"""Playing, promoting and deleting variations in review mode."""
import unittest

import sgf_tree
from tests.helpers import AppTestCase, make_app

SGF = "(;GM[1]SZ[9];B[ee];W[cc];B[gg];W[gc])"


class VariationTest(AppTestCase):
    async def test_play_delete_promote(self):
        with open("game.sgf", "w", encoding="utf-8") as f:
            f.write(SGF)
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "im game.sgf")
            game = list(gotui.move_history)
            await self.command(gotui, pilot, "rv 2")
            self.assertIn("already", await self.command(gotui, pilot, "e5"))
            await self.command(gotui, pilot, "c3")
            await self.command(gotui, pilot, "pass")
            self.assertEqual(gotui._review_moves()[2:], [("B", "C3"), ("W", "pass")])
            await self.command(gotui, pilot, "er")
            self.assertEqual(gotui.move_history, game)  # only a variation so far
            await self.command(gotui, pilot, "rv 2")
            await self.command(gotui, pilot, "v 2")
            await self.command(gotui, pilot, "ff")
            await self.command(gotui, pilot, "del")
            self.assertEqual(gotui._review_moves()[2:], [("B", "C3")])
            await self.command(gotui, pilot, "b 9")
            await self.command(gotui, pilot, "f 1")
            self.assertIn("part of the game", await self.command(gotui, pilot, "delete"))
            await self.command(gotui, pilot, "f 1")
            await self.command(gotui, pilot, "v 2")
            await self.command(gotui, pilot, "promote")
            self.assertEqual(gotui.move_history, game[:2] + [("B", "C3")])
            await self.command(gotui, pilot, "er")
            await self.command(gotui, pilot, "ex out.sgf")
            with open("out.sgf", encoding="utf-8") as f:
                root = sgf_tree.parse(f.read())
            fork = root.main_line()[2]
            self.assertEqual([child.move[1] for child in fork.children], ["cg", "gg"])
            self.assertEqual(len(fork.children[1].main_line()), 2)  # the old game


if __name__ == "__main__":
    unittest.main()
