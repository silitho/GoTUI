import unittest

from tests.helpers import AppTestCase, make_app


class LayoutTest(AppTestCase):
    async def test_board_and_log_are_equally_high(self) -> None:
        for size in (9, 13, 19):
            for style in ("classic", "graphic"):
                with self.subTest(size=size, style=style):
                    gotui = make_app(size=size, board_style=style)
                    async with self.run_app(gotui) as pilot:
                        await self.settle(gotui, pilot)
                        board = gotui.query_one("#board")
                        side = gotui.query_one("#side")
                        full = board.outer_size.height
                        self.assertEqual(full, side.outer_size.height)

                        await self.command(gotui, pilot, "h")
                        self.assertEqual(board.outer_size.height, side.outer_size.height)
                        self.assertLess(board.outer_size.height, full)
                        # as high as the board needs, not a row more or less
                        self.assertEqual(
                            board.size.height,
                            board.get_content_height(board.container_size, gotui.size, board.size.width),
                        )
                        help_panel = gotui.query_one("#help-panel")
                        self.assertEqual(help_panel.region.y, board.region.bottom)

                        await self.command(gotui, pilot, "h")
                        self.assertEqual(board.outer_size.height, full)
                        self.assertEqual(side.outer_size.height, full)

    async def test_small_window_keeps_some_help(self) -> None:
        gotui = make_app(size=19, board_style="graphic")
        async with gotui.run_test(size=(100, 30)) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "h")
            help_panel = gotui.query_one("#help-panel")
            self.assertGreaterEqual(help_panel.outer_size.height, gotui.MIN_HELP_HEIGHT)
            self.assertEqual(
                gotui.query_one("#board").outer_size.height,
                gotui.query_one("#side").outer_size.height,
            )


if __name__ == "__main__":
    unittest.main()
