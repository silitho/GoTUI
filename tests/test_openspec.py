"""The findings of the OpenSpec review (ME-1006 to ME-1036)."""
import json
import os
import shlex
import sys
from unittest import mock

import app
import batch
import engine_options
import sgf_tree
import stats
from tests.helpers import MOCK_ENGINE, ROOT, AppTestCase, make_app

FAULTY = os.path.join(ROOT, "testing", "faulty_engine.py")


def faulty(*switches, second=None, **kwargs):
    if second is not None:
        kwargs.update(engine2_path=sys.executable, engine2_args=[FAULTY, *second])
    gotui = make_app(**kwargs)
    gotui.engine.args = [FAULTY, *switches]
    gotui._engine_args = list(gotui.engine.args)
    return gotui


def write(name, text, encoding="utf-8"):
    with open(name, "w", encoding=encoding) as f:
        f.write(text)
    return name


def read(name, encoding="utf-8"):
    with open(name, encoding=encoding) as f:
        return f.read()


class SgfFileTest(AppTestCase):
    def test_damaged_file_and_further_games_are_noticed(self):
        self.assertEqual(sgf_tree.parse("(;SZ[9];B[cc];W[dd]x;B[ee])").damaged, 1)
        self.assertEqual(sgf_tree.parse("(;SZ[9];B[cc]").damaged, 1)
        root = sgf_tree.parse("(;SZ[9];B[cc])(;SZ[9];B[dd])")
        self.assertEqual((root.damaged, root.rest), (0, "(;SZ[9];B[dd])"))

    def test_stones_set_midgame_survive_saving(self):
        for text in (
            "(;SZ[9];B[cc];AB[gg]AW[hh];W[dd])",
            "(;SZ[9];B[cc](;AB[gg];W[dd])(;W[ee]))",
            "(;SZ[9];B[cc];AE[cc])",
        ):
            self.assertEqual(sgf_tree.serialize(sgf_tree.parse(text).copy()).strip(), text)

    def test_charsets(self):
        latin = "(;CA[ISO-8859-1]PB[Müller])".encode("latin-1")
        self.assertEqual(sgf_tree.decode(latin), (latin.decode("latin-1"), "iso8859-1"))
        self.assertEqual(sgf_tree.decode("(;PB[Müller])".encode("latin-1"))[1], "latin-1")
        self.assertEqual(sgf_tree.decode("(;CA[ISO-8859-1]PB[Müller])".encode())[1], "utf-8")

    def test_batch_overwrite_loses_nothing(self):
        reviewer = mock.Mock(review=mock.Mock(return_value=1))
        damaged = "(;GM[1]SZ[9];B[cc];W[dd]x;B[ee])"
        write("d.sgf", damaged)
        self.assertEqual(batch.run(["d.sgf"], reviewer, True, out=lambda *_: None), 1)
        self.assertEqual(read("d.sgf"), damaged)
        write("l.sgf", "(;GM[1]CA[ISO-8859-1]PB[Müller];B[cc])(;GM[1]PB[Jörg];B[dd])", "latin-1")
        self.assertEqual(batch.run(["l.sgf"], reviewer, True, out=lambda *_: None), 0)
        saved = read("l.sgf", "latin-1")
        self.assertIn("Müller", saved)
        self.assertIn("Jörg", saved)

    async def test_load_rejected_size_keeps_the_game(self):
        gotui = faulty()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "D4")
            write("a.sgf", "(;GM[1]SZ[30];B[cc])")
            await self.command(gotui, pilot, "loadsgf a.sgf")
            self.assertEqual((gotui.board_size, len(gotui.move_history)), (9, 2))

    async def test_handicap_of_the_file_and_other_games(self):
        gotui = make_app(engine=MOCK_ENGINE, handicap=3)
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            write("a.sgf", "(;GM[1]SZ[9]HA[2];W[ee])")
            await self.command(gotui, pilot, "loadsgf a.sgf")
            self.assertEqual(len(gotui.handicap_stones), 2)
            await self.command(gotui, pilot, "guess a.sgf")
            self.assertEqual(len(gotui.review_setup[2]), 2)
            await self.command(gotui, pilot, "exitreview")
            write("b.sgf", "(;GM[2]SZ[9];B[cc])")
            self.assertIn("not a Go game", await self.command(gotui, pilot, "loadsgf b.sgf"))

    async def test_setup_after_undo_and_deleted_analysis(self):
        gotui = make_app(auto_analyze=True, auto_analyze_duration=0.2)
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            write("a.sgf", "(;GM[1]SZ[9];B[cc];W[dd])")
            await self.command(gotui, pilot, "loadsgf a.sgf")
            await self.command(gotui, pilot, "undo")
            await self.command(gotui, pilot, "setup b C7")
            await self.command(gotui, pilot, "savesgf b.sgf")
            self.assertNotIn(";W[dd]", read("b.sgf"))
            await self.command(gotui, pilot, "D4")
            await self.command(gotui, pilot, "comment -")
            await self.command(gotui, pilot, "savesgf c.sgf")
            self.assertNotIn("C[", read("c.sgf").split(";")[-1])

    async def test_promote_keeps_a_copy_of_a_finished_game(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "D4")
            await self.command(gotui, pilot, "resign")
            self.assertIn("over already", await self.command(gotui, pilot, "resign"))
            await self.command(gotui, pilot, "review 0")
            await self.command(gotui, pilot, "C3")
            await self.command(gotui, pilot, "promote")
            backups = [f for f in os.listdir(".") if f.endswith("_promote.sgf")]
            self.assertIn("RE[W+Resign]", read(backups[0]))


