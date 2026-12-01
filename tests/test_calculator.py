import unittest
import math

from Arduino import voltage_to_force, voltage_to_velocity
from calculator import FlowIntegrator, volume_flow
from config import A_JET, ALPHA_DEG, ETA, K, RHO, V0, V1


class CalculatorTests(unittest.TestCase):
    def test_volume_flow(self) -> None:
        self.assertEqual(volume_flow(2.0, 590.0), 1180.0)

    def test_original_voltage_and_velocity_formula_is_unchanged(self) -> None:
        voltage = 2.0
        force = K * max(voltage - V0, 0.0)
        expected_velocity = force / (
            ETA * RHO * A_JET * V1 * math.cos(math.radians(ALPHA_DEG)) ** 2
        )
        self.assertEqual(voltage_to_force(voltage, K, V0), force)
        self.assertEqual(voltage_to_velocity(voltage), expected_velocity)

    def test_constant_flow_integrates_actual_elapsed_time(self) -> None:
        integrator = FlowIntegrator(channel_area=590.0, max_sample_gap=10.0)
        integrator.add_sample(1180.0, 0.0)
        result = integrator.add_sample(1180.0, 10.0)
        self.assertEqual(result.added_volume, 11800.0)
        self.assertEqual(result.elapsed_seconds, 10.0)

    def test_changing_flow_uses_left_rectangle_intervals(self) -> None:
        integrator = FlowIntegrator(channel_area=590.0, max_sample_gap=5.0)
        first = integrator.add_sample(1180.0, 0.0)
        second = integrator.add_sample(590.0, 5.0)
        third = integrator.add_sample(0.0, 10.0)
        self.assertEqual(first.added_volume, 0.0)
        self.assertEqual(second.added_volume, 5900.0)
        self.assertEqual(third.added_volume, 2950.0)
        self.assertEqual(
            second.added_volume + third.added_volume,
            1180.0 * 5.0 + 590.0 * 5.0,
        )

    def test_first_sample_and_large_gap_do_not_integrate_unknown_time(self) -> None:
        integrator = FlowIntegrator(channel_area=590.0, max_sample_gap=2.0)
        first = integrator.add_sample(1180.0, 0.0)
        gap = integrator.add_sample(1180.0, 10.0)
        next_interval = integrator.add_sample(1180.0, 11.0)
        self.assertEqual(first.added_volume, 0.0)
        self.assertTrue(gap.gap_detected)
        self.assertEqual(gap.added_volume, 0.0)
        self.assertEqual(next_interval.added_volume, 1180.0)


if __name__ == "__main__":
    unittest.main()
