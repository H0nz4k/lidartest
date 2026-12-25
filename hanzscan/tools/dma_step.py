"""Finite, double-buffered STEP waveforms on a dedicated local pigpiod."""
import queue
import time

from motor_test import pulse_rate
from turntable import hd_width, hd_rate

PIN = 23
MASK = 1 << PIN
WRAP = 0xffffffff
BLOCK_US = 120_000
HIGH_US = 50


def connect():
    try:
        import pigpio
    except ImportError as exc:
        raise RuntimeError("DMA vyžaduje python3-pigpio") from exc
    # pigpiod v79 -l binds only ::1 when an IPv6 socket is available.
    # Stay on loopback even if the caller has set PIGPIO_ADDR.
    for host in ("::1", "127.0.0.1"):
        pi = pigpio.pi(host, 8888, show_errors=False)
        if pi.connected:
            break
    else:
        raise RuntimeError("Lokální pigpiod neodpovídá na [::1]:8888 ani 127.0.0.1:8888")
    try:
        if not hasattr(pi, "wave_create_and_pad"):
            raise RuntimeError("Aktualizuj python3-pigpio (chybí wave_create_and_pad)")
        if pi.wave_tx_busy():
            raise RuntimeError("pigpiod již vysílá, DMA vyžaduje vlastní instanci")
        return pi, pigpio
    except BaseException:
        pi.stop()
        raise


def check_daemon():
    pi, _ = connect()
    pi.stop()


def clock_origin(pi):
    # Map pigpio's wrapping tick to CLOCK_MONOTONIC at the shortest local RTT.
    samples = []
    for _ in range(4):
        before = time.monotonic_ns() // 1000
        tick = pi.get_current_tick()
        after = time.monotonic_ns() // 1000
        samples.append((after - before, (before + after) // 2, tick))
    _, us, tick = min(samples)
    return us, tick


class DmaStep:
    def __init__(self, disable):
        self.disable = disable
        self.ids = set()
        self.active = False
        self.pi, self.lib = connect()
        try:
            self.pi.write(PIN, 0)
            self.edges = queue.SimpleQueue()
            self.cb = self.pi.callback(PIN, self.lib.RISING_EDGE,
                                       lambda pin, level, tick: self.edges.put(tick))
        except BaseException:
            self.pi.stop()
            raise

    def _delete(self, wid):
        self.pi.wave_delete(wid)
        self.ids.remove(wid)

    def off(self):
        if self.active:
            self.pi.wave_tx_stop()
            if self.pi.wave_tx_busy():
                raise RuntimeError("DMA stále vysílá, odpoj VMOT")
            self.active = False
        self.pi.write(PIN, 0)
        if self.pi.read(PIN) != 0:
            raise RuntimeError("STEP není LOW, odpoj VMOT")
        for wid in list(self.ids):
            self._delete(wid)

    def close(self):
        try:
            self.cb.cancel()
        finally:
            self.pi.stop()

    def run(self, delta, profile, history, stop, beat, pulses, lease, *, turn_steps=0, speeds=(), cap=None):
        pi, lib = self.pi, self.lib
        count, sign = abs(delta), 1 if delta > 0 else -1
        lo, hi, ramp = profile
        if speeds and (turn_steps <= 0 or count != turn_steps * len(speeds)):
            raise ValueError("Chybný počet otáček DMA")

        width = ramp if cap is not None and len(speeds)==1 else hd_width(turn_steps, ramp)
        def period(i):
            rate = hd_rate(i, turn_steps, speeds, width, cap) if speeds else pulse_rate(i, count, ramp, lo, hi)
            if not 1 <= rate <= 3200:
                raise ValueError("DMA vyžaduje 1–3200 STEP/s")
            return round(1_000_000 / rate)

        def guard():
            if stop.value:
                raise InterruptedError("STOP")
            last = beat.value
            age = (int(time.monotonic() * 1000) - last) & WRAP
            if age > lease:
                raise InterruptedError(f"Watchdog DMA: řídicí proces na Pi se neohlásil {age} ms (limit {lease} ms)")

        def create(start):
            data = []
            duration = 0
            end = start
            while end < count and duration < BLOCK_US:
                us = period(end)
                data.extend((lib.pulse(MASK, 0, HIGH_US), lib.pulse(0, MASK, us - HIGH_US)))
                duration += us
                end += 1
            guard()
            pi.wave_add_new()
            pi.wave_add_generic(data)
            # Equal resource slots allow reusing one while its neighbour runs.
            wid = pi.wave_create_and_pad(45)
            self.ids.add(wid)
            return wid, end, duration / 1e6

        seen = 0
        confirmed = 0
        stamp, previous = clock_origin(pi)

        def collect():
            nonlocal seen, stamp, previous
            while True:
                try:
                    tick = self.edges.get_nowait()
                except queue.Empty:
                    break
                dt = (tick - previous) & WRAP
                if dt > 0x7fffffff or seen >= count:
                    raise RuntimeError("Neočekávaná hrana STEP")
                if seen:
                    expected = period(seen - 1)
                    history.observe(dt * 1000, expected * 1000)
                    if abs(dt - expected) > max(100, expected // 2):
                        raise RuntimeError("Výpadek časování nebo odečtu STEP")
                stamp += dt
                previous = tick
                history.record(history.current.value + sign, stamp / 1000)
                pulses.value += 1
                seen += 1

        try:
            guard()
            current, end, duration = create(0)
            guard()
            self.active = True
            pi.wave_send_using_mode(current, lib.WAVE_MODE_ONE_SHOT)
            while True:
                deadline = time.monotonic() + duration + .25
                following = None
                if end < count:
                    following, next_end, next_duration = create(end)
                    guard()
                    if pi.wave_tx_at() != current:
                        raise RuntimeError("DMA nestihlo připravit další blok")
                    pi.wave_send_using_mode(following, lib.WAVE_MODE_ONE_SHOT_SYNC)
                while True:
                    guard()
                    collect()
                    at = pi.wave_tx_at()
                    if at == following or at == lib.NO_TX_WAVE:
                        break
                    if time.monotonic() > deadline:
                        raise RuntimeError("DMA nedokončilo blok")
                    time.sleep(.001)
                if at == lib.NO_TX_WAVE:
                    # A very short final block may finish between two polls.
                    if following is not None and next_end != count:
                        raise RuntimeError("Předčasný konec DMA")
                    break
                self._delete(current)
                collect()
                if seen <= confirmed:
                    raise RuntimeError("Chybí zpětný odečet GPIO23")
                confirmed = end
                current, end, duration = following, next_end, next_duration
            deadline = time.monotonic() + .15
            while seen < count:
                guard()
                collect()
                if seen < count:
                    if time.monotonic() > deadline:
                        raise RuntimeError(f"DMA: zachyceno {seen}/{count} hran STEP")
                    time.sleep(.001)
            self.off()
        except BaseException:
            # Drop active-low EN before any daemon round trip, even on SIGTERM.
            try:
                self.disable()
            finally:
                self.off()
            raise


if __name__ == "__main__":
    try:
        check_daemon()
    except (RuntimeError, OSError) as exc:
        raise SystemExit(f"Kontrola DMA selhala. {exc}") from None
