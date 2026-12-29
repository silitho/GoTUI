import sys
import unittest

from gtp_engine import GTPResponse
from tests.helpers import FAKE_KATAGO, AppTestCase, make_app


class NewGameSizeTest(AppTestCase):
    async def test_size_argument(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            komi = gotui.komi
            await self.command(gotui, pilot, "new 19")
            self.assertEqual((gotui.board_size, gotui.komi), (19, komi))
            await self.command(gotui, pilot, "n")
            self.assertEqual(gotui.board_size, 19)
            await self.command(gotui, pilot, "n 13")
            self.assertEqual(gotui.board_size, 13)

    async def test_bad_size_keeps_the_game(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "C3")
            moves = list(gotui.move_history)
            for text in ("new 1", "new 5", "new 25", "new x", "n 9 9"):
                log = await self.command(gotui, pilot, text)
                self.assertIn("Usage: new [9|13|19]", log)
                self.assertEqual((gotui.move_history, gotui.board_size), (moves, 9))

    async def test_engine_rejects_size(self):
        for second in (False, True):
            extra = dict(engine2_path=sys.executable, engine2_args=[FAKE_KATAGO]) if second else {}
            gotui = make_app(**extra)
            async with self.run_app(gotui) as pilot:
                await self.settle(gotui, pilot)
                engine = gotui.engine2 if second else gotui.engine
                send = engine.send
                engine.send = lambda command, timeout=None: (
                    GTPResponse(False, "unacceptable size", "? unacceptable size") if command == "boardsize 19"
                    else send(command, timeout=timeout)
                )
                await self.command(gotui, pilot, "g" if second else "C3")
                moves = list(gotui.move_history)
                board = gotui.engine.send("showboard").text
                log = await self.command(gotui, pilot, "new 19")
                self.assertIn("rejects board size 19", log)
                self.assertEqual((gotui.move_history, gotui.board_size, gotui.next_board_size), (moves, 9, 9))
                self.assertEqual(gotui.engine.send("showboard").text, board)


if __name__ == "__main__":
    unittest.main()
