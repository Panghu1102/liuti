import unittest

from measurement import Measurement, MeasurementState


class MeasurementTests(unittest.TestCase):
    def test_pause_excludes_disconnected_interval_and_resumes(self) -> None:
        measurement = Measurement(channel_area=590.0, max_sample_gap=10.0)
        self.assertTrue(measurement.start())
        measurement.process_voltage(2.0, timestamp=0.0)
        measurement.process_voltage(2.0, timestamp=5.0)

        self.assertTrue(measurement.pause())
        measurement.process_voltage(2.0, timestamp=15.0)
        measurement.process_voltage(2.0, timestamp=20.0)

        snapshot = measurement.snapshot()
        self.assertEqual(snapshot.effective_seconds, 10.0)
        self.assertAlmostEqual(snapshot.total_volume, 10.0 * snapshot.last_flow)
        self.assertEqual(snapshot.state, MeasurementState.RUNNING)

    def test_invalid_voltage_pauses_and_discards_missing_interval(self) -> None:
        measurement = Measurement(channel_area=590.0)
        measurement.start()
        measurement.process_voltage(2.0, timestamp=0.0)
        with self.assertRaises(ValueError):
            measurement.process_voltage(float("nan"), timestamp=5.0)
        self.assertEqual(measurement.state, MeasurementState.PAUSED)
        measurement.process_voltage(2.0, timestamp=20.0)
        self.assertEqual(measurement.effective_seconds, 0.0)

    def test_stop_freezes_results_and_ignores_later_samples(self) -> None:
        measurement = Measurement(channel_area=590.0, max_sample_gap=10.0)
        measurement.start()
        measurement.process_voltage(2.0, timestamp=0.0)
        measurement.process_voltage(2.0, timestamp=5.0)
        self.assertTrue(measurement.stop())
        frozen = measurement.snapshot()

        measurement.process_voltage(4.0, timestamp=10.0)
        after = measurement.snapshot()
        self.assertEqual(after, frozen)
        self.assertEqual(after.state, MeasurementState.STOPPED)
        self.assertFalse(measurement.start())

    def test_start_and_stop_are_idempotent(self) -> None:
        measurement = Measurement()
        self.assertTrue(measurement.start())
        self.assertFalse(measurement.start())
        self.assertTrue(measurement.stop())
        self.assertFalse(measurement.stop())


if __name__ == "__main__":
    unittest.main()
