import unittest

from tests.helpers import AppTestCase, make_app


class SGFTest(AppTestCase):
    async def test_export_and_import(self):
        gotui = make_app(black_name="Mi]chael", white_rank="5k")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "C3")
            await self.command(gotui, pilot, "pass")
            moves = list(gotui.move_history)
            self.assertEqual(len(moves), 4)
            await self.command(gotui, pilot, "ex game.sgf")
            with open("game.sgf", encoding="utf-8") as f:
                sgf = f.read()
            self.assertIn("SZ[9]", sgf)
            self.assertIn("KM[6.5]", sgf)
            self.assertIn(r"PB[Mi\]chael]", sgf)
            self.assertIn(";B[cg]", sgf)  # C3: third column, seventh row from the top
            await self.command(gotui, pilot, "new")
            self.assertEqual(gotui.move_history, [])
            await self.command(gotui, pilot, "im game.sgf")
            self.assertEqual(gotui.move_history, moves)
            self.assertEqual(gotui.game_players["PB"], "Mi]chael")
            self.assertEqual(gotui.game_players["WR"], "5k")
            self.assertEqual(gotui.side_to_move, "B")

    def test_coordinates(self):
        gotui = make_app()
        for coord in ("A1", "J9", "D4", "pass"):
            self.assertEqual(gotui._sgf_to_coord(gotui._coord_to_sgf(coord), 9), coord)


if __name__ == "__main__":
    unittest.main()
