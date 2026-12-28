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
