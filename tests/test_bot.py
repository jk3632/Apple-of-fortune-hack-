import unittest

from bot import MarketSnapshot, DISCLAIMER, format_snapshot


class MarketSnapshotTests(unittest.TestCase):
    def test_format_snapshot_includes_required_fields(self):
        snapshot = MarketSnapshot(
            symbol="AAPL",
            name="Apple Inc.",
            currency="USD",
            price=225.0,
            previous_close=220.0,
            change_percent=2.2727,
            volume=123456,
            fifty_two_week_high=230.0,
            fifty_two_week_low=180.0,
        )

        output = format_snapshot(snapshot)

        self.assertIn("AAPL", output)
        self.assertIn("225.00", output)
        self.assertIn("+2.27%", output)
        self.assertIn("123,456", output)

    def test_disclaimer_is_not_empty(self):
        self.assertIn("Educational", DISCLAIMER)
        self.assertIn("financial professional", DISCLAIMER)


if __name__ == "__main__":
    unittest.main()
