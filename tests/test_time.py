import time
import unittest

from tests.helpers import make_app


class TimeControlTest(unittest.TestCase):
    def move(self, gotui, seconds: float, color: str = "B") -> None:
        """Let `color` spend `seconds` on one move."""
        gotui.turn_color = color
        gotui.turn_started_at = time.monotonic() - seconds
        gotui._stop_clock_and_deduct()

    def test_japanese(self):
        gotui = make_app(main_time=10, byoyomi_time=30, byoyomi_periods=2)
        self.move(gotui, 4)
        self.assertAlmostEqual(gotui.clocks["B"]["main"], 6, delta=0.5)
        self.move(gotui, 16)  # 10 s over main time, inside one period
        self.assertEqual(gotui.clocks["B"]["byo_periods"], 2)
        self.move(gotui, 31)
        self.assertEqual(gotui.clocks["B"]["byo_periods"], 1)
        self.assertFalse(gotui.clocks["B"]["time_up"])
        self.move(gotui, 31)
        self.assertTrue(gotui.clocks["B"]["time_up"])
        self.assertFalse(gotui.clocks["W"]["time_up"])

    def test_canadian(self):
        gotui = make_app(time_system="canadian", byoyomi_time=60, byoyomi_stones=2)
        self.move(gotui, 20)
        self.assertEqual(gotui.clocks["B"]["byo_stones_left"], 1)
        self.move(gotui, 20)  # period completed: fresh time and stones
        self.assertEqual(gotui.clocks["B"]["byo_stones_left"], 2)
        self.assertEqual(gotui.clocks["B"]["byo_time"], 60)
        self.move(gotui, 61)
        self.assertTrue(gotui.clocks["B"]["time_up"])

    def test_fischer(self):
        gotui = make_app(time_system="fischer", main_time=20, fischer_increment=5)
        self.move(gotui, 8)
        self.assertAlmostEqual(gotui.clocks["B"]["main"], 17, delta=0.5)
        self.move(gotui, 18)
        self.assertTrue(gotui.clocks["B"]["time_up"])


if __name__ == "__main__":
    unittest.main()
