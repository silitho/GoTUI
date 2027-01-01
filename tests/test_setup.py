"""Set-up positions: loading "AB"/"AW" and the 'setup' command."""
import unittest

import sgf_tree
from tests.helpers import AppTestCase, make_app

PROBLEM = "(;GM[1]SZ[9]AB[cc][dc]AW[cd]PL[W];AW[ee:fe];W[dd]C[Correct])"


class SetupTest(AppTestCase):
    def write(self, text):
        with open("problem.sgf", "w", encoding="utf-8") as f:
            f.write(text)

    def exported(self):
        with open("out.sgf", encoding="utf-8") as f:
            return sgf_tree.parse(f.read())

    async def test_load_review_and_save(self):
        self.write(PROBLEM)
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            output = await self.command(gotui, pilot, "im problem.sgf")
            self.assertIn("Set up 2 black and 3 white", output)
            self.assertEqual(gotui.handicap_stones, [])
            self.assertEqual(gotui.setup_stones[:2], [("B", "C7"), ("B", "D7")])
            self.assertEqual(gotui.move_history, [("W", "D6")])
            await self.command(gotui, pilot, "rv 0")
            self.assertEqual(gotui.review_setup[4], "W")
            await self.command(gotui, pilot, "er")
            await self.command(gotui, pilot, "ex out.sgf")
            root = self.exported()
            self.assertEqual(root.props["AB"], ["cc", "dc"])
            self.assertEqual(root.props["AW"], ["cd", "ee", "fe"])
            self.assertEqual(root.props["PL"], ["W"])
            self.assertNotIn("HA", root.props)

    async def test_setup_command(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "setup b C3,D3 A2 B1")
            output = await self.command(gotui, pilot, "su w A1")
            self.assertIn("no liberty", output)
            await self.command(gotui, pilot, "su - D3")
            await self.command(gotui, pilot, "su w E5")
            await self.command(gotui, pilot, "setup to w")
            self.assertEqual(gotui.side_to_move, "W")
            self.assertEqual(
                gotui.setup_stones, [("B", "C3"), ("B", "A2"), ("B", "B1"), ("W", "E5")]
            )
            await self.command(gotui, pilot, "ex out.sgf")
            self.assertEqual(self.exported().props["PL"], ["W"])
            await self.command(gotui, pilot, "setup clear")
            self.assertEqual((gotui.setup_stones, gotui.side_to_move), ([], "B"))
            await self.command(gotui, pilot, "e5")
            self.assertIn("before the first move", await self.command(gotui, pilot, "su b C3"))

    async def test_handicap_file_stays_handicap(self):
        self.write("(;GM[1]SZ[9]HA[2]AB[cg][gc])")
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "im problem.sgf")
            self.assertEqual(gotui.handicap_stones, ["C3", "G7"])
            self.assertEqual((gotui.setup_stones, gotui.side_to_move), ([], "W"))


if __name__ == "__main__":
    unittest.main()
