import json
from pathlib import Path
import unittest
from unittest import mock

from textual.color import Color

from tests.helpers import AppTestCase, make_app

import app
import board_view
import engine_options
from gtp_engine import GTPResponse


class StubEngine:
    """Answers like an engine that knows `commands`."""

    def __init__(self, path: str, commands=(), models=()):
        self.path, self.commands, self.models, self.sent = path, commands, models, []

    def send(self, command: str) -> GTPResponse:
        name, _, argument = command.partition(" ")
        if name == "known_command":
            return GTPResponse(True, "true" if argument in self.commands else "false", "")
        self.sent.append(command)
        text = json.dumps(list(self.models)) if name == "kata-get-models" else ""
        return GTPResponse(True, text, "")


KATAGO = ("kata-set-rules", "kata-set-param")


class OptionsTest(unittest.TestCase):
    def test_ranks(self):
        for rank, value in (("30k", 30), ("10K", 10), ("1k", 1), ("1d", 0), ("9d", -8)):
            self.assertEqual(engine_options.parse_rank(rank), value)
        for rank in ("0k", "31k", "10d", "10", "k", ""):
            self.assertIsNone(engine_options.parse_rank(rank))

    def test_command_lines(self):
        self.assertEqual(
            engine_options.start_args("/usr/games/gnugo", ["--mode", "gtp"], "chinese", "10k"),
            ["--mode", "gtp", "--chinese-rules"],
        )
        weak = engine_options.start_args("pachi", ["threads=4"], "", "10k")
        self.assertEqual((weak[:2], weak[-1]), (["--nodcnn", "-t"], "threads=4"))
        self.assertEqual(engine_options.start_args("pachi", ["-t", "5"], "", "10k"), ["-t", "5"])
        self.assertEqual(engine_options.start_args("katago", ["gtp"], "japanese", "5k"), ["gtp"])

    def test_katago(self):
        engine = StubEngine("katago", KATAGO, [{"usesHumanSLProfile": True}])
        engine_options.apply(engine, "japanese", "5k")
        self.assertIn("kata-set-rules japanese", engine.sent)
        self.assertIn("kata-set-param humanSLProfile rank_5k", engine.sent)

    def test_katago_without_human_model(self):
        engine = StubEngine("katago", KATAGO, [{"usesHumanSLProfile": False}])
        [message] = engine_options.apply(engine, "", "5k")
        self.assertIn("human model", message)
        self.assertEqual(engine.sent, ["kata-get-models"])

    def test_gnugo(self):
        engine = StubEngine("gnugo", ("level",))
        engine_options.apply(engine, "", "12k")
        self.assertEqual(engine.sent, ["level 7"])


class MoveNumbersTest(AppTestCase):
    def test_numbers_on_stones(self):
        text = "   A B C\n 3 . . .\n 2 . X O\n 1 . . ."
        plain = board_view.render(text, "C2", numbers={"B2": 7, "C2": 108}).plain
        self.assertIn(" 7 8", plain)
        self.assertNotIn("⚫", plain)

    async def test_command(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "C3")
            await self.command(gotui, pilot, "numbers 10")
            self.assertEqual(gotui.move_numbers, 10)
            self.assertIn(" 1─", str(gotui.query_one("#board").render()))
            await self.command(gotui, pilot, "mn")
            self.assertEqual(gotui.move_numbers, 0)


class LineColorTest(AppTestCase):
    async def test_default_is_light_green(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            green = Color.parse("#c8cea5")
            self.assertEqual(gotui.query_one("#board").styles.border_top[1], green)
            self.assertEqual(gotui.query_one("#titlebar").styles.background, green)
            self.assertEqual(gotui.query_one("#titlebar").styles.color, Color.parse("#000000"))

    async def test_frames_and_title_bar(self):
        gotui = make_app(line_color="green")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            green = Color.parse("green")
            for name in ("#board", "#side", "#tree"):
                self.assertEqual(gotui.query_one(name).styles.border_top[1], green)
            self.assertEqual(gotui.query_one("#info-box").styles.border_bottom[1], green)
            self.assertEqual(gotui.query_one("#titlebar").styles.background, green)
            self.assertNotEqual(gotui.query_one("#help-panel").styles.border_top[1], green)
            await self.command(gotui, pilot, "saveconfig saved.json")
            self.assertIn('"line_color": "green"', Path("saved.json").read_text())

    async def test_help_panel_stays_orange(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.command(gotui, pilot, "h")
            help_panel = gotui.query_one("#help-panel")
            orange = help_panel.styles.border_top[1]
            help_panel.focus()
            await pilot.pause()
            self.assertEqual(help_panel.styles.border_top[1], orange)
            for name in ("MarkdownH2", "MarkdownBullet"):
                self.assertEqual(
                    gotui.query(f"#help-markdown {name}").first().styles.color,
                    Color.parse("#c8cea5"),
                )
            self.assertEqual(help_panel.styles.scrollbar_color_hover, orange)
            self.assertEqual(help_panel.styles.scrollbar_color_active, orange)

    def test_bad_color(self):
        with mock.patch("sys.argv", ["app.py", "--line-color", "nope"]):
            with self.assertRaises(SystemExit) as exit_:
                app.parse_args()
        self.assertIn("nope", str(exit_.exception))


if __name__ == "__main__":
    unittest.main()
