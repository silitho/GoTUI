from tests.helpers import AppTestCase, make_app

GAME = "(;GM[1]SZ[9]KM[6.5]PB[Black]PW[White];B[cg];W[gc])"


class InputKeepsKeyboardTest(AppTestCase):
    async def test_click_on_a_panel_and_typing_q(self):
        gotui = make_app(board_style="graphic")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            line = gotui.query_one("#cmd-input")
            for target in ("#log", "#board", "#info"):
                await pilot.click(target)
                self.assertIs(gotui.focused, line, target)
            # reached with Tab, the log still passes letters on; 'q' doesn't quit
            gotui.query_one("#log").focus()
            await pilot.press("q")
            self.assertIs(gotui.focused, line)
            self.assertEqual(line.value, "q")
            self.assertTrue(gotui.is_running)

    async def test_log_is_wrapped_again_beside_the_tree(self):
        gotui = make_app(board_style="graphic")
        async with gotui.run_test(size=(120, 40)) as pilot:
            await self.settle(gotui, pilot)
            log = gotui.query_one("#log")
            log.clear()
            gotui.log_line("word " * 30)
            await pilot.pause(0.05)
            wide = log.scrollable_content_region.width
            gotui.toggle_tree()
            await pilot.pause(0.2)
            narrow = log.scrollable_content_region.width
            self.assertLess(narrow, wide)
            self.assertTrue(all(len(s.text.rstrip()) <= narrow for s in log.lines))
            self.assertEqual(" ".join(s.text.strip() for s in log.lines).split(), ["word"] * 30)


class LoadedNamesTest(AppTestCase):
    async def test_default_names_are_not_taken_over(self):
        with open("game.sgf", "w", encoding="utf-8") as f:
            f.write(GAME)
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "loadsgf game.sgf")
            self.assertEqual(gotui._player_name("B"), "you")
            self.assertNotEqual(gotui._player_name("W"), "White")


class AnalysisTableTest(AppTestCase):
    async def test_short_rows_with_the_lead_of_a_colour(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            log = await self.command(gotui, pilot, "analyze")
            self.assertIn("move win score vis.", " ".join(log.split()))
            self.assertRegex(log, r"[BW]\+\d+\.\d")
            self.assertNotIn("scoreLead", log)
