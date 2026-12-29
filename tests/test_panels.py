import unittest

import panels
from tests.helpers import AppTestCase, app, make_app


class HelpersTest(unittest.TestCase):
    def test_strip_engine_info(self):
        gnugo = "   A B\n 2 . . 2     WHITE (O) has captured 0 stones\n 1 . . 1     BLACK (X) has captured 3 stones\n   A B"
        self.assertEqual(panels.strip_engine_info(gnugo), "   A B\n 2 . . 2\n 1 . . 1\n   A B")
        katago = (
            "MoveNum: 3 HASH: 1B5E\n   A B C\n 2 X3O1.\n 1 . X2.\nNext player: White\n"
            'Rules: {"komi":7.5}\nB stones captured: 0\nW stones captured: 2'
        )
        self.assertEqual(panels.strip_engine_info(katago), "   A B C\n 2 X O .\n 1 . X .")
        pachi = "Move:   5  Komi: 6.5  Handicap: 0  Captures B: 1 W: 0  "
        self.assertEqual(panels.strip_engine_info(pachi), "Move:   5  Komi: 6.5  Handicap: 0")

    def test_condense_keeps_the_whole_game(self):
        self.assertEqual(panels.condense([1, 2, 3], 5), [1, 2, 3])
        self.assertEqual(panels.condense([0, 10, 20, 30], 2), [5, 25])

    def test_line_chart_stays_within_its_width(self):
        for moves in (1, 7, 80, 400):
            chart = panels.line_chart([50.0] * moves, 40, 5)
            self.assertEqual(len(chart), 5)
            self.assertLessEqual(max(map(len, chart)), 40)


class PanelsTest(AppTestCase):
    async def test_box_shows_players_and_captures(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            gotui.move_history = [("B", "A2"), ("W", "A1"), ("B", "B1")]
            gotui._draw_panels()
            box = str(gotui.query_one("#info").render())
            self.assertRegex(box, r"Black +you +(\n +)?captured 1")
            self.assertIn("9×9 · komi 6.5", box)
            self.assertIn("no time limit", box)

    async def test_window_title_tells_the_games_apart(self):
        for style in ("classic", "graphic"):
            with self.subTest(style=style):
                gotui = make_app(board_style=style)
                async with self.run_app(gotui) as pilot:
                    await self.settle(gotui, pilot)
                    self.assertEqual(gotui.title, f"fake_katago.py · 9×9 · {style}")
                    self.assertIn(f"GoTUI {app.__version__}", str(gotui.query_one("#titlebar").render()))

    async def test_notify_listed_only_when_on(self):
        for mode, shown in (("off", False), ("bell", True)):
            with self.subTest(mode=mode):
                gotui = make_app(notify=mode)
                async with gotui.run_test(size=(120, 50)) as pilot:
                    await self.settle(gotui, pilot)
                    gotui._draw_panels()
                    await pilot.pause(0.05)
                    self.assertEqual("notify" in str(gotui.query_one("#info").render()), shown)

    async def test_box_scrolls_in_a_small_window(self):
        for height, scrolls in ((50, False), (24, True)):
            with self.subTest(height=height):
                gotui = make_app()
                async with gotui.run_test(size=(120, height)) as pilot:
                    await self.settle(gotui, pilot)
                    gotui._draw_panels()
                    await pilot.pause(0.05)
                    self.assertIn("autosave", str(gotui.query_one("#info").render()))
                    box = gotui.query_one("#info-box")
                    self.assertEqual(box.max_scroll_y > 0, scrolls)
                    self.assertGreaterEqual(gotui.query_one("#log").size.height, 8)

    async def test_graph_under_the_board_or_in_the_box(self):
        for height, under in ((50, True), (24, False)):
            with self.subTest(height=height):
                gotui = make_app(graph=True)
                async with gotui.run_test(size=(120, height)) as pilot:
                    await self.settle(gotui, pilot)
                    gotui.move_winrates = [("B", 55.0), ("W", 40.0)]
                    gotui._draw_panels()
                    await pilot.pause(0.05)
                    board = str(gotui.query_one("#board").render())
                    box = str(gotui.query_one("#info").render())
                    self.assertEqual("Winrate Black · 2 moves" in board, under)
                    self.assertEqual("60.0%" in box, not under)


if __name__ == "__main__":
    unittest.main()
