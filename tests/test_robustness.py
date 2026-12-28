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


if __name__ == "__main__":
    unittest.main()
