import glob
import unittest

from tests.helpers import MOCK_ENGINE, AppTestCase, make_app


class UndoTest(AppTestCase):
    async def test_undo_takes_back_one_exchange(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "C3")
            await self.command(gotui, pilot, "D4")
            before = list(gotui.move_history)
            await self.command(gotui, pilot, "u")
            self.assertEqual(gotui.move_history, before[:2])
            self.assertEqual(gotui.side_to_move, "B")

    async def test_undo_without_moves(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "u")
            self.assertEqual(gotui.move_history, [])
            self.assertEqual(gotui.side_to_move, "B")


class HintAndScoreTest(AppTestCase):
    async def test_hint_does_not_move(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            output = await self.command(gotui, pilot, "hint")
            self.assertIn("Hint for Black: E5", output)
            self.assertEqual(gotui.move_history, [])

    async def test_score_from_analysis(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            self.assertIn("Black ahead by 3.5 points", await self.command(gotui, pilot, "so"))

    async def test_engine_without_either(self):
        gotui = make_app(MOCK_ENGINE)
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            self.assertIn("can't give a hint", await self.command(gotui, pilot, "ht"))
            self.assertIn("can't estimate the score", await self.command(gotui, pilot, "score"))
            self.assertFalse(gotui.game_over)


class PlayFromTest(AppTestCase):
    async def test_drop_later_moves_and_keep_the_old_game(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "C3")
            await self.command(gotui, pilot, "D4")
            old = list(gotui.move_history)
            await self.command(gotui, pilot, "rv 2")
            output = await self.command(gotui, pilot, "playfrom")
            self.assertIn("2 later move(s) dropped", output)
            self.assertFalse(gotui.review_mode)
            self.assertEqual(gotui.move_history, old[:2])
            self.assertEqual(gotui.side_to_move, "B")
            [backup] = glob.glob("game_*_playfrom.sgf")
            with open(backup, encoding="utf-8") as f:
                self.assertEqual(f.read().count(";B["), 2)
            board = gotui.engine.send("showboard").text
            self.assertIn("2 moves played", board)

    async def test_engine_moves_when_it_is_its_turn(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "C3")
            await self.command(gotui, pilot, "D4")
            await self.command(gotui, pilot, "rv 1")
            await self.command(gotui, pilot, "pf")
            self.assertEqual(len(gotui.move_history), 2)
            self.assertEqual(gotui.side_to_move, "B")

    async def test_needs_review_mode(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            self.assertIn("Not in review mode", await self.command(gotui, pilot, "playfrom"))


if __name__ == "__main__":
    unittest.main()