class GameTest(AppTestCase):
    async def test_late_engine_move_is_taken_back(self):
        gotui = faulty("--slow", "2", main_time=1.0, time_system="fischer")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "D4")
            self.assertEqual(len(gotui.move_history), 1)
            self.assertIn("1 moves played", gotui.engine.send("showboard").text)

    async def test_clocks(self):
        gotui = make_app(time_system="fischer", fischer_increment=30.0)
        self.assertEqual(gotui.clocks["B"]["main"], 30.0)
        gotui = make_app(time_system="canadian", main_time=1.0, byoyomi_time=1.0)
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await pilot.pause(3.5)
            self.assertEqual(gotui.game_result, "W+T")

    async def test_clock_stands_still_in_review(self):
        gotui = make_app(main_time=100.0)
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "D4")
            await self.command(gotui, pilot, "review")
            self.assertIsNone(gotui.turn_color)
            await self.command(gotui, pilot, "exitreview")
            self.assertEqual(gotui.turn_color, "B")

    async def test_no_answer_of_an_engine_after_its_timeout(self):
        gotui = faulty("--slow", "2", genmove_timeout=1.0)
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "D4")
            await pilot.pause(1.5)
            self.assertIn("timed out earlier", await self.command(gotui, pilot, "/showboard"))
            await self.command(gotui, pilot, "undo")
            self.assertTrue(gotui.game_over)

    async def test_failed_replay_empties_the_board(self):
        gotui = faulty()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "D4")
            gotui.engine.args += ["--reject", "play W"]
            await self.command(gotui, pilot, "restart")
            self.assertEqual(gotui.move_history, [])
            self.assertIn("0 moves played", gotui.engine.send("showboard").text)
            self.assertTrue([f for f in os.listdir(".") if f.endswith("_restart.sgf")])

    async def test_autoplay_gives_up(self):
        gotui = faulty("--die", "genmove", autoplay_auto_restart=True)
        gotui.AUTOPLAY_RESTART_PAUSE = 0
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            self.assertIn("giving up", await self.command(gotui, pilot, "autoplay"))

    async def test_rejections(self):
        gotui = faulty("--reject", "fixed_handicap", "--reject", "undo", handicap=2)
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            self.assertEqual((gotui.side_to_move, gotui.move_history), ("B", []))
            self.assertIn("Nothing to take back", await self.command(gotui, pilot, "undo"))
            await self.command(gotui, pilot, "D4")
            await self.command(gotui, pilot, "undo")
            self.assertEqual(len(gotui.move_history), 2)

    async def test_engine_that_cannot_be_started(self):
        write("noexec", "x")
        gotui = make_app()
        gotui.engine.path = os.path.abspath("noexec")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            self.assertIn("Cannot start engine", self.log_text(gotui))

    async def test_both_engines_stay_in_step(self):
        gotui = faulty(second=["--reject", "play B C3"])
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await self.command(gotui, pilot, "/play b E5")
            self.assertIn("1 moves played", gotui.engine2.send("showboard").text)
            await self.command(gotui, pilot, "undo")
            await self.command(gotui, pilot, "/clear_board")
            self.assertIn("rejected", await self.command(gotui, pilot, "C3"))
            self.assertEqual(gotui.move_history, [])
            self.assertIn("0 moves played", gotui.engine.send("showboard").text)


