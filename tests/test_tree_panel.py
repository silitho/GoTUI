import unittest

from tests.helpers import AppTestCase, make_app

import sgf_tree
import tree_view

#: C3, G7, then E5 (main line) or C7 G3.
GAME = "(;GM[1]SZ[9]KM[7];B[cg];W[gc]C[note](;B[ee];W[])(;B[cc];W[gg]))"


class TreeViewTest(unittest.TestCase):
    def test_variations_are_numbered(self):
        root = sgf_tree.parse(GAME)
        fork = root.main_line()[2]
        text, line = tree_view.render(root, fork, lambda point: point or "pass")
        self.assertEqual(
            text.plain.split("\n"),
            ["1 ● cg", "2 ○ gc ✎", "├ 1) 3 ● ee", "│    4 ○ pass", "└ 2) 3 ● cc", "     4 ○ gg"],
        )
        self.assertEqual(line, 1)

    def test_empty_and_very_long_games(self):
        root = sgf_tree.Node()
        self.assertEqual(tree_view.render(root, root, str)[1], -1)
        node = root
        for i in range(2000):
            node = node.child("BW"[i % 2], "aa")
        self.assertEqual(tree_view.render(root, node, str)[1], 1999)


class TreePanelTest(AppTestCase):
    async def check(self, width: int, shown: str) -> None:
        with open("game.sgf", "w", encoding="utf-8") as f:
            f.write(GAME)
        gotui = make_app(board_style="graphic")
        async with gotui.run_test(size=(width, 40)) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "loadsgf game.sgf")
            await self.command(gotui, pilot, "tree")
            self.assertTrue(gotui.query_one(shown).display)
            self.assertTrue(gotui.query_one("#log").display)
            self.assertGreater(gotui.query_one("#log").size.height, 0)
            await self.command(gotui, pilot, "review 2")
            self.assertEqual(gotui._variation_labels(), {"E5": "1", "C7": "2"})
            self.assertIn("2)", str(gotui.query_one(f"{shown} Static").render()))
            await self.command(gotui, pilot, "var 2")
            self.assertEqual(gotui._tree_shown[2], 4)  # the line of C7
            # what is logged next to the tree is wrapped to the log's width
            wrapped = [line.text.strip() for line in gotui.query_one("#log").lines]
            self.assertGreater(max(map(len, wrapped)), 10, wrapped)
            await self.command(gotui, pilot, "tr")
            self.assertFalse(gotui.query_one(shown).display)
            log = gotui.query_one("#log")
            self.assertTrue(log.display)

    async def test_own_box_in_a_wide_window(self):
        await self.check(160, "#tree")

    async def test_below_the_log_in_a_narrow_window(self):
        await self.check(80, "#tree-inline")

    async def test_hidden_while_guessing(self):
        with open("game.sgf", "w", encoding="utf-8") as f:
            f.write(GAME)
        gotui = make_app(board_style="graphic")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "tree")
            await self.command(gotui, pilot, "guess game.sgf")
            self.assertEqual(gotui._tree_shown[1], "Hidden while guessing.")
