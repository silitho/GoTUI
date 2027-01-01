import os
import unittest

from tests.helpers import FAKE_KATAGO, MOCK_ENGINE, AppTestCase, make_app

import sys

import app
import batch
import scoring
import sgf_tree
from gtp_engine import GTPEngine


def wall(color: str, column: str) -> list[tuple[str, str]]:
    return [(color, f"{column}{row}") for row in range(1, 6)]


class CountTest(unittest.TestCase):
    """5x5: Black's wall on B, White's on D, one White stone inside Black's side."""

    def setUp(self):
        moves = wall("B", "B") + wall("W", "D") + [("W", "A3")]
        self.board, self.prisoners = scoring.replay(5, [], moves)
        self.dead = {scoring.point("A3", 5)}

    def count(self, dead, rules, komi=0.5):
        return scoring.count(self.board, 5, dead, self.prisoners, komi, 0, rules)[0]

    def test_area(self):
        self.assertEqual(self.count(self.dead, ""), 10 - 10 - 0.5)

    def test_territory(self):
        # Black: 5 points of territory and 1 dead stone; White: 5 points.
        self.assertEqual(self.count(self.dead, "japanese"), 6 - 5 - 0.5)

    def test_alive_stone_spoils_the_territory(self):
        self.assertEqual(self.count(set(), "japanese"), 0 - 5 - 0.5)

    def test_captures(self):
        board, prisoners = scoring.replay(5, [], [("W", "A1"), ("B", "A2"), ("B", "B1")])
        self.assertEqual(prisoners, {"B": 1, "W": 0})
        self.assertNotIn(scoring.point("A1", 5), board)


class DeadCommandTest(AppTestCase):
    async def test_marking_changes_the_result(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "C3")
            output = await self.command(gotui, pilot, "dead")
            self.assertIn("Dead stones: none", output)
            white = gotui.move_history[1][1]
            output = await self.command(gotui, pilot, f"dead {white}")
            self.assertIn(f"Dead stones: {white}", output)
            self.assertIn("B+74.5", output)  # 81 points of area, komi 6.5
            self.assertIn("✕", str(gotui.query_one("#board").render()))
            self.assertIn("No stone", await self.command(gotui, pilot, "dd A1"))
            await self.command(gotui, pilot, "dead off")
            self.assertIsNone(gotui.scoring)


class ResultTest(AppTestCase):
    async def load(self, gotui, pilot, sgf: str) -> None:
        with open("g.sgf", "w", encoding="utf-8") as f:
            f.write(sgf)
        await self.command(gotui, pilot, "loadsgf g.sgf")

    async def test_bare_dead_keeps_the_result(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.load(gotui, pilot, "(;SZ[9]KM[6.5]RE[B+R];B[cc];W[gg];B[];W[])")
            output = await self.command(gotui, pilot, "dead")
            self.assertIn("result stays B+R", output)
            self.assertIsNone(gotui.game_result)
            for command in ("dead G3", "dead G3"):
                await self.command(gotui, pilot, command)
            self.assertEqual(gotui.game_result, "W+6.5")
            output = await self.command(gotui, pilot, "dead off")
            self.assertIn("Result restored: B+R", output)
            self.assertIsNone(gotui.game_result)

    async def test_bare_dead_sets_a_missing_result_which_stays(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.load(gotui, pilot, "(;SZ[9]KM[6.5];B[cc];W[gg];B[];W[])")
            await self.command(gotui, pilot, "dead")
            self.assertEqual(gotui.game_result, "W+6.5")
            await self.command(gotui, pilot, "dead G3")
            await self.command(gotui, pilot, "dead off")
            self.assertEqual(gotui.game_result, "B+74.5")

    async def test_dead_stone_in_neutral_ground_is_crossed_out(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.load(gotui, pilot, "(;SZ[9]KM[6.5];B[cg];W[gc];W[ee])")
            await self.command(gotui, pilot, "dead E5")
            self.assertEqual(str(gotui.query_one("#board").render()).count("✕"), 1)

    async def test_marking_first_starts_from_the_engines_dead_stones(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.load(gotui, pilot, "(;SZ[9]KM[6.5];B[cg];W[gc];W[ee])")
            real = gotui.gtp
            gotui.gtp = lambda command, *a, **k: (
                "G7" if command == "final_status_list dead" else real(command, *a, **k)
            )
            self.assertIn("Dead stones: E5 G7", await self.command(gotui, pilot, "dead E5"))
            await self.command(gotui, pilot, "dead off")
            self.assertIn("Dead stones: none", await self.command(gotui, pilot, "dead G7"))
            self.assertIn("Dead stones: none", await self.command(gotui, pilot, "dead none"))

    async def test_superscript_digit_is_no_coordinate(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            self.assertIn("No stone", await self.command(gotui, pilot, "dead A²"))
            self.assertIn("Usage", await self.command(gotui, pilot, "numbers ²"))

    async def test_handicap_points_follow_the_engine_rules(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            gotui.handicap_stones = ["C3", "G7"]
            answers = {"N": 2, "N-1": 1, "0": 0}
            for bonus, points in answers.items():
                gotui.gtp = lambda *a, **k: f'{{"scoring":"AREA","whiteHandicapBonus":"{bonus}"}}'
                self.assertEqual(gotui._counting_rules(), ("chinese", points))
            gotui.gtp = lambda *a, **k: None
            self.assertEqual(gotui._counting_rules(), ("chinese", 0))
            del gotui.gtp


class BatchReviewTest(AppTestCase):
    def reviewer(self, script):
        engine = GTPEngine(sys.executable, [script])
        engine.start()
        self.addCleanup(engine.kill)
        return batch.Reviewer(
            engine, ["kata-analyze", "lz-analyze"], 10, 0.2, app._INFO_RE,
            lambda value: float(value) * 100, lambda drop: None,
        )

    def test_comments_are_written_once(self):
        with open("g.sgf", "w", encoding="utf-8") as f:
            f.write("(;SZ[9]KM[6.5];B[cg]C[mine](;W[gc])(;W[cc]))")
        for _ in range(2):
            self.assertEqual(batch.run(["g.sgf"], self.reviewer(FAKE_KATAGO), True, out=lambda s: None), 0)
        with open("g.sgf", encoding="utf-8") as f:
            line = sgf_tree.parse(f.read()).main_line()
        self.assertEqual(line[1].comment.count("kata-analyze:"), 1)
        self.assertTrue(line[1].comment.startswith("mine\n"))
        self.assertEqual(len(line[1].children), 2)

    def test_copy_and_engine_without_analysis(self):
        with open("g.sgf", "w", encoding="utf-8") as f:
            f.write("(;SZ[9];B[cg])")
        self.assertEqual(batch.run(["g.sgf"], self.reviewer(FAKE_KATAGO), False, out=lambda s: None), 0)
        self.assertTrue(os.path.exists("g_review.sgf"))
        messages = []
        self.assertEqual(batch.run(["g.sgf"], self.reviewer(MOCK_ENGINE), False, out=messages.append), 1)
        self.assertIn("no analysis", messages[0])


if __name__ == "__main__":
    unittest.main()
