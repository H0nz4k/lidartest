#!/usr/bin/env python3
"""Offline verification: no GPIO or motor necessary."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import motor_test as motor


class Pin:
    def __init__(self, number, active_high=True, initial_value=False):
        self.number = number
        self.active_high = active_high
        self.value = initial_value
        self.pulses = 0

    def on(self):
        self.value = True
        self.pulses += 1

    def off(self):
        self.value = False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class MotorTest(unittest.TestCase):
    def test_verified_profile(self):
        self.assertEqual(motor.build_plan(16, 360), (3200, 800, 300, 3200))
        self.assertEqual(motor.build_plan(16, 90)[0], 800)
        self.assertEqual(motor.build_plan(1, 90)[0], 50)
        self.assertEqual(motor.build_plan(1, 360)[3], 200)

    def test_symmetric_ramp(self):
        rates = [motor.pulse_rate(i, 3200, 800, 300, 3200) for i in range(3200)]
        self.assertEqual(rates, rates[::-1])
        self.assertEqual(rates[0], 300)
        self.assertEqual(rates[800], 3200)
        self.assertEqual(rates[-1], 300)
        self.assertEqual(rates[:801], sorted(rates[:801]))

    def test_invalid_plan(self):
        for args in [(32, 90, None), (16, 361, None), (16, 0, None),
                     (16, float("nan"), None), (16, 90, 3201), (1, 90, 3200)]:
            with self.assertRaises(ValueError):
                motor.build_plan(*args)

    def test_roundtrip(self):
        pins = {}
        def create(n, **kwargs):
            pins[n] = Pin(n, **kwargs)
            return pins[n]
        motor.run_motor(create, motor.build_plan(16, 360), wait=lambda _: None)
        self.assertEqual(pins[23].pulses, 6400)
        self.assertFalse(pins[25].active_high)
        self.assertFalse(pins[25].value)
        self.assertFalse(pins[23].value)
        self.assertFalse(pins[24].value)

    def test_interrupt_disables_output(self):
        pins = {}
        def create(n, **kwargs):
            pins[n] = Pin(n, **kwargs)
            return pins[n]
        def interrupt(_):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            motor.run_motor(create, motor.build_plan(16, 360), wait=interrupt)
        self.assertFalse(pins[25].value)
        self.assertFalse(pins[23].value)


if __name__ == "__main__":
    unittest.main()
