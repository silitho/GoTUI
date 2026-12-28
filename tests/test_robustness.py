import os
import sys
import unittest

from tests.helpers import ROOT, AppTestCase, make_app

from gtp_engine import GTPEngine

NOISY = os.path.join(ROOT, "testing", "noisy_engine.py")


class StderrTest(unittest.TestCase):
    def test_talkative_engine_keeps_answering(self):
        engine = GTPEngine(sys.executable, [NOISY])
        engine.start()
        self.addCleanup(engine.kill)
        for _ in range(40):  # 200 KB, far more than a pipe holds
            self.assertTrue(engine.send("name", timeout=5).ok)
        self.assertIn("noise 049", engine.read_stderr())


class BracketTest(AppTestCase):
    async def test_brackets_are_shown_as_typed(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            for text in ("[/]", "/[bold]", "loadsgf [/x].sgf", "set [/] [b]", "export [/]"):
                output = await self.command(gotui, pilot, text)
                self.assertIn(f"> {text}", output)
            self.assertTrue(gotui.is_running)


class ReviewEngineDiesTest(AppTestCase):
    async def test_review_is_left_and_the_game_goes_on(self):
        gotui = make_app(NOISY)
        gotui.engine.args.append("marker")  # this first instance survives
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "D4")
            output = await self.command(gotui, pilot, "review")
            self.assertIn("The review engine failed", output)
            self.assertIn("out of [memory]", output)
            self.assertFalse(gotui.review_mode)
            self.assertNotIn("error", await self.command(gotui, pilot, "E5"))


class NextTimeControlTest(AppTestCase):
    async def test_set_main_time_waits_for_the_next_game(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "set main-time 600")
            self.assertFalse(gotui.time_control_enabled)
            self.assertNotIn("lost on time", await self.command(gotui, pilot, "D4"))
            self.assertFalse(gotui.game_over)
            await self.command(gotui, pilot, "new")
            self.assertTrue(gotui.time_control_enabled)
            self.assertEqual(gotui.clocks["B"]["main"], 600.0)



class ClockAndResultTest(AppTestCase):
    async def test_japanese_periods_and_time_loss(self):
        gotui = make_app(byoyomi_time=30, byoyomi_periods=3, autosave=True)
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            gotui._consume_byoyomi("W", 70)
            self.assertEqual(gotui.clocks["W"]["byo_periods"], 1)
            await self.command(gotui, pilot, "D4")
            gotui.turn_started_at -= 200
            gotui._tick_clock_display()
            self.assertEqual(gotui.game_result, "W+T")
            with open("autosave.sgf", encoding="utf-8") as f:
                self.assertIn("RE[W+T]", f.read())
            await self.command(gotui, pilot, "restart")
            self.assertTrue(gotui.game_over)
            self.assertEqual(gotui.game_result, "W+T")

    async def test_restart_keeps_a_resignation(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "D4")
            await self.command(gotui, pilot, "resign")
            await self.command(gotui, pilot, "restart")
            self.assertEqual((gotui.game_over, gotui.game_result), (True, "W+Resign"))
            await self.command(gotui, pilot, "undo")
            self.assertFalse(gotui.game_over)
            self.assertEqual(gotui.side_to_move, "B")

    async def test_undo_after_the_engine_resigned(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "D4")
            # As after an engine resignation: our move, no answer.
            gotui.move_history.append(("B", "E5"))
            gotui.game_over, gotui.game_result = True, "B+Resign"
            await self.command(gotui, pilot, "undo")
            self.assertEqual(len(gotui.move_history), 2)
            self.assertEqual(gotui.side_to_move, "B")

    async def test_loaded_result_stays_until_played_on(self):
        with open("r.sgf", "w", encoding="utf-8") as f:
            f.write("(;GM[1]SZ[9]RE[B+R];B[cc];W[gg])")
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "loadsgf r.sgf")
            self.assertIn("RE[B+R]", gotui._generate_sgf())
            await self.command(gotui, pilot, "D4")
            self.assertNotIn("RE[", gotui._generate_sgf())

    async def test_set_checks_values_and_works_in_review(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            self.assertIn("Invalid value", await self.command(gotui, pilot, "set size 30"))
            self.assertEqual(gotui.next_board_size, 9)
            await self.command(gotui, pilot, "D4")
            await self.command(gotui, pilot, "review")
            await self.command(gotui, pilot, "set size 13")
            self.assertEqual(gotui.next_board_size, 13)


if __name__ == "__main__":
    unittest.main()
