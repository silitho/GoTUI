import unittest

from tests.helpers import AppTestCase, make_app

import stats


def game(result: str, handicap: int = 0, komi: float = 6.5, color: str = "B") -> dict:
    return {"color": color, "handicap": handicap, "komi": komi, "outcome": result}


class SuggestTest(unittest.TestCase):
    def test_three_in_a_row_move_one_step(self):
        self.assertEqual(stats.suggest([game("loss")] * 3, 19)[:2], (0, 0.5))
        self.assertEqual(stats.suggest([game("loss", komi=0.5)] * 3, 19)[:2], (2, 0.5))
        self.assertEqual(stats.suggest([game("win")] * 3, 19)[:2], (0, 13.5))
        # As White, winning means Black gets more.
        self.assertEqual(stats.suggest([game("win", color="W")] * 3, 19)[:2], (0, 0.5))

    def test_otherwise_it_stays(self):
        self.assertIsNone(stats.suggest([], 19))
        self.assertEqual(stats.suggest([game("loss"), game("win"), game("loss")], 19)[:2], (0, 6.5))
        self.assertEqual(stats.suggest([game("loss", 4, 0.5)] * 3, 7)[:2], (4, 0.5))


class RecordingTest(AppTestCase):
    async def test_results_are_recorded_and_applied(self):
        gotui = make_app(stats_file="s.json")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            for _ in range(3):
                await self.command(gotui, pilot, "D4")
                await self.command(gotui, pilot, "resign")
                await self.command(gotui, pilot, "restart")  # must not count twice
                self.assertEqual(len(stats.load("s.json")), _ + 1)
                if _ < 2:
                    await self.command(gotui, pilot, "new")
            self.assertIn("handicap 0, komi 0.5", await self.command(gotui, pilot, "stats"))
            await self.command(gotui, pilot, "stats apply")
            self.assertEqual(gotui.next_komi, 0.5)
            await self.command(gotui, pilot, "undo")
            self.assertEqual(len(stats.load("s.json")), 2)

    async def test_a_broken_file_is_left_alone(self):
        with open("s.json", "w", encoding="utf-8") as f:
            f.write("{oops")
        gotui = make_app(stats_file="s.json")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "D4")
            self.assertIn("Could not record", await self.command(gotui, pilot, "resign"))
        with open("s.json", encoding="utf-8") as f:
            self.assertEqual(f.read(), "{oops")


if __name__ == "__main__":
    unittest.main()
