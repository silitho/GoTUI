"""'mark', 'nextmark' and the "?" of the analysis."""
import unittest

import sgf_tree
import tree_view
from tests.helpers import AppTestCase, make_app

SGF = "(;GM[1]SZ[9];B[ee];W[cc];B[gg]HO[1];W[gc])"


def read(path):
    with open(path, encoding="utf-8") as f:
        return sgf_tree.parse(f.read()).main_line()


class MarkTest(AppTestCase):
    async def test_mark_jump_and_save(self):
        with open("game.sgf", "w", encoding="utf-8") as f:
            f.write(SGF)
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "im game.sgf")
            self.assertIn("marked ! good move", await self.command(gotui, pilot, "mark good"))
            self.assertIn("Usage", await self.command(gotui, pilot, "mark nice"))
            await self.command(gotui, pilot, "rv 0")
            self.assertIn("no move", await self.command(gotui, pilot, "mark bad"))
            self.assertIn("hotspot", await self.command(gotui, pilot, "nextmark"))
            self.assertEqual(gotui.review_ply, 3)
            await self.command(gotui, pilot, "mk good")
            await self.command(gotui, pilot, "mk bad")  # replaces "good", keeps the hotspot
            self.assertIn("? bad move, ★ hotspot", await self.command(gotui, pilot, "mark"))
            self.assertIn("good move", await self.command(gotui, pilot, "nk"))
            self.assertIn("No later", await self.command(gotui, pilot, "nk"))
            await self.command(gotui, pilot, "pk")
            self.assertEqual(gotui.review_ply, 3)
            await self.command(gotui, pilot, "er")
            await self.command(gotui, pilot, "ex out.sgf")
            line = read("out.sgf")
            self.assertEqual(
                [sorted(k for k in n.props if k in ("TE", "BM", "HO")) for n in line[1:]],
                [[], [], ["BM", "HO"], ["TE"]],
            )
            await self.command(gotui, pilot, "mark -")
            await self.command(gotui, pilot, "ex out.sgf")
            self.assertNotIn("TE", read("out.sgf")[4].props)

    async def test_analysis_marks_mistakes_until_overruled(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            gotui.move_history = [("B", "E5"), ("W", "C3"), ("B", "G7")]
            gotui.move_analysis = [
                "kata-analyze: x [Blunder, -30.0%]", "kata-analyze: x [Inaccuracy, -5.0%]",
                "kata-analyze: x [Mistake, -12.0%]",
            ]
            marked = lambda: ["BM" in node.props for node in gotui._game_tree()[1][1:]]
            self.assertEqual(marked(), [True, False, True])
            steps = gotui._game_steps()[0]
            self.assertIn("?", tree_view.render(steps, 3, str)[0].plain)
            await self.command(gotui, pilot, "mark -")
            self.assertEqual(marked(), [True, False, False])


if __name__ == "__main__":
    unittest.main()
