import tempfile
import unittest
from pathlib import Path

from pscad_mcp.analysis import Channel, analyse_signal, frequency_metrics, load_csv


class ChannelValidationTests(unittest.TestCase):
    def test_rejects_non_monotonic_time(self):
        with self.assertRaises(ValueError):
            Channel("V", "pu", (0.0, 0.2, 0.1), (1.0, 1.0, 1.0))

    def test_rejects_mismatched_lengths(self):
        with self.assertRaises(ValueError):
            Channel("V", "pu", (0.0, 1.0), (1.0,))


class MetricsTests(unittest.TestCase):
    def test_signal_metrics_known_values(self):
        channel = Channel(
            "POI_V", "pu",
            (0.0, 1.0, 2.0, 3.0, 4.0),
            (1.0, 1.2, 1.1, 1.0, 1.0),
        )
        result = analyse_signal(
            channel,
            initial_window_s=(0.0, 0.0),
            final_window_s=(3.0, 4.0),
            settling_tolerance=0.01,
        )
        self.assertAlmostEqual(result.initial_mean, 1.0)
        self.assertAlmostEqual(result.final_mean, 1.0)
        self.assertAlmostEqual(result.maximum, 1.2)
        self.assertAlmostEqual(result.minimum, 1.0)
        self.assertEqual(result.settling_time_s, 3.0)

    def test_frequency_metrics_known_values(self):
        channel = Channel(
            "F", "Hz",
            (0.0, 1.0, 2.0, 3.0),
            (50.0, 49.8, 49.9, 50.0),
        )
        result = frequency_metrics(
            channel,
            nominal_frequency_hz=50.0,
            initial_window_s=(0.0, 0.0),
            final_window_s=(3.0, 3.0),
        )
        self.assertAlmostEqual(result["nadir_hz"], 49.8)
        self.assertAlmostEqual(result["peak_absolute_rocof_hz_per_s"], 0.2)

    def test_rejects_wrong_frequency_unit(self):
        channel = Channel("F", "pu", (0.0, 1.0), (1.0, 1.0))
        with self.assertRaises(ValueError):
            frequency_metrics(
                channel, nominal_frequency_hz=50.0,
                initial_window_s=(0.0, 0.0), final_window_s=(1.0, 1.0)
            )


class CsvImportTests(unittest.TestCase):
    def test_loads_wide_csv(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "case.csv"
            path.write_text(
                "time,POI_V,SynCon_Q\n0,1.0,10\n1,0.98,12\n",
                encoding="utf-8",
            )
            dataset = load_csv(
                path, units={"POI_V": "pu", "SynCon_Q": "MVAr"},
                software="PSCAD"
            )
            self.assertEqual(dataset.software, "PSCAD")
            self.assertEqual(dataset.channels["POI_V"].values, (1.0, 0.98))
            self.assertEqual(dataset.channels["SynCon_Q"].unit, "MVAr")


if __name__ == "__main__":
    unittest.main()