class ConfigTest(AppTestCase):
    def parse(self, config: str, *argv: str):
        write("c.json", config)
        with mock.patch.object(sys, "argv", ["app.py", "--config", "c.json", *argv]):
            return app.parse_args()

    def test_values(self):
        args = self.parse(
            '{"engine2": "katago", "engine2_args": "gtp", "autosave": "no", '
            '"auto_analyze": "off", "autosave_file": "a//b.sgf", // comment\n "siez": 9}'
        )
        self.assertEqual((args.engine2, args.engine2_args), ("katago", "gtp"))
        self.assertEqual((args.autosave, args.auto_analyze, args.autosave_file), (False, False, "a//b.sgf"))
        self.assertIn("siez", args.config_warnings[0])

    def test_bad_values(self):
        for config, argv in (
            ('{"size": 9.7}', ()), ("{}", ("--komi", "nan")), ("{}", ("--engine-args", 'a "b')),
            ('{"autosave": "maybe"}', ()),
        ):
            with self.assertRaises(SystemExit):
                self.parse(config, *argv)

    async def test_saveconfig(self):
        gotui = faulty("--log", "my log.txt")
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            write("s.json", '{"engine2": "gnugo"}')
            await self.command(gotui, pilot, "saveconfig s.json")
            saved = json.loads(read("s.json"))
            self.assertEqual(shlex.split(saved["engine_args"])[-1], "my log.txt")
            self.assertEqual(saved["engine2"], "gnugo")
            self.assertIn("Usage", await self.command(gotui, pilot, "saveconfig --profil x"))

    def test_keep_means_keep(self):
        game = {"size": 19, "handicap": 0, "komi": 7.5, "outcome": "win", "color": "B"}
        self.assertEqual(stats.suggest([game], 19)[:2], (0, 7.5))

    def test_winrate_of_one(self):
        self.assertEqual(app.GoTUI._winrate_to_pct(None, "1", "kata-analyze"), 100.0)
        self.assertEqual(app.GoTUI._winrate_to_pct(None, "1", "lz-analyze"), 0.01)


class SmallFindingsTest(AppTestCase):
    async def test_deleting_a_branch_asks_once(self):
        gotui = make_app()
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            write("a.sgf", "(;GM[1]SZ[9](;B[cc];W[dd];B[ee])(;B[gg]))")
            await self.command(gotui, pilot, "loadsgf a.sgf")
            await self.command(gotui, pilot, "review 0")
            await self.command(gotui, pilot, "C3")
            await self.command(gotui, pilot, "D4")
            await self.command(gotui, pilot, "review 0")
            await self.command(gotui, pilot, "review 1")
            gotui.review_path = [gotui.sgf_root, *gotui.sgf_root.children[-1].main_line()]
            gotui._review_goto(1)
            first = await self.command(gotui, pilot, "delete")
            self.assertEqual(len(gotui.sgf_root.children), 3, first)
            await self.command(gotui, pilot, "delete")
            self.assertEqual(len(gotui.sgf_root.children), 2)

    async def test_loaded_game_is_not_counted(self):
        for text, counted in (
            ("(;GM[1]SZ[9]PB[Honinbo]PW[Inoue];B[cc])", False),
            ("(;GM[1]SZ[9]AP[gotui:1.0];B[cc];W[dd])", True),
        ):
            gotui = make_app(stats_file="st.json")
            async with self.run_app(gotui) as pilot:
                await self.settle(gotui, pilot)
                write("a.sgf", text)
                await self.command(gotui, pilot, "loadsgf a.sgf")
                await self.command(gotui, pilot, "resign")
                self.assertEqual(os.path.exists("st.json"), counted, text)

    async def test_low_time_bell_without_periods(self):
        gotui = make_app(main_time=3.0, low_time_seconds=2, notify="bell")
        rung = []
        gotui.bell = lambda: rung.append(True)
        async with self.run_app(gotui) as pilot:
            await self.settle(gotui, pilot)
            await pilot.pause(2.0)
            self.assertTrue(rung)

    def test_level_of_pachi_with_own_playouts(self):
        engine = mock.Mock(path="/usr/bin/pachi", args=["-t", "_1200"])
        engine.send.return_value = mock.Mock(ok=False, text="")
        self.assertIn("no effect", engine_options.apply(engine, "", "3k")[0])
