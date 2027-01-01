"""The 'draw' command and the marks of a game record on the graphic board."""
import unittest

import board_view
import sgf_tree
from tests.helpers import MOCK_ENGINE, AppTestCase, make_app

SGF = "(;GM[1]SZ[9];B[ee]TR[ee]LB[cc:ko bis]SQ[aa:ba];W[cc]AR[aa:bb])"


def saved(name: str) -> "sgf_tree.Node":
    with open(name, encoding="utf-8") as f:
        return sgf_tree.parse(f.read())


class MarksTest(AppTestCase):
    async def test_draw_and_save(self):
        gotui = make_app(MOCK_ENGINE, board_style="graphic")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "e5")
            await self.command(gotui, pilot, "draw tr E5 a1")
            await self.command(gotui, pilot, "draw letter A2 A3")
            await self.command(gotui, pilot, "draw number A4")
            await self.command(gotui, pilot, "draw text A5 Ko")
            await self.command(gotui, pilot, "draw clear A1")
            self.assertEqual(
                gotui._board_marks(), {"E5": "△", "A2": "A", "A3": "B", "A4": "1", "A5": "Ko"},
            )
            drawn = gotui._board_drawing.plain
            for sign in ("△", "Ko"):
                self.assertIn(sign, drawn)
            self.assertIn("Usage", await self.command(gotui, pilot, "draw star E5"))
            self.assertIn("not a point", await self.command(gotui, pilot, "draw tr Z9"))
            await self.command(gotui, pilot, "ex out.sgf")
            node = saved("out.sgf").main_line()[-1]
            self.assertEqual(node.props["TR"], ["ee"])
            self.assertEqual(node.props["LB"], ["ah:A", "ag:B", "af:1", "ae:Ko"])

    async def test_loaded_file_and_review(self):
        with open("game.sgf", "w", encoding="utf-8") as f:
            f.write(SGF)
        gotui = make_app(MOCK_ENGINE)  # classic board: marks go to the log
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "im game.sgf")
            log = await self.command(gotui, pilot, "rv 1")
            self.assertIn("△ E5", log)
            self.assertIn("□ A9 B9", log)
            self.assertIn("ko bis C7", log)
            await self.command(gotui, pilot, "draw circle G3")
            await self.command(gotui, pilot, "er")
            await self.command(gotui, pilot, "ex out.sgf")
            line = saved("out.sgf").main_line()
            self.assertEqual(line[1].props["CR"], ["gg"])
            self.assertEqual(line[1].props["SQ"], ["aa", "ba"])
            self.assertEqual(line[2].props["AR"], ["aa:bb"])

    def test_render(self):
        text = "   A B C\n 3 . . .\n 2 . X .\n 1 . . ."
        plain = board_view.render(text, marks={"B2": "□", "A1": "abc"}).plain
        self.assertIn(" □", plain)
        self.assertIn("ab", plain)
        self.assertNotIn("abc", plain)
        self.assertEqual(
            len(plain.split("\n")), len(board_view.render(text).plain.split("\n")),
        )


if __name__ == "__main__":
    unittest.main()
