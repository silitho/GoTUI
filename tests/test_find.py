"""'find', 'nextfork', 'nextcomment', 'first' and 'last' in review mode."""
import unittest

from tests.helpers import AppTestCase, make_app

SGF = "(;GM[1]SZ[9];B[ee];W[cc]C[A calm answer](;B[gg];W[gc])(;B[cg]C[Ko threat];W[gg]))"


class FindTest(AppTestCase):
    async def test_find_and_jumps(self):
        with open("game.sgf", "w", encoding="utf-8") as f:
            f.write(SGF)
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "im game.sgf")
            await self.command(gotui, pilot, "rv 0")
            await self.command(gotui, pilot, "nc")
            self.assertEqual(gotui.review_ply, 2)
            await self.command(gotui, pilot, "first")
            await self.command(gotui, pilot, "nextfork")
            self.assertEqual(gotui.review_ply, 2)
            self.assertIn("No later branch", await self.command(gotui, pilot, "nf"))
            await self.command(gotui, pilot, "last")
            self.assertEqual(gotui.review_ply, 4)
            await self.command(gotui, pilot, "first")
            output = await self.command(gotui, pilot, "find ko")
            self.assertIn("1 of 1", output)
            self.assertEqual(gotui._review_moves()[2], ("B", "C3"))  # a variation
            output = await self.command(gotui, pilot, "fd G3")
            self.assertIn("of 2", output)
            first = gotui._review_moves()[: gotui.review_ply]
            await self.command(gotui, pilot, "find")
            self.assertNotEqual(gotui._review_moves()[: gotui.review_ply], first)
            await self.command(gotui, pilot, "find")
            self.assertEqual(gotui._review_moves()[: gotui.review_ply], first)
            self.assertIn("No comment with 'zzz'", await self.command(gotui, pilot, "find zzz"))


if __name__ == "__main__":
    unittest.main()
