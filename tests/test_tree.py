import unittest

from tests.helpers import AppTestCase, make_app

import sgf_tree

#: C3, G7, then two ways to continue: E5 (main line) or C7 G3.
GAME = (
    "(;GM[1]SZ[9]KM[7]PB[Honinbo]PW[Inoue]EV[Castle game]C[An old game]"
    ";B[cg];W[gc]C[a calm \\] answer](;B[ee]C[tengen];W[])(;B[cc];W[gg]))"
)


class TreeTest(unittest.TestCase):
    def test_round_trip(self):
        root = sgf_tree.parse(GAME)
        self.assertEqual([n.move for n in root.main_line()[1:]], [("B", "cg"), ("W", "gc"), ("B", "ee"), ("W", "")])
        fork = root.main_line()[2]
        self.assertEqual(fork.comment, "a calm ] answer")
        self.assertEqual(len(fork.children), 2)
        again = sgf_tree.parse(sgf_tree.serialize(root))
        self.assertEqual(sgf_tree.serialize(again), sgf_tree.serialize(root))
        self.assertEqual(again.props["EV"], ["Castle game"])

    def test_odd_files(self):
        root = sgf_tree.parse("(;SZ[9];B[tt];C[note];W[aa])")
        self.assertEqual([n.move for n in root.main_line()[1:]], [("B", ""), ("W", "aa")])
        self.assertEqual(root.children[0].comment, "note")
        with self.assertRaises(ValueError):
            sgf_tree.parse("hello")

    def test_long_game(self):
        text = "(;SZ[19]" + ";B[aa];W[bb]" * 1000 + ")"
        root = sgf_tree.parse(text)
        self.assertEqual(len(sgf_tree.serialize(root.copy())), len(text) + 1)


class VariationTest(AppTestCase):
    def write(self) -> None:
        with open("game.sgf", "w", encoding="utf-8") as f:
            f.write(GAME)

    def exported(self) -> sgf_tree.Node:
        with open("out.sgf", encoding="utf-8") as f:
            return sgf_tree.parse(f.read())

    async def test_load_review_variation_and_save(self):
        self.write()
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "im game.sgf")
            self.assertEqual(len(gotui.move_history), 4)
            output = await self.command(gotui, pilot, "rv 2")
            self.assertIn("a calm ] answer", output)
            self.assertIn("1) E5 (shown), 2) C7", output)
            await self.command(gotui, pilot, "var 2")
            self.assertEqual(gotui._review_moves()[2:], [("B", "C7"), ("W", "G3")])
            await self.command(gotui, pilot, "b")
            await self.command(gotui, pilot, "v 1")
            self.assertEqual(gotui._review_moves()[2], ("B", "E5"))
            await self.command(gotui, pilot, "b")
            await self.command(gotui, pilot, "v 2")
            self.assertEqual(gotui._review_moves()[2:], [("B", "C7"), ("W", "G3")])
            await self.command(gotui, pilot, "bb")
            self.assertEqual(gotui.review_ply, 0)
            await self.command(gotui, pilot, "ff")
            self.assertEqual(gotui.review_ply, 4)
            self.assertEqual(gotui._review_moves()[2:], [("B", "C7"), ("W", "G3")])
            await self.command(gotui, pilot, "er")
            self.assertEqual(gotui.move_history[2], ("B", "E5"))
            await self.command(gotui, pilot, "ex out.sgf")
            root = self.exported()
            self.assertEqual(len(root.main_line()[2].children), 2)
            self.assertEqual(root.props["EV"], ["Castle game"])
            self.assertEqual(root.comment, "An old game")

    async def test_playfrom_variation_keeps_both(self):
        self.write()
        gotui = make_app(human_color="w")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "new")
            await self.command(gotui, pilot, "im game.sgf")
            await self.command(gotui, pilot, "rv 2")
            await self.command(gotui, pilot, "var 2")
            await self.command(gotui, pilot, "playfrom")
            self.assertEqual(gotui.move_history[2], ("B", "C7"))
            await self.command(gotui, pilot, "ex out.sgf")
            fork = self.exported().main_line()[2]
            self.assertEqual([c.move for c in fork.children], [("B", "cc"), ("B", "ee")])
            self.assertEqual(fork.children[1].comment, "tengen")

    async def test_comments(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "C3")
            await self.command(gotui, pilot, "comment [good] move")
            self.assertIn("[good] move", await self.command(gotui, pilot, "cm"))
            await self.command(gotui, pilot, "rv 1")
            await self.command(gotui, pilot, "cm my opening")
            self.assertIn("my opening", await self.command(gotui, pilot, "cm"))
            await self.command(gotui, pilot, "er")
            await self.command(gotui, pilot, "ex out.sgf")
            line = self.exported().main_line()
            self.assertEqual([n.comment for n in line[1:]], ["my opening", "[good] move"])
            await self.command(gotui, pilot, "cm -")
            await self.command(gotui, pilot, "ex out.sgf")
            self.assertEqual(self.exported().main_line()[2].comment, "")


class GuessTest(AppTestCase):
    async def test_guess_one_color(self):
        with open("game.sgf", "w", encoding="utf-8") as f:
            f.write(GAME)
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "C3")
            mine = list(gotui.move_history)
            output = await self.command(gotui, pilot, "guess game.sgf b")
            self.assertIn("Honinbo vs. Inoue", output)
            self.assertIn("Move 1: Black to play", output)
            output = await self.command(gotui, pilot, "c3")
            self.assertIn("Correct: C3. You guessed 1 of 1", output)
            self.assertIn("White played G7", output)
            self.assertIn("Move 3: Black", output)
            output = await self.command(gotui, pilot, "D4")
            self.assertIn("The game move was E5. You guessed 1 of 2 (50%)", output)
            self.assertIn("End of the game", output)
            self.assertIn("guessing", await self.command(gotui, pilot, "u"))
            await self.command(gotui, pilot, "er")
            self.assertIsNone(gotui.guess)
            self.assertEqual(gotui.move_history, mine)


if __name__ == "__main__":
    unittest.main()
