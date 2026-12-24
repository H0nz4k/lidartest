#!/usr/bin/env python3
"""Standalone Raspberry Pi 3B+ A4988 bench test (no LiDAR or XIAO required)."""
import argparse
from contextlib import ExitStack
from math import isfinite
from time import sleep

# BCM numbering, not physical header pins.
PIN_ENABLE, PIN_STEP, PIN_DIR = 25, 23, 24
FULL_STEPS_PER_REV = 200
MICROSTEPS = (1, 2, 4, 8, 16)


def pulse_rate(index, count, ramp_steps, min_speed, max_speed):
    """Match the smooth, symmetric ramp tested on the real motor."""
    ramp = min(index / ramp_steps, (count - 1 - index) / ramp_steps, 1)
    return min_speed + (max_speed - min_speed) * ramp


def build_plan(microsteps, degrees, max_speed=None):
    if microsteps not in MICROSTEPS or not isfinite(degrees) or not 0 < degrees <= 360:
        raise ValueError("Mikrokroky 1/2/4/8/16 a úhel v rozsahu (0, 360].")
    steps_per_rev = FULL_STEPS_PER_REV * microsteps
    count = round(steps_per_rev * degrees / 360)
    if count < 1:
        raise ValueError("Úhel je menší než jeden mikrokrok.")
    # Keep the verified 60 rpm theoretical ceiling even if DIP settings change.
    ceiling = float(steps_per_rev)
    speed = ceiling if max_speed is None else max_speed
    if not isfinite(speed) or not 0 < speed <= ceiling:
        raise ValueError(f"--max-speed musí být >0 a <= {ceiling:g} impulsů/s.")
    return count, 50 * microsteps, min(300 * microsteps / 16, speed), speed


def run_motor(output_device, plan, wait=sleep):
    count, ramp_steps, min_speed, max_speed = plan
    with ExitStack() as stack:
        # EN is active LOW: initial logical OFF drives it HIGH.
        en = stack.enter_context(output_device(PIN_ENABLE, active_high=False, initial_value=False))
        step = stack.enter_context(output_device(PIN_STEP, initial_value=False))
        direction = stack.enter_context(output_device(PIN_DIR, initial_value=False))
        try:
            en.on()
            for forward in (True, False):
                direction.value = forward
                wait(0.1)
                for i in range(count):
                    delay = 1 / (2 * pulse_rate(i, count, ramp_steps, min_speed, max_speed))
                    step.on()
                    wait(delay)
                    step.off()
                    wait(delay)
                wait(0.5)
        finally:
            # Release holding current even on Ctrl+C or errors.
            en.off()
            step.off()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--microsteps", type=int, choices=MICROSTEPS, default=16,
                        help="Musí odpovídat fyzickému DIP, výchozí 16.")
    parser.add_argument("--degrees", type=float, default=360,
                        help="Nominální úhel tam a zpět (max. 360°, výchozí 360).")
    parser.add_argument("--max-speed", type=float, default=None,
                        help="Max. impulzů STEP za sekundu; výchozí 200 x microsteps.")
    parser.add_argument("--run", action="store_true",
                        help="Výslovně povolí pohyb; pouze volný motor na stole.")
    args = parser.parse_args(argv)
    try:
        plan = build_plan(args.microsteps, args.degrees, args.max_speed)
    except ValueError as exc:
        parser.error(str(exc))
    count, ramp, low, high = plan
    actual_angle = 360 * count / (FULL_STEPS_PER_REV * args.microsteps)
    print(f"DIP 1/{args.microsteps}: {count} impulzů na směr, "
          f"{actual_angle:.3f}° nominálně, {low:g}–{high:g} impulzů/s, ramp {ramp}.",
          flush=True)
    if not args.run:
        print("Bez pohybu. Po kontrole DIP, kabelů a volné osy spusť s --run.")
        return 0
    try:
        from gpiozero import OutputDevice
    except ImportError:
        print("Chybí gpiozero: sudo apt install -y python3-gpiozero python3-lgpio")
        return 2
    try:
        run_motor(OutputDevice, plan)
    except KeyboardInterrupt:
        print("\nPřerušeno; EN deaktivován (hardwarový pull-up nutný po uvolnění GPIO).")
        return 130
    print("Hotovo: dva směry, EN deaktivován; skutečný úhel ověř mechanicky.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
