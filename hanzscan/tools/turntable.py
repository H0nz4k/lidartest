"""One-way turntable planning and optional active-low GPIO17 index diagnostics."""

import shutil
import threading

from motor_test import pulse_rate


def durations(steps, turns, lo, hi, ramp):
    """One ramp at either end of the whole scan. Skip constant-rate interior."""
    total = steps * turns
    edge = min(ramp, total // 2)
    result = [steps / hi] * turns
    if lo != hi:
        for i in range(edge):
            extra = 1 / pulse_rate(i, total, ramp, lo, hi) - 1 / hi
            result[i // steps] += extra
            result[(total - 1 - i) // steps] += extra
    return tuple(result)


def hd_start(target):
    return max(1., min(100., target / 2))


def hd_width(steps, ramp):
    # Keep the start, centred transitions and finish disjoint even on small rigs.
    return min(max(2, ramp), steps // 2)


def hd_rate(i, steps, rates, width, cap=None):
    """Cubic ease at either end and across seams. Match step_native.c."""
    turn, offset = divmod(i, steps)
    left = offset < steps // 2
    distance = offset if left else steps - 1 - offset
    target = rates[turn]
    if distance >= width:
        return target
    other = turn - 1 if left else turn + 1
    if not 0 <= other < len(rates):
        start = hd_start(target)
        if cap is not None:
            start = min(start, cap)
        t = distance / width
        return start + (target - start) * (t * t * (3 - 2 * t))
    # Sample at pulse centres, symmetrically around the boundary.
    t = .5 - (distance + .5) / width
    if t <= 0:
        return target
    return target + (rates[other] - target) * (t * t * (3 - 2 * t))


def hd_durations(steps, rates, width, cap=None):
    """Sum only the two changing regions. Repeated turns share the result."""
    cache = {}
    result = []
    for j, rate in enumerate(rates):
        key = (rates[j-1] if j else None, rate, rates[j+1] if j+1 < len(rates) else None)
        if key not in cache:
            left = width if j == 0 else width // 2
            right = width if j == len(rates)-1 else width // 2
            a, b = j * steps, (j+1) * steps
            seconds = (steps-left-right) / rate
            for region in (range(a, a+left), range(b-right, b)):
                seconds += sum(1 / hd_rate(i, steps, rates, width, cap) for i in region)
            cache[key] = seconds
        result.append(cache[key])
    return tuple(result)


def require_space(folder, seconds):
    # Budget for CSV, raw/colour PLY, temporary SQLite bins and filtered PLY.
    needed = int(seconds * 1_000_000) + 128 * 1024**2
    if shutil.disk_usage(folder).free < needed:
        raise ValueError(f"Odhad místa pro sken je {needed / 1e9:.2f} GB. Sniž počet otáček.")


class HallIndex:
    """An independent observation. Never drive or re-zero STEP from an index."""
    def __init__(self, motor, spr, device=None):
        if device is None:
            from gpiozero import DigitalInputDevice
            device = DigitalInputDevice
        self.motor = motor
        self.spr = spr
        self.edges = []
        self.lock = threading.Lock()
        self.pin = device(17, pull_up=True)
        try:
            self.pin.when_activated = self.mark
        except Exception:
            self.pin.close()
            raise

    def mark(self):
        with self.lock:
            n = self.motor.pulses
            if n and (not self.edges or n - self.edges[-1] >= self.spr // 10):
                self.edges.append(n)

    def report(self, final=False):
        with self.lock:
            edges = self.edges.copy()
        deltas = [b - a - self.spr for a, b in zip(edges, edges[1:])]
        n = self.motor.pulses
        stale = n - (edges[-1] if edges else 0) > 1.1 * self.spr
        warning = ""
        if stale or (final and n >= self.spr and not edges):
            warning = "Chybí průchod magnetu"
        elif any(abs(d) > max(3, self.spr * .01) for d in deltas):
            warning = "Zkontroluj převod, prokluz a magnet"
        return dict(edges=edges, errors_steps=deltas, warning=warning)

    def close(self):
        self.pin.close()
