"""The 'info' command: showing and changing the game's info."""
import unittest

import sgf_tree
from tests.helpers import AppTestCase, make_app

SGF = "(;GM[1]SZ[9]PB[Anna]BR[5k]EV[Cup]RE[B+R];B[ee];W[cc])"


def saved(name: str) -> dict:
    with open(name, encoding="utf-8") as f:
        return sgf_tree.parse(f.read()).props


class InfoTest(AppTestCase):
    async def test_show_change_clear(self):
        with open("game.sgf", "w", encoding="utf-8") as f:
            f.write(SGF)
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "im game.sgf")
            listing = await self.command(gotui, pilot, "info")
            for value in ("Anna", "5k", "Cup", "B+R"):
                self.assertIn(value, listing)
            await self.command(gotui, pilot, 'info event "Club Night"')
            await self.command(gotui, pilot, "info WR 2d")
            await self.command(gotui, pilot, "info name [x] [/]")
            await self.command(gotui, pilot, "info blackrank -")
            await self.command(gotui, pilot, "info result W+3.5")
            box = gotui._info_text(True)
            for value in ("Club Night", "2d", "x"):
                self.assertIn(value, box)
            self.assertNotIn("5k", box)
            self.assertIn("Usage", await self.command(gotui, pilot, "info colour red"))
            await self.command(gotui, pilot, "ex out.sgf")
            props = saved("out.sgf")
            self.assertEqual(props["EV"], ["Club Night"])
            self.assertEqual(props["WR"], ["2d"])
            self.assertEqual(props["GN"], ["[x] [/]"])
            self.assertEqual(props["RE"], ["W+3.5"])
            self.assertNotIn("BR", props)

    async def test_in_review_survives_a_variation(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "e5")
            await self.command(gotui, pilot, "rv 1")
            await self.command(gotui, pilot, "info event Cup")
            await self.command(gotui, pilot, "c3")
            await self.command(gotui, pilot, "er")
            await self.command(gotui, pilot, "ex out.sgf")
            self.assertEqual(saved("out.sgf")["EV"], ["Cup"])
            await self.command(gotui, pilot, "new")
            self.assertEqual(gotui.info_value("EV"), "")


if __name__ == "__main__":
    unittest.main()
