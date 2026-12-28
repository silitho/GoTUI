import glob
import unittest

from tests.helpers import FAKE_KATAGO, MOCK_ENGINE, AppTestCase, make_app

import sys


def two_engines(second: str = FAKE_KATAGO, **kwargs):
    return make_app(engine2_path=sys.executable, engine2_args=[second], **kwargs)


class CompareTest(AppTestCase):
    async def test_side_by_side_with_history(self):
        gotui = two_engines()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "compare")
            await self.command(gotui, pilot, "C3")
            output = await self.command(gotui, pilot, "cp")
            self.assertIn("Move 1, White to play", output)
            self.assertIn("1. D4", output)
            self.assertEqual(len(gotui.compare_history), 2)

    async def test_engine_without_analysis(self):
        gotui = two_engines(MOCK_ENGINE)
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            self.assertIn("(no analysis)", await self.command(gotui, pilot, "compare"))

    async def test_needs_two_engines(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            self.assertIn("needs two engines", await self.command(gotui, pilot, "compare"))
            self.assertIn("needs two engines", await self.command(gotui, pilot, "to 2"))


class TournamentTest(AppTestCase):
    async def test_colors_alternate_and_results_are_counted(self):
        gotui = two_engines(size=3)
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            engines = (gotui.engine, gotui.engine2)
            # The fake engine passes once the 3x3 board is full.
            output = await self.command(gotui, pilot, "tournament 2")
            self.assertIn("Tournament finished: 2 game(s)", output)
            # final_score of the fake engine is always "0.5": no winner named.
            self.assertIn("without result: 2", output)
            self.assertEqual((gotui.engine, gotui.engine2), engines)
            self.assertEqual(len(glob.glob("game_*_tournament_*.sgf")), 2)

    def test_result(self):
        gotui = make_app()
        for result, black in (("B+3.5", True), ("W+Resign", False), ("0", None), (None, None)):
            gotui.game_result = result
            self.assertIs(gotui._black_won(), black)


if __name__ == "__main__":
    unittest.main()
