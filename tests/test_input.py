import unittest

from tests.helpers import AppTestCase, make_app

import board_view


class ClickTest(AppTestCase):
    async def test_click_places_a_stone(self):
        gotui = make_app(board_style="graphic")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            board = gotui.query_one("#board")
            # The crossing of C7 (third column, third row), as drawn.
            line = str(board.render()).split("\n")[4]
            self.assertEqual(line[:2].strip(), "7")
            left = board.content_region.x - board.region.x
            top = board.content_region.y - board.region.y
            await pilot.click("#board", offset=(left + 9, top + 4))
            await self.settle(gotui, pilot)
            self.assertEqual(gotui.move_history[0], ("B", "C7"))
            await pilot.click("#board", offset=(left, top))  # beside the grid
            await self.settle(gotui, pilot)
            self.assertEqual(len(gotui.move_history), 2)

    def test_both_columns_of_a_point(self):
        self.assertEqual(board_view.point_at(4, 2, 9), "A9")
        self.assertEqual(board_view.point_at(5, 10, 9), "A1")
        self.assertIsNone(board_view.point_at(3, 2, 9))
        self.assertIsNone(board_view.point_at(22, 2, 9))


class HistoryTest(AppTestCase):
    async def test_up_and_down(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "D4")
            await self.command(gotui, pilot, "so")
            entry = gotui.query_one("#cmd-input")
            entry.value = "dra"
            for key, expected in (("up", "so"), ("up", "D4"), ("up", "D4"), ("down", "so"), ("down", "dra")):
                await pilot.press(key)
                self.assertEqual(entry.value, expected)


if __name__ == "__main__":
    unittest.main()
