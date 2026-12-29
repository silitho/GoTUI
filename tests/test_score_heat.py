"""'graph score' (ME-780) and the heatmap, 'heat' (ME-781)."""
import unittest

from tests.helpers import MOCK_ENGINE, AppTestCase, make_app

import app  # noqa: E402
import board_view  # noqa: E402

BOARD = "   " + " ".join("ABCDEFGHJ") + "\n" + "\n".join(
    f"{row:>2} " + " ".join("." * 9) for row in range(9, 0, -1)
)


def line(*candidates) -> str:
    return " ".join(
        f"info move {move} visits 10 winrate 0.5" + (f" scoreLead {score}" if score is not None else "")
        for move, score in candidates
    )


class HeatFieldTest(unittest.TestCase):
    def fields(self, *candidates):
        return make_app()._heat_fields(app._INFO_RE.findall(line(*candidates)))

    def test_marks_are_the_points_lost(self):
        fields = self.fields(("E5", 5.0), ("C3", 3.8), ("pass", 0), ("G7", -6.0))
        self.assertEqual([mark for mark, _ in fields.values()], ["★", "1", "+"])
        self.assertEqual(list(fields), ["E5", "C3", "G7"])
        self.assertNotEqual(fields["E5"][1], fields["G7"][1])

    def test_no_score_no_heatmap(self):
        self.assertEqual(self.fields(("E5", None), ("C3", None)), {})

    def test_field_is_drawn_on_the_crossing_only(self):
        drawn = board_view.render(BOARD, heat={"E5": ("★", "#1e7d32")})
        row = drawn.plain.split("\n")[2 + 4]
        self.assertEqual(row[4 + 2 * 4:4 + 2 * 4 + 2], "─★")


class CommandTest(AppTestCase):
    async def test_graph_score(self):
        gotui = make_app(board_style="graphic")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            gotui.move_winrates = [("B", 55.0, 2.0), ("W", 40.0, 3.0)]
            self.assertEqual(gotui._black_perspective_scores(), [2.0, -3.0])
            await self.command(gotui, pilot, "graph score")
            board = str(gotui.query_one("#board").render())
            self.assertIn("Score Black · 2 moves analyzed · now W+3.0", board)
            self.assertNotIn("Winrate", board)
            await self.command(gotui, pilot, "gr winrate")
            self.assertIn("Winrate Black", str(gotui.query_one("#board").render()))

    async def test_engine_without_score(self):
        gotui = make_app(board_style="graphic")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            gotui.move_winrates = [("B", 55.0, None)]
            await self.command(gotui, pilot, "graph score")
            self.assertIn("engine reports no score", str(gotui.query_one("#board").render()))

    async def test_heat_replaces_the_letters(self):
        gotui = make_app(board_style="graphic")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "analyze")
            self.assertNotIn("★", str(gotui.query_one("#board").render()))
            await self.command(gotui, pilot, "heat")
            self.assertIn("★", str(gotui.query_one("#board").render()))
            self.assertIn("★", await self.command(gotui, pilot, "analyze"))
            await self.command(gotui, pilot, "heat")
            self.assertNotIn("★", str(gotui.query_one("#board").render()))


class VariationTest(AppTestCase):
    async def test_pv_numbers_the_sequence(self):
        gotui = make_app(board_style="graphic")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            board = lambda: str(gotui.query_one("#board").render())
            self.assertIn("D4 C3 G7", await self.command(gotui, pilot, "analyze"))
            shown = await self.command(gotui, pilot, "pv a")
            self.assertIn("Variation A (Black first): 1 D4 2 C3 3 G7", shown)
            self.assertIn(" 1", board().split("\n")[2 + 5])
            self.assertNotIn("A", board().split("\n")[2 + 5][4:-4])
            await self.command(gotui, pilot, "pv")
            self.assertIn("A", board().split("\n")[2 + 5][4:-4])
            self.assertIn("No sequence", await self.command(gotui, pilot, "pv e"))


class LiveAnalysisTest(AppTestCase):
    async def wait_for(self, pilot, condition) -> None:
        for _ in range(100):
            if condition():
                return
            await pilot.pause(0.1)
        self.fail("timed out")

    async def type(self, gotui, pilot, text: str) -> None:
        gotui.query_one("#cmd-input").value = text
        await pilot.press("enter")

    async def test_runs_on_across_moves_until_off(self):
        gotui = make_app(board_style="graphic")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            board = lambda: str(gotui.query_one("#board").render())
            await self.type(gotui, pilot, "analyze on")
            await self.wait_for(pilot, lambda: "Black to play: A D4" in board())
            await self.type(gotui, pilot, "E5")
            await self.wait_for(pilot, lambda: len(gotui.move_history) == 2)
            await self.wait_for(
                pilot, lambda: gotui._candidates and len(gotui._candidates[0]) == 2
                and gotui._live_stop is not None,
            )
            self.assertNotIn("busy", self.log_text(gotui))
            await self.type(gotui, pilot, "a off")
            await self.settle(gotui, pilot)
            self.assertIsNone(gotui._live_stop)
            self.assertNotIn("to play:", board())
            self.assertFalse(gotui._engine_lock.locked())

    async def test_engine_that_cannot_analyze(self):
        gotui = make_app(MOCK_ENGINE, board_style="graphic")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.type(gotui, pilot, "analyze on")
            await self.wait_for(pilot, lambda: "can't analyze" in self.log_text(gotui))
            self.assertFalse(gotui.live_analysis)


if __name__ == "__main__":
    unittest.main()
