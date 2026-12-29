import unittest

from tests.helpers import MOCK_ENGINE, AppTestCase, make_app


class CandidateTest(AppTestCase):
    async def test_letters_on_the_graphic_board(self):
        gotui = make_app(board_style="graphic")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            output = await self.command(gotui, pilot, "analyze")
            self.assertIn("A  D4", output)
            # "D4" is the fake engine's first candidate: row 4, fourth column.
            row = str(gotui.query_one("#board").render()).split("\n")[7]
            self.assertEqual(row[11], "A")
            await self.command(gotui, pilot, "E5")
            self.assertNotIn("A", str(gotui.query_one("#board").render()).split("\n")[7])


class BlunderTest(AppTestCase):
    async def test_offer_to_undo(self):
        # The fake engine's winrate is about 50% for whoever is to move, so
        # every move "drops" about 0: with this threshold that is a blunder.
        gotui = make_app(auto_analyze=True, blunder_threshold=-50)
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "D4")
            self.assertIn("E5 was a blunder", await self.command(gotui, pilot, "E5"))
            await self.command(gotui, pilot, "undo")
            self.assertEqual([c for _, c in gotui.move_history][:1], ["D4"])
            self.assertEqual(len(gotui.move_history), 2)


class NoAnalysisTest(AppTestCase):
    async def test_reported_once(self):
        gotui = make_app(MOCK_ENGINE, auto_analyze=True)
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            self.assertIn("can't analyze", await self.command(gotui, pilot, "D4"))
            self.assertNotIn("can't analyze", await self.command(gotui, pilot, "C3"))
            self.assertIn("engine can't analyze", str(gotui._graph_text(80)))


class MistakeJumpTest(AppTestCase):
    async def test_jumps_between_marked_moves(self):
        mark = "kata-analyze: D4 winrate 40.0% visits 5 [Mistake, -12.0%\\]"
        with open("m.sgf", "w", encoding="utf-8") as f:
            f.write(f"(;GM[1]SZ[9];B[cc]C[{mark}];W[gg];B[cg]C[{mark}];W[gc])")
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "loadsgf m.sgf")
            await self.command(gotui, pilot, "review 0")
            for command, ply in (("nm", 1), ("nextmistake", 3), ("nm", 3), ("pm", 1)):
                await self.command(gotui, pilot, command)
                self.assertEqual(gotui.review_ply, ply, command)


if __name__ == "__main__":
    unittest.main()
