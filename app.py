"""A Textual TUI for playing Go against any GTP engine (Pachi, GNU Go, KataGo, ...).

Usage:
    python app.py --engine pachi --size 9 --komi 6.5 --color b

    # with a simple time control (10 min main time + 3x30s Japanese byoyomi)
    python app.py --engine pachi --main-time 600 --byoyomi-time 30 --byoyomi-periods 3

    # analysis mode against KataGo (or Leela Zero via --analyze-cmd lz-analyze)
    python app.py --engine katago --engine-args "gtp -model /path/to/YOUR_MODEL.bin.gz -config /path/to/YOUR_CONFIG.cfg"

Controls:
    Type a coordinate (e.g. "D4") to play a move as the human color.
    "/<cmd>"   - send a raw GTP command straight to the engine (e.g. "/showboard",
                 "/final_score", "/komi 7.5")
    "pass"     - pass
    "undo"     - undo the last move
    "resign" [b|w] - resign the game; in spectator mode, specify which side
    "analyze"  - run a short position analysis (KataGo/Leela-Zero style engines)
    "analyze" avoid|allow <points> - analyze without / only these next moves (KataGo)
    "analyze" on|off - keep analyzing until switched off
    "pv" [a-e] - show the expected sequence after that candidate; "pv" removes it
    "comment" [text|-] - comment of the last (or reviewed) move
    "var" <n> (v) - in review mode: follow another variation
    "guess" <file> [b|w] - replay a game, guessing each move
    "compare" [auto] - both engines analyze the position (spectator mode)
    "tournament" <n> - games between the two engines (spectator mode)
    "stats" [apply] - results against the engine and a suggestion for the next game
    "dead" [points|none|off] - count with the dead stones you mark
    "nextmistake" / "prevmistake" - in review: jump between the analysis' findings
    "mark" good|bad|hotspot|- - judge the last (or reviewed) move
    "nextmark" / "prevmark" - in review: jump between marked moves
    "numbers" [n|off] - number the last n moves on the board
    "hint" - name a good move without playing it
    "score" - estimated score right now (GNU Go, KataGo)
    "playfrom" - in review mode: drop the later moves and play on from there
    "territory" - toggle the estimated territory on the board (KataGo)
    "genmove"  - force the engine to play one move for whoever is currently to move
    "autoplay" - repeatedly genmove until the game ends or "break" stops it
    "break"    - stop a running autoplay after the current move finishes
    "autoanalyze" - toggle silent analysis after every move, saved as SGF comments;
                    also flags costly moves (Blunder/Mistake/Inaccuracy)
    "graph" - toggle the whole-game graph under the board
    "graph winrate" / "graph score" - show the winrate or the score lead there
    "heat" - coloured fields with the points lost instead of the letters of "analyze"
    "new" / "newgame" [9|13|19] - reset the board and start a fresh game (same engine session)
    "restart"  - kill and restart the engine process (e.g. if it crashed),
                 replaying the game so far into the fresh process (not a new game)
    "savesgf" / "export" [filename] - save the game so far as an SGF file
    "loadsgf" / "import" <filename> - load an SGF file and replay it (resume/step through)
    "autosave" - toggle saving the game to a fixed file after every move
    "review" [n] - non-destructively enter review mode at move n (default: latest)
    "back" / "forward" [n] - step n plies back/forward in review mode (default: 1)
    "bb" / "ff" (first / last) - in review mode: jump to the start / end of the shown line
    "find" <point|text> - in review: next move on that point or comment with that text
    "nextfork" / "nextcomment" - in review: jump to the next branch or comment
    "setup" b|w|- <points> - set up stones before the first move
    a coordinate or "pass" in review - try a move as a new variation
    "promote" / "delete" - in review: make the shown line the game / delete the shown move
    "exitreview" - leave review mode, back to live play
    "clear" / "cls" - clear the log panel
    "set" <key> <value> - change a setting for the next game (e.g. "set size 19")
    "saveconfig" [filename] - save current settings as defaults for next launch
    "livegraph" - toggle the live winrate bar/sparkline shown during analyze
    "help" / "h" - toggle the help panel
    "quit" / "q" / Ctrl+C - exit

Shorthands (type + Enter, same as the full word): g p u a n c q h b f, and
ap br aa gr lg te ht so pf mn cm v bb ff fd nf nc su pr del gu cp to dd nm pm mk nk pk st ex im as rv er sc.
See the in-app help panel ('h') for the full reference.

After every human move the engine is automatically asked for its reply
(genmove), so a normal game just means typing coordinates back and forth.

Time control (optional, off by default):
    --main-time seconds of absolute thinking time per side
    --time-system japanese (default) / canadian / fischer
    --byoyomi-time seconds per byoyomi period (japanese or canadian)
    --byoyomi-periods number of byoyomi periods per side (japanese only)
    --byoyomi-stones moves per period (canadian only, default 20)
    --fischer-increment seconds added back to main time per move (fischer only)
    --notify off (default) / bell / os / both - alert on your turn or low time
    --low-time-stones alert once this few canadian stones remain (default 3)
    --low-time-seconds alert once main time/last period drops this low (default 30)
Japanese: one period, reset fresh every move, burned if a single move
exceeds it. Canadian: a shared time budget across --byoyomi-stones moves,
only reset once all of them are completed within it. Fischer: no
byoyomi at all - the increment is added back after every completed move.

Analysis mode (KataGo / Leela Zero):
    Sends a streaming analyze command (kata-analyze / lz-analyze) for a
    fixed duration, then interrupts it and shows the top candidate moves
    with winrate/visits for the side to move. Requires an engine that
    implements that GTP extension: KataGo, Leela Zero and Pachi (through
    lz-analyze) do, GNU Go does not.
    A live winrate bar + sparkline is shown above the board while the
    analysis runs (--live-graph/--no-live-graph, or the 'livegraph'
    command to toggle at runtime).
"""

from __future__ import annotations

import argparse
from collections import deque
import json
import math
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import threading
import time
from datetime import datetime

from textual import events
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.color import Color, ColorParseError
from textual.containers import Horizontal, ScrollableContainer, Vertical, VerticalScroll
from textual.css.query import NoMatches
from textual.widgets import Footer, Input, Markdown, RichLog, Static
from rich.markup import MarkupError, escape
from rich.text import Text as RichText

from gtp_engine import EngineError, GTPEngine
from gtp_engine import API_VERSION as _GTP_ENGINE_API_VERSION
import batch
import board_view
from drag_scroll import DragScroll
import panels
import editing
import engine_options
import matches
import scoring
import sgf_tree
import tree_view
import stats

DEFAULT_CONFIG_PATH = os.path.expanduser("~/.gotui.json")
#: Named profiles (--profile <name>) are config files in this directory.
PROFILE_DIR = os.path.expanduser("~/.gotui")
_PROFILE_NAME_RE = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*")

#: Hardcoded fallback defaults for every CLI option that can also come from
#: the config file. Precedence: explicit CLI flag > config file > this.
_CONFIGURABLE_DEFAULTS = {
    "engine": "pachi",
    "engine_args": "",
    "size": 9,
    "komi": 6.5,
    "handicap": 0,
    "genmove_timeout": 0.0,
    "autoplay_auto_restart": False,
    "color": "b",
    "black_name": "",
    "white_name": "",
    "black_rank": "",
    "white_rank": "",
    "board": "classic",
    "move_numbers": 0,
    "line_color": "",
    "rules": "",
    "level": "",
    "log_file": "gotui.log",
    "stats_file": "~/.gotui/stats.json",
    "main_time": 0.0,
    "byoyomi_time": 0.0,
    "byoyomi_periods": 0,
    "time_system": "japanese",
    "byoyomi_stones": 20,
    "fischer_increment": 0.0,
    "low_time_stones": 3,
    "low_time_seconds": 30.0,
    "blunder_threshold": 20.0,
    "mistake_threshold": 10.0,
    "inaccuracy_threshold": 5.0,
    "analyze_cmd": "kata-analyze",
    "analyze_interval": 10,
    "analyze_duration": 3.0,
    "live_graph": True,
    "graph": False,
    "notify": "off",
    "auto_analyze": False,
    "auto_analyze_duration": 0.3,
    "autosave": False,
    "autosave_file": "autosave.sgf",
    "engine2": None,
    "engine2_args": "",
}


#: A string (kept) or a // comment (dropped).
_JSONC_COMMENT_RE = re.compile(r'("(?:\\.|[^"\\\n])*")|//.*$', re.MULTILINE)


def _strip_jsonc_comments(text: str) -> str:
    """Strip // line comments so the config file can be JSONC (JSON with
    comments) rather than plain JSON, which has no comment syntax at all.
    A `//` inside a string (a URL, a path) stays."""
    return _JSONC_COMMENT_RE.sub(lambda m: m.group(1) or "", text)


def _profile_path(name: str) -> str | None:
    """Config file of the profile `name`, or None if the name is not usable
    as a plain file name (path separators, leading dot, spaces...)."""
    if not _PROFILE_NAME_RE.fullmatch(name):
        return None
    return os.path.join(PROFILE_DIR, f"{name}.json")


def _profile_names() -> list[str]:
    """Names of the saved profiles, sorted."""
    return sorted(p.stem for p in Path(PROFILE_DIR).glob("*.json"))


def _load_config_file(path: str, warnings: list[str] | None = None) -> dict:
    """Load and JSONC-decomment the config file, if it exists. Returns an
    empty dict (not an error) for a missing file or any parse failure -
    printing a warning for the latter case, but never raising, since a
    broken config file shouldn't prevent the app from starting with
    built-in defaults."""
    if not path or not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
        data = json.loads(_strip_jsonc_comments(raw))
    except Exception as exc:
        message = f"could not read config file '{path}': {exc}"
        print(f"warning: {message}", file=sys.stderr)
        if warnings is not None:
            warnings.append(message)
        return {}
    return data if isinstance(data, dict) else {}

__version__ = "1.64.3"

#: Frames, lines and title bar, unless `line_color` names another color.
DEFAULT_LINE_COLOR = "#c8cea5"

# app.py's calls into GTPEngine (e.g. stream_analyze's on_info parameter)
# assume this exact interface version. If gtp_engine.py wasn't updated
# alongside app.py, calls would fail deep inside some worker thread with a
# confusing raw TypeError/AttributeError - check it up front instead.
_REQUIRED_GTP_ENGINE_API_VERSION = 6
if _GTP_ENGINE_API_VERSION != _REQUIRED_GTP_ENGINE_API_VERSION:
    raise SystemExit(
        f"app.py and gtp_engine.py are out of sync: app.py needs "
        f"gtp_engine.py API version {_REQUIRED_GTP_ENGINE_API_VERSION}, "
        f"but found version {_GTP_ENGINE_API_VERSION}. Make sure both "
        f"files come from the same download/release - re-download "
        f"gtp_engine.py alongside app.py."
    )

COORD_RE = re.compile(r"^[A-HJ-Za-hj-z](?:[1-9]|1[0-9]|2[0-5])$")
# One candidate in a kata-analyze/lz-analyze line: move, visits, winrate and
# (KataGo only) scoreLead. Engines put other "key value" pairs in between -
# current KataGo sends "visits N edgeVisits N utility X winrate Y ..." - so
# those are skipped, without running on into the next candidate.
_SKIP = r"(?: (?!info |pv )\S+ \S+)*?"
#: The sequence an engine expects after a candidate move.
_PV_RE = re.compile(r" pv ((?:(?:[A-HJ-Za-hj-z]\d{1,2}|pass)(?: |$))+)", re.IGNORECASE)
#: The mark 'autoanalyze' and --batch-review put into a move's comment.
_MARKED_RE = re.compile(r"\[(Inaccuracy|Mistake|Blunder), -")

_INFO_RE = re.compile(
    rf"move (\S+) visits (\d+){_SKIP} winrate ([\d.eE+-]+)"
    rf"(?:{_SKIP} scoreLead (-?[\d.eE+-]+))?"
)
# Matches a showboard row like "19 . . . X . ..." or " 9 . . . O . ..." -
# leading whitespace, a row number, then the rest of the line.
_ROW_RE = re.compile(r"^\s*(\d+)\s(.*)$")


class CommandInput(Input):
    """The input field.

    All shortcut letters (g/p/u/a/n/c/q/h) - including 'h' for help - type
    normally and stay visible, exactly like any other input field; you
    always see what you've typed. Whether a submitted single letter should
    be treated as a shortcut is decided in on_input_submitted() instead,
    once the full text is known.

    (An earlier version tried to guess intent from a bare keystroke alone,
    holding it invisibly until the next key arrived - but "g", "p", "a",
    "n", "c", "q" and "h" are all valid Go board columns too, and there's
    no way to tell "the user pressed the shortcut and stopped" apart from
    "the user is pausing to think of the next digit of a coordinate" from
    timing or the next key alone. Typing visibly and deciding at Enter is
    simpler and never ambiguous.)

    PageUp/PageDown scroll the log panel directly, without needing to Tab
    away first - clicking the scrollbar itself is unreliable in many
    terminal emulators (needs full mouse-tracking support that isn't
    always forwarded, especially over SSH), so this is the quick path.
    Home/End are left alone since Input already uses those to jump within
    the typed text. Up/Down step through what was entered before, as in a
    shell.
    """

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.history: list[str] = []
        self._position: int | None = None  # in history; None = not browsing
        self._draft = ""  # what was typed before browsing began

    def remember(self, text: str) -> None:
        if not self.history or self.history[-1] != text:
            self.history.append(text)
            del self.history[:-500]
        self._position = None

    def _browse(self, step: int) -> None:
        if self._position is None:
            if step > 0 or not self.history:
                return
            self._draft, self._position = self.value, len(self.history)
        self._position = max(0, self._position + step)
        if self._position >= len(self.history):
            self._position = None
            self.value = self._draft
        else:
            self.value = self.history[self._position]
        self.cursor_position = len(self.value)

    def _scroll_log(self, direction: str) -> None:
        """Page the log panel up/down without needing to Tab to it first
        - see the class docstring for why this matters."""
        try:
            log = self.app.query_one("#log", RichLog)
        except Exception:
            return
        if direction == "up":
            log.scroll_page_up()
        else:
            log.scroll_page_down()

    async def _on_key(self, event: events.Key) -> None:
        """Intercept PageUp/PageDown for log scrolling; everything else
        (including the shortcut letters) falls through to Input's normal
        key handling, so it types visibly like any other character."""
        if event.key in ("pageup", "pagedown"):
            event.stop()
            event.prevent_default()
            self._scroll_log("up" if event.key == "pageup" else "down")
            return
        if event.key in ("up", "down"):
            event.stop()
            event.prevent_default()
            self._browse(-1 if event.key == "up" else 1)
            return
        await super()._on_key(event)


class LogPanel(DragScroll, RichLog):
    """The log. A click leaves the keyboard with the input line, and a
    change of width wraps everything written so far again."""

    FOCUS_ON_CLICK = False
    #: entries kept for wrapping again
    MAX_ENTRIES = 2000

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._entries: deque = deque(maxlen=self.MAX_ENTRIES)
        self._wrapped_at = 0  # columns the lines on screen are wrapped to
        self._replaying = False

    def write(self, content, width=None, expand=False, shrink=True,
              scroll_end=None, animate=False):
        # Before its first size RichLog holds writes back and calls write
        # again later, so only that call is remembered.
        if self._size_known and not self._replaying:
            # Only the first entry sets the width: a later one may be written
            # after the log has narrowed but before on_resize hears of it.
            if not self._entries:
                self._wrapped_at = width or self.scrollable_content_region.width
            self._entries.append(content)
        return super().write(content, width, expand, shrink, scroll_end, animate)

    def clear(self):
        if not self._replaying:
            self._entries.clear()
        return super().clear()

    def on_resize(self, event: events.Resize) -> None:
        width = self.scrollable_content_region.width
        if not width or width == self._wrapped_at:
            return
        at_end = self.scroll_offset.y >= self.max_scroll_y
        self._wrapped_at = width
        self._replaying = True
        try:
            self.clear()
            for content in list(self._entries):
                self.write(content, scroll_end=False)
        finally:
            self._replaying = False
        if at_end:
            self.scroll_end(animate=False)


class SideScroll(DragScroll, ScrollableContainer):
    """The tree panel: scrolls without taking the keyboard on a click."""

    FOCUS_ON_CLICK = False


class HelpScroll(DragScroll, VerticalScroll):
    """The help panel and the box above the log, likewise."""

    FOCUS_ON_CLICK = False


class BoardView(DragScroll, Static):
    """The board panel; a click on the graphic board plays there."""

    def update(self, content="", *, layout: bool = True) -> None:
        """A new board may have another height, which the panels follow."""
        super().update(content, layout=layout)
        if self.is_attached:
            self.call_after_refresh(self.app.fit_panels)

    def on_click(self, event: events.Click) -> None:
        offset = event.get_content_offset(self)
        if offset is not None and not self.dragged:
            self.app.click_board(offset.x, offset.y)


class GoTUI(
    matches.MatchCommands, scoring.ScoringCommands, stats.StatsCommands, editing.SgfCommands,
    panels.GamePanels, App
):
    """The Textual application. Owns the primary engine (`self.engine`,
    Black in spectator mode) and optionally a second one (`self.engine2`,
    White in spectator mode - None otherwise, in which case one process
    plays both sides as needed). Coordinates the game state (whose turn
    it is, clocks, move history) with the engine I/O, which always runs
    on a worker thread via `_run_engine_op` - never the main thread,
    since a slow-thinking engine would otherwise freeze the whole UI
    (including keybindings and Ctrl+C) until it responded.

    See the module docstring at the top of this file for the full
    command/CLI reference; this class implements the behavior behind it.
    """

    CSS = """
    Screen {
        layout: vertical;
    }
    #cmd-input {
        dock: bottom;
        /* The footer is docked to the bottom too and would otherwise be
           drawn over the input's lower border. */
        margin-bottom: 1;
    }
    #hints {
        height: 1;
        padding: 0 1;
        color: $text-muted;
    }
    /* Textual's own focus border of the input line, in the line color too. */
    #cmd-input:focus {
        border: tall $frame-focus;
    }
    #body {
        height: 1fr;
        min-height: 10;
    }
    #board {
        width: 3fr;
        height: 100%;
        border: round $frame;
        padding: 1 0 1 1;
        content-align: left top;
        text-wrap: nowrap;
        text-overflow: clip;
        overflow-x: auto;
        overflow-y: auto;
    }
    #side {
        width: 1fr;
        border: round $frame;
    }
    #side:focus-within {
        border: heavy $frame-focus;
    }
    /* The game tree ('tree'): a box of its own left of the side column, or
       below the log if the window is too narrow for that. */
    #tree {
        width: 28;
        height: 100%;
        border: round $frame;
        border-title-color: $frame;
        display: none;
    }
    #tree:focus {
        border: heavy $frame-focus;
    }
    #tree-inline {
        width: 100%;  /* as #log: else two columns stay free */
        height: 1fr;
        border-top: solid $frame;
        border-title-color: $frame;
        display: none;
    }
    #tree, #tree-inline {
        /* no room right of the text: the scrollbar sits at the frame */
        padding: 0 0 0 1;
        background: $background;
    }
    #tree Static, #tree-inline Static {
        width: auto;
    }
    #titlebar {
        height: 1;
        margin: 0 1 1 1;
        padding: 0 1;
        background: $frame;
        color: $frame-text;
        text-style: bold;
    }
    /* As high as its text; scrolls where that would crowd out the log. */
    #info-box {
        height: auto;
        border-bottom: solid $frame;
        background: $background;
        /* the free column on the right is the scrollbar's, one wide */
        scrollbar-gutter: stable;
    }
    #info {
        height: auto;
        padding: 0 0 0 1;
        background: $background;
    }
    #log {
        /* RichLog's own width would leave two columns free beside it */
        width: 100%;
        height: 1fr;
        overflow-x: hidden;
        /* the scrollbar never lies over the last column */
        scrollbar-gutter: stable;
        background: $background;
        padding: 0 0 0 1;
    }
    #help-panel {
        /* Takes whatever the board leaves over, see fit_panels(). */
        height: 1fr;
        border: round $accent;
        padding: 0 0 0 1;
        display: none;
    }
    #help-panel:focus, #help-panel:focus-within {
        border: heavy $accent;
    }
    #help-markdown {
        padding: 0 1;
        background: $background;
    }
    /* Headings, bullets and rule of the help in the line color, not blue. */
    #help-markdown MarkdownH1, #help-markdown MarkdownH2,
    #help-markdown MarkdownH3, #help-markdown MarkdownBullet {
        color: $frame;
    }
    #help-markdown MarkdownHorizontalRule {
        border-bottom: solid $frame 50%;
    }
    /* Scrollbars in the color of the frame around them, faded; full while
       the mouse is on them. */
    #board, #tree, #tree-inline, #log, #info-box {
        scrollbar-color: $frame 50%;
        scrollbar-color-hover: $frame-focus;
        scrollbar-color-active: $frame-focus;
    }
    #help-panel, #help-panel * {
        scrollbar-color: $accent 50%;
        scrollbar-color-hover: $accent;
        scrollbar-color-active: $accent;
    }
    #board, #tree, #tree-inline, #log, #info-box, #help-panel, #help-panel * {
        scrollbar-background: $background;
        scrollbar-background-hover: $background;
        scrollbar-background-active: $background;
        scrollbar-corner-color: $background;
        scrollbar-size-vertical: 1;
    }
    """

    BINDINGS = [
        # Deliberately NOT bound here: g/p/u/a/n/c (genmove/pass/undo/
        # analyze/new/clear). Binding them at the App level would let a
        # single keypress trigger them instantly whenever focus happens to
        # be somewhere other than the input field (e.g. the log panel,
        # reached via Tab to scroll with Home/End) - completely bypassing
        # the deliberate "type visibly, decide only at Enter" design in
        # CommandInput/on_input_submitted, which exists specifically to
        # prevent an accidental single keystroke from firing a game
        # action (worst case: 'n' silently starting a new game and
        # discarding the current one). These letters are only handled via
        # the input field's own text-command dispatch. 'h' and 'q' are no
        # keys either: typed anywhere they go to the input line, see on_key.
        Binding("ctrl+c", "quit", "Quit", show=False),
    ]

    def __init__(
        self,
        engine_path: str,
        engine_args: list[str],
        size: int,
        komi: float,
        human_color: str,
        main_time: float = 0.0,
        byoyomi_time: float = 0.0,
        byoyomi_periods: int = 0,
        time_system: str = "japanese",
        byoyomi_stones: int = 20,
        fischer_increment: float = 0.0,
        low_time_stones: int = 3,
        low_time_seconds: float = 30.0,
        blunder_threshold: float = 20.0,
        mistake_threshold: float = 10.0,
        inaccuracy_threshold: float = 5.0,
        autoplay_auto_restart: bool = False,
        analyze_cmd: str = "kata-analyze",
        analyze_interval: int = 10,
        analyze_duration: float = 3.0,
        live_graph: bool = True,
        graph: bool = False,
        notify: str = "off",
        auto_analyze: bool = False,
        auto_analyze_duration: float = 0.3,
        autosave: bool = False,
        autosave_file: str = "autosave.sgf",
        handicap: int = 0,
        genmove_timeout: float = 0.0,
        log_file: str | None = "gotui.log",
        config_path: str = DEFAULT_CONFIG_PATH,
        board_style: str = "classic",
        engine2_path: str | None = None,
        engine2_args: list[str] | None = None,
        black_name: str = "",
        white_name: str = "",
        black_rank: str = "",
        white_rank: str = "",
        move_numbers: int = 0,
        rules: str = "",
        level: str = "",
        stats_file: str = "",
        line_color: str = "",
        config_warnings: list[str] | None = None,
    ):
        """All parameters mirror the CLI flags of the same name (see the
        module docstring / `parse_args()`) - this is what `main()` builds
        from parsed args, but tests construct it directly too, which is
        why every parameter has a sensible default rather than requiring
        the caller to specify everything.

        `engine2_path` being given (vs. None) is what turns on spectator
        mode (`self.spectator_mode`): a second, independent `GTPEngine` is
        created for White, and the human plays no fixed side - `_engine_for()`
        routes each command to whichever engine is responsible for the
        color in question."""
        #: Color of the frames, lines and title bar ("" = DEFAULT_LINE_COLOR).
        #: Set before super().__init__(), which already asks for the CSS.
        self.line_color = line_color
        super().__init__()
        self._config_warnings = list(config_warnings or [])
        #: the variation 'delete' has asked about
        self._delete_asked: "sgf_tree.Node | None" = None
        self.config_path = config_path
        #: "classic" (the engine's showboard text) or "graphic" (board_view).
        self.board_style = board_style
        #: SGF PB/PW/BR/WR as configured, and those of the current game
        #: (which differ after 'loadsgf').
        self.configured_players = {
            "PB": black_name, "PW": white_name, "BR": black_rank, "WR": white_rank,
        }
        self.game_players = dict(self.configured_players)
        self._last_board_text: str | None = None
        #: 'tree': whether the game tree is open, and what it shows.
        self.tree_open = False
        self._tree_shown: tuple | None = None
        self._tree_below_log = False  # sharing the side column, narrow window
        #: The board as last drawn, without what _draw_panels() adds under it.
        self._board_drawing: "RichText | None" = None
        #: False while live analysis and graph fit under the board.
        self._graph_in_box = True
        self.version = __version__
        #: Size of the graphic board on screen, None while it shows text.
        self._drawn_size: int | None = None
        #: Where finished games against the engine are recorded ("" = not).
        self.stats_file = stats_file
        #: Identifies the running game in there, and whether the engine
        #: moved for the player ('genmove', 'autoplay'): then it doesn't count.
        self.game_id = ""
        self._engine_played_for_human = False
        self.new_game_id()
        #: (moves it belongs to, {coordinate: letter}) of the last 'analyze'.
        #: (moves played, letter per point, heatmap field per point) of the
        #: last 'analyze', shown while that position is on the board
        self._candidates: tuple[tuple, dict[str, str], dict[str, tuple[str, str]]] | None = None
        #: 'heat': coloured fields instead of the letters
        self.heat_enabled = False
        #: (moves played, colour to move, sequence per letter) of the last
        #: analysis, and the (moves played, colour, sequence) 'pv' has on the board
        self._variations: tuple[tuple, str, dict[str, list[str]]] | None = None
        self._variation: tuple[tuple, str, list[str]] | None = None
        #: (ply, coordinate) of a blunder the human may want to take back.
        self._blunder: tuple[int, str] | None = None
        #: How many of the latest moves carry their number on the board.
        self.move_numbers = move_numbers
        #: "japanese", "chinese" or "" (the engine's own default), and the
        #: playing strength as a rank like "10k" ("" = full strength).
        self.rules = rules
        self.level = level
        #: --engine-args as given; 'saveconfig' must not pick up the options
        #: that engine_options adds for rules and level.
        self._engine_args = list(engine_args)
        self.engine = GTPEngine(engine_path, engine_options.start_args(engine_path, engine_args, rules, level))
        self.engine2 = None
        if engine2_path:
            self.engine2 = GTPEngine(
                engine2_path, engine_options.start_args(engine2_path, engine2_args or [], rules, level)
            )
        self.spectator_mode = self.engine2 is not None
        self.log_file_path = log_file
        self._log_file_handle = None
        self.board_size = size
        self.komi = komi
        #: Size/komi for the *next* game ('set', saveconfig). board_size and
        #: komi above belong to the running game and its SGF.
        self.next_board_size = size
        self.next_komi = komi
        self.handicap = handicap
        self.genmove_timeout = genmove_timeout
        self.handicap_stones: list[str] = []
        #: other stones on the board before the first move, as (color, point),
        #: and who starts ("" = White after handicap stones, else Black)
        self.setup_stones: list[tuple[str, str]] = []
        self.first_to_move = ""
        self.human_color = human_color.upper()
        self.engine_color = "W" if self.human_color == "B" else "B"
        self.pass_streak = 0
        self.game_over = False
        # Guards against overlapping engine operations. Textual's
        # exclusive=True on run_worker only cancels/deschedules a worker -
        # it cannot forcibly stop a plain Python thread that's already
        # mid-flight in a blocking call. Without this lock, two threads
        # could talk to the same engine subprocess pipe at once, garbling
        # the request/response interleaving and corrupting game state
        # (e.g. side_to_move getting stuck forever).
        self._engine_lock = threading.Lock()
        #: 'analyze on': search on while nothing else needs the engine.
        #: That search holds the engine lock; `_live_stop` (set while it
        #: runs, both under `_live_mutex`) makes it hand the lock over.
        self.live_analysis = False
        self._live_stop: threading.Event | None = None
        self._live_mutex = threading.Lock()
        self.side_to_move = "B"  # Black always moves first in Go
        self.move_history: list[tuple[str, str]] = []
        self.game_result: str | None = None
        #: RE of a loaded file, with the moves it is the result of.
        self.loaded_result: tuple[list, str] | None = None

        # -- time control --------------------------------------------------
        #: "japanese" (default, backward-compatible): one byoyomi period,
        #: reset fresh on every move, burned if a single move exceeds it.
        #: "canadian": a fixed time budget shared across `byoyomi_stones`
        #: moves, resetting only once all of them are completed within it.
        #: "fischer": no byoyomi at all - a fixed increment is added back
        #: to the main time budget after every completed move.
        self.time_system = time_system
        self.byoyomi_stones = int(byoyomi_stones)
        self.fischer_increment = float(fischer_increment)
        self.low_time_stones = int(low_time_stones)
        self.low_time_seconds = float(low_time_seconds)
        #: Move-quality thresholds (percentage points of own-side winrate
        #: dropped because of a move) for the KaTrain-style Blunder/
        #: Mistake/Inaccuracy classification - see _classify_move_quality().
        self.blunder_threshold = float(blunder_threshold)
        self.mistake_threshold = float(mistake_threshold)
        self.inaccuracy_threshold = float(inaccuracy_threshold)
        self.time_control_enabled = (
            main_time > 0
            or fischer_increment > 0
            or (time_system == "japanese" and byoyomi_periods > 0)
            or (time_system == "canadian" and byoyomi_time > 0)
        )
        self._initial_main_time = float(main_time)
        self._initial_byo_time = float(byoyomi_time)
        self._initial_byo_periods = int(byoyomi_periods)
        #: Time control for the *next* game ('set', saveconfig), by the name
        #: of the attribute that holds the running game's value.
        self.next_time = {
            name: getattr(self, name) for name in (
                "time_system", "byoyomi_stones", "fischer_increment",
                "_initial_main_time", "_initial_byo_time", "_initial_byo_periods",
            )
        }

        def _fresh_clock() -> dict:
            """Build one side's initial clock state - called once per
            color so Black and White each get their own independent dict
            (not a shared reference)."""
            return {
                "main": float(
                    fischer_increment if time_system == "fischer" and main_time <= 0 else main_time
                ),
                "byo_time": float(byoyomi_time),
                "byo_periods": int(byoyomi_periods),
                "byo_stones_left": int(byoyomi_stones),
                "time_up": False,
                "low_time_warned": False,
            }

        self.clocks = {"B": _fresh_clock(), "W": _fresh_clock()}
        self.turn_color: str | None = None
        self.turn_started_at: float | None = None
        #: (colour, seconds of the move used) while a review has stopped it
        self._paused_clock: tuple[str, float] | None = None
        #: a loaded game of others: it doesn't count in the statistics
        self._foreign_game = False

        # -- analysis mode --------------------------------------------------
        self.analyze_cmd = analyze_cmd
        self.analyze_interval = analyze_interval
        self.analyze_duration = analyze_duration
        self.live_graph_enabled = live_graph
        #: Whole-game winrate graph, shown right-aligned in the analysis
        #: bar (see 'graph' command) - unlike live_graph_enabled (which
        #: only matters during an active analyze), this is a persistent
        #: toggle that keeps updating as auto_analyze collects more data,
        #: until 'graph' is typed again to turn it off.
        self.graph_enabled = graph
        #: what 'graph' draws: "winrate" or "score" (never both)
        self.graph_kind = "winrate"
        #: The left-hand (live per-analysis) portion of the analysis bar
        #: text, tracked separately so it can be recombined with the
        #: right-aligned whole-game graph whenever either one changes.
        self._analysis_left_text = ""
        self.notify = notify
        self.auto_analyze = auto_analyze
        #: Engines already reported as unable to analyze, so that
        #: auto-analysis says it once per engine instead of after every move.
        self._cannot_analyze: set = set()
        self.auto_analyze_duration = auto_analyze_duration
        self.autosave = autosave
        self.autosave_file = autosave_file
        #: Parallel to move_history - move_analysis[i] is either None or a
        #: short analysis comment for move_history[i], set by
        #: _run_auto_analysis() when auto_analyze is on. Used as SGF C[]
        #: comments on export.
        self.move_analysis: list[str | None] = []
        #: Moves (as a tuple up to and including it) the person marked or
        #: unmarked: the analysis doesn't put its "?" on those again.
        self._judged: set[tuple] = set()
        #: Parallel to move_history/move_analysis - move_winrates[i] is
        #: either None or (color, winrate_pct, score_lead), where `color` is whichever
        #: side the winrate was computed FOR (self.side_to_move at the
        #: time, i.e. the side about to move after move_history[i]). This
        #: ALTERNATES color every entry, since whoever's turn it becomes
        #: alternates every move - `graph` normalizes all of these to one
        #: consistent perspective (Black's) before charting them.
        #: score_lead is None if the engine reports none (only KataGo does).
        self.move_winrates: list[tuple | None] = []
        #: Non-destructive move-by-move review, using a completely
        #: separate, throwaway engine instance so the live game's own
        #: engine/state is never touched. See _enter_review().
        self.review_mode = False
        self.review_engine: "GTPEngine | None" = None
        self.review_ply = 0
        #: The game tree under review and the line shown in it: path[0] is
        #: the root, path[n] the node of move n. `review_setup` is
        #: (board size, komi, handicap stones) of that game.
        self.review_path: list[sgf_tree.Node] = []
        self.review_setup: tuple = (size, komi, [], [], "B")  # ..., handicap, setup, first
        #: 'guess': the color guessed ("" = both) and the score, else None.
        self.guess: dict | None = None
        #: What the running game keeps beyond move_history: variations,
        #: comments and other properties of a loaded SGF file.
        self.sgf_root: sgf_tree.Node | None = None
        #: 'compare auto', and what the two engines said per position.
        self.compare_auto = False
        self.compare_history: dict[tuple, list[float | None]] = {}
        #: The engine that scores the games while a tournament runs.
        self._referee: "GTPEngine | None" = None
        #: 'dead': (moves it belongs to, dead points, ownership), else None.
        self.scoring: tuple | None = None
        #: ((game, moves), count, (result before,) or None) once a 'dead' count
        #: is the result; 'dead off' brings the one before back.
        self._replaced_result: tuple | None = None
        self._find_query = ""  # what 'find' looked for last
        #: 'autoplay': repeatedly genmove for whoever's to move (both
        #: sides in normal mode, alternating engines in spectator mode)
        #: until the game ends or 'break' sets the stop flag below.
        self._autoplay_active = False
        self._autoplay_stop_requested = False
        #: If True, autoplay auto-restarts the engine and replays the
        #: game to keep going when the engine fails (crash/timeout)
        #: mid-autoplay, rather than stopping - useful for stress-testing
        #: engine stability over many games unattended. Never applies to
        #: a normal game end (resign, double pass, time forfeit) or a
        #: manual 'break' - only a genuine engine failure.
        self.autoplay_auto_restart = autoplay_auto_restart
        #: Set by gtp() when an EngineError is caught (crash or timeout),
        #: reset at the top of every _genmove_for() call - lets autoplay
        #: distinguish "the engine itself failed" from other reasons
        #: game_over might be True (which don't set this flag).
        self._engine_failure_pending = False
        #: Set once the app is shutting down: killing the engines then makes
        #: whatever a worker thread is waiting for fail, which is expected.
        self._quitting = False
        #: 'territory': ownership estimate shown on the board. `_territory`
        #: is (stones on the analyzed board, one value per point from
        #: Black's view) - only drawn while the board still looks like that.
        self.territory_enabled = False
        self._territory: tuple[list, list[float]] | None = None
        self._winrate_history: list[float] = []

    # -- layout -------------------------------------------------------

    @property
    def line_hex(self) -> str:
        """`line_color` as markup takes it."""
        return Color.parse(self.line_color or DEFAULT_LINE_COLOR).hex

    def get_css_variables(self) -> dict[str, str]:
        """The theme's variables plus the ones behind `line_color`: every
        frame and line but the help panel's, and the title bar."""
        variables = super().get_css_variables()
        color = Color.parse(self.line_hex)
        frame = focus = color.hex
        # White would be unreadable on a light color.
        text = "#000000" if color.brightness > 0.6 else "#ffffff"
        variables.update({"frame": frame, "frame-focus": focus, "frame-text": text})
        return variables

    def compose(self) -> ComposeResult:
        """Lay out the widget tree. The game's data is in the box above
        the log; live analysis and winrate graph go under the board, see
        panels.py."""
        with Horizontal(id="body"):
            yield BoardView("starting engine...", id="board")
            with SideScroll(id="tree"):
                yield Static()
            with Vertical(id="side"):
                yield Static("", id="titlebar")
                with HelpScroll(id="info-box"):
                    yield Static("", id="info")
                yield LogPanel(id="log", wrap=True, highlight=False, markup=True, min_width=1)
                with SideScroll(id="tree-inline"):
                    yield Static()
        with HelpScroll(id="help-panel"):
            yield Markdown(id="help-markdown")
        yield Static("Press [bold]h[/bold] for commands and shortcuts.", id="hints")
        yield CommandInput(placeholder="move or command — h for help", id="cmd-input")
        yield Footer()

    def on_mount(self) -> None:
        """Textual lifecycle hook, called once the app is ready to
        render. Kicks off `start_game()` on a worker thread (never the
        main thread - the engine might take a while to launch and
        respond to setup commands, and blocking here would freeze the
        whole UI until it did)."""
        self.query_one("#cmd-input", Input).focus()
        # In the browser a drag scrolls (serve.py), it must not mark text too.
        self.ALLOW_SELECT = not self.is_web
        self.query_one("#help-markdown", Markdown).update(self._load_help_markdown())
        # Deferred: the panels have no size before the first layout pass.
        self.call_after_refresh(self._draw_panels)
        self.set_interval(1.0, self._tick_clock_display)
        self._open_log_file()
        for warning in self._config_warnings:
            self.log_line(f"[yellow]Warning: {escape(warning)}[/yellow]")
        self.run_worker(
            lambda: self._run_engine_op(self.start_game), thread=True, exclusive=True, group="engine"
        )

    def _open_log_file(self) -> None:
        """Open (append mode) the plain-text session log, if configured.
        A failure here is non-fatal - just logged to the in-app panel -
        since losing the file log shouldn't stop the person from playing."""
        if not self.log_file_path:
            return
        try:
            self._log_file_handle = open(self.log_file_path, "a", encoding="utf-8")
            self._log_file_handle.write(
                f"\n=== Session started {datetime.now().isoformat(timespec='seconds')} "
                f"({self.engine.path}, {self.board_size}x{self.board_size}) ===\n"
            )
            self._log_file_handle.flush()
        except Exception as exc:
            self._log_file_handle = None
            self.log_line(f"[yellow]Could not open log file '{escape(str(self.log_file_path))}': {escape(str(exc))}[/yellow]")

    # -- engine plumbing ------------------------------------------------

    def _color_name(self, c: str) -> str:
        """"B"/"W" -> "Black"/"White", for display text."""
        return "Black" if c == "B" else "White"

    def _ui(self, func, *args, **kwargs) -> None:
        """Run a UI-touching callable safely, whether we're on the main
        (event loop) thread or on a worker thread doing blocking engine I/O."""
        if threading.current_thread() is threading.main_thread():
            func(*args, **kwargs)
        else:
            self.call_from_thread(func, *args, **kwargs)

    def log_line(self, text: str) -> None:
        """Thread-safe entry point for writing to the log panel - safe to
        call from a worker thread doing engine I/O, unlike touching the
        widget directly. Actual writing happens in `_log_line_now()`.
        Silent while quitting (see `_quitting`)."""
        if self._quitting:
            return
        self._ui(self._log_line_now, text)

    def _log_line_now(self, text: str) -> None:
        """Write to both the on-screen log panel (with markup/formatting
        intact) and the plain-text log file (markup stripped, timestamped,
        continuation lines indented), if one is open. Must run on the
        main thread - called via `log_line()`, never directly from a
        worker thread."""
        try:
            rendered = RichText.from_markup(text)
        except MarkupError:  # never let a stray bracket end the app
            rendered = RichText(text)
        self.query_one("#log", RichLog).write(rendered)
        if self._log_file_handle is not None:
            plain = rendered.plain
            ts = datetime.now().strftime("%H:%M:%S")
            physical_lines = plain.split("\n")
            try:
                self._log_file_handle.write(f"[{ts}] {physical_lines[0]}\n")
                for cont in physical_lines[1:]:
                    self._log_file_handle.write(f"           {cont}\n")
                self._log_file_handle.flush()
            except Exception:
                pass

    def _run_engine_op(self, func, *args, **kwargs) -> None:
        """Run one logical engine operation (a full human move, a full
        genmove round, an analysis, ...) with exclusive access to the
        engine. If another such operation is still in flight, refuse
        instead of letting two threads race on the same engine pipe."""
        with self._live_mutex:
            acquired = self._engine_lock.acquire(blocking=False)
            live = self._live_stop
        if not acquired and live is not None:
            live.set()
            acquired = self._engine_lock.acquire(timeout=15.0)
        if not acquired:
            self.log_line(
                "[yellow]Engine is still busy with the previous action — please wait a moment and try again.[/yellow]"
            )
            return
        try:
            func(*args, **kwargs)
        except EngineError as exc:
            if not self._quitting:
                self.log_line(f"[bold red]engine error:[/bold red] {escape(str(exc))}")
        finally:
            self._engine_lock.release()
            self._start_live_analysis()

    # -- continuous analysis ('analyze on') -----------------------------

    #: centiseconds between two reports, at least; the board needs no more
    LIVE_INTERVAL = 50

    def switch_live_analysis(self, on: bool) -> None:
        """'analyze on' / 'analyze off'. Called with the engine lock held, so
        the search itself starts when that operation is done."""
        self.live_analysis = on
        self._cannot_analyze.clear()
        self.log_line(
            "[dim]Continuous analysis on - it runs until 'analyze off'.[/dim]"
            if on else "[dim]Continuous analysis off.[/dim]"
        )
        self._ui(self._draw_panels)

    def _stop_live_analysis(self) -> None:
        with self._live_mutex:
            if self._live_stop is not None:
                self._live_stop.set()

    def _start_live_analysis(self) -> None:
        if self.live_analysis and not self._quitting:
            self._ui(self.run_worker, self._run_live_analysis, thread=True, group="live")

    def _run_live_analysis(self) -> None:
        with self._live_mutex:
            if (
                not self.live_analysis or self._quitting or self.game_over
                or self.review_mode or self.guess is not None
                or not self._engine_lock.acquire(blocking=False)
            ):
                return
            stop = self._live_stop = threading.Event()
        started = time.monotonic()
        try:
            self._search_live(stop)
        except EngineError as exc:
            if not self._quitting and not stop.is_set():
                self.live_analysis = False
                self.log_line(f"[bold red]analysis failed:[/bold red] {escape(str(exc))}")
        finally:
            if not self._quitting:
                self._ui(self._show_live, None, "", "")
            with self._live_mutex:
                self._live_stop = None
                self._engine_lock.release()
        if not stop.is_set() and self.live_analysis:
            if time.monotonic() - started > 1.0:
                self._start_live_analysis()  # the engine ended the search
            else:
                self.live_analysis = False
                self.log_line("[yellow]The engine stops analyzing at once - continuous analysis off.[/yellow]")
                self._ui(self._draw_panels)

    def _search_live(self, stop: threading.Event) -> None:
        color = self.side_to_move
        engine = self._engine_for(color)
        history = tuple(self.move_history)
        shown = [0.0]

        def on_info(line: str) -> None:
            if _INFO_RE.search(line) and not stop.is_set() and time.monotonic() - shown[0] >= 0.5:
                shown[0] = time.monotonic()
                self._ui(self._show_live, history, color, line)

        commands = [self.analyze_cmd]
        commands += [name for name in self.KNOWN_ANALYZE_CMDS if name != self.analyze_cmd]
        interval = max(self.analyze_interval, self.LIVE_INTERVAL)
        for name in commands:
            _, supported, _ = engine.stream_analyze(
                f"{name} {color} {interval}", 3600.0, follow_up="showboard",
                on_info=on_info, stop=stop,
            )
            if supported:
                self.analyze_cmd = name
                return
        self.live_analysis = False
        self.log_line("[yellow]This engine can't analyze - continuous analysis off.[/yellow]")
        self._ui(self._draw_panels)

    def _show_live(self, history: tuple | None, color: str, info: str) -> None:
        """Put the latest report on the board and in one line under it; with
        `history` None, take the line away again. Main thread only."""
        if history is None:
            self._analysis_left_text = ""
            self._draw_panels()
            return
        matches = _INFO_RE.findall(info)
        if not self.live_analysis or self.review_mode or history != tuple(self.move_history):
            return
        letters = dict(zip((match[0].upper() for match in matches[:5]), "ABCDE"))
        self._candidates = (history, letters, self._heat_fields(matches))
        self._remember_variations(history, color, info, letters)
        try:
            width = self.query_one("#board").content_region.width
        except NoMatches:
            return
        line = f"{self._color_name(color)} to play:"
        for number, (move, _, winrate, score) in enumerate(matches[:3]):
            entry = f"{move} {self._winrate_to_pct(winrate):.0f}%"
            if move.upper() in letters:
                entry = f"{letters[move.upper()]} {entry}"
            if score:
                entry += " " + panels.score_text(float(score) if color == "B" else -float(score))
            entry = (" · " if number else " ") + entry
            if number and len(line) + len(entry) > width:
                break
            line += entry
        self._analysis_left_text = escape(line)
        if self._graphic_board() and self._last_board_text:
            self._update_board_widget(self._last_board_text)
        else:
            self._draw_panels()

    def gtp(
        self,
        command: str,
        quiet: bool = False,
        engine: "GTPEngine | None" = None,
        timeout: float | None = None,
    ) -> str | None:
        """Send a raw GTP command, log it, return the payload text (or None on error).
        `engine` lets callers target a specific engine instance (used for
        spectator mode's second engine); defaults to the primary one.
        `timeout` (seconds) bounds the wait - used for `genmove` when
        `--genmove-timeout` is configured, since a few real engines have
        been observed to occasionally think far past their own configured
        time budget (or hang outright) instead of responding."""
        target = engine or self.engine
        label = "" if target is self.engine else "[engine 2] "
        try:
            resp = target.send(command, timeout=timeout)
        except EngineError as exc:
            self.log_line(f"[bold red]{label}engine error:[/bold red] {escape(str(exc))}")
            self.game_over = True
            self._engine_failure_pending = True
            return None

        if not quiet:
            ts = datetime.now().strftime("%H:%M:%S")
            marker = "[green]=[/green]" if resp.ok else "[red]?[/red]"
            self.log_line(f"[dim]{ts}[/dim] {label}{marker} [bold]{escape(str(command))}[/bold]")
            if resp.text:
                self.log_line(escape(resp.text))

        if not resp.ok:
            return None
        return resp.text

    def _engine_for(self, color: str) -> "GTPEngine":
        """Which engine instance is responsible for `color`. In normal
        (single-engine) mode, self.engine2 is None and this always
        returns self.engine, regardless of color - one process plays
        both sides as needed, same as always. In spectator mode
        (--engine2 given), Black uses self.engine and White uses
        self.engine2."""
        if color == "W" and self.engine2 is not None:
            return self.engine2
        return self.engine

    def _gtp_mirrored(self, command: str, quiet: bool = True) -> str | None:
        """Send a setup/state command (boardsize, komi, clear_board, play,
        undo, time_settings, fixed_handicap) to the primary engine, and -
        in spectator mode only - also to the second engine, so both stay
        in sync with the actual game state. Returns the primary engine's
        response; a problem mirroring to the second engine is logged but
        doesn't block on the primary's already-successful result."""
        primary_result = self.gtp(command, quiet=quiet)
        if self.engine2 is None or primary_result is None:
            return primary_result  # rejected: the second engine doesn't get it
        try:
            answer = self.engine2.send(command)
        except EngineError as exc:
            self.log_line(f"[bold red][engine 2] error:[/bold red] {escape(str(exc))}")
            return primary_result
        word = command.split()[0]
        if not answer.ok and word in ("boardsize", "komi", "clear_board", "play", "undo"):
            self.log_line(f"[red][engine 2] rejected '{escape(command)}': {escape(answer.text)}[/red]")
            if word == "play":  # keep the two boards the same
                self.gtp("undo", quiet=True)
                return None
        return primary_result

    def refresh_board(self) -> None:
        """Fetch the current board from the primary engine (`self.engine`
        - in spectator mode this is Black's engine, but since both
        engines are kept in sync via mirrored commands, either would show
        the same position) and update the board panel. Falls back to a
        placeholder message if the engine gave no board text at all
        (e.g. it doesn't implement `showboard`)."""
        board_text = self.gtp("showboard", quiet=True)
        if board_text:
            board_text = self._normalize_board_text(board_text)
            board_text = self._ensure_blank_line_before_header(board_text)
        self._ui(self._update_board_widget, board_text)

    def _ensure_blank_line_before_header(self, text: str) -> str:
        """Some engines (e.g. Pachi) print a status line like
        'Move: 5  Komi: 6.5  Handicap: 0  ...' directly above the
        coordinate header with no separating blank line, which reads as
        one cramped block. Insert a blank line between them for
        readability, but only where it isn't already there."""
        lines = text.split("\n")
        out: list[str] = []
        for i, line in enumerate(lines):
            out.append(line)
            if i + 1 >= len(lines):
                continue
            nxt = lines[i + 1].strip()
            is_info_line = bool(line.strip()) and re.search(r"\bkomi\b", line, re.IGNORECASE)
            is_header_next = bool(nxt) and bool(re.match(r"^[A-Za-z](\s+[A-Za-z])*$", nxt))
            if is_info_line and is_header_next:
                out.append("")
        return "\n".join(out)

    def _normalize_board_text(self, text: str) -> str:
        """Re-justify the row-number prefix (and the coordinate header's
        indent) so they line up consistently - but ONLY if there's a
        genuine, detectable inconsistency (e.g. some engines format
        single- vs double-digit row numbers with different widths). If the
        engine's own output is already internally consistent, it is
        returned completely unchanged, even if it uses a different
        convention than we'd otherwise assume - rewriting already-correct
        output was itself a bug (it broke Pachi's alignment after only
        GNU Go's was actually inconsistent)."""
        lines = text.split("\n")
        if len(lines) < 2:
            return text

        # (prefix_length, digit_string, remainder_after_the_prefix)
        row_info = []
        for line in lines[1:]:
            m = _ROW_RE.match(line)
            if m:
                digits, remainder = m.group(1), m.group(2)
                prefix_len = len(line) - len(remainder)
                row_info.append((prefix_len, digits, remainder))

        if not row_info:
            return text  # doesn't look like a row-numbered board - leave alone

        prefix_lengths = {p for p, _, _ in row_info}
        header = lines[0]
        header_stripped = header.strip()
        looks_like_header = bool(header_stripped) and bool(
            re.match(r"^[A-Za-z](\s+[A-Za-z])*$", header_stripped)
        )
        header_indent = len(header) - len(header.lstrip(" "))

        already_consistent = len(prefix_lengths) == 1 and (
            not looks_like_header or header_indent == next(iter(prefix_lengths))
        )
        if already_consistent:
            return text

        num_width = max(len(digits) for _, digits, _ in row_info)
        out_lines: list[str] = []
        if looks_like_header:
            out_lines.append(" " * (num_width + 1) + header_stripped)
        else:
            out_lines.append(header)

        for line in lines[1:]:
            m = _ROW_RE.match(line)
            if m:
                digits, remainder = m.group(1), m.group(2)
                out_lines.append(f"{digits:>{num_width}} {remainder}")
            else:
                out_lines.append(line)
        return "\n".join(out_lines)

    def _graphic_board(self) -> bool:
        """Territory and move numbers only exist on the graphic board, so
        that one is used while either is switched on."""
        return (
            self.board_style == "graphic" or self.territory_enabled or self.move_numbers > 0
            or self._scoring_values() is not None
        )

    def set_move_numbers(self, argument: str | None) -> None:
        """The 'numbers' command: toggle, or number the last `argument`
        moves."""
        if argument is None:
            count = 0 if self.move_numbers else 5
        elif argument.lower() == "off":
            count = 0
        elif argument.isdecimal():
            count = int(argument)
        else:
            self.log_line("[yellow]Usage: numbers [count|off], e.g. 'numbers 10'[/yellow]")
            return
        self.move_numbers = count
        self.log_line(
            f"[dim]Move numbers on the last {count} move(s).[/dim]" if count
            else "[dim]Move numbers turned off.[/dim]"
        )
        if self.review_mode:
            self._review_goto(self.review_ply)
        else:
            self.refresh_board()

    def _update_board_widget(self, board_text: str | None) -> None:
        """Must run on the main thread - called via `self._ui(...)`,
        never directly from a worker thread doing engine I/O."""
        self._last_board_text = board_text
        self._drawn_size = None
        if board_text:
            board_text = panels.strip_engine_info(board_text)
        if board_text and self._graphic_board():
            history = self.move_history
            if self.review_mode:
                history = self._review_moves()[:self.review_ply]
            last_move = history[-1][1] if history else None
            ownership = None
            counted = None if self.review_mode else self._scoring_values()
            dead = None
            if counted is not None:
                parsed = board_view.parse(board_text)
                if parsed is not None and len(parsed[0]) ** 2 == len(counted):
                    ownership = counted
                    dead = self.scoring[1]
            elif self.territory_enabled and self._territory is not None:
                parsed = board_view.parse(board_text)
                if parsed is not None and parsed[0] == self._territory[0]:
                    ownership = self._territory[1]
            numbers = {}
            if self.move_numbers:
                first = max(0, len(history) - self.move_numbers)
                numbers = {coord: i + 1 for i, (_, coord) in enumerate(history) if i >= first}
            letters = heat = variation = None
            if (
                not self.review_mode and self._variation is not None
                and self._variation[0] == tuple(self.move_history)
            ):
                variation = self._variation_marks(*self._variation[1:])
            elif (
                not self.review_mode and self._candidates is not None
                and self._candidates[0] == tuple(self.move_history)
            ):
                if self.heat_enabled and self._candidates[2]:
                    heat = self._candidates[2]
                else:
                    letters = self._candidates[1]
            elif self.review_mode and self.guess is None:
                letters = self._variation_labels()
            marks = self._board_marks()
            if self.review_mode and letters:  # the record's own marks come first
                letters = {point: sign for point, sign in letters.items() if point not in marks}
            drawn = board_view.render(
                board_text, last_move, ownership, numbers, letters, heat, variation, marks, dead,
            )
            if drawn is not None:
                self._drawn_size = len(board_view.parse(board_text)[0])
            self._board_drawing = drawn or RichText(board_text)
        elif board_text:
            self._board_drawing = RichText(board_text)  # literal, whatever the engine sends
        else:
            self._board_drawing = RichText("(engine does not support showboard)")
        self._draw_panels()

    def _variation_labels(self) -> dict[str, str]:
        """Where the reviewed game branches: the number of each continuation
        ('var <n>') by the point it is played on."""
        if not self.review_path:
            return {}
        children = self.review_path[self.review_ply].children
        if not 1 < len(children) <= 9:  # one column per label
            return {}
        size = self.review_setup[0]
        return {
            self._sgf_to_coord(child.move[1], size).upper(): str(i)
            for i, child in enumerate(children, start=1) if child.move[1]
        }

    # -- game tree panel ----------------------------------------------------

    #: columns of the tree's own box, and what the side column needs beside it
    TREE_WIDTH = 28
    MIN_SIDE_WIDTH = 20

    def toggle_tree(self) -> None:
        """The 'tree' command: open or close the game tree."""
        self.tree_open = not self.tree_open
        self._tree_shown = None
        self._draw_panels()
        self.call_after_refresh(self._fit_and_draw)

    def _draw_tree(self) -> None:
        """Place and fill the tree panel. Must run on the main thread."""
        try:
            own = self.query_one("#tree", ScrollableContainer)
            inline = self.query_one("#tree-inline", ScrollableContainer)
            log = self.query_one("#log", RichLog)
        except NoMatches:
            return
        room = self.size.width - self.TREE_WIDTH
        board = 0
        if self._board_drawing is not None:  # its width, plus frame and padding
            board = max(line.cell_len for line in self._board_drawing.split("\n")) + 4
        narrow = room // 4 < self.MIN_SIDE_WIDTH or room * 3 // 4 < board
        own.display = self.tree_open and not narrow
        inline.display = self.tree_open and narrow
        shared = self.tree_open and narrow
        # The log gives up (or gets back) rows: keep its last lines in view.
        if shared != self._tree_below_log:
            self._tree_below_log = shared
            self.call_after_refresh(log.scroll_end, animate=False)
        if not self.tree_open:
            return
        panel = inline if inline.display else own
        panel.border_title = "Tree"
        if self.guess is not None:  # it would give the next move away
            text, line = RichText("Hidden while guessing.", style="dim"), -1
        else:
            if self.review_mode:
                if not self.review_path:
                    return
                steps, ply = tree_view.steps_along(self.review_path), self.review_ply
            else:
                steps, ply = self._game_steps()
            size = self._shown_game()[0]
            text, line = tree_view.render(
                steps, ply,
                lambda point: self._sgf_to_coord(point, size).upper() if point else "pass",
            )
        shown = (panel.id, text.plain, line)
        if shown == self._tree_shown:  # leave the person's scrolling alone
            return
        self._tree_shown = shown
        panel.query_one(Static).update(text)

        def show_current() -> None:
            height = panel.scrollable_content_region.height
            if not panel.scroll_y <= line < panel.scroll_y + height:
                panel.scroll_to(y=max(0, line - height // 2), animate=False)

        if line >= 0:
            self.call_after_refresh(show_current)

    def _place_handicap_and_set_first_mover(self, count: int | None = None) -> None:
        """Place fixed handicap stones for Black via GTP (if configured)
        and set whose turn it is afterward - White moves first in a
        handicap game, since Black already got the compensation stones."""
        self.handicap_stones = []
        self.setup_stones, self.first_to_move = [], ""
        count = self.handicap if count is None else count
        if count and count > 0:
            resp = self.gtp(f"fixed_handicap {count}")
            if resp:
                self.handicap_stones = [c.strip().upper() for c in resp.split() if c.strip()]
                self.log_line(
                    f"[dim]Placed {len(self.handicap_stones)} handicap stones "
                    f"for Black: {' '.join(self.handicap_stones)}[/dim]"
                )
                if self.engine2 is not None:
                    # Mirror via explicit plays rather than trusting the
                    # second engine's own fixed_handicap to pick identical
                    # points.
                    for stone in self.handicap_stones:
                        self.gtp(f"play B {stone}", quiet=True, engine=self.engine2)
            else:
                self.log_line(
                    "[yellow]Engine didn't return handicap stone positions "
                    "('fixed_handicap' not supported?) - continuing without "
                    "handicap.[/yellow]"
                )
        # Without its stones Black hasn't been given anything: Black starts.
        self.side_to_move = "W" if self.handicap_stones else "B"

    def _reset_game_state(self) -> None:
        """Reset in-memory game state back to a fresh start (move
        history, clocks, pass streak, etc.) WITHOUT touching the engine
        process or sending it anything - callers are responsible for the
        matching `clear_board`/`boardsize`/`komi` GTP commands, since the
        right sequencing differs between `new_game()`, `restart_engine()`,
        and `load_sgf()`."""
        self.pass_streak = 0
        self.game_over = False
        self.side_to_move = "B"
        self.turn_color = None
        self.turn_started_at = None
        self._paused_clock = None
        self._foreign_game = False
        self.move_history = []
        self.move_analysis = []
        self.move_winrates = []
        self._judged = set()
        self.game_result = None
        self.loaded_result = None
        self.scoring = None
        self._candidates = None
        self.new_game_id()
        self._engine_played_for_human = False
        for color in ("B", "W"):
            c = self.clocks[color]
            c["main"] = self._start_main_time()
            c["byo_time"] = self._initial_byo_time
            c["byo_periods"] = self._initial_byo_periods
            c["byo_stones_left"] = self.byoyomi_stones
            c["time_up"] = False
            c["low_time_warned"] = False

    def _report_early_engine_death(self, engine: "GTPEngine", flag_name: str) -> None:
        """Log a clear diagnostic (which engine, exit code, stderr, and a
        nudge to check for placeholder paths) for the specific case of a
        process that spawned but exited before any GTP command was even
        sent - `GTPEngine.start()` itself can't detect this, only that
        the binary existed at all."""
        stderr = engine.read_stderr()
        exit_code = engine.proc.returncode if engine.proc is not None else None
        msg = (
            f"[bold red]'{escape(str(engine.path))}' (from {escape(str(flag_name))}) exited immediately "
            f"after starting (exit code: {exit_code}) - before any commands "
            f"were even sent.[/bold red] This usually means the binary itself "
            f"ran but rejected its arguments right away, e.g. a model file or "
            f"config path in {escape(str(flag_name))}-args that doesn't actually exist "
            f"(double-check for leftover placeholder paths if this came from "
            f"a copied example command)."
        )
        if stderr:
            msg += f"\nstderr:\n{escape(str(stderr))}"
        self.log_line(msg)

    def start_game(self) -> None:
        """Launch the engine process(es) and perform initial GTP setup
        (boardsize/komi/time_settings/clear_board/handicap). Runs on a
        worker thread (dispatched from `on_mount()`), since starting a
        process and waiting for its first responses can take a moment."""
        try:
            self.engine.start()
            if self.engine2 is not None:
                self.engine2.start()
        except EngineError as exc:
            self.log_line(f"[bold red]failed to start engine:[/bold red] {escape(str(exc))}")
            self.game_over = True
            return

        # Some engines spawn successfully as a process but then exit
        # almost immediately (e.g. a bad model/config path, as with a
        # copy-pasted example command that still has placeholder
        # filenames) - GTPEngine.start() only catches the binary itself
        # not existing, not this. Give the OS a brief moment to actually
        # run the process, then verify it's still alive before sending
        # any GTP commands - otherwise every one of them would separately
        # (and confusingly) fail with "engine is not running".
        time.sleep(0.3)
        if not self.engine.is_alive():
            self._report_early_engine_death(self.engine, "--engine")
            self.game_over = True
            return
        if self.engine2 is not None and not self.engine2.is_alive():
            self._report_early_engine_death(self.engine2, "--engine2")
            self.game_over = True
            return

        if self._gtp_mirrored(f"boardsize {self.board_size}") is None:
            self.log_line(
                f"[bold red]The engine rejects board size {self.board_size}.[/bold red] "
                "Type 'new 9' (or 13, 19) for another one."
            )
            self.game_over = True
            return
        self._gtp_mirrored(f"komi {self.komi}")
        if self.time_control_enabled:
            byo_stones = self._time_settings_byo_stones()
            self._gtp_mirrored(
                f"time_settings {int(self.clocks['B']['main'])} "
                f"{int(self.clocks['B']['byo_time'])} {byo_stones}"
            )
        self._gtp_mirrored("clear_board")
        self._apply_engine_options()
        self._place_handicap_and_set_first_mover()
        self.refresh_board()
        if self.spectator_mode:
            self.log_line(
                f"[bold]Spectator mode.[/bold] {escape(str(self.engine.path))} (Black) vs. "
                f"{escape(str(self.engine2.path))} (White). Press 'g' to advance one move "
                f"at a time, or type a move yourself to override."
            )
        else:
            self.log_line(
                f"[bold]New game.[/bold] You are {self._color_name(self.human_color)}. "
                f"Type a coordinate to play, 'analyze' for a position read, "
                f"or raw GTP with a leading '/'."
            )
        self._start_clock(self.side_to_move)
        if not self.spectator_mode and self.side_to_move != self.human_color:
            self._genmove_for(self.side_to_move)

    def _apply_engine_options(self) -> None:
        """Send --rules and --level to the engine(s), as far as that works
        over GTP (the rest went into their command line)."""
        engines = [self.engine] + ([self.engine2] if self.engine2 is not None else [])
        for engine in engines:
            try:
                for message in engine_options.apply(engine, self.rules, self.level):
                    self.log_line(escape(message))
            except EngineError as exc:
                self.log_line(f"[bold red]engine error:[/bold red] {escape(str(exc))}")

    def new_game(self) -> None:
        """Reset the board and start a fresh game, without restarting the
        engine process or the app. Resends boardsize/komi/time_settings in
        case they were changed via 'set' since the last game - otherwise
        those changes would silently not take effect."""
        self.clear_log()
        previous_size = self.board_size
        self._apply_next_settings()
        if self._gtp_mirrored(f"boardsize {self.board_size}") is None and self.board_size != previous_size:
            self.log_line(
                f"[red]The engine rejects board size {self.board_size} - staying with {previous_size}.[/red]"
            )
            self.board_size = self.next_board_size = previous_size
            self._gtp_mirrored(f"boardsize {self.board_size}")
        self._gtp_mirrored(f"komi {self.komi}")
        if self.time_control_enabled:
            byo_stones = self._time_settings_byo_stones()
            self._gtp_mirrored(
                f"time_settings {int(self._start_main_time())} "
                f"{int(self._initial_byo_time)} {byo_stones}"
            )
        self._gtp_mirrored("clear_board")
        self._reset_game_state()
        self.sgf_root = None
        self._place_handicap_and_set_first_mover()
        self.refresh_board()
        self.log_line(
            f"[bold]New game started.[/bold] You are {self._color_name(self.human_color)}."
        )
        self._update_territory()
        self._start_clock(self.side_to_move)
        if not self.spectator_mode and self.side_to_move != self.human_color:
            self._genmove_for(self.side_to_move)

    #: the board sizes 'new' takes; 'set size' allows the others
    NEW_GAME_SIZES = ("9", "13", "19")

    def _new_game_command(self, args: list[str]) -> None:
        """`new [9|13|19]`: a size works like 'set size' followed by 'new'. A bad
        one, or one an engine rejects, leaves the running game alone."""
        if args:
            if len(args) > 1 or args[0] not in self.NEW_GAME_SIZES:
                self.log_line("[yellow]Usage: new \\[9|13|19], e.g. 'new 19'[/yellow]")
                return
            size = int(args[0])
            if size != self.board_size and not self._engines_accept_size(size):
                return
            self.next_board_size = size
        self.new_game()

    def _engines_accept_size(self, size: int) -> bool:
        """Try `boardsize` on the engine(s) before the running game is thrown
        away. GTP has no way to ask; a rejected size leaves a board as it is."""
        accepted = []
        for engine in (self.engine, self.engine2):
            if engine is None:
                continue
            if self.gtp(f"boardsize {size}", quiet=True, engine=engine) is None:
                break
            accepted.append(engine)
        else:
            return True
        # An engine that did accept has an empty board now: put the game back.
        stones = self._initial_stones() + self.move_history
        for engine in accepted:
            for command in [f"boardsize {self.board_size}", "clear_board"] + [
                f"play {color} {coord}" for color, coord in stones
            ]:
                self.gtp(command, quiet=True, engine=engine)
        self.log_line(f"[red]The engine rejects board size {size} - the game goes on.[/red]")
        return False

    def _apply_next_settings(self) -> None:
        """Make the size, komi and time control chosen with 'set' those of the
        current game. Only call this when a new game is about to start."""
        for name, value in self.next_time.items():
            setattr(self, name, value)
        self.time_control_enabled = (
            self._initial_main_time > 0
            or self.fischer_increment > 0
            or (self.time_system == "japanese" and self._initial_byo_periods > 0)
            or (self.time_system == "canadian" and self._initial_byo_time > 0)
        )
        self.board_size = self.next_board_size
        self.komi = self.next_komi
        self.game_players = dict(self.configured_players)

    def action_restart_engine(self) -> None:
        """Dispatch for 'restart'. Deliberately does NOT go through the
        normal _run_engine_op lock-gate - if some other operation is
        genuinely stuck (e.g. an engine that hung mid-genmove), it's
        holding that lock forever, and 'restart' would just report "still
        busy" forever too, exactly when it's needed most. Instead: kill
        the engine process immediately and unconditionally (this is what
        actually unblocks the stuck operation, whose blocked read will
        get EOF and let it finish, releasing the lock); only then wait
        briefly for that release before running the actual restart logic
        under the lock as normal."""
        self.log_line("[yellow]Killing engine process(es) (unblocks anything stuck)...[/yellow]")
        self._stop_live_analysis()
        self.engine.kill()
        if self.engine2 is not None:
            self.engine2.kill()
        self.run_worker(self._restart_after_kill, thread=True, exclusive=True, group="engine")

    def _restart_after_kill(self) -> None:
        """Second half of the restart dance (see `action_restart_engine`'s
        docstring): waits, bounded, for the just-killed engine's stuck
        operation to notice and release the lock, then runs the actual
        `restart_engine()` under it like any other engine op. The 10s
        bound is generous slack, not an expected wait - killing the
        process should unblock things almost immediately."""
        acquired = self._engine_lock.acquire(timeout=10.0)
        if not acquired:
            self.log_line(
                "[bold red]Could not restart: the engine lock is still held "
                "10s after killing the process - this shouldn't happen. "
                "Please quit (Ctrl+C) and relaunch.[/bold red]"
            )
            return
        try:
            self.restart_engine()
        finally:
            self._engine_lock.release()
            self._start_live_analysis()

    def restart_engine(self, preserve_game: bool = True) -> None:
        """Kill the current engine process(es) (in case still alive after
        crashing) and start completely fresh ones, resending boardsize/
        komi/time_settings. By default, replays the game's moves so far
        into the fresh engine(s) afterward rather than starting over - a
        crash shouldn't cost the whole game, especially mid-`autoplay`
        (see `start_autoplay`'s `autoplay_auto_restart`). Pass
        `preserve_game=False` for the old behavior (a brand new game
        instead) - e.g. if you suspect the crash is tied to this exact
        position and would rather not immediately risk repeating it."""
        saved_history = list(self.move_history) if preserve_game else []
        saved_analysis = list(self.move_analysis) if preserve_game else []
        saved_winrates = list(self.move_winrates) if preserve_game else []
        saved_judged = set(self._judged) if preserve_game else set()
        saved_handicap = list(self.handicap_stones)
        saved_setup = (list(self.setup_stones), self.first_to_move) if preserve_game else ([], "")
        keep = bool(saved_history or saved_setup[0])
        saved_result, saved_loaded = self.game_result, self.loaded_result
        saved_passes = self.pass_streak
        saved_time_up = [c for c in ("B", "W") if self.clocks[c]["time_up"]]
        saved_id, saved_engine_played = self.game_id, self._engine_played_for_human
        saved_foreign = self._foreign_game
        saved_sgf = self._generate_sgf() if keep else ""  # should replaying fail
        if not keep:
            self._apply_next_settings()
        self.clear_log()
        self.log_line("[yellow]Restarting engine(s)...[/yellow]")
        self.engine.kill()
        self.engine = GTPEngine(self.engine.path, self.engine.args)
        if self.engine2 is not None:
            self.engine2.kill()
            self.engine2 = GTPEngine(self.engine2.path, self.engine2.args)
        try:
            self.engine.start()
            if self.engine2 is not None:
                self.engine2.start()
        except EngineError as exc:
            self.log_line(f"[bold red]failed to restart engine:[/bold red] {escape(str(exc))}")
            self.game_over = True
            return
        if self._quitting:  # quit arrived while the new processes started
            self.engine.kill()
            if self.engine2 is not None:
                self.engine2.kill()
            return
        self._gtp_mirrored(f"boardsize {self.board_size}")
        self._gtp_mirrored(f"komi {self.komi}")
        if self.time_control_enabled:
            byo_stones = self._time_settings_byo_stones()
            self._gtp_mirrored(
                f"time_settings {int(self._start_main_time())} "
                f"{int(self._initial_byo_time)} {byo_stones}"
            )
        self._gtp_mirrored("clear_board")
        self._apply_engine_options()
        self._reset_game_state()
        if keep:
            # The running game keeps its own handicap stones, whatever
            # 'set handicap' says about the next one.
            self.handicap_stones = saved_handicap
            self.setup_stones, self.first_to_move = saved_setup
            self.side_to_move = self._first_color()
        else:
            self.sgf_root = None
            self._place_handicap_and_set_first_mover()
        replayed = False
        if keep and not saved_history:
            for color, coord in self._initial_stones():
                self._gtp_mirrored(f"play {color} {coord}")
        if saved_history:
            self.log_line(
                f"[dim]Replaying {len(saved_history)} move(s) into the fresh "
                f"engine(s)...[/dim]"
            )
            replay_ok = True
            stones = self._initial_stones()
            for color, coord in stones + saved_history:
                if self._gtp_mirrored(f"play {color} {coord}") is None:
                    replay_ok = False
                    break
            if replay_ok:
                self.move_history = saved_history
                self.move_analysis = saved_analysis
                self.move_winrates = saved_winrates
                self._judged = saved_judged
                self.side_to_move = "W" if saved_history[-1][0] == "B" else "B"
                self.pass_streak = saved_passes
                self.game_id, self._engine_played_for_human = saved_id, saved_engine_played
                self._foreign_game = saved_foreign
                self.loaded_result = saved_loaded
                if saved_result or saved_passes >= 2:
                    self.game_result = saved_result
                    self.game_over = True
                    for color in saved_time_up:
                        self.clocks[color]["time_up"] = True
                replayed = True
            else:
                self.log_line(
                    "[bold red]Replaying the game into the fresh engine failed "
                    "- continuing with a brand new game instead.[/bold red]"
                )
                if self.engine.is_alive():
                    self._abandon_game(saved_sgf)
                else:
                    self.log_line(
                        "[bold red]The engine also failed during replay - "
                        "game over.[/bold red]"
                    )
        self.refresh_board()
        self._update_territory()
        if replayed:
            self.log_line(
                f"[bold]Engine restarted, game preserved[/bold] "
                f"({len(saved_history)} move(s) replayed). "
                f"You are {self._color_name(self.human_color)}."
            )
        else:
            self.log_line(
                f"[bold]Engine restarted.[/bold] You are {self._color_name(self.human_color)}."
            )
        if self.game_over:
            if self.game_result:
                self.log_line(f"[dim]The game had ended: {escape(self.game_result)}[/dim]")
            return
        self._start_clock(self.side_to_move)
        if not self.spectator_mode and self.side_to_move != self.human_color:
            self._genmove_for(self.side_to_move)

    def _abandon_game(self, sgf: str) -> None:
        """Start over after a failed replay: empty boards, and the game that
        couldn't be replayed saved to a file."""
        backup = f"game_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_restart.sgf"
        try:
            with open(backup, "w", encoding="utf-8") as f:
                f.write(sgf)
            self.log_line(f"[dim]The game until now is in '{escape(backup)}'.[/dim]")
        except OSError as exc:
            self.log_line(f"[bold red]Could not save the old game:[/bold red] {escape(str(exc))}")
        self.game_over = False  # the failed replay call may have set this
        self._gtp_mirrored("clear_board")
        self.sgf_root = None
        self._reset_game_state()
        self._place_handicap_and_set_first_mover()

    # -- time control -----------------------------------------------------

    def _start_main_time(self) -> float:
        """The main time a side starts with. Fischer without any would be
        lost at once: the increment counts for the first move."""
        if self.time_system == "fischer" and self._initial_main_time <= 0:
            return self.fischer_increment
        return self._initial_main_time

    @staticmethod
    def _fmt_time(seconds: float) -> str:
        """Seconds -> "MM:SS", clamped to non-negative (a slightly
        negative value can occur transiently right at a deduction)."""
        seconds = max(0, int(seconds))
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    def _clock_text(self) -> str:
        """Render the clock bar's text: each side's remaining main time
        or byoyomi/increment budget (format depends on `self.time_system`),
        an in-progress "+Ns" counter for whoever is currently thinking,
        and a "*" marking whose turn it is."""
        if not self.time_control_enabled:
            return "no time limit"
        now = time.monotonic()
        bits = []
        for color in ("B", "W"):
            c = self.clocks[color]
            if c["main"] > 0:
                budget = f"{self._fmt_time(c['main'])} main"
                if self.time_system == "fischer":
                    budget += f" (+{self._fmt_time(self.fischer_increment)}/move)"
            elif self.time_system == "canadian":
                budget = f"{self._fmt_time(c['byo_time'])} CB, {c['byo_stones_left']} stones left"
            elif self.time_system == "fischer":
                budget = "0:00 main (out of time)"
            else:
                budget = f"{self._fmt_time(c['byo_time'])} BY x{c['byo_periods']}"
            thinking = ""
            if self.turn_color == color and self.turn_started_at is not None:
                thinking = f" (+{int(now - self.turn_started_at)}s)"
            marker = "*" if self.turn_color == color else " "
            bits.append(f"{marker}{self._color_name(color)}: {budget}{thinking}")
        return "\n".join(bits)

    def _tick_clock_display(self) -> None:
        """Called once a second (via `set_interval` in `on_mount`) to
        refresh the clock bar's text and check for a time-based forfeit -
        this is the *only* place sudden-death/byoyomi expiry is actually
        detected, since it's the one thing that must happen even while
        nobody is otherwise interacting with the app (an engine thinking
        for a long time doesn't itself trigger any other code path)."""
        try:
            self._update_box(self._graph_in_box)
        except NoMatches:
            return  # app is shutting down and its widgets are already gone
        if not self.time_control_enabled or self.game_over:
            return
        if self.turn_color is None or self.turn_started_at is None:
            return
        c = self.clocks[self.turn_color]
        elapsed = time.monotonic() - self.turn_started_at
        out_of_time = False
        if self.time_system == "fischer":
            # No cushion at all in Fischer mode - blowing through the
            # current main-time budget is immediately fatal.
            if elapsed > c["main"]:
                out_of_time = True
        elif self.time_system == "canadian":
            if c["main"] > 0:
                # Still in main time: fatal once this move has also used up
                # the whole period behind it (none: sudden death).
                if elapsed > c["main"] + max(0.0, c["byo_time"]):
                    out_of_time = True
            else:
                # In the Canadian period already: fatal once this single
                # move alone exceeds however much of the period is left,
                # regardless of how many stones remain to play.
                if elapsed > c["byo_time"]:
                    out_of_time = True
        else:
            # Japanese (default): out once this move is past main time and
            # has used up every period that was left.
            over = elapsed - c["main"]
            if over > 0:
                out_of_time = c["byo_periods"] <= 0 or self._periods_used_up(c, over) >= c["byo_periods"]
            elif c["main"] <= 0 and c["byo_periods"] <= 0:
                out_of_time = True
        self._check_low_time(self.turn_color, elapsed)
        if out_of_time:
            self._lose_on_time(self.turn_color)

    def _notify_turn(self) -> None:
        """Alert that it's now the human's turn - handy with a long time
        control where the engine might think for minutes, so you don't
        have to keep watching the screen. `self.notify` is one of "off"
        (default), "bell", "os", or "both". Always called from a worker
        thread (via `_genmove_for`), so anything touching the terminal/UI
        must go through `self._ui()`."""
        if self.notify in ("bell", "both"):
            self._ui(self.bell)
        if self.notify in ("os", "both"):
            self._os_notify("Your turn", "GoTUI: it's your move.")

    def _check_low_time(self, color: str, elapsed: float = 0.0) -> None:
        """Fire the same `self.notify` alert (bell/os/both), but for a
        different trigger: a shrinking time budget, not a turn change -
        the last byoyomi period (japanese), a low stone count in the
        current period (canadian, threshold `--low-time-stones`), or a
        low main-time reserve (fischer, threshold `--low-time-seconds`).
        Only human_color's clock is checked (matching `_notify_turn`'s
        restriction), and never in spectator mode. Fires once per
        low-time episode - `low_time_warned` resets automatically once
        the clock is no longer in the low state (e.g. a Canadian period
        just reset with fresh stones), so a later low episode can alert
        again."""
        if self.notify == "off" or self.spectator_mode or color != self.human_color:
            return
        c = self.clocks[color]
        main = c["main"] - elapsed  # what the move being thought about leaves
        if self.time_system == "fischer":
            is_low = main <= self.low_time_seconds
        elif self.time_system == "canadian":
            if self._initial_byo_time <= 0:  # main time only
                is_low = main <= self.low_time_seconds
            else:
                is_low = main <= 0 and c["byo_stones_left"] <= self.low_time_stones
        else:  # japanese
            if self._initial_byo_periods <= 0:  # main time only
                is_low = main <= self.low_time_seconds
            else:
                used = self._periods_used_up(c, -main) if elapsed and main < 0 else 0
                is_low = main <= 0 and c["byo_periods"] - used <= 1
        if not is_low:
            c["low_time_warned"] = False
            return
        if c["low_time_warned"]:
            return
        c["low_time_warned"] = True
        if self.notify in ("bell", "both"):
            self._ui(self.bell)
        if self.notify in ("os", "both"):
            self._os_notify("Low on time", "GoTUI: running low on time.")

    @staticmethod
    def _applescript_string(s: str) -> str:
        """Escape and wrap `s` as an AppleScript string literal.
        AppleScript only has double-quoted strings (no single-quoted
        form at all) - Python's `repr()` picks single or double quotes
        depending on the string's own content, which produced invalid
        AppleScript (e.g. `with title 'Your turn'`) whenever it happened
        to choose single quotes, silently breaking the notification."""
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

    @staticmethod
    def _powershell_string(s: str) -> str:
        """Escape and wrap `s` as a PowerShell single-quoted string
        literal. Single-quoted strings in PowerShell take everything
        literally except a literal single quote, which must be doubled
        (`''`) - a different escaping convention than Python's `repr()`,
        which uses backslash-escaping and doesn't match PowerShell syntax."""
        return "'" + s.replace("'", "''") + "'"

    def _os_notify(self, title: str, message: str) -> None:
        """Best-effort OS-level notification (macOS/Linux/Windows). Never
        raises - if the platform's notification tool isn't available,
        this silently does nothing rather than disrupting the game."""
        try:
            if sys.platform == "darwin":
                script = (
                    f"display notification {self._applescript_string(message)} "
                    f"with title {self._applescript_string(title)}"
                )
                subprocess.Popen(
                    ["osascript", "-e", script],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
            elif sys.platform.startswith("linux"):
                subprocess.Popen(
                    ["notify-send", title, message],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
            elif sys.platform == "win32":
                # PowerShell toast via BurntToast is not guaranteed to be
                # installed; fall back to a simple message balloon using
                # the widely-available Windows Forms API instead.
                ps_script = (
                    "Add-Type -AssemblyName System.Windows.Forms; "
                    "$n = New-Object System.Windows.Forms.NotifyIcon; "
                    "$n.Icon = [System.Drawing.SystemIcons]::Information; "
                    f"$n.BalloonTipTitle = {self._powershell_string(title)}; "
                    f"$n.BalloonTipText = {self._powershell_string(message)}; "
                    "$n.Visible = $true; "
                    "$n.ShowBalloonTip(5000);"
                )
                subprocess.Popen(
                    ["powershell", "-NoProfile", "-Command", ps_script],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
        except Exception:
            pass  # best-effort only - never let a notification failure affect the game

    def _start_clock(self, color: str) -> None:
        """Mark `color`'s clock as the one currently running. A no-op if
        time control isn't enabled at all."""
        if not self.time_control_enabled:
            return
        if self.review_mode:  # starts when the review ends
            self._paused_clock = (color, 0.0)
            return
        self.turn_color = color
        self.turn_started_at = time.monotonic()

    def _pause_clock(self) -> None:
        """Stop the running clock without charging anything yet."""
        if self.turn_color is None or self.turn_started_at is None:
            return
        self._paused_clock = (self.turn_color, time.monotonic() - self.turn_started_at)
        self.turn_color = None
        self.turn_started_at = None

    def _resume_clock(self) -> None:
        if self._paused_clock is None:
            return
        color, used = self._paused_clock
        self._paused_clock = None
        self.turn_color = color
        self.turn_started_at = time.monotonic() - used

    def _stop_clock_and_deduct(self) -> float:
        """Stop whichever clock is running and deduct elapsed time from
        that side's budget, according to the configured time system, and
        return the elapsed seconds (0 if disabled)."""
        if not self.time_control_enabled or self.turn_color is None or self.turn_started_at is None:
            return 0.0
        elapsed = time.monotonic() - self.turn_started_at
        color = self.turn_color
        c = self.clocks[color]
        if self.time_system == "fischer":
            # No byoyomi cushion at all: deduct, then add the increment
            # back - but only if the move didn't already blow the budget,
            # since the increment rewards a *completed* move in time, not
            # a forfeited one.
            c["main"] -= elapsed
            if c["main"] < 0:
                c["time_up"] = True
            else:
                c["main"] += self.fischer_increment
        elif c["main"] > 0:
            c["main"] -= elapsed
            if c["main"] < 0:
                overflow = -c["main"]
                c["main"] = 0.0
                self._consume_byoyomi(color, overflow)
        else:
            self._consume_byoyomi(color, elapsed)
        self._check_low_time(color)
        self.turn_color = None
        self.turn_started_at = None
        return elapsed

    def _consume_byoyomi(self, color: str, elapsed: float) -> None:
        """Spend byoyomi time for `color`, once already past main time -
        Japanese or Canadian style depending on `self.time_system`
        (never called at all in Fischer mode, which has no byoyomi)."""
        c = self.clocks[color]
        if self.time_system == "canadian":
            # A single shared time budget across `byoyomi_stones` moves:
            # deduct cumulatively, and only reset (fresh time, fresh stone
            # count) once the whole batch is completed within budget.
            c["byo_time"] -= elapsed
            if c["byo_time"] < 0:
                c["time_up"] = True
                return
            c["byo_stones_left"] -= 1
            if c["byo_stones_left"] <= 0:
                c["byo_time"] = self._initial_byo_time
                c["byo_stones_left"] = self.byoyomi_stones
        else:
            # Japanese: a fresh byo_time for every move; each full period a
            # move runs over is gone for good.
            c["byo_periods"] = max(0, c["byo_periods"] - self._periods_used_up(c, elapsed))
            if c["byo_periods"] <= 0:
                c["time_up"] = True

    @staticmethod
    def _periods_used_up(clock: dict, elapsed: float) -> int:
        """How many Japanese byoyomi periods one move of `elapsed` seconds
        (past main time) costs. All of them if there is nothing to spend."""
        if clock["byo_periods"] <= 0 or clock["byo_time"] <= 0:
            return clock["byo_periods"] if elapsed > 0 else 0
        return max(0, math.ceil(elapsed / clock["byo_time"]) - 1)

    def _time_settings_byo_stones(self) -> int:
        """The 'byo_yomi_stones' value to send with GTP `time_settings`,
        matching the configured time system: Japanese uses 1 (one move
        per period), Canadian uses the configured stones-per-period count
        (this is exactly what that GTP parameter is for), Fischer uses 0
        (no byoyomi at all - the increment isn't a native GTP concept, so
        it's applied purely on our own side via `time_left`)."""
        if self.time_system == "fischer":
            return 0
        if self.time_system == "canadian":
            return self.byoyomi_stones if self._initial_byo_time > 0 else 0
        return 1 if self._initial_byo_periods > 0 else 0

    def _time_left_args(self, color: str) -> tuple[int, int]:
        """Build the (time, stones) pair for the GTP `time_left` command,
        matching whichever time system is configured: plain main time
        (stones=0) while still in it; once in byoyomi, the Japanese
        single-period budget (stones=1) or the Canadian period's
        remaining time and stone count."""
        c = self.clocks[color]
        if c["main"] > 0:
            return int(c["main"]), 0
        if self.time_system == "canadian":
            return int(c["byo_time"]), max(1, c["byo_stones_left"])
        return int(c["byo_time"]), 1

    def _check_time_forfeit(self, color: str) -> bool:
        """True (and ends the game) if `color` has already run out of
        time - checked before acting on their behalf, as a second line of
        defense alongside the per-second check in `_tick_clock_display`."""
        if not self.time_control_enabled:
            return False
        if self.clocks[color]["time_up"]:
            self._lose_on_time(color)
            return True
        return False

    def _lose_on_time(self, color: str) -> None:
        """End the game with `color` out of time (once)."""
        self.clocks[color]["time_up"] = True
        result = f"{'W' if color == 'B' else 'B'}+T"
        self.game_over = True
        if self.game_result == result:
            return
        self.game_result = result
        self.log_line(f"[bold red]{self._color_name(color)} lost on time![/bold red]")
        self._record_result()
        if self.autosave:
            self._autosave_game(even_if_empty=True)

    def _revive_clocks(self) -> None:
        """For taking back moves: a side that had run out of time gets a
        full clock again, or the game would end at once."""
        for clock in self.clocks.values():
            if clock["time_up"]:
                clock.update(
                    main=self._start_main_time(), byo_time=self._initial_byo_time,
                    byo_periods=self._initial_byo_periods,
                    byo_stones_left=self.byoyomi_stones, time_up=False,
                )

    # -- game actions ---------------------------------------------------

    def human_move(self, coord: str) -> None:
        """Play `coord` for whoever is allowed to act right now (the
        configured human_color normally, or whoever's actually to move in
        spectator mode, where any side can be manually overridden). In
        normal mode, automatically triggers the engine's reply afterward;
        in spectator mode it doesn't - the pace there is controlled
        entirely by 'g'."""
        if self.game_over:
            self.log_line("[yellow]Game is over. Type 'quit' to exit.[/yellow]")
            return
        # In spectator mode there's no fixed "human's turn" - typing a
        # coordinate overrides whichever side is currently to move.
        # Outside spectator mode, it's strictly the configured human_color.
        acting_color = self.side_to_move if self.spectator_mode else self.human_color
        if self.side_to_move != acting_color:
            self.log_line(
                f"[yellow]Not your turn — {self._color_name(self.side_to_move)} is to move "
                f"(press 'g' or type 'genmove' to let the engine play it).[/yellow]"
            )
            return
        self._stop_clock_and_deduct()
        if self._check_time_forfeit(acting_color):
            return
        result = self._gtp_mirrored(f"play {acting_color} {coord}", quiet=False)
        if result is None:
            self._start_clock(acting_color)  # illegal move, still their turn
            return
        self.move_history.append((acting_color, coord.upper()))
        self.pass_streak = 0
        self.refresh_board()
        other_color = "W" if acting_color == "B" else "B"
        self.side_to_move = other_color
        self._start_clock(other_color)
        self._blunder = None
        self._after_move_hooks()
        blunder = self._blunder  # of this move: the engine's reply comes next
        if not self.spectator_mode:
            self._genmove_for(other_color)
            if blunder is not None:
                self.log_line(
                    f"[bold yellow]{blunder[1]} was a blunder.[/bold yellow] 'undo' takes it "
                    "back, so you can try another move."
                )

    def _genmove_for(self, color: str) -> bool:
        """Ask the engine responsible for `color` to generate and play a
        move (in spectator mode, Black and White may be two different
        engine processes - see _engine_for).

        Used both for the automatic engine reply after a human move, and by
        the 'g' key/action which can force a genmove for *either* side -
        e.g. to have the engine play the human's stone too, or to step
        through an engine-vs-engine spectator game one ply at a time.

        Returns True if the game continues afterwards, False if it just
        ended (resign, double pass, time forfeit, or an engine error).

        While `autoplay` is running, the actual genmove duration is
        appended to the move/pass log line (e.g. "(1.3s)") - a direct way
        to see whether moves are taking progressively longer, without
        needing external tools; not shown during normal single-move play,
        where the clock's own live "+Ns" counter already covers this.
        """
        if self.game_over:
            return False
        self._engine_failure_pending = False
        other = "W" if color == "B" else "B"
        acting_engine = self._engine_for(color)
        if not self.spectator_mode and color == self.human_color:
            self._engine_played_for_human = True

        if self.time_control_enabled:
            t, stones = self._time_left_args(color)
            self.gtp(f"time_left {color} {t} {stones}", quiet=True, engine=acting_engine)
        genmove_started_at = time.monotonic()
        move = self.gtp(f"genmove {color}", engine=acting_engine, timeout=self.genmove_timeout or None)
        genmove_elapsed = time.monotonic() - genmove_started_at
        self._stop_clock_and_deduct()
        if move is None:
            if self.genmove_timeout:
                self.log_line(
                    f"[yellow]If that was a {self.genmove_timeout:.0f}s genmove timeout: "
                    f"use 'restart' to get a fresh engine process before continuing.[/yellow]"
                )
            return False
        move_norm = move.strip().lower()

        # Out of time while the engine was thinking: the move doesn't count,
        # so it must not stay on the engine's board either.
        if self._check_time_forfeit(color):
            if move_norm != "resign" and self.gtp("undo", quiet=True, engine=acting_engine) is None:
                self.log_line("[yellow]The engine couldn't take its late move back - use 'restart'.[/yellow]")
            self.refresh_board()
            return False

        # In spectator mode, tell the OTHER engine about this move too, so
        # both stay in sync with the actual game state (they're separate
        # processes with separate internal boards).
        if self.engine2 is not None:
            other_engine = self._engine_for(other)
            if move_norm != "resign" and other_engine is not acting_engine:
                if self.gtp(f"play {color} {move.strip()}", quiet=True, engine=other_engine) is None:
                    self.log_line(
                        f"[red]The other engine rejected {escape(move.strip())} - the boards "
                        "differ now, use 'restart'.[/red]"
                    )

        self.refresh_board()

        if move_norm == "resign":
            winner = other
            self.game_result = f"{winner}+Resign"
            self.log_line(
                f"[bold green]{self._color_name(color)} resigns. "
                f"{self._color_name(winner)} wins![/bold green]"
            )
            self.game_over = True
            self._after_move_hooks()
            return False
        timing_note = f" [dim]({genmove_elapsed:.1f}s)[/dim]" if self._autoplay_active else ""
        if move_norm == "pass":
            self.log_line(f"{self._color_name(color)} passes.{timing_note}")
            self.pass_streak += 1
            self.move_history.append((color, "pass"))
        else:
            self.log_line(f"{self._color_name(color)} plays [bold]{move.upper()}[/bold].{timing_note}")
            self.pass_streak = 0
            self.move_history.append((color, move.upper()))
        if self._graphic_board():
            # The board was fetched before this move was recorded: redraw
            # so the last-move highlight points at it.
            self._ui(self._update_board_widget, self._last_board_text)

        self.side_to_move = other
        if self.pass_streak >= 2:
            self._maybe_end_game()
            self._after_move_hooks()
            return False
        self._start_clock(other)
        if (
            not self.spectator_mode
            and not self._autoplay_active
            and other == self.human_color
            and color != self.human_color
        ):
            self._notify_turn()
        self._after_move_hooks()
        return True

    def force_genmove(self) -> None:
        """The 'g' action: force the engine to generate and play a move for
        whoever is currently to move - just one half-move (ply). It does
        NOT chain into the other side automatically; press 'g' again if
        you also want the engine to reply for the other color."""
        if self.game_over:
            self.log_line("[yellow]Game is over.[/yellow]")
            return
        self._genmove_for(self.side_to_move)

    #: how often autoplay restarts a failing engine before it gives up, and
    #: how long it waits before each time
    AUTOPLAY_MAX_RESTARTS = 3
    AUTOPLAY_RESTART_PAUSE = 1.0

    def start_autoplay(self) -> None:
        """The 'autoplay' command: repeatedly genmove for whoever's
        currently to move - in normal mode this means the engine plays
        BOTH sides continuously (the human isn't manually moving during
        autoplay); in spectator mode, both engines just keep alternating
        without needing 'g' pressed each time - until the game ends or
        'break' stops it. This whole loop runs as a single engine
        operation (called via `_process_command` under `_run_engine_op`,
        so it holds the engine lock for its entire duration) - no other
        command can interleave mid-sequence. 'break' deliberately
        bypasses that lock (see `request_autoplay_stop`) rather than
        waiting for autoplay to finish on its own, setting a flag this
        loop polls between moves.

        If `autoplay_auto_restart` is on and the engine itself fails
        (crash or genmove timeout - see `_engine_failure_pending`) rather
        than the game ending normally (resign, double pass, time
        forfeit), this restarts the engine, replays the game and keeps
        autoplaying instead of stopping - useful for unattended
        stress-testing of engine stability over many games."""
        if self.game_over:
            self.log_line("[yellow]Game is over.[/yellow]")
            return
        if self._autoplay_active:
            self.log_line("[yellow]Autoplay is already running - use 'break' to stop it.[/yellow]")
            return
        self._autoplay_active = True
        self._autoplay_stop_requested = False
        self.log_line("[bold]Autoplay started[/bold] - use 'break' to stop.")
        restart_count = 0
        in_a_row = 0  # restarts without a move in between
        try:
            while not self._autoplay_stop_requested:
                if self._genmove_for(self.side_to_move):
                    in_a_row = 0
                else:
                    if (
                        self.autoplay_auto_restart
                        and self._engine_failure_pending
                        and not self._autoplay_stop_requested
                    ):
                        if in_a_row >= self.AUTOPLAY_MAX_RESTARTS:
                            self.log_line(
                                f"[bold red]The engine failed again after {in_a_row} restarts "
                                "without a single move - giving up.[/bold red]"
                            )
                            break
                        restart_count += 1
                        in_a_row += 1
                        time.sleep(self.AUTOPLAY_RESTART_PAUSE)
                        if self._autoplay_stop_requested:
                            break
                        self.log_line(
                            f"[yellow]Engine failure during autoplay (auto-restart "
                            f"#{restart_count}) - restarting the engine and "
                            f"resuming...[/yellow]"
                        )
                        self.restart_engine()
                        continue
                    break
        finally:
            stopped_by_break = self._autoplay_stop_requested
            self._autoplay_active = False
            self._autoplay_stop_requested = False
            restarts_note = f" ({restart_count} auto-restart(s) along the way)" if restart_count else ""
            if stopped_by_break:
                self.log_line(f"[dim]Autoplay stopped.{restarts_note}[/dim]")
            elif self.game_over:
                self.log_line(f"[dim]Autoplay stopped - game over.{restarts_note}[/dim]")

    def request_autoplay_stop(self) -> None:
        """Dispatch for 'break'. Deliberately bypasses the normal
        _run_engine_op lock-gate, the same way 'restart' does and for
        the same reason: autoplay holds that lock for its whole running
        duration (it's one continuous operation, not one per move), so
        waiting for the lock here would mean waiting for autoplay to
        finish on its own - defeating the entire point of being able to
        interrupt it. This just sets a flag the autoplay loop polls
        between moves; it doesn't kill anything, so the current move (if
        one is in flight) still completes normally before autoplay
        actually stops."""
        if not self._autoplay_active:
            self.log_line("[yellow]Autoplay isn't currently running.[/yellow]")
            return
        self._autoplay_stop_requested = True
        self.log_line("[dim]Stopping autoplay after the current move finishes...[/dim]")

    def _maybe_end_game(self) -> None:
        """Called after two consecutive passes. Asks the primary engine
        for `final_score` (used as the single "referee" even in spectator
        mode, since two different engines could legitimately disagree)
        and ends the game either way - even if the engine gives no score,
        the double pass itself still ends it."""
        score = self.gtp("final_score", engine=self._referee)
        self.game_over = True
        if score:
            self.game_result = score
            self.log_line(f"[bold]Game over. Result: {escape(str(score))}[/bold]")
        else:
            self.log_line("[bold]Game over (both players passed).[/bold]")
        if not self._autoplay_active:
            self.log_line("[dim]Dead stones counted wrong? 'dead' shows them and lets you change them.[/dim]")

    def human_pass(self) -> None:
        """Same acting-color logic as `human_move()` - see its docstring -
        just for a pass instead of a coordinate."""
        if self.game_over:
            return
        acting_color = self.side_to_move if self.spectator_mode else self.human_color
        if self.side_to_move != acting_color:
            self.log_line(
                f"[yellow]Not your turn — {self._color_name(self.side_to_move)} is to move.[/yellow]"
            )
            return
        self._stop_clock_and_deduct()
        if self._check_time_forfeit(acting_color):
            return
        self._gtp_mirrored(f"play {acting_color} pass")
        self.move_history.append((acting_color, "pass"))
        self.pass_streak += 1
        self.refresh_board()
        other_color = "W" if acting_color == "B" else "B"
        self.side_to_move = other_color
        if self.pass_streak >= 2:
            self._maybe_end_game()
            self._after_move_hooks()
            return
        self._start_clock(other_color)
        self._after_move_hooks()
        if not self.spectator_mode:
            self._genmove_for(other_color)

    def human_undo(self) -> None:
        """Take back the last exchange: the human's last move and the
        engine's answer to it, if there was one (the engine may have
        resigned instead). Also revokes a resignation or other result."""
        had_moves = bool(self.move_history)
        # Back to the human's turn: their last move, and what came after
        # it. Spectators have no turn of their own - take back two.
        history = self.move_history
        if self.spectator_mode:
            count = min(2, len(history))
        else:
            count = next(
                (len(history) - i for i in range(len(history) - 1, -1, -1)
                 if history[i][0] == self.human_color), 0,
            )
            count = min(count, 2)
        if not count and not self.game_result and not self.game_over:
            self.log_line("[yellow]Nothing to take back.[/yellow]")
            return
        for taken in range(count):
            if self._gtp_mirrored("undo") is None:
                self.log_line("[yellow]The engine can't take a move back.[/yellow]")
                if not taken:
                    return
                break
            self.side_to_move = history.pop()[0]
        del self.move_analysis[len(history):]
        del self.move_winrates[len(history):]
        self.loaded_result = None
        self._forget_result()
        self._revive_clocks()
        if self.graph_enabled:
            self._refresh_analysis_bar()
        # An earlier pass still counts towards "both passed".
        self.pass_streak = 1 if history and history[-1][1] == "pass" else 0
        self.game_over = False
        self.game_result = None
        if self.autosave and had_moves:
            # Don't leave the old result or the undone moves in the file.
            self._autosave_game(even_if_empty=True)
        self.refresh_board()
        self._update_territory()
        self._start_clock(self.side_to_move)
        self.log_line("[yellow]Undid last exchange.[/yellow]")

    def human_resign(self, color: str | None = None) -> None:
        """Resign the game. In normal mode, always resigns as
        `human_color` (backward compatible - `color` is ignored there,
        since there's exactly one unambiguous meaning of "resign" for a
        human playing one fixed side). In spectator mode, `color` must be
        given explicitly ("resign b" / "resign w"), since there's no
        single natural side to resign "on behalf of" when both sides are
        just engines playing each other."""
        if self.game_over:
            self.log_line("[yellow]The game is over already.[/yellow]")
            return
        if self.spectator_mode:
            if color not in ("b", "w"):
                self.log_line(
                    "[yellow]In spectator mode, specify which side resigns: "
                    "'resign b' or 'resign w'.[/yellow]"
                )
                return
            resigning_color = color.upper()
            winner_color = "W" if resigning_color == "B" else "B"
        else:
            resigning_color = self.human_color
            winner_color = self.engine_color
        self._stop_clock_and_deduct()
        self.game_result = f"{winner_color}+Resign"
        self.log_line(f"[bold]{self._color_name(resigning_color)} resigns.[/bold]")
        self.game_over = True
        self._after_move_hooks()

    # -- SGF export -------------------------------------------------------

    #: GTP board columns skip "I", but are otherwise sequential - which
    #: means the index of a letter in this string is directly usable as
    #: the 0-based SGF column index too (SGF doesn't skip any letters).
    _SGF_GTP_COLS = "ABCDEFGHJKLMNOPQRSTUVWXYZ"

    def _coord_to_sgf(self, coord: str, board_size: int | None = None) -> str:
        """GTP coordinate (e.g. "D4", or "pass") -> SGF coordinate (e.g.
        "dg", or "" for a pass). GTP skips the letter "I"; SGF's a-z
        alphabet doesn't skip anything, but since GTP's own column letters
        (A-H, J-T, ...) are already sequential once I is excluded, their
        index in `_SGF_GTP_COLS` is directly usable as the SGF column
        index too - no separate remapping table needed. Rows flip
        direction: GTP counts from the bottom, SGF from the top."""
        if coord.lower() == "pass":
            return ""
        col_letter = coord[0].upper()
        try:
            row_num = int(coord[1:])
            col_idx = self._SGF_GTP_COLS.index(col_letter)
        except (ValueError, IndexError):
            return ""  # unrecognized coordinate shape - omit rather than guess
        row_idx = (board_size or self.board_size) - row_num  # SGF rows run top-to-bottom
        if not (0 <= col_idx < 26 and 0 <= row_idx < 26):
            return ""  # out of range for single-letter SGF coordinates
        return chr(ord("a") + col_idx) + chr(ord("a") + row_idx)

    def _header_props(self) -> dict[str, list[str]]:
        """The SGF root properties of the running game."""
        root = self.sgf_root.props if self.sgf_root is not None else {}
        props = {
            "GM": ["1"],
            "FF": ["4"],
            "CA": ["UTF-8"],
            "SZ": [str(self.board_size)],
            "KM": [str(self.komi)],
            "PB": [self.game_players["PB"] or "Black"],
            "PW": [self.game_players["PW"] or "White"],
            "AP": [f"gotui:{__version__}"],
            "DT": root.get("DT", [datetime.now().strftime("%Y-%m-%d")]),
        }
        if self.rules:
            props["RU"] = [self.rules.capitalize()]
        for rank_prop in ("BR", "WR"):
            if self.game_players[rank_prop]:
                props[rank_prop] = [self.game_players[rank_prop]]
        result = self.game_result
        if not result and self.loaded_result and self.loaded_result[0] == self.move_history:
            result = self.loaded_result[1]
        if result:
            props["RE"] = [result]
        if self.handicap_stones:
            props["HA"] = [str(len(self.handicap_stones))]
            props["AB"] = [self._coord_to_sgf(c) for c in self.handicap_stones]
        if self.setup_stones:
            for color, coord in self.setup_stones:
                props.setdefault("A" + color, []).append(self._coord_to_sgf(coord))
            props["PL"] = [self.move_history[0][0] if self.move_history else self._first_color()]
        return props

    def _game_tree(self) -> tuple["sgf_tree.Node", list["sgf_tree.Node"]]:
        """A copy of the whole game tree in which the running game is the
        main line, with the analysis comments of 'autoanalyze', and the
        nodes of that line (root first)."""
        root = self.sgf_root.copy() if self.sgf_root is not None else sgf_tree.Node()
        header = self._header_props()
        for key, values in root.props.items():
            if key not in ("RE", "HA", "AB", "AW", "AE", "PL"):
                header.setdefault(key, values)
        root.props = header
        path = [root]
        for i, (color, coord) in enumerate(self.move_history):
            parent = path[-1]
            node = parent.child(color, self._coord_to_sgf(coord))
            parent.children.remove(node)
            parent.children.insert(0, node)
            analysis = self.move_analysis[i] if i < len(self.move_analysis) else None
            if analysis and analysis not in node.comment:
                node.comment = "\n".join(filter(None, [node.comment, analysis]))
            if self._found_bad(i, node, analysis):
                node.props["BM"] = ["1"]
            path.append(node)
        return root, path

    def _game_steps(self) -> tuple[list["tree_view.Step"], int]:
        """The running game as the tree panel shows it, followed by the moves
        of a loaded file that lie ahead, and the number of moves played. The
        order is that of _game_tree, but nothing is copied: the panel is
        redrawn often and a file can hold a very large tree."""
        node = self.sgf_root
        steps: list[tree_view.Step] = []
        for i, (color, coord) in enumerate(self.move_history):
            point = self._coord_to_sgf(coord)
            children = node.children if node is not None else []
            node = next((child for child in children if child.move == (color, point)), None)
            shown = node or sgf_tree.Node({color: [point]})
            analysis = self.move_analysis[i] if i < len(self.move_analysis) else None
            if self._found_bad(i, shown, analysis):
                shown = sgf_tree.Node({**shown.props, "BM": ["1"]})
            choices = [shown]
            choices += [child for child in children if child is not node]
            steps.append((choices, 0, bool(analysis)))
        if node is not None:
            steps += tree_view.steps_along(node.main_line())
        return steps, len(self.move_history)

    def _found_bad(self, index: int, node: "sgf_tree.Node", analysis: str | None) -> bool:
        """Whether the analysis makes move `index` of the game a "?": a
        mistake or blunder that nobody has judged otherwise."""
        found = _MARKED_RE.search(analysis or "")
        return (
            bool(found) and found.group(1) != "Inaccuracy"
            and not any(prop in node.props for prop in sgf_tree.JUDGEMENTS)
            and tuple(self.move_history[: index + 1]) not in self._judged
        )

    def _kept_node(self, moves: list[tuple[str, str]], size: int) -> "sgf_tree.Node":
        """The node of the tree the game keeps that `moves` lead to, added
        if it isn't there yet."""
        if self.sgf_root is None:
            self.sgf_root = sgf_tree.Node()
        node = self.sgf_root
        for color, coord in moves:
            point = "" if coord == "pass" else self._coord_to_sgf(coord, size)
            node = node.child(color, point)
        return node

    def _generate_sgf(self) -> str:
        """The SGF text of the game played so far, variations included."""
        return sgf_tree.serialize(self._game_tree()[0])

    def export_sgf(self, filename: str | None = None) -> None:
        """Write the game so far to an SGF file - auto-timestamped if no
        filename is given. Bound to the `ex`/`export`/`savesgf` commands."""
        if not self.move_history and not self.setup_stones:
            self.log_line("[yellow]No moves played yet - nothing to export.[/yellow]")
            return
        if not filename:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"game_{ts}.sgf"
        try:
            sgf = self._generate_sgf()
            with open(filename, "w", encoding="utf-8") as f:
                f.write(sgf)
        except Exception as exc:
            self.log_line(f"[bold red]Failed to export SGF:[/bold red] {escape(str(exc))}")
            return
        self.log_line(f"[green]Game exported to '{escape(str(filename))}' ({len(self.move_history)} moves).[/green]")

    def _sgf_to_coord(self, sgf_coord: str, board_size: int) -> str:
        """Inverse of `_coord_to_sgf()` - SGF coordinate -> GTP coordinate,
        for replaying a loaded SGF file against the engine. `board_size`
        is passed explicitly (rather than always using `self.board_size`)
        since it's called during `load_sgf()` after the SGF's own board
        size has been read but potentially before `self.board_size` is
        updated to match."""
        if not sgf_coord:
            return "pass"
        try:
            col_idx = ord(sgf_coord[0]) - ord("a")
            row_idx = ord(sgf_coord[1]) - ord("a")
        except IndexError:
            return "pass"
        if not (0 <= col_idx < 26 and 0 <= row_idx < 26):
            return "pass"
        row_num = board_size - row_idx
        if not (0 <= col_idx < len(self._SGF_GTP_COLS)) or row_num < 1:
            return "pass"
        return f"{self._SGF_GTP_COLS[col_idx]}{row_num}"

    def _parse_sgf(self, text: str) -> dict:
        """What GoTUI needs from an SGF file, plus its whole tree. Raises
        ValueError if `text` is no SGF."""
        root = sgf_tree.parse(text)

        def value(name: str, default: str = "") -> str:
            return root.props.get(name, [default])[0].strip()

        if value("GM") not in ("", "1"):
            raise ValueError(f"not a Go game (GM[{value('GM')}])")

        def number(name: str, kind, default):
            try:
                return kind(value(name).split(":")[0])
            except ValueError:
                return default

        return {
            "root": root,
            # "Black" and "White" are what GoTUI writes without a name
            "players": {
                prop: "" if value(prop) == {"PB": "Black", "PW": "White"}.get(prop) else value(prop)
                for prop in ("PB", "PW", "BR", "WR")
            },
            "size": number("SZ", int, self.board_size),
            "komi": number("KM", float, self.komi),
            "handicap": number("HA", int, 0),
            # Without HA, "AB" is a position set up, like "AW".
            "handicap_stones": list(root.props.get("AB", [])) if number("HA", int, 0) > 0 else [],
            "setup": [
                (color, point)
                for color in (("W",) if number("HA", int, 0) > 0 else ("B", "W"))
                for point in root.props.get("A" + color, [])
            ],
            "first": value("PL").upper()[:1] if value("PL").upper()[:1] in ("B", "W") else "",
            "moves": [node.move for node in root.main_line()[1:]],
        }

    # -- review and guess mode ----------------------------------------------

    def _warn_damaged(self, root: "sgf_tree.Node") -> None:
        if root.damaged:
            self.log_line(
                f"[bold yellow]This file is damaged at line {root.damaged}: what follows "
                "is not loaded and would be missing if you save over it.[/bold yellow]"
            )

    def _review_moves(self) -> list[tuple[str, str]]:
        """The moves of the line under review, as in move_history."""
        size = self.review_setup[0]
        moves = []
        for node in self.review_path[1:]:
            color, point = node.move
            coord = self._sgf_to_coord(point, size)
            moves.append((color, coord if coord == "pass" else coord.upper()))
        return moves

    def _start_review_engine(self) -> bool:
        try:
            self.review_engine = GTPEngine(self.engine.path, self.engine.args)
            self.review_engine.start()
            engine_options.apply(self.review_engine, self.rules, "")
        except EngineError as exc:
            self.log_line(f"[bold red]Failed to start review engine:[/bold red] {escape(str(exc))}")
            self.review_engine = None
            return False
        return True

    def _enter_review(self, ply: int | None = None) -> None:
        """Enter (or jump within) non-destructive review mode: spins up a
        completely separate, throwaway engine instance and replays
        the game up to `ply` (default: the full game so far) -
        the live game's own engine/state is never touched by this. Blocks
        all normal gameplay commands (see `_process_command`'s guard)
        until `exitreview`."""
        if self.review_mode:
            self._review_goto(len(self.review_path) - 1 if ply is None else ply)
            return
        root, path = self._game_tree()
        if len(path) == 1 and not root.children and not self.setup_stones:
            self.log_line("[yellow]No moves played yet - nothing to review.[/yellow]")
            return
        if not self._start_review_engine():
            return
        self.review_mode = True
        self._pause_clock()
        # Moves of a loaded file that lie ahead are there to look at too.
        self.review_path = path + path[-1].main_line()[1:]
        self.review_setup = (
            self.board_size, self.komi, list(self.handicap_stones), list(self.setup_stones), self._first_color()
        )
        self._review_goto(len(path) - 1 if ply is None else ply, announce=True)

    def _review_show(self, ply: int) -> bool:
        """Set up the review engine's position after `ply` moves and show
        it - rebuilt from scratch each time, which keeps it correct however
        far and in whatever direction one jumps."""
        size, komi, handicap, setup, _ = self.review_setup
        moves = self._review_moves()
        try:
            self.review_engine.send(f"boardsize {size}")
            self.review_engine.send(f"komi {komi}")
            self.review_engine.send("clear_board")
            rejected = []
            for color, coord in [("B", stone) for stone in handicap] + setup:
                if not self.review_engine.send(f"play {color} {coord}").ok:
                    rejected.append(coord)
            if rejected:
                self.log_line(
                    f"[yellow]The engine rejected these setup stones: {', '.join(rejected)}.[/yellow]"
                )
            for color, coord in moves[:ply]:
                self.review_engine.send(f"play {color} {coord}")
            self.review_ply = ply
            board_text = self.review_engine.send("showboard").text
        except EngineError as exc:
            if self._quitting:
                return False
            self.log_line(f"[bold red]The review engine failed:[/bold red] {escape(str(exc))}")
            self._exit_review()
            return False
        if board_text:
            board_text = self._normalize_board_text(board_text)
            board_text = self._ensure_blank_line_before_header(board_text)
        self._ui(self._update_board_widget, board_text)
        return True

    def _log_comment(self, node: "sgf_tree.Node") -> None:
        if node.comment:
            self.log_line(f"Comment: {escape(node.comment)}")

    def _review_goto(self, ply: int, announce: bool = False) -> None:
        """Show move `ply` of the reviewed line, with its comment and the
        variations that branch off there."""
        if self.review_engine is None:
            return
        total = len(self.review_path) - 1
        ply = max(0, min(total, ply))
        if not self._review_show(ply):
            return
        if announce:
            self.log_line(
                f"[bold]Entering review mode[/bold] at move {ply}/{total}. "
                f"Use 'back'/'forward' [n] to navigate, 'exitreview' to return to live play."
            )
        else:
            self.log_line(f"[dim]Review: move {ply}/{total}[/dim]")
        if ply > 0:
            last_color, last_coord = self._review_moves()[ply - 1]
            self.log_line(f"[dim]Last move: {self._color_name(last_color)} {last_coord}[/dim]")
        node = self.review_path[ply]
        self._log_comment(node)
        if tree_view.marks(node):
            self.log_line(f"Mark: {self._mark_text(node)}")
        self._log_marks(node)
        if len(node.children) > 1:
            following = self.review_path[ply + 1] if ply < total else None
            names = []
            for i, child in enumerate(node.children, start=1):
                coord = self._sgf_to_coord(child.move[1], self.review_setup[0])
                names.append(f"{i}) {coord}" + (" (shown)" if child is following else ""))
            self.log_line(f"Variations from here: {', '.join(names)} - 'var <n>' switches.")

    def jump_to_mistake(self, step: int) -> None:
        """'nextmistake'/'prevmistake': go to the next (step 1) or previous
        (-1) move of the reviewed line that analysis marked."""
        if not self.review_mode:
            self.log_line("[yellow]Not in review mode - use 'review' first.[/yellow]")
            return
        ply = self.review_ply + step
        while 0 < ply < len(self.review_path):
            if _MARKED_RE.search(self.review_path[ply].comment):
                self._review_goto(ply)
                return
            ply += step
        where = "later" if step > 0 else "earlier"
        hint = "" if any(_MARKED_RE.search(n.comment) for n in self.review_path) else (
            " No move here is marked - 'autoanalyze' while playing or --batch-review does that."
        )
        self.log_line(f"[yellow]No {where} inaccuracy, mistake or blunder.{hint}[/yellow]")

    def choose_variation(self, argument: str) -> None:
        """The 'var <n>' command: follow variation n from the shown move."""
        if not self.review_mode:
            self.log_line("[yellow]Not in review mode - use 'review' first.[/yellow]")
            return
        node = self.review_path[self.review_ply]
        if not argument.isdecimal() or not 1 <= int(argument) <= len(node.children):
            self.log_line(
                f"[yellow]No variation '{escape(str(argument))}' here - this move has "
                f"{len(node.children)} continuation(s).[/yellow]"
            )
            return
        chosen = node.children[int(argument) - 1]
        self.review_path = self.review_path[: self.review_ply + 1] + chosen.main_line()
        self._review_goto(self.review_ply + 1)

    def comment_command(self, text: str | None) -> None:
        """'comment': show, write or ('-') delete the comment of the last
        move, or of the move shown in review mode."""
        if self.review_mode:
            moves = self._review_moves()[: self.review_ply]
            node = self.review_path[self.review_ply]
        else:
            moves = self.move_history
            node = self._game_tree()[1][-1]
        if text is None:
            if node.comment:
                self._log_comment(node)
            else:
                self.log_line("[dim]No comment here. Write one with 'comment <text>'.[/dim]")
            return
        node.comment = "" if text == "-" else text
        ply = len(moves)
        if text == "-" and ply and moves == self.move_history[:ply] and ply <= len(self.move_analysis):
            self.move_analysis[ply - 1] = None  # or saving would write it again
        self._ui(self._draw_panels)
        # Write it into what the game keeps, too.
        size = self.review_setup[0] if self.review_mode else self.board_size
        self._kept_node(moves, size).comment = node.comment
        self.log_line("[dim]Comment deleted.[/dim]" if text == "-" else "[dim]Comment saved with this move.[/dim]")
        if self.autosave and not self.review_mode:
            self._autosave_game()

    def start_guess(self, argument: str) -> None:
        """'guess <file> [b|w]': replay a game, guessing every next move (or
        those of one color). Uses the review engine, so the running game
        stays as it is."""
        parts = argument.rsplit(maxsplit=1)
        color = ""
        if len(parts) == 2 and parts[1].lower() in ("b", "w"):
            argument, color = parts[0], parts[1].upper()
        try:
            parsed = self._parse_sgf(sgf_tree.read(argument)[0])
        except (OSError, ValueError) as exc:
            self.log_line(f"[bold red]Failed to read SGF file '{escape(str(argument))}':[/bold red] {escape(str(exc))}")
            return
        if not parsed["moves"]:
            self.log_line("[yellow]This file has no moves to guess.[/yellow]")
            return
        size = parsed["size"]
        if not 2 <= size <= 25:
            self.log_line(f"[bold red]Board size {size} is not possible (2 to 25).[/bold red]")
            return
        if not self._start_review_engine():
            return
        handicap = [self._sgf_to_coord(c, size).upper() for c in parsed["handicap_stones"]]
        try:
            accepted = self.review_engine.send(f"boardsize {size}").ok
            if accepted and not handicap and not parsed["setup"] and parsed["handicap"] > 1:
                # "HA" without the stones: the usual points.
                self.review_engine.send("clear_board")
                placed = self.review_engine.send(f"fixed_handicap {parsed['handicap']}")
                handicap = placed.text.upper().split() if placed.ok else []
        except EngineError as exc:
            self.log_line(f"[bold red]The review engine failed:[/bold red] {escape(str(exc))}")
            accepted = False
        if not accepted:
            self.log_line(f"[bold red]The engine rejects board size {size}.[/bold red]")
            self.review_engine.kill()
            self.review_engine = None
            return
        setup = [(color, self._sgf_to_coord(c, size).upper()) for color, c in parsed["setup"]]
        self.review_mode = True
        self._pause_clock()
        self.review_path = parsed["root"].main_line()
        self.review_setup = (size, parsed["komi"], handicap, setup, self._start_color(parsed, handicap))
        self.guess = {"color": color, "hits": 0, "tries": 0}
        players = parsed["players"]
        self.log_line(
            f"[bold]Guess the next move[/bold] - {escape(players['PB'] or 'Black')} vs. "
            f"{escape(players['PW'] or 'White')}, {len(parsed['moves'])} moves. Type a coordinate "
            f"or 'pass'; 'exitreview' stops."
        )
        self._warn_damaged(parsed["root"])
        self._log_comment(self.review_path[0])
        self.review_ply = 0
        self._guess_advance(0)

    def _guess_advance(self, ply: int) -> None:
        """Play the moves not to be guessed, show the position and ask for
        the next one - or sum up at the end."""
        moves = self._review_moves()
        wanted = self.guess["color"]
        start = ply
        while ply < len(moves) and wanted and moves[ply][0] != wanted:
            ply += 1
        if not self._review_show(ply):
            return
        for i in range(start, ply):
            self.log_line(f"[dim]{self._color_name(moves[i][0])} played {moves[i][1]}.[/dim]")
            self._log_comment(self.review_path[i + 1])
        self._log_marks(self.review_path[ply])
        if ply >= len(moves):
            self.log_line(f"[bold green]End of the game. {self._guess_score()}[/bold green]")
            return
        self.log_line(f"Move {ply + 1}: {self._color_name(moves[ply][0])} to play - your guess?")

    def _guess_score(self) -> str:
        hits, tries = self.guess["hits"], self.guess["tries"]
        share = f" ({100 * hits / tries:.0f}%)" if tries else ""
        return f"You guessed {hits} of {tries}{share}."

    def make_guess(self, coord: str) -> None:
        moves = self._review_moves()
        if self.review_ply >= len(moves):
            self.log_line("[yellow]The game is over - 'exitreview' returns to yours.[/yellow]")
            return
        actual = moves[self.review_ply][1]
        size = self.review_setup[0]
        if coord.lower() != "pass" and scoring.point(coord, size) is None:
            self.log_line(f"[yellow]'{escape(coord)}' is not a point on this board.[/yellow]")
            return
        self.guess["tries"] += 1
        if coord.upper() == actual.upper():
            self.guess["hits"] += 1
            self.log_line(f"[green]Correct: {actual}.[/green] {self._guess_score()}")
        else:
            self.log_line(f"[yellow]The game move was {actual}.[/yellow] {self._guess_score()}")
        self._log_comment(self.review_path[self.review_ply + 1])
        self._guess_advance(self.review_ply + 1)

    def _exit_review(self) -> None:
        """Leave review mode, killing the throwaway review engine and
        restoring the live board display - the live game's engine was
        never touched, so nothing needs to be restored on that side."""
        if not self.review_mode:
            self.log_line("[yellow]Not currently in review mode.[/yellow]")
            return
        if self.review_engine is not None:
            self.review_engine.kill()
            self.review_engine = None
        if self.guess is not None:
            self.log_line(f"[bold]{self._guess_score()}[/bold]")
            self.guess = None
        self.review_mode = False
        self.review_ply = 0
        self.review_path = []
        self._resume_clock()
        self.log_line("[dim]Exited review mode - back to live play.[/dim]")
        self.refresh_board()

    def load_sgf(self, filename: str) -> None:
        """Load an SGF file and replay its main line against the engine
        (mirrored to both engines in spectator mode), resetting the
        current game first. Board size/komi/handicap come from the file
        itself, overriding the current session's if different. Stops
        early (rather than erroring out entirely) if the engine rejects
        a move partway through, so a partially-corrupt or hand-edited SGF
        still loads as much as it validly can."""
        try:
            text = sgf_tree.read(filename)[0]
        except Exception as exc:
            self.log_line(f"[bold red]Failed to read SGF file '{escape(str(filename))}':[/bold red] {escape(str(exc))}")
            return

        try:
            parsed = self._parse_sgf(text)
        except ValueError as exc:
            self.log_line(f"[bold red]Failed to read SGF file '{escape(str(filename))}':[/bold red] {escape(str(exc))}")
            return
        size = parsed["size"]
        if size != self.board_size:
            # Make sure of the size before the running game is thrown away.
            if not 2 <= size <= 25:
                self.log_line(
                    f"[bold red]Board size {size} is not possible (2 to 25) - the game goes on.[/bold red]"
                )
                return
            if not self._engines_accept_size(size):
                return
            self.log_line(
                f"[yellow]SGF board size ({size}) differs from the current "
                f"session ({self.board_size}) - switching to {size}x{size} "
                f"for this session.[/yellow]"
            )
            self.board_size = size
        self.komi = parsed["komi"]
        self.next_board_size = self.board_size
        self.next_komi = self.komi

        self.clear_log()
        self._gtp_mirrored(f"boardsize {self.board_size}")
        self._gtp_mirrored(f"komi {self.komi}")
        self._gtp_mirrored("clear_board")
        self._reset_game_state()
        self.handicap_stones = []
        self.setup_stones, self.first_to_move = [], ""
        self.game_players = parsed["players"]
        self.sgf_root = parsed["root"]
        # Only an unfinished game GoTUI saved with your names is yours to finish.
        self._foreign_game = not (
            parsed["root"].props.get("AP", [""])[0].startswith("gotui:")
            and not parsed["root"].props.get("RE", [""])[0].strip()
            and all(
                parsed["players"][key] in ("", self.configured_players[key]) for key in ("PB", "PW")
            )
        )

        if parsed["handicap_stones"]:
            coords = [self._sgf_to_coord(c, self.board_size) for c in parsed["handicap_stones"]]
            for coord in coords:
                self._gtp_mirrored(f"play B {coord}")
            self.handicap_stones = [c.upper() for c in coords]
        elif parsed["handicap"] > 1 and not parsed["setup"]:
            self._place_handicap_and_set_first_mover(parsed["handicap"])
        rejected = []
        for color, sgf_coord in parsed["setup"]:
            coord = self._sgf_to_coord(sgf_coord, self.board_size)
            if coord == "pass":
                continue
            if self._gtp_mirrored(f"play {color} {coord}") is None:
                rejected.append(coord.upper())
            else:
                self.setup_stones.append((color, coord.upper()))
        if rejected:
            self.log_line(f"[yellow]The engine rejected these setup stones: {', '.join(rejected)}.[/yellow]")
            self.game_over = False
        if self.setup_stones:
            black = sum(color == "B" for color, _ in self.setup_stones)
            self.log_line(f"[dim]Set up {black} black and {len(self.setup_stones) - black} white stone(s).[/dim]")
        if parsed["root"].lost_setup:
            self.log_line(
                "[yellow]This file sets stones in the middle of the game; those are not shown "
                "on the board, but stay in the file when you save it.[/yellow]"
            )
        self._warn_damaged(parsed["root"])
        self.first_to_move = self._start_color(parsed, self.handicap_stones)
        self.side_to_move = self._first_color()

        replayed = 0
        for color, sgf_coord in parsed["moves"]:
            coord = self._sgf_to_coord(sgf_coord, self.board_size)
            result = self._gtp_mirrored(f"play {color} {coord}")
            if result is None:
                self.log_line(
                    f"[yellow]Stopped replay at move {replayed + 1} - the "
                    f"engine rejected it (illegal position?).[/yellow]"
                )
                break
            display_coord = "pass" if coord == "pass" else coord.upper()
            self.move_history.append((color, display_coord))
            self.pass_streak = self.pass_streak + 1 if coord == "pass" else 0
            self.side_to_move = "W" if color == "B" else "B"
            replayed += 1

        result = self.sgf_root.props.get("RE", [""])[0].strip()
        if result and replayed == len(parsed["moves"]):
            self.loaded_result = (list(self.move_history), result)
        self.refresh_board()
        self._log_comment(self.sgf_root.main_line()[replayed])
        self._log_marks(self.sgf_root.main_line()[replayed], self.board_size)
        self.log_line(
            f"[green]Loaded '{escape(str(filename))}': {replayed} move(s) replayed. "
            f"{self._color_name(self.side_to_move)} to move.[/green]"
        )
        self._update_territory()
        self._start_clock(self.side_to_move)

    # -- config file & in-app settings -------------------------------------

    def save_config(self, filename: str | None = None) -> None:
        """Write the current session's settings as plain JSON (no
        comments preserved, even if the file being overwritten had them -
        see `gotui.example.json` for an annotated template to keep around
        separately) to `filename`, or `self.config_path` if not given.
        Deliberately excludes `engine2`/`engine2_args` (spectator mode),
        so a one-off spectator session never silently becomes the
        default for a future normal game."""
        path = filename or self.config_path
        words = (filename or "").split()
        if words and words[0].startswith("--") and words[0] != "--profile":
            self.log_line("[yellow]Usage: saveconfig [<file> | --profile <name>][/yellow]")
            return
        if words and words[0] == "--profile":
            path = _profile_path(words[1]) if len(words) == 2 else None
            if path is None:
                self.log_line(
                    "[yellow]Usage: saveconfig --profile <name> (letters, digits, "
                    "'-', '_', '.')[/yellow]"
                )
                return
        data = {
            "engine": self.engine.path,
            "engine_args": shlex.join(self._engine_args),
            "size": self.next_board_size,
            "komi": self.next_komi,
            "handicap": self.handicap,
            "genmove_timeout": self.genmove_timeout,
            "autoplay_auto_restart": self.autoplay_auto_restart,
            "color": self.human_color.lower(),
            "black_name": self.configured_players["PB"],
            "white_name": self.configured_players["PW"],
            "black_rank": self.configured_players["BR"],
            "white_rank": self.configured_players["WR"],
            "board": self.board_style,
            "move_numbers": self.move_numbers,
            "line_color": self.line_color,
            "rules": self.rules,
            "level": self.level,
            "log_file": self.log_file_path or "",
            "stats_file": self.stats_file,
            "main_time": self.next_time["_initial_main_time"],
            "byoyomi_time": self.next_time["_initial_byo_time"],
            "byoyomi_periods": self.next_time["_initial_byo_periods"],
            "time_system": self.next_time["time_system"],
            "byoyomi_stones": self.next_time["byoyomi_stones"],
            "fischer_increment": self.next_time["fischer_increment"],
            "low_time_stones": self.low_time_stones,
            "low_time_seconds": self.low_time_seconds,
            "blunder_threshold": self.blunder_threshold,
            "mistake_threshold": self.mistake_threshold,
            "inaccuracy_threshold": self.inaccuracy_threshold,
            "analyze_cmd": self.analyze_cmd,
            "analyze_interval": self.analyze_interval,
            "analyze_duration": self.analyze_duration,
            "live_graph": self.live_graph_enabled,
            "graph": self.graph_enabled,
            "notify": self.notify,
            "auto_analyze": self.auto_analyze,
            "auto_analyze_duration": self.auto_analyze_duration,
            "autosave": self.autosave,
            "autosave_file": self.autosave_file,
        }
        # A second engine set up in that file by hand stays there.
        old = _load_config_file(path)
        data.update({key: old[key] for key in ("engine2", "engine2_args") if key in old})
        try:
            if words and words[0] == "--profile":
                os.makedirs(PROFILE_DIR, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
                f.write("\n")
        except Exception as exc:
            self.log_line(f"[bold red]Failed to save config:[/bold red] {escape(str(exc))}")
            return
        if words and words[0] == "--profile":
            self.log_line(
                f"[green]Profile saved to '{escape(str(path))}' - start it with "
                f"--profile {escape(str(words[1]))}.[/green]"
            )
            return
        self.log_line(
            f"[green]Settings saved to '{escape(str(path))}' - used as defaults next time "
            f"you start without the matching CLI flags.[/green]"
        )

    #: setting name -> (attribute name, type caster). "size"/"komi"/
    #: "handicap" take effect with the next game, the genmove-timeout and
    #: analyze-* ones immediately; time-control keys are handled separately below since they
    #: also need to flip time_control_enabled.
    _SETTABLE_KEYS = {
        "size": ("next_board_size", int),
        "komi": ("next_komi", float),
        "handicap": ("handicap", int),
        "analyze-cmd": ("analyze_cmd", str),
        "analyze-interval": ("analyze_interval", int),
        "analyze-duration": ("analyze_duration", float),
        "genmove-timeout": ("genmove_timeout", float),
    }

    #: (smallest, largest) value 'set' accepts; None = no limit.
    _SETTING_RANGES = {
        "size": (2, 25),  # GTP has 25 column letters
        "handicap": (0, None),
        "analyze-interval": (1, None),
        "analyze-duration": (0.001, None),
        "genmove-timeout": (0, None),
    }

    def set_setting(self, key: str, value: str) -> None:
        """Handle the `set <key> <value>` command. Most keys here take
        effect with the next game (`new`, or a `restart` with no
        moves to preserve), but a few - genmove-timeout, notify, and the analyze-*
        keys - apply immediately since they don't need a fresh game to
        matter."""
        key = key.lower()
        if key in ("main-time", "byoyomi-time", "byoyomi-periods", "byoyomi-stones", "fischer-increment", "time-system"):
            if key == "time-system":
                choice = value.lower()
                if choice not in ("japanese", "canadian", "fischer"):
                    self.log_line(
                        f"[red]Invalid value for time-system: '{escape(str(value))}'. "
                        f"Choices: japanese, canadian, fischer[/red]"
                    )
                    return
                self.next_time["time_system"] = choice
                parsed = choice
            else:
                try:
                    parsed = int(value) if key in ("byoyomi-periods", "byoyomi-stones") else float(value)
                    if not (1 if key == "byoyomi-stones" else 0) <= parsed < float("inf"):
                        raise ValueError(value)
                except ValueError:
                    self.log_line(f"[red]Invalid value for {escape(str(key))}: '{escape(str(value))}'[/red]")
                    return
                if key == "main-time":
                    self.next_time["_initial_main_time"] = parsed
                elif key == "byoyomi-time":
                    self.next_time["_initial_byo_time"] = parsed
                elif key == "byoyomi-periods":
                    self.next_time["_initial_byo_periods"] = parsed
                elif key == "byoyomi-stones":
                    self.next_time["byoyomi_stones"] = parsed
                else:  # fischer-increment
                    self.next_time["fischer_increment"] = parsed
            self.log_line(f"[dim]{escape(str(key))} set to {parsed}. Takes effect on the next 'new' or 'restart'.[/dim]")
            return
        if key == "notify":
            choice = value.lower()
            if choice not in ("off", "bell", "os", "both"):
                self.log_line(f"[red]Invalid value for notify: '{escape(str(value))}'. Choices: off, bell, os, both[/red]")
                return
            self.notify = choice
            self.log_line(f"[dim]notify set to {choice}. Takes effect immediately.[/dim]")
            return
        if key in ("low-time-stones", "low-time-seconds"):
            try:
                parsed = int(value) if key == "low-time-stones" else float(value)
                if not (1 if key == "low-time-stones" else 0) <= parsed < float("inf"):
                    raise ValueError(value)
            except ValueError:
                self.log_line(f"[red]Invalid value for {escape(str(key))}: '{escape(str(value))}'[/red]")
                return
            if key == "low-time-stones":
                self.low_time_stones = parsed
            else:
                self.low_time_seconds = parsed
            self.log_line(f"[dim]{escape(str(key))} set to {parsed}. Takes effect immediately.[/dim]")
            return
        if key in ("blunder-threshold", "mistake-threshold", "inaccuracy-threshold"):
            try:
                parsed = float(value)
                if not 0 <= parsed < float("inf"):
                    raise ValueError(value)
            except ValueError:
                self.log_line(f"[red]Invalid value for {escape(str(key))}: '{escape(str(value))}'[/red]")
                return
            if key == "blunder-threshold":
                self.blunder_threshold = parsed
            elif key == "mistake-threshold":
                self.mistake_threshold = parsed
            else:
                self.inaccuracy_threshold = parsed
            self.log_line(f"[dim]{escape(str(key))} set to {parsed}. Takes effect immediately.[/dim]")
            if not self.inaccuracy_threshold <= self.mistake_threshold <= self.blunder_threshold:
                self.log_line(
                    "[yellow]Note: the thresholds should rise from inaccuracy over mistake "
                    "to blunder.[/yellow]"
                )
            return
        if key not in self._SETTABLE_KEYS:
            known = ", ".join(sorted(list(self._SETTABLE_KEYS) + [
                "main-time", "byoyomi-time", "byoyomi-periods", "byoyomi-stones",
                "fischer-increment", "time-system", "notify",
                "low-time-stones", "low-time-seconds",
                "blunder-threshold", "mistake-threshold", "inaccuracy-threshold",
            ]))
            self.log_line(f"[red]Unknown setting '{escape(str(key))}'. Known settings: {known}[/red]")
            return
        attr, caster = self._SETTABLE_KEYS[key]
        try:
            casted = caster(value)
        except ValueError:
            self.log_line(f"[red]Invalid value for {escape(str(key))}: '{escape(str(value))}'[/red]")
            return
        low, high = self._SETTING_RANGES.get(key, (None, None))
        if (
            (low is not None and not casted >= low) or (high is not None and not casted <= high)
            or (isinstance(casted, float) and not math.isfinite(casted))
        ):
            wanted = f"{low} to {high}" if high is not None else f"at least {low}" if low is not None else "a number"
            self.log_line(f"[red]Invalid value for {escape(str(key))}: '{escape(str(value))}' ({wanted})[/red]")
            return
        setattr(self, attr, casted)
        if key in ("genmove-timeout", "analyze-cmd", "analyze-interval", "analyze-duration"):
            self.log_line(f"[dim]{escape(str(key))} set to {casted}. Takes effect immediately.[/dim]")
        else:
            self.log_line(f"[dim]{escape(str(key))} set to {casted}. Takes effect with the next game ('new').[/dim]")

    #: The two known streaming-analysis command names in the wild. If the
    #: configured one isn't supported, we automatically try the other
    #: before giving up - e.g. Pachi implements "lz-analyze" but not
    #: "kata-analyze", the default.
    KNOWN_ANALYZE_CMDS = ("kata-analyze", "lz-analyze")

    def _classify_move_quality(self, drop_pct: float) -> str | None:
        """Classify a move by how many percentage points its own side's
        winrate dropped because of it (KaTrain-style categories,
        configurable via --blunder-threshold/--mistake-threshold/
        --inaccuracy-threshold). None means no notable drop - the move
        isn't flagged at all, matching KaTrain's own approach of only
        calling out moves that actually cost something, not grading
        every single one."""
        if drop_pct >= self.blunder_threshold:
            return "Blunder"
        if drop_pct >= self.mistake_threshold:
            return "Mistake"
        if drop_pct >= self.inaccuracy_threshold:
            return "Inaccuracy"
        return None

    def _run_auto_analysis(self) -> None:
        """Called automatically after every move when `auto_analyze` is
        on: runs a short, completely silent analysis of the resulting
        position and stores a one-line comment (top move/winrate/visits)
        alongside the move that was just played, for later SGF export.
        Also classifies the move's own quality (Blunder/Mistake/
        Inaccuracy, KaTrain-style - see `_classify_move_quality`) by how
        many points its own side's winrate dropped, logging a distinct
        message for anything notably bad. Never disrupts play - any
        failure (unsupported command, crash, timeout) is swallowed
        silently rather than ending the game or logging anything, since
        this is a background nicety, not a core action the person
        explicitly asked for right now. The one exception: an engine that
        has no analysis command at all is reported once, since 'autoanalyze'
        and 'graph' would otherwise just stay empty."""
        if not self.move_history:
            return
        analyze_color = self.side_to_move
        analyze_engine = self._engine_for(analyze_color)
        cmds_to_try = [self.analyze_cmd]
        for alt in self.KNOWN_ANALYZE_CMDS:
            if alt not in cmds_to_try:
                cmds_to_try.append(alt)

        info_lines: list[str] = []
        used_cmd = None
        for cmd_name in cmds_to_try:
            cmd = f"{cmd_name} {analyze_color} {self.analyze_interval}"
            try:
                info_lines, supported, _board_resp = analyze_engine.stream_analyze(
                    cmd, self.auto_analyze_duration, follow_up="showboard",
                )
            except EngineError:
                return  # silent - a flaky background analysis shouldn't end the game
            if supported:
                used_cmd = cmd_name
                break

        if used_cmd is None:
            self._report_no_analysis(analyze_engine)
            return
        if not info_lines:
            return
        if used_cmd != self.analyze_cmd:
            self.analyze_cmd = used_cmd  # remember, same as the interactive 'analyze' does

        matches = _INFO_RE.findall(info_lines[-1])
        if not matches:
            return
        mv, visits, winrate, score = matches[0]
        wr_pct = self._winrate_to_pct(winrate)

        # move_analysis/move_winrates may be shorter than move_history if
        # auto_analyze was only just turned on mid-game - pad them, and drop
        # anything left over from undone moves, so indices stay aligned.
        move_idx = len(self.move_history) - 1
        for values in (self.move_analysis, self.move_winrates):
            del values[move_idx:]
            values.extend([None] * (move_idx - len(values)))

        # Move-quality classification (KaTrain-style): compare the
        # mover's own winrate right before this move against right after
        # it. move_winrates[i-1] is already in the mover's own
        # perspective (see move_winrates' own docstring for why), while
        # wr_pct here is in the OPPONENT's perspective (analyze_color is
        # whoever's now to move), so it needs inverting for the mover's
        # own "after" value. Skipped for the first move (no "before" to
        # compare against) or if the previous move has no data (e.g.
        # auto_analyze was only just turned on).
        quality_note = ""
        if move_idx >= 1 and self.move_winrates[move_idx - 1] is not None:
            mover_before = self.move_winrates[move_idx - 1][1]
            mover_after = 100.0 - wr_pct
            drop = mover_before - mover_after
            quality = self._classify_move_quality(drop)
            if quality is not None:
                quality_note = f" [{quality}, -{drop:.1f}%]"
                mover_color, mover_coord = self.move_history[move_idx]
                if quality == "Blunder":
                    self._blunder = (move_idx + 1, mover_coord)
                self.log_line(
                    f"[yellow]{quality}: {self._color_name(mover_color)}'s "
                    f"{mover_coord} cost {drop:.1f}% winrate.[/yellow]"
                )

        extra = f", scoreLead {float(score):.1f}" if score else ""
        comment = f"{used_cmd}: {mv} winrate {wr_pct:.1f}% visits {visits}{extra}{quality_note}"
        self.move_analysis.append(comment)
        self.move_winrates.append((analyze_color, wr_pct, float(score) if score else None))
        if self.graph_enabled:
            self._refresh_analysis_bar()

    def _report_no_analysis(self, engine: "GTPEngine") -> None:
        if engine in self._cannot_analyze:
            return
        self._cannot_analyze.add(engine)
        self.log_line(
            "[yellow]This engine can't analyze, so auto-analyze and the winrate "
            "graph get no data from it (KataGo and Leela Zero can).[/yellow]"
        )
        if self.graph_enabled:
            self._refresh_analysis_bar()

    def _autosave_game(self, even_if_empty: bool = False) -> None:
        """Silently write the game so far to a fixed file (overwritten
        each time), so a crash mid-game doesn't lose progress. Never logs
        on success (would spam the log after every single move); a
        failure IS logged, since a broken safety net is worth knowing
        about."""
        if not self.move_history and not even_if_empty:
            return
        try:
            sgf = self._generate_sgf()
            with open(self.autosave_file, "w", encoding="utf-8") as f:
                f.write(sgf)
        except Exception as exc:
            self.log_line(f"[yellow]Autosave to '{escape(str(self.autosave_file))}' failed: {escape(str(exc))}[/yellow]")

    def _after_move_hooks(self) -> None:
        """Called after every move (any kind, any mode) has been recorded
        in move_history - runs the optional auto-analysis and/or
        autosave. Autosave still runs even if the game just ended (a
        resign or final double-pass), since capturing the final result
        is exactly the point; auto-analysis is skipped in that case
        (there's no meaningful "next position" to analyze)."""
        if self.auto_analyze and not self.game_over:
            self._run_auto_analysis()
        if self.game_over:
            self._record_result()
        self._update_territory()
        self._ui(self._draw_panels)  # whose turn it is, or who has won
        if self.compare_auto and self.engine2 is not None and not self.game_over:
            self.run_compare(self.auto_analyze_duration)
        if self.autosave:
            self._autosave_game()

    def _update_territory(self) -> None:
        """Ask the engine who will own which point and redraw the board
        with that estimate. Does nothing unless 'territory' is on; switches
        it off again if the engine can't deliver."""
        if not self.territory_enabled or self._quitting or self._engine_failure_pending:
            return
        color = self.side_to_move
        cmd = f"kata-analyze {color} {self.analyze_interval} ownership true"
        try:
            info_lines, supported, board_resp = self._engine_for(color).stream_analyze(
                cmd, self.auto_analyze_duration, follow_up="showboard",
            )
        except EngineError as exc:
            self._switch_territory_off(f"territory estimate failed: {exc}")
            return
        if not supported:
            self._switch_territory_off(
                "This engine has no territory estimate (it needs KataGo's "
                "'kata-analyze ... ownership true')."
            )
            return
        lines = [line for line in info_lines if " ownership " in line]
        if not lines:
            self.log_line("[yellow]No territory estimate received - type 'te' twice to retry.[/yellow]")
            return
        board_text = self._ensure_blank_line_before_header(self._normalize_board_text(board_resp.text))
        parsed = board_view.parse(board_text)
        values: list[float] = []
        for token in lines[-1].split(" ownership ", 1)[1].split():
            try:
                values.append(float(token))
            except ValueError:
                break  # the next section, e.g. ownershipStdev
        if parsed is None or len(values) != len(parsed[0]) ** 2:
            self._switch_territory_off("Can't draw the territory estimate on this engine's board.")
            return
        # KataGo reports from the view of the side to move.
        sign = 1.0 if color == "B" else -1.0
        self._territory = (parsed[0], [sign * v for v in values])
        self._ui(self._update_board_widget, board_text)

    def _switch_territory_off(self, reason: str) -> None:
        """Turn 'territory' off and say why."""
        self.territory_enabled = False
        self._territory = None
        self.log_line(f"[yellow]{escape(str(reason))}[/yellow]")
        self.refresh_board()

    def toggle_territory(self) -> None:
        """The 'territory' command."""
        self.territory_enabled = not self.territory_enabled
        self._territory = None
        if not self.territory_enabled:
            self.log_line("[dim]Territory estimate turned off.[/dim]")
            self.refresh_board()
            return
        self.log_line("[dim]Territory estimate turned on - updated after every move.[/dim]")
        self.refresh_board()
        self._update_territory()

    def _parse_restriction(self, words: list[str]) -> tuple[str, list[str]] | None:
        """Turn the words after 'analyze' (`avoid D4 Q16`, `allow A1:E5`)
        into ("avoid" or "allow", list of points) - or None if they make no
        sense on the current board. 'X:Y' is the rectangle between two
        corners."""
        columns = self._SGF_GTP_COLS[: self.board_size]

        def point(text: str) -> tuple[int, int] | None:
            if len(text) < 2 or text[0] not in columns or not text[1:].isdecimal():
                return None
            row = int(text[1:])
            return (columns.index(text[0]), row) if 1 <= row <= self.board_size else None

        mode = words[0].lower() if words else ""
        if mode not in ("avoid", "allow"):
            return None
        points: list[str] = []
        for word in " ".join(words[1:]).replace(",", " ").upper().split():
            corners = [point(part) for part in word.split(":")]
            if len(corners) > 2 or None in corners:
                return None
            (x1, y1), (x2, y2) = corners[0], corners[-1]
            for x in range(min(x1, x2), max(x1, x2) + 1):
                for y in range(min(y1, y2), max(y1, y2) + 1):
                    name = f"{columns[x]}{y}"
                    if name not in points:
                        points.append(name)
        return (mode, points) if points else None

    #: the "info move ..." parts of an analysis line (used by matches.py)
    INFO_RE = _INFO_RE

    def _knows(self, engine: "GTPEngine", command: str) -> bool:
        """Whether `engine` says it has the GTP command `command`."""
        resp = engine.send(f"known_command {command}")
        return resp.ok and resp.text.strip().lower() == "true"

    def _quick_analysis(
        self, engine: "GTPEngine", color: str, extra: str = "", duration: float | None = None,
    ) -> list[str]:
        """One analysis of `duration` (default: `--analyze-duration`) seconds for `color`: the
        "info ..." lines, or [] if the engine can't analyze."""
        commands = [self.analyze_cmd] + [c for c in self.KNOWN_ANALYZE_CMDS if c != self.analyze_cmd]
        for name in commands:
            args = extra if name == "kata-analyze" else ""
            lines, supported, _ = engine.stream_analyze(
                f"{name} {color} {self.analyze_interval}{args}", duration or self.analyze_duration,
            )
            if supported:
                self.analyze_cmd = name
                return lines
        return []

    def show_hint(self) -> None:
        """The 'hint' command: name a good move for the side to move without
        playing it. Uses `reg_genmove`, and the best move of an analysis
        where the engine lacks that (KataGo)."""
        if self.game_over:
            self.log_line("[yellow]Game is over - no hint.[/yellow]")
            return
        color = self.side_to_move
        engine = self._engine_for(color)
        self.log_line(f"[dim]Looking for a hint for {self._color_name(color)}...[/dim]")
        try:
            move = None
            if self._knows(engine, "reg_genmove"):
                resp = engine.send(f"reg_genmove {color}", timeout=self.genmove_timeout or None)
                move = resp.text.strip() if resp.ok else None
            if not move:
                found = [m for line in self._quick_analysis(engine, color) for m in _INFO_RE.findall(line)[:1]]
                move = found[-1][0] if found else None
        except EngineError as exc:
            self.log_line(f"[bold red]hint failed:[/bold red] {escape(str(exc))}")
            self.game_over = True
            self._engine_failure_pending = True
            return
        if not move:
            self.log_line("[yellow]This engine can't give a hint (no 'reg_genmove', no analysis).[/yellow]")
            return
        shown = move.lower() if move.lower() in ("pass", "resign") else move.upper()
        self.log_line(f"Hint for {self._color_name(color)}: [bold green]{escape(str(shown))}[/bold green] (not played)")

    def show_score(self) -> None:
        """The 'score' command: who is ahead by how much right now - GNU
        Go's `estimate_score`, or KataGo's `scoreLead`."""
        color = self.side_to_move
        engine = self._engine_for(color)
        lead = None  # points Black is ahead
        try:
            if self._knows(engine, "estimate_score"):
                resp = engine.send("estimate_score", timeout=self.genmove_timeout or None)
                match = re.match(r"\s*(?:([BW])\+([\d.]+)|0(?:\.0)?\b)", resp.text) if resp.ok else None
                if match:
                    points = float(match.group(2) or 0)
                    lead = -points if match.group(1) == "W" else points
            else:
                self.log_line("[dim]Estimating the score...[/dim]")
                lines = self._quick_analysis(engine, color, " rootInfo true")
                if lines:
                    root = lines[-1].partition(" rootInfo ")[2] or lines[-1]
                    match = re.search(r"\bscore(?:Lead|Mean) (-?[\d.]+(?:e-?\d+)?)", root)
                    if match:
                        # KataGo reports from the view of the side to move.
                        lead = float(match.group(1)) * (1 if color == "B" else -1)
        except EngineError as exc:
            self.log_line(f"[bold red]score failed:[/bold red] {escape(str(exc))}")
            self.game_over = True
            self._engine_failure_pending = True
            return
        if lead is None:
            self.log_line(
                "[yellow]This engine can't estimate the score (it needs GNU Go's "
                "'estimate_score' or KataGo's analysis).[/yellow]"
            )
        elif round(lead, 1) == 0:
            self.log_line("Score estimate: [bold]even[/bold].")
        else:
            leader = "Black" if lead > 0 else "White"
            self.log_line(f"Score estimate: [bold]{leader} ahead by {abs(lead):.1f} points[/bold] (komi included).")

    def play_from_review(self) -> None:
        """The 'playfrom' command: continue the game from the position shown
        in review mode. The moves after it are dropped, after the whole game
        has been saved to an SGF file."""
        if not self.review_mode:
            self.log_line("[yellow]Not in review mode - use 'review <move>' first, then 'playfrom'.[/yellow]")
            return
        if self.guess is not None:
            self.log_line("[yellow]Not while guessing - 'exitreview' first.[/yellow]")
            return
        ply = self.review_ply
        kept = self._review_moves()[:ply]
        if kept == self.move_history:
            self.log_line("[yellow]This is the last move already - nothing to drop. Use 'exitreview' to play on.[/yellow]")
            return
        backup = f"game_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_playfrom.sgf"
        try:
            with open(backup, "w", encoding="utf-8") as f:
                f.write(self._generate_sgf())
        except Exception as exc:
            self.log_line(f"[bold red]Could not save the old game, nothing changed:[/bold red] {escape(str(exc))}")
            return
        # The reviewed tree holds the old game too: nothing gets lost.
        self.sgf_root = self.review_path[0]
        self.review_mode = False
        self.review_ply = 0
        self.review_path = []
        self._resume_clock()
        if self.review_engine is not None:
            self.review_engine.kill()
            self.review_engine = None
        dropped = self._take_over(kept, backup)
        if dropped is None:
            return
        if self.graph_enabled:
            self._refresh_analysis_bar()
        if self.autosave:
            self._autosave_game(even_if_empty=True)
        self.refresh_board()
        self._update_territory()
        self.log_line(
            f"[green]Playing on from move {ply}: {dropped} later move(s) dropped. "
            f"The old game is in '{escape(str(backup))}'.[/green]"
        )
        self._start_clock(self.side_to_move)
        if not self.spectator_mode and self.side_to_move != self.human_color:
            self._genmove_for(self.side_to_move)

    def _take_over(self, kept: list[tuple[str, str]], backup: str = "") -> int | None:
        """Make `kept` the moves of the running game ('playfrom', 'promote').
        The number of moves of the old game that are no longer part of it, or
        None if the engine rejected one."""
        self._stop_clock_and_deduct()
        #: moves the old and the new game share
        common = 0
        while common < min(len(kept), len(self.move_history)) and kept[common] == self.move_history[common]:
            common += 1
        dropped = len(self.move_history) - common
        self._gtp_mirrored("clear_board")
        for color, coord in self._initial_stones() + kept:
            if self._gtp_mirrored(f"play {color} {coord}") is None:
                self.game_over = True
                way_back = f", or 'loadsgf {escape(str(backup))}' to get the old game back" if backup else ""
                self.log_line(f"[bold red]The engine rejected the replay - use 'restart'{way_back}.[/bold red]")
                return None
        self.move_history[:] = kept
        del self.move_analysis[common:]
        del self.move_winrates[common:]
        self.game_over = False
        self.game_result = None
        self.pass_streak = 1 if kept and kept[-1][1] == "pass" else 0
        if kept:
            self.side_to_move = "W" if kept[-1][0] == "B" else "B"
        else:
            self.side_to_move = self._first_color()
        self.loaded_result = None
        self._forget_result()
        self._revive_clocks()
        return dropped

    def run_analysis(self, restriction: tuple[str, list[str]] | None = None) -> None:
        """The 'analyze' command: run a streaming kata-analyze/lz-analyze
        for `self.analyze_duration` seconds and show the top candidate
        moves. Tries `self.analyze_cmd` first, then falls back to
        whichever of `KNOWN_ANALYZE_CMDS` it didn't already try -
        remembering whichever one actually worked for the rest of the
        session. Updates the live winrate bar/sparkline as results
        stream in, if enabled.

        `restriction` (see `_parse_restriction`) limits the next move to be
        searched; only KataGo's `kata-analyze` can do that."""
        if self.game_over:
            self.log_line("[yellow]Game is over.[/yellow]")
            return

        cmds_to_try = [self.analyze_cmd]
        for alt in self.KNOWN_ANALYZE_CMDS:
            if alt not in cmds_to_try:
                cmds_to_try.append(alt)
        if restriction:
            cmds_to_try = ["kata-analyze"]

        # Analyze from the perspective of whoever is actually to move, using
        # the engine responsible for that color - not hardcoded to
        # human_color, which is meaningless in spectator mode (and could
        # even be wrong in normal mode if analyze is called when it
        # happens not to be the human's turn).
        analyze_color = self.side_to_move
        analyze_engine = self._engine_for(analyze_color)

        self.log_line(f"[dim]Analyzing for {self._color_name(analyze_color)} ({self.analyze_duration:.1f}s)...[/dim]")
        suffix = ""
        if restriction:
            mode, points = restriction
            # The last number: how many plies deep the restriction holds.
            suffix = f" {mode} {analyze_color} {','.join(points)} 1"
            shown = " ".join(points[:12]) + (f" ... ({len(points)} points)" if len(points) > 12 else "")
            self.log_line(f"[dim]Next move {'without' if mode == 'avoid' else 'only from'}: {escape(str(shown))}[/dim]")

        use_live = self.live_graph_enabled
        if use_live:
            self._winrate_history = []
            self._ui(self._show_analysis_bar, True)

        def on_info(line: str) -> None:
            """Called for each streamed "info ..." line as it arrives -
            updates the live winrate bar/sparkline in real time rather
            than waiting for the whole analysis window to finish."""
            matches = _INFO_RE.findall(line)
            if not matches:
                return
            mv, visits, winrate, _score = matches[0]
            wr_pct = self._winrate_to_pct(winrate)
            self._winrate_history.append(wr_pct)
            if len(self._winrate_history) > 60:
                self._winrate_history = self._winrate_history[-60:]
            self._ui(self._update_analysis_bar, mv, wr_pct, visits)

        info_lines: list[str] = []
        board_resp = None
        used_cmd = None
        for cmd_name in cmds_to_try:
            cmd = f"{cmd_name} {analyze_color} {self.analyze_interval}{suffix}"
            try:
                info_lines, supported, board_resp = analyze_engine.stream_analyze(
                    cmd, self.analyze_duration, follow_up="showboard",
                    on_info=on_info if use_live else None,
                )
            except EngineError as exc:
                self.log_line(f"[bold red]analysis failed:[/bold red] {escape(str(exc))}")
                self.log_line(
                    "[yellow]The engine process may have died - use 'restart' before "
                    "continuing to play, rather than waiting to find out on your next move.[/yellow]"
                )
                self.game_over = True
                self._engine_failure_pending = True
                if use_live:
                    self._ui(self._show_analysis_bar, False)
                return
            if supported:
                used_cmd = cmd_name
                break

        if use_live:
            self._ui(self._show_analysis_bar, False)

        if used_cmd is None and restriction:
            answer = f" It answered: {board_resp.text}" if board_resp is not None and board_resp.text else ""
            self.log_line(
                "[yellow]This engine can't restrict the analysis (avoid/allow needs "
                f"KataGo's 'kata-analyze').{escape(str(answer))}[/yellow]"
            )
            self.refresh_board()
            return

        if used_cmd is None:
            tried = ", ".join(cmds_to_try)
            self.log_line(
                f"[yellow]This engine doesn't support streaming analysis "
                f"(tried: {escape(str(tried))}).[/yellow]"
            )
            self.refresh_board()  # no follow_up was sent, so fetch the board ourselves
            return

        if used_cmd != self.analyze_cmd and not restriction:
            # Remember it for next time this session, and let the person know.
            self.log_line(
                f"[dim](this engine uses '{escape(str(used_cmd))}', not '{escape(str(self.analyze_cmd))}' - "
                f"switching for the rest of this session.)[/dim]"
            )
            self.analyze_cmd = used_cmd

        if not info_lines:
            self.log_line(
                f"[yellow]No analysis output from '{escape(str(self.analyze_cmd))}'.[/yellow]"
            )
        else:
            self._variation = None
            moves = [m[0].upper() for m in _INFO_RE.findall(info_lines[-1])[:5]]
            letters = dict(zip(moves, "ABCDE"))
            self._candidates = (
                tuple(self.move_history), letters,
                self._heat_fields(_INFO_RE.findall(info_lines[-1])),
            )
            self._remember_variations(tuple(self.move_history), analyze_color, info_lines[-1], letters)
            if self.heat_enabled and not self._candidates[2]:
                self.log_line(
                    "[yellow]The heatmap needs an engine that reports the score "
                    "(KataGo).[/yellow]"
                )
            self.log_line(self._format_analysis(info_lines[-1]))
            if restriction:
                mode, points = restriction
                moves = [m[0].upper() for m in _INFO_RE.findall(info_lines[-1])]
                if any((move in points) == (mode == "avoid") for move in moves if move != "PASS"):
                    self.log_line(
                        "[yellow]The engine ignored the restriction - these results "
                        "cover other moves too.[/yellow]"
                    )

        if board_resp is not None and board_resp.ok:
            self._ui(self._update_board_widget, board_resp.text)

    def _winrate_to_pct(self, winrate_str: str, command: str = "") -> float:
        """kata-analyze reports winrate as a float in [0,1]; lz-analyze
        reports it as an integer in [0,10000] (10000x the winrate) - same
        underlying quantity, different scale (per KataGo's own GTP
        extension spec). Blindly assuming the kata-analyze float scale
        against an engine actually using lz-analyze (e.g. Pachi, which
        only implements lz-analyze) produced wildly wrong values like
        "511600.0%" (5116 * 100), which then saturated the winrate bar
        completely and clamped the whole sparkline to its densest
        character. Detect the scale from the value itself - anything > 1
        cannot be a valid [0,1] fraction, so must be the 0-10000 integer
        scale - rather than trusting the command name alone."""
        val = float(winrate_str)
        # A plain "1" could be either: 100% from kata-analyze, 0.01% from lz-analyze.
        command = command or getattr(self, "analyze_cmd", "")
        if val > 1.0 or (str(winrate_str) == "1" and command.startswith("lz")):
            return val / 100.0  # 0-10000 scale -> 0-100 percentage
        return val * 100.0  # 0-1 scale -> 0-100 percentage

    _SPARK_CHARS = "▁▂▃▄▅▆▇█"

    def _sparkline(self, values: list[float], vmin: float | None = None, vmax: float | None = None) -> str:
        """Render `values` as a block-character trend line. By default,
        auto-scales to the values' own observed min/max rather than a
        fixed 0-100% winrate range - a sparkline's job is to show
        relative trend, and real winrate fluctuations during a single
        short analysis are typically just a few percentage points, not
        the full theoretical range. A fixed 0-100 scale made even a
        genuine, visible swing invisible (each of the 8 characters would
        represent ~12.5 percentage points, swallowing anything smaller).
        Pass explicit vmin/vmax to opt back into a fixed scale instead."""
        if not values:
            return ""
        if vmin is None:
            vmin = min(values)
        if vmax is None:
            vmax = max(values)
        span = (vmax - vmin) or 1.0
        chars = []
        for v in values:
            idx = int((v - vmin) / span * (len(self._SPARK_CHARS) - 1))
            idx = max(0, min(len(self._SPARK_CHARS) - 1, idx))
            chars.append(self._SPARK_CHARS[idx])
        return "".join(chars)

    def _winrate_bar(self, pct: float, width: int = 20) -> str:
        """Fixed 0-100% filled/empty progress bar for the current winrate
        - deliberately absolute-scale, unlike `_sparkline()`'s adaptive
        scale, since this shows one specific value rather than a trend."""
        filled = max(0, min(width, int(round(pct / 100 * width))))
        return "█" * filled + "░" * (width - filled)

    def _show_analysis_bar(self, show: bool) -> None:
        """The row's space is always reserved (see CSS) so starting/
        stopping analysis never resizes the board/log panels - only the
        left-hand text changes here; the right-aligned whole-game graph
        (if enabled) is unaffected."""
        if not show:
            self._analysis_left_text = ""
            self._refresh_analysis_bar()

    def _update_analysis_bar(self, move: str, winrate: float, visits: str) -> None:
        """Refresh the analysis bar's left-hand (live per-analysis) text
        with the latest candidate move, winrate bar, and sparkline.
        Called on every streamed info line while `analyze` is running
        (via `on_info` in `run_analysis`)."""
        graph = self._winrate_bar(winrate)
        spark = self._sparkline(self._winrate_history)
        self._analysis_left_text = (
            f"[bold]Analysis[/bold] {move:<4} {graph} {winrate:5.1f}%  "
            f"visits {visits:<6} {spark}"
        )
        self._refresh_analysis_bar()

    def _refresh_analysis_bar(self) -> None:
        """Thread-safe: redraw after the live analysis text or the winrate
        data has changed."""
        self._ui(self._draw_panels)

    def _black_perspective_winrates(self) -> list[float]:
        """Normalize `move_winrates` (which alternate perspective color
        every move - see its own docstring for why) to Black's
        perspective throughout, skipping moves `auto_analyze` had no
        data for (never interpolated or guessed)."""
        return [
            wr if color == "B" else 100.0 - wr
            for entry in self.move_winrates
            if entry is not None
            for color, wr, *_ in [entry]
        ]

    def _black_perspective_scores(self) -> list[float]:
        """Like `_black_perspective_winrates`, for the score lead."""
        return [
            score if color == "B" else -score
            for entry in self.move_winrates
            if entry is not None
            for color, _, score in [entry]
            if score is not None
        ]

    #: (points lost up to here, field colour) of the heatmap
    HEAT_COLORS = (
        (0, "#1e7d32"), (1, "#4f8f2a"), (2, "#8a9a1e"),
        (4, "#c79a12"), (7, "#cf6a14"),
    )
    HEAT_WORST = "#b83227"
    HEAT_MOVES = 8

    def _heat_fields(self, matches: list[tuple]) -> dict[str, tuple[str, str]]:
        """(mark, colour) per candidate of an analysis: a star on the best
        move, else the points it loses against that ("+" from ten on). Empty
        without score leads."""
        if not matches or not matches[0][3]:
            return {}
        best = float(matches[0][3])
        fields: dict[str, tuple[str, str]] = {}
        for number, (move, _, _, score) in enumerate(matches[:self.HEAT_MOVES]):
            if move.lower() == "pass" or not score:
                continue
            loss = max(0, round(best - float(score)))
            color = next((c for upto, c in self.HEAT_COLORS if loss <= upto), self.HEAT_WORST)
            mark = "★" if number == 0 else str(loss) if loss < 10 else "+"
            fields[move.upper()] = (mark, color)
        return fields

    PV_MOVES = 10

    def _principal_variations(self, line: str) -> dict[str, list[str]]:
        """Candidate move -> the sequence the engine expects, starting with it."""
        found = {}
        for part in line.split("info ")[1:]:
            candidate, sequence = _INFO_RE.match(part), _PV_RE.search(part)
            if candidate and sequence:
                found[candidate[1].upper()] = sequence[1].upper().split()[:self.PV_MOVES]
        return found

    def _remember_variations(self, history: tuple, color: str, line: str,
                             letters: dict[str, str]) -> None:
        sequences = self._principal_variations(line)
        self._variations = (
            history, color,
            {letter: sequences[move] for move, letter in letters.items() if move in sequences},
        )

    def _variation_marks(self, color: str, moves: list[str]) -> dict[str, tuple[int, str]]:
        """Where 'pv' puts which number; the first move on a point counts."""
        marks: dict[str, tuple[int, str]] = {}
        for number, move in enumerate(moves, 1):
            if move != "PASS":
                marks.setdefault(move, (number, color if number % 2 else ("W" if color == "B" else "B")))
        return marks

    def show_variation(self, letter: str | None) -> None:
        """'pv <letter>': the expected sequence after that candidate, numbered
        on the graphic board and written to the log. 'pv' alone removes it."""
        if letter is None:
            self._variation = None
        else:
            history, color, sequences = self._variations or ((), "", {})
            moves = sequences.get(letter.upper())
            if moves is None or history != tuple(self.move_history):
                self.log_line(
                    "[yellow]No sequence for that letter - 'analyze' first (A to E, "
                    "KataGo and Leela Zero).[/yellow]"
                )
                return
            self._variation = (history, color, moves)
            numbered = " ".join(f"{number} {move}" for number, move in enumerate(moves, 1))
            self.log_line(f"Variation {letter.upper()} ({self._color_name(color)} first): {numbered}")
        if self._graphic_board():
            self.refresh_board()

    def toggle_heat(self) -> None:
        """The 'heat' command: coloured fields instead of the letters."""
        self.heat_enabled = not self.heat_enabled
        where = "on the board and in the log" if self._graphic_board() else "in the log"
        self.log_line(
            f"[dim]Heatmap turned {'on' if self.heat_enabled else 'off'}. It shows with "
            f"'analyze' {where}: ★ best move, digit = points lost.[/dim]"
        )
        if self._graphic_board():
            self.refresh_board()

    def show_graph(self, kind: str) -> None:
        """'graph winrate' / 'graph score': switch on that graph."""
        self.graph_kind = kind
        self.graph_enabled = True
        self.log_line(
            f"[dim]Showing the {kind} graph (needs 'autoanalyze' to have data).[/dim]"
        )
        self._refresh_analysis_bar()

    def toggle_game_graph(self) -> None:
        """The 'graph' command: toggle the whole-game winrate or score graph,
        shown under the board - unlike `livegraph`
        (which only matters during an active `analyze`), this is a
        persistent toggle that keeps updating as `auto_analyze` collects
        more data over the rest of the game, until `graph` is typed again
        to turn it off."""
        self.graph_enabled = not self.graph_enabled
        state = "on" if self.graph_enabled else "off"
        self.log_line(
            f"[dim]Whole-game {self.graph_kind} graph turned {state} "
            f"(shown under the board; needs "
            f"'autoanalyze' to have data to show).[/dim]"
        )
        self._refresh_analysis_bar()

    #: moves of each expected sequence written to the log ('pv' shows more)
    LOG_PV_MOVES = 6

    def _format_analysis(self, line: str) -> str:
        """Render the final analysis line (after the collection window
        ends) as a short table of the top candidate moves, for the log
        panel."""
        matches = _INFO_RE.findall(line)
        if not matches:
            return f"[dim]{escape(line)}[/dim]"
        rows = []
        lettered = self._candidates[1] if self._candidates is not None else {}
        heat = self._candidates[2] if self._candidates is not None and self.heat_enabled else {}
        sequences = self._principal_variations(line)
        for mv, visits, winrate, score in matches[:self.HEAT_MOVES if heat else 5]:
            wr_pct = self._winrate_to_pct(winrate)
            lead = ""
            if score:  # for the side to move; shown with the colour ahead
                black = self.side_to_move == "B"
                lead = panels.score_text(float(score) if black else -float(score))
            letter = f"{lettered[mv.upper()]} " if mv.upper() in lettered else "  "
            if heat:
                field = heat.get(mv.upper())
                letter = f"[bold #ffffff on {field[1]}]{field[0]}[/] " if field else "  "
            rows.append(f" {letter}{mv:<4}{wr_pct:5.1f}% {lead:<6}{visits:>5}")
            if sequences.get(mv.upper()):
                moves = sequences[mv.upper()]
                more = " …" if len(moves) > self.LOG_PV_MOVES else ""
                rows.append(f"[dim]   {' '.join(moves[:self.LOG_PV_MOVES])}{more}[/dim]")
        header = (f"[bold]Top candidates for {self._color_name(self.side_to_move)}:[/bold]"
                  "\n[dim]   move   win score vis.[/dim]")
        return header + "\n" + "\n".join(rows)

    # -- input handling ---------------------------------------------------

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Textual event handler fired on Enter in the input field - the
        single entry point for everything the person types. `quit`,
        `restart`, and `break` are special-cased to run immediately on
        the main thread rather than going through the normal lock-gated
        worker dispatch below: `quit` needs to work even if the engine is
        stuck (kills it directly); `restart`'s whole job is recovering
        from exactly that stuck state, so it can't wait behind the same
        lock a stuck operation is holding; and `break` needs to interrupt
        `autoplay` while it's running, which holds that same lock for its
        entire duration (one continuous operation, not one per move) - so
        waiting for the lock would mean waiting for autoplay to finish on
        its own. Everything else goes to `_process_command()` on a worker
        thread, since it may need to call the engine and block for a
        while."""
        text = event.value.strip()
        event.input.value = ""
        if not text:
            return
        event.input.remember(text)
        self._submit(text)

    def click_board(self, column: int, line: int) -> None:
        """A click at this text position of the board panel."""
        if self._drawn_size is None:
            return
        coord = board_view.point_at(column, line, self._drawn_size)
        if coord is not None:
            self._submit(coord)

    LIVE_COMMANDS = {
        f"{command} {word}": word == "on"
        for command in ("a", "analyze", "analyse") for word in ("on", "off")
    }
    GRAPH_COMMANDS = {
        f"{command} {kind}": kind
        for command in ("graph", "gr") for kind in ("winrate", "score")
    }

    def _submit(self, text: str) -> None:
        """Act on a line of input, typed or clicked."""

        self.log_line(f"[bold cyan]> {escape(str(text))}[/bold cyan]")

        if text.lower() in ("quit", "exit", "q"):
            self.action_quit()
            return

        if text.lower() == "restart":
            self.action_restart_engine()
            return

        if text.lower() in ("br", "break"):
            self.request_autoplay_stop()
            return

        if text.lower() in ("h", "help"):
            # Only shows/hides a panel, so it must not be rejected as "busy"
            # while the engine thinks or autoplay runs.
            self.toggle_help()
            return

        if text.lower() in ("tr", "tree"):
            # Display only, like help.
            self.toggle_tree()
            return

        if text.lower() in ("gr", "graph"):
            # Display only, no engine call: same reasoning as for help.
            self.toggle_game_graph()
            return

        if text.lower() in self.GRAPH_COMMANDS:
            self.show_graph(self.GRAPH_COMMANDS[text.lower()])
            return

        # Everything else may call the engine and block for a while -
        # never do that on the main thread, or the whole UI (including
        # keybindings) freezes until the engine responds.
        self.run_worker(
            lambda: self._run_engine_op(self._process_command, text),
            thread=True,
            exclusive=True,
            group="engine",
        )

    def _process_command(self, text: str) -> None:
        """Dispatch a submitted line of input (already known non-empty,
        with quit/restart/break already handled by the caller) to whatever it
        matches: a named command/shortcut letter, a raw `/gtp-command`,
        or - falling through to the very end - a board coordinate. Runs
        on a worker thread under the engine lock (see `_run_engine_op`),
        so it's safe for any branch here to block on the engine."""
        low = text.lower()
        if self.guess is not None:
            if low in ("p", "pass") or COORD_RE.match(text):
                self.make_guess("pass" if low in ("p", "pass") else text)
                return
            if low not in (
                "exitreview", "er", "endreview", "help", "h", "clear", "cls", "c",
                "graph", "gr", "tree", "tr", "numbers", "mn", "heat", *self.GRAPH_COMMANDS, *self.LIVE_COMMANDS,
            ) and not low.startswith(("numbers ", "mn ")):
                self.log_line("[yellow]You're guessing - type a move, or 'exitreview' to stop.[/yellow]")
                return
        if self.review_mode and low not in (
            "back", "b", "forward", "f", "bb", "ff", "first", "last", "find", "fd", "nextfork", "nf", "nextcomment", "nc", "promote", "pr", "delete", "del", "exitreview", "er", "endreview", "review",
            "rv", "help", "h", "clear", "cls", "c", "graph", "gr", *self.GRAPH_COMMANDS, *self.LIVE_COMMANDS, "heat", "tree", "tr", "playfrom", "pf", "numbers", "mn", "comment", "cm", "draw",
            "nextmistake", "nm", "prevmistake", "pm", "stats", "st", "info",
            "mark", "mk", "nextmark", "nk", "prevmark", "pk",
        ) and not (self.guess is None and (low in ("p", "pass") or COORD_RE.match(text))) and not low.startswith(("back ", "b ", "forward ", "f ", "review ", "rv ", "numbers ", "mn ", "comment ", "cm ", "var ", "v ", "find ", "fd ", "set ", "stats ", "st ", "info ", "draw ", "mark ", "mk ")):
            self.log_line(
                "[yellow]You're in review mode - use 'exitreview' first to "
                "play, pass, or otherwise touch the live game.[/yellow]"
            )
            return
        if self.review_mode and (low in ("p", "pass") or COORD_RE.match(text)):
            self.play_variation("pass" if low in ("p", "pass") else text)
            return
        if low in ("pr", "promote"):
            self.promote_variation()
            return
        if low in ("del", "delete"):
            self.delete_variation()
            return
        if low in ("p", "pass"):
            self.human_pass()
            return
        if low in ("u", "undo"):
            self.human_undo()
            return
        if low == "resign" or low.startswith("resign "):
            parts = text.split(maxsplit=1)
            color_arg = parts[1].strip().lower() if len(parts) > 1 else None
            self.human_resign(color_arg)
            return
        if low in ("g", "genmove"):
            self.force_genmove()
            return
        if low in ("ap", "autoplay"):
            self.start_autoplay()
            return
        if low in ("a", "analyze", "analyse"):
            self.run_analysis()
            return
        if low in self.LIVE_COMMANDS:
            self.switch_live_analysis(self.LIVE_COMMANDS[low])
            return
        if low.startswith(("a ", "analyze ", "analyse ")):
            restriction = self._parse_restriction(text.split()[1:])
            if restriction is None:
                self.log_line(
                    "[yellow]Usage: analyze avoid|allow <points>, e.g. 'analyze avoid D4 E5' "
                    "or 'analyze allow A1:E5' (points must be on the board).[/yellow]"
                )
                return
            self.run_analysis(restriction)
            return
        if low in ("nm", "nextmistake", "pm", "prevmistake"):
            self.jump_to_mistake(1 if low in ("nm", "nextmistake") else -1)
            return
        if low in ("nk", "nextmark", "pk", "prevmark"):
            self.jump_to_mark(1 if low in ("nk", "nextmark") else -1)
            return
        if low in ("mk", "mark") or low.startswith(("mk ", "mark ")):
            parts = low.split(maxsplit=1)
            self.mark_command(parts[1].strip() if len(parts) > 1 else None)
            return
        if low in ("cm", "comment") or low.startswith(("cm ", "comment ")):
            parts = text.split(maxsplit=1)
            self.comment_command(parts[1].strip() if len(parts) > 1 else None)
            return
        if low in ("fd", "find") or low.startswith(("fd ", "find ")):
            parts = text.split(maxsplit=1)
            self.find_command(parts[1].strip() if len(parts) > 1 else None)
            return
        if low in ("nf", "nextfork", "nc", "nextcomment"):
            self.jump_ahead("fork" if low in ("nf", "nextfork") else "comment")
            return
        if low in ("su", "setup") or low.startswith(("su ", "setup ")):
            self.setup_command(low.split()[1:])
            return
        if low == "draw" or low.startswith("draw "):
            self.draw_command(text.split()[1:])
            return
        if low == "info" or low.startswith("info "):
            self.info_command(text.split(maxsplit=2)[1:])
            return
        if low.startswith(("v ", "var ")):
            self.choose_variation(text.split(maxsplit=1)[1].strip())
            return
        if low.startswith(("gu ", "guess ")):
            if self.review_mode:
                self.log_line("[yellow]Leave review mode first ('exitreview').[/yellow]")
                return
            self.start_guess(text.split(maxsplit=1)[1].strip())
            return
        if low in ("gu", "guess"):
            self.log_line("[yellow]Usage: guess <filename.sgf> [b|w][/yellow]")
            return
        if low in ("cp", "compare") or low.startswith(("cp ", "compare ")):
            parts = low.split(maxsplit=1)
            self.compare_command(parts[1].strip() if len(parts) > 1 else None)
            return
        if low in ("to", "tournament") or low.startswith(("to ", "tournament ")):
            parts = low.split(maxsplit=1)
            self.tournament_command(parts[1].strip() if len(parts) > 1 else None)
            return
        if low in ("st", "stats") or low.startswith(("st ", "stats ")):
            parts = low.split(maxsplit=1)
            if len(parts) > 1 and parts[1].strip() != "apply":
                self.log_line("[yellow]Usage: stats [apply][/yellow]")
                return
            self.stats_command(parts[1].strip() if len(parts) > 1 else None)
            return
        if low in ("dd", "dead") or low.startswith(("dd ", "dead ")):
            parts = low.split(maxsplit=1)
            self.dead_command(parts[1].strip() if len(parts) > 1 else None)
            return
        if low in ("mn", "numbers") or low.startswith(("mn ", "numbers ")):
            parts = text.split(maxsplit=1)
            self.set_move_numbers(parts[1].strip() if len(parts) > 1 else None)
            return
        if low in ("ht", "hint"):
            self.show_hint()
            return
        if low in ("so", "score"):
            self.show_score()
            return
        if low in ("pf", "playfrom"):
            self.play_from_review()
            return
        if low in ("te", "territory"):
            self.toggle_territory()
            return
        words = low.split()
        if words and words[0] in ("n", "new", "newgame"):
            self._new_game_command(words[1:])
            return
        if low in ("rv", "review") or low.startswith(("review ", "rv ")):
            parts = text.split(maxsplit=1)
            ply = None
            if len(parts) > 1:
                try:
                    ply = int(parts[1].strip())
                except ValueError:
                    self.log_line(f"[red]Invalid move number: '{escape(str(parts[1].strip()))}'[/red]")
                    return
            self._enter_review(ply)
            return
        if low in ("back", "b") or low.startswith(("back ", "b ")):
            if not self.review_mode:
                self.log_line("[yellow]Not in review mode - use 'review' first.[/yellow]")
                return
            parts = text.split(maxsplit=1)
            step = 1
            if len(parts) > 1:
                try:
                    step = int(parts[1].strip())
                except ValueError:
                    self.log_line(f"[red]Invalid step count: '{escape(str(parts[1].strip()))}'[/red]")
                    return
            self._review_goto(self.review_ply - step)
            return
        if low in ("forward", "f") or low.startswith(("forward ", "f ")):
            if not self.review_mode:
                self.log_line("[yellow]Not in review mode - use 'review' first.[/yellow]")
                return
            parts = text.split(maxsplit=1)
            step = 1
            if len(parts) > 1:
                try:
                    step = int(parts[1].strip())
                except ValueError:
                    self.log_line(f"[red]Invalid step count: '{escape(str(parts[1].strip()))}'[/red]")
                    return
            self._review_goto(self.review_ply + step)
            return
        if low in ("bb", "ff", "first", "last"):
            if not self.review_mode:
                self.log_line("[yellow]Not in review mode - use 'review' first.[/yellow]")
                return
            self._review_goto(0 if low in ("bb", "first") else len(self.review_path) - 1)
            return
        if low in ("er", "exitreview", "endreview"):
            self._exit_review()
            return
        if low in ("lg", "livegraph", "live-graph"):
            self.live_graph_enabled = not self.live_graph_enabled
            state = "on" if self.live_graph_enabled else "off"
            self.log_line(f"[dim]Live analysis graph turned {state}.[/dim]")
            return
        if low in ("aa", "autoanalyze", "auto-analyze"):
            self.auto_analyze = not self.auto_analyze
            state = "on" if self.auto_analyze else "off"
            self._cannot_analyze.clear()  # switched on again: say it again
            self.log_line(
                f"[dim]Automatic per-move analysis turned {state}. "
                f"Comments will {'now ' if self.auto_analyze else 'no longer '}be "
                f"attached to moves in the SGF export.[/dim]"
            )
            return
        if low in ("tr", "tree"):
            self._ui(self.toggle_tree)
            return
        if low in ("gr", "graph"):
            self.toggle_game_graph()
            return
        if low in self.GRAPH_COMMANDS:
            self.show_graph(self.GRAPH_COMMANDS[low])
            return
        if low == "heat":
            self.toggle_heat()
            return
        if low == "pv" or low.startswith("pv "):
            self.show_variation(low[3:].strip() or None)
            return
        if low in ("as", "autosave"):
            self.autosave = not self.autosave
            state = "on" if self.autosave else "off"
            self.log_line(
                f"[dim]Autosave turned {state}"
                + (f" (writing to '{escape(str(self.autosave_file))}' after every move).[/dim]" if self.autosave else ".[/dim]")
            )
            return
        if low in ("ex", "export", "savesgf") or low.startswith(("ex ", "export ", "savesgf ")):
            parts = text.split(maxsplit=1)
            filename = parts[1].strip() if len(parts) > 1 else None
            self.export_sgf(filename)
            return
        if low.startswith(("im ", "loadsgf ", "import ")):
            filename = text.split(maxsplit=1)[1].strip()
            self.load_sgf(filename)
            return
        if low in ("im", "loadsgf", "import"):
            self.log_line("[yellow]Usage: loadsgf <filename.sgf> (or: import <filename.sgf>)[/yellow]")
            return
        if low.startswith("set "):
            parts = text.split(maxsplit=2)
            if len(parts) < 3:
                self.log_line("[yellow]Usage: set <key> <value>, e.g. 'set size 19'[/yellow]")
                return
            self.set_setting(parts[1], parts[2])
            return
        if low in ("sc", "saveconfig") or low.startswith(("saveconfig ", "sc ")):
            parts = text.split(maxsplit=1)
            filename = parts[1].strip() if len(parts) > 1 else None
            self.save_config(filename)
            return
        if low in ("h", "help"):
            self.toggle_help()
            return
        if low in ("c", "clear", "cls"):
            self.clear_log()
            return
        if text.startswith("/"):
            raw_cmd = text[1:].strip()
            if not raw_cmd:
                self.log_line("[yellow]Empty command after '/' — nothing sent.[/yellow]")
                return
            self._raw_command(raw_cmd)
            self.refresh_board()
            return
        if COORD_RE.match(text):
            self.human_move(text.upper())
            return

        self.log_line(f"[red]Not a recognized coordinate or command:[/red] {escape(str(text))}")

    def _raw_command(self, command: str) -> None:
        """'/...': whatever changes the board goes to both engines."""
        word = command.split()[0].lower()
        if self.engine2 is not None and word in ("play", "undo", "clear_board", "boardsize", "komi"):
            self._gtp_mirrored(command, quiet=False)
            return
        answer = self.gtp(command)
        parts = command.split()
        if self.engine2 is not None and word == "genmove" and answer and len(parts) > 1:
            if answer.strip().lower() != "resign":
                self.gtp(f"play {parts[1]} {answer.strip()}", quiet=True, engine=self.engine2)

    # -- key bindings ---------------------------------------------------

    def on_key(self, event: events.Key) -> None:
        """A character typed while the input line doesn't have the keyboard
        (after Tab to the log, say) goes there all the same."""
        if len(self.screen_stack) > 1 or not event.is_printable:
            return
        try:
            line = self.query_one("#cmd-input", Input)
        except NoMatches:
            return
        if self.focused is line or event.character is None:
            return
        event.stop()
        event.prevent_default()
        line.focus()
        line.insert_text_at_cursor(event.character)

    def toggle_help(self) -> None:
        """Show/hide the help panel - it always exists in the layout
        (unlike the analysis bar's approach), so this just flips its
        `display` property."""
        panel = self.query_one("#help-panel", VerticalScroll)
        panel.display = not panel.display
        self._draw_panels()
        self.call_after_refresh(self._fit_and_draw)

    #: rows the help panel and the board/log row keep in a small window
    MIN_HELP_HEIGHT = 4
    MIN_BODY_HEIGHT = 10

    def fit_panels(self) -> None:
        """Set the height of the board/log row. With the help open it is
        just as high as the board needs and the help gets the rest;
        without it the row fills the window. Board and log are always
        equally high."""
        try:
            body = self.query_one("#body")
            board = self.query_one("#board", BoardView)
            panel = self.query_one("#help-panel")
        except NoMatches:
            return
        if not panel.display:
            body.styles.height = "1fr"
            return
        others = self.query("#hints, #cmd-input, Footer")
        available = self.size.height - sum(
            w.outer_size.height + w.styles.margin.top + w.styles.margin.bottom for w in others
        )
        frame = board.styles.gutter.height
        content = board.get_content_height(board.container_size, self.size, board.size.width)
        if board.show_horizontal_scrollbar:
            content += 1
        height = min(content + frame, available - self.MIN_HELP_HEIGHT)
        body.styles.height = max(height, self.MIN_BODY_HEIGHT)

    def on_resize(self) -> None:
        self.call_after_refresh(self._fit_and_draw)

    def _fit_and_draw(self) -> None:
        self.fit_panels()
        self.call_after_refresh(self._draw_panels)

    def _load_help_markdown(self) -> str:
        """Read help.md (next to this script) for the help panel's
        content - kept as a plain external file rather than hardcoded in
        Python, so it can be edited without touching the code, and reads
        naturally as Markdown instead of a hand-aligned text table."""
        help_path = Path(__file__).parent / "help.md"
        try:
            return help_path.read_text(encoding="utf-8")
        except OSError as exc:
            return f"*Could not load help.md: {exc}*"

    def clear_log(self) -> None:
        """Thread-safe entry point - see `log_line()`'s equivalent note."""
        self._ui(self._clear_log_now)

    def _clear_log_now(self) -> None:
        """Must run on the main thread - called via `clear_log()`."""
        self.query_one("#log", RichLog).clear()

    def action_quit(self) -> None:
        """Bound to 'q'/Ctrl+C. Never waits on the engine here: if it's
        stuck, kill it outright so the app can always exit immediately,
        from the main thread, no matter what a worker thread is currently
        blocked on."""
        self._quitting = True
        self._autoplay_stop_requested = True  # also rules out an auto-restart
        self.engine.kill()
        if self.engine2 is not None:
            self.engine2.kill()
        if self.review_engine is not None:
            self.review_engine.kill()
        self.exit()

    def on_unmount(self) -> None:
        """Textual lifecycle hook, called on app shutdown - make sure
        both engine processes (if any), the review engine (if reviewing),
        and the log file handle are cleaned up regardless of how the app
        is exiting."""
        self._set_terminal_title(None)
        self._quitting = True
        self._autoplay_stop_requested = True
        self._stop_live_analysis()
        self.engine.kill()
        if self.engine2 is not None:
            self.engine2.kill()
        if self.review_engine is not None:
            self.review_engine.kill()
        if self._log_file_handle is not None:
            try:
                self._log_file_handle.close()
            except OSError:
                pass


_HELP_EPILOG = """\
In-app commands (type into the input field + Enter):
  D4, G16, ...      play a move at that coordinate
  pass  (p)         pass
  undo  (u)         undo the last exchange
  resign [b|w]      resign the game (no shortcut, on purpose); in spectator mode, specify which side
  genmove  (g)      play one move for whoever is to move (press again for the other side)
  autoplay (ap)     repeatedly genmove until the game ends or 'break' stops it
  break    (br)     stop a running autoplay after the current move finishes
  analyze  (a)      short position analysis (KataGo, Leela Zero, Pachi)
  analyze avoid|allow <points>  analyze without / only these next moves (KataGo), e.g. 'a allow A1:E5'
  analyze on|off    keep analyzing until switched off
  pv [a-e]          the expected sequence after that candidate; 'pv' removes it
  heat              coloured fields with the points lost instead of the letters A to E
  hint      (ht)    name a good move for whoever is to move, without playing it
  score     (so)    estimated score right now (GNU Go, KataGo)
  playfrom  (pf)    in review mode: drop the later moves and play on from here
  comment [text|-] (cm)  show, write or delete the comment of the last (or reviewed) move
  D4, pass          in review mode: add that move as a variation
  promote (pr)      in review mode: make the shown line the game, the old one stays as variation
  delete (del)      in review mode: delete the shown move and all that follows it
  var <n>  (v)      in review mode: follow another variation of the SGF
  tree, tr          open or close the game tree (narrow window: below the log)
  guess <file> [b|w] (gu)  replay a game and guess each next move
  compare [auto] (cp)  both engines analyze the position (spectator mode)
  tournament <n> (to)  n games between the two engines, colors alternating; 'break' stops
  stats [apply] (st)  results against the engine, suggested handicap and komi
  dead [points|none|off] (dd)  count with the dead stones you mark (groups toggle)
  nextmistake (nm), prevmistake (pm)  in review: jump to the next/previous move the analysis faulted
  mark good|bad|hotspot|- (mk)  mark the last (or reviewed) move: ! ? ★ in the tree
  nextmark (nk), prevmark (pk)  in review: jump to the next/previous marked move
  numbers [n|off] (mn)  number the last n moves on the board (default 5)
  territory (te)    toggle the estimated territory on the board (KataGo)
  autoanalyze (aa)  toggle silent analysis after every move, saved as SGF comments; flags costly moves (Blunder/Mistake/Inaccuracy); needs KataGo or Leela Zero
  graph    (gr)     toggle the whole-game graph under the board
  graph winrate|score  show the winrate or the score lead there
  new / newgame (n) [9|13|19]  start a fresh game (board + clock reset), e.g. 'n 19'
  restart           restart the engine process (e.g. after a crash), replaying the game so far (not a new game)
  savesgf/export/ex [f]  save the game so far as an SGF file
  loadsgf/import/im <file> load an SGF file and replay it (resume or step through)
  autosave (as)     toggle saving the game to a fixed file after every move
  review [n] (rv)   enter review mode at move n (default: latest), non-destructively
  back/forward [n] (b/f)  step n plies back/forward in review mode (default: 1)
  bb / ff (first / last)  in review mode: jump to the start / end of the shown line
  find <point|text> (fd)  in review: next move on that point or comment with the text
  nextfork (nf), nextcomment (nc)  in review: jump to the next branch / comment
  setup b|w|- <points> (su)  set up stones before the first move; 'setup to b|w', 'setup clear'
  draw triangle|square|circle|cross|letter|number <points>  mark points; 'draw text <point> <label>', 'draw clear [points]'
  exitreview (er)   leave review mode, back to live play
  /<gtp-command>    send a raw GTP command, e.g. /showboard, /final_score

  clear / cls  (c)  clear the log panel
  set <key> <val>   change a setting for the next game, e.g. 'set size 19'
  saveconfig (sc)   save current settings as defaults for next launch
  saveconfig --profile <name>  save them as a named profile (start with --profile <name>)
  livegraph (lg)    toggle the live winrate bar/sparkline shown during analyze
  help  (h)         toggle the help panel
  quit  (q)         exit (Ctrl+C always works too, even if the engine hangs)

Shorthands (g p u a n c q h b f, ap br aa gr lg te ht so pf mn cm v bb ff fd nf nc su pr del gu cp to dd nm pm mk nk pk st ex im as rv er sc) type
visibly like any other text; whether it counts as a shorthand or as the start
of a coordinate/word is decided once you press Enter and the app can see the
whole input - see the in-app help panel ('h') for more detail.

Examples:
  # Basic game against Pachi, playing Black on a 9x9 board
  python app.py --engine pachi

  # GNU Go instead, 19x19, playing White
  python app.py --engine gnugo --engine-args "--mode gtp" --size 19 --komi 7.5 --color w

  # 10 minutes main time + 3x30s Japanese byoyomi, engine resource-limited
  python app.py --engine pachi --engine-args "threads=4,max_tree_size=500" \\
      --main-time 600 --byoyomi-time 30 --byoyomi-periods 3

  # Canadian byoyomi: 20 minutes main + 25 moves per 10-minute period
  python app.py --engine pachi --main-time 1200 --time-system canadian \\
      --byoyomi-time 600 --byoyomi-stones 25

  # Fischer increment: 20 minutes main + 15s added back after every move
  python app.py --engine pachi --main-time 1200 --time-system fischer \\
      --fischer-increment 15

  # Alert (bell) once running low, not just on turn changes
  python app.py --engine pachi --main-time 600 --byoyomi-time 30 --byoyomi-periods 3 \\
      --notify bell --low-time-seconds 60

  # KataGo with analysis mode enabled
  python app.py --engine katago --engine-args "gtp -model /path/to/YOUR_MODEL.bin.gz -config /path/to/YOUR_CONFIG.cfg" \\
      --analyze-cmd kata-analyze --analyze-duration 4

  # Try it out without a real engine installed
  python app.py --engine python3 --engine-args "mock_engine.py"

  # 4-stone handicap game, playing White (the stronger side moves first here)
  python app.py --engine pachi --handicap 4 --komi 0.5 --color w

  # Spectator mode: watch Pachi (Black) play KataGo (White)
  # - use 'autoplay' once in-app to have both engines play continuously,
  #   'break' to pause them, instead of pressing 'g' for every move
  python app.py --engine pachi --engine2 katago \\
      --engine2-args "gtp -model /path/to/YOUR_MODEL.bin.gz -config /path/to/YOUR_CONFIG.cfg"

  # Alert (terminal bell) when it becomes your turn again
  python app.py --engine pachi --main-time 600 --byoyomi-time 30 --byoyomi-periods 3 --notify bell

  # Silent per-move analysis (saved as SGF comments) plus crash-safe autosave
  # - use the 'graph' command anytime to see the whole game's winrate trend
  # - costly moves get flagged as Blunder/Mistake/Inaccuracy automatically
  python app.py --engine pachi --auto-analyze --autosave

  # Stricter move-quality flagging (lower thresholds catch more, smaller drops)
  python app.py --engine pachi --auto-analyze \\
      --blunder-threshold 15 --mistake-threshold 7 --inaccuracy-threshold 3

  # Using a config file for defaults instead - see gotui.example.json for
  # an annotated template; copy it to ~/.gotui.json (the default path)
  # and everything above just becomes:
  python app.py

See README.md / README_de.md for the full reference.
"""


def _validate_and_coerce_args(args: argparse.Namespace) -> None:
    """Config-file values skip argparse's own type coercion and choices
    checks - those only apply to actual CLI flags, since the config file
    is just a plain dict loaded from JSON. Validate everything here too,
    so a typo or wrong type in the config file produces one clear error
    message at startup instead of a confusing failure, or worse, silent
    incorrect behavior deep in the app (e.g. an invalid --color value
    from a hand-edited config never matching either "B" or "W", which
    would silently break whose-turn-is-it logic rather than raising)."""
    errors: list[str] = []

    def _as_int(name: str, minimum: int | None = None) -> None:
        """Coerce `args.<name>` to int in place, recording an error
        instead of raising if it's not a valid int or below `minimum`."""
        try:
            raw = getattr(args, name)
            val = int(raw)
            if isinstance(raw, float) and raw != val:
                raise ValueError(raw)
        except (TypeError, ValueError, OverflowError):
            errors.append(f"{name} must be an integer, got {getattr(args, name)!r}")
            return
        if minimum is not None and val < minimum:
            errors.append(f"{name} must be >= {minimum}, got {val}")
            return
        setattr(args, name, val)

    def _as_float(name: str, minimum: float | None = None) -> None:
        """Same as `_as_int()` but for float-valued settings."""
        try:
            val = float(getattr(args, name))
            if not math.isfinite(val):
                raise ValueError(val)
        except (TypeError, ValueError):
            errors.append(f"{name} must be a number, got {getattr(args, name)!r}")
            return
        if minimum is not None and val < minimum:
            errors.append(f"{name} must be >= {minimum}, got {val}")
            return
        setattr(args, name, val)

    args.board = _board_style(args.board)
    if args.board not in ("classic", "graphic"):
        errors.append(f"board must be 'classic' or 'graphic', got {args.board!r}")

    _as_int("size", minimum=2)
    if isinstance(args.size, int) and args.size > 25:
        errors.append(f"size must be <= 25, got {args.size}")
    _as_float("komi")
    _as_int("handicap", minimum=0)
    _as_float("genmove_timeout", minimum=0)
    _as_float("main_time", minimum=0)
    _as_float("byoyomi_time", minimum=0)
    _as_int("byoyomi_periods", minimum=0)
    _as_int("byoyomi_stones", minimum=1)
    _as_float("fischer_increment", minimum=0)
    _as_int("low_time_stones", minimum=1)
    _as_float("low_time_seconds", minimum=0)
    _as_float("blunder_threshold", minimum=0)
    _as_float("mistake_threshold", minimum=0)
    _as_float("inaccuracy_threshold", minimum=0)
    _as_int("analyze_interval", minimum=1)
    _as_float("analyze_duration", minimum=0.001)

    color = str(args.color).lower()
    if color not in ("b", "w"):
        errors.append(f"color must be 'b' or 'w', got {args.color!r}")
    else:
        args.color = color

    notify = str(args.notify).lower()
    if notify not in ("off", "bell", "os", "both"):
        errors.append(f"notify must be one of off/bell/os/both, got {args.notify!r}")
    else:
        args.notify = notify

    time_system = str(args.time_system).lower()
    if time_system not in ("japanese", "canadian", "fischer"):
        errors.append(f"time_system must be one of japanese/canadian/fischer, got {args.time_system!r}")
    else:
        args.time_system = time_system

    def _as_bool(name: str) -> None:
        """Coerce `args.<name>` to bool in place - a config-file value
        might be a literal "true"/"false" string (JSON has real booleans,
        but a hand-edited config file could still get this wrong) rather
        than an actual bool, unlike a CLI flag which argparse already
        coerces correctly via BooleanOptionalAction."""
        val = getattr(args, name)
        if isinstance(val, bool):
            return
        word = str(val).strip().lower()
        if word in ("true", "yes", "on", "1"):
            setattr(args, name, True)
        elif word in ("false", "no", "off", "0", "", "none"):
            setattr(args, name, False)
        else:
            errors.append(f"{name} must be true or false, got {val!r}")

    _as_int("move_numbers", minimum=0)
    args.line_color = str(args.line_color or "").strip()
    if args.line_color:
        try:
            Color.parse(args.line_color)
        except ColorParseError:
            errors.append(
                f"--line-color/line_color: {args.line_color!r} is not a color "
                "(a name like green or a value like #2e7d32)"
            )
    args.rules = str(args.rules or "").strip().lower()
    if args.rules not in ("", "japanese", "chinese"):
        errors.append(f"--rules/rules: '{args.rules}' is not one of japanese, chinese")
    args.level = str(args.level or "").strip().lower()
    if args.level and engine_options.parse_rank(args.level) is None:
        errors.append(f"--level/level: '{args.level}' is not a rank from 30k to 9d")

    for name in ("black_name", "white_name", "black_rank", "white_rank", "stats_file"):
        value = getattr(args, name)
        setattr(args, name, "" if value is None else str(value).strip())

    _as_bool("live_graph")
    _as_bool("autoplay_auto_restart")
    _as_bool("graph")
    _as_bool("auto_analyze")
    _as_bool("autosave")

    _as_float("auto_analyze_duration", minimum=0.001)

    args.engine2 = str(args.engine2).strip() if args.engine2 else None
    args.engine2_args = str(args.engine2_args or "")
    for name in ("engine_args", "engine2_args"):
        try:
            shlex.split(str(getattr(args, name)))
        except ValueError as exc:
            errors.append(f"{name}: {exc} in {getattr(args, name)!r}")

    if errors:
        raise SystemExit(
            "Invalid configuration (check your --config file or CLI flags):\n  "
            + "\n  ".join(errors)
        )


def _board_style(value):
    """Normalize a --board value, accepting the German spellings too."""
    if not isinstance(value, str):
        return value
    value = value.lower()
    return {"klassisch": "classic", "grafisch": "graphic"}.get(value, value)


def parse_args() -> argparse.Namespace:
    """Parse CLI flags, then resolve any left unset (still None) against
    the config file (see `_load_config_file`) and finally the hardcoded
    defaults in `_CONFIGURABLE_DEFAULTS` - in that precedence order.
    Config-file values are validated the same as CLI ones (see
    `_validate_and_coerce_args`), since they skip argparse's own
    type/choices checking."""
    p = argparse.ArgumentParser(
        description="Textual TUI for GTP Go engines",
        epilog=_HELP_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    source = p.add_mutually_exclusive_group()
    source.add_argument(
        "--profile",
        default=None,
        help=f"use the named settings profile {PROFILE_DIR}/<name>.json instead "
        f"of the default config file; create one with the in-app command "
        f"'saveconfig --profile <name>'",
    )
    source.add_argument(
        "--config",
        default=None,
        help=f"JSON config file providing defaults for the options below "
        f"(default: {DEFAULT_CONFIG_PATH}); any CLI flag you pass always "
        f"overrides it. Use the in-app 'saveconfig' command to write your "
        f"current settings there for next time.",
    )
    p.add_argument("--engine", default=None, help=f"engine binary name or path (default: {_CONFIGURABLE_DEFAULTS['engine']})")
    p.add_argument(
        "--engine-args",
        default=None,
        help=(
            "extra CLI args for the engine binary, as ONE quoted string, "
            "e.g. --engine-args \"--mode gtp\""
        ),
    )
    p.add_argument(
        "--engine2",
        default=None,
        help="a SECOND engine binary (name or path) to play White - enables "
        "spectator mode: --engine plays Black, --engine2 plays White, and "
        "you referee with 'g'/'pass'/etc. instead of playing yourself",
    )
    p.add_argument(
        "--engine2-args",
        default=None,
        help="extra CLI args for the second engine, same quoting as --engine-args",
    )
    p.add_argument("--size", type=int, default=None, help=f"board size (default: {_CONFIGURABLE_DEFAULTS['size']})")
    p.add_argument("--komi", type=float, default=None, help=f"komi (default: {_CONFIGURABLE_DEFAULTS['komi']})")
    p.add_argument(
        "--handicap",
        type=int,
        default=None,
        help="number of handicap stones for Black, placed via the engine's "
        "'fixed_handicap' (default: 0 = even game); White moves first when set",
    )
    p.add_argument("--color", choices=["b", "w"], default=None, help="your color (default: b)")
    for side in ("black", "white"):
        p.add_argument(f"--{side}-name", default=None, help=f"{side.title()} player's name in the SGF export (default: {side.title()})")
        p.add_argument(f"--{side}-rank", default=None, help=f"{side.title()} player's rank in the SGF export, e.g. 5k or 2d (default: none)")
    p.add_argument(
        "--stats-file", default=None,
        help="where results of finished games are kept, for 'stats' "
        f"(default: {_CONFIGURABLE_DEFAULTS['stats_file']}; '' records nothing)",
    )
    p.add_argument(
        "--batch-review", nargs="+", metavar="SGF", default=None,
        help="don't start the app: analyze these saved games with --engine and write "
        "comments into copies (<name>_review.sgf)",
    )
    p.add_argument(
        "--batch-overwrite", action="store_true",
        help="with --batch-review: write into the files themselves",
    )
    p.add_argument(
        "--move-numbers", type=int, default=None,
        help="number this many of the latest moves on the board (default: 0 = none)",
    )
    p.add_argument(
        "--line-color", default=None,
        help="color of the frames, lines and title bar, a name (green) or "
        "a value (#2e7d32); the help panel stays orange (default: light green #c8cea5)",
    )
    p.add_argument(
        "--rules", type=str.lower, choices=["japanese", "chinese"], default=None,
        help="game rules (KataGo and GNU Go; default: the engine's own)",
    )
    p.add_argument(
        "--level", type=str.lower, default=None,
        help="playing strength as a rank, 30k to 9d, e.g. 10k (GNU Go and Pachi: "
        "approximate; KataGo: needs a -human-model)",
    )
    p.add_argument(
        "--board",
        type=_board_style,
        choices=["classic", "graphic"],
        default=None,
        help="how to draw the board (default: classic) - 'classic' shows the "
        "engine's showboard text as is, 'graphic' draws a wooden board with "
        "grid lines and round stones",
    )
    p.add_argument(
        "--genmove-timeout",
        type=float,
        default=None,
        help="give up waiting for a single genmove after this many seconds "
        "(default: 0 = disabled/unbounded); use this if an engine occasionally "
        "thinks far past its own configured time budget or hangs outright - "
        "the engine is considered compromised after a timeout, so 'restart' "
        "is needed before continuing, but at least the app doesn't hang forever",
    )
    p.add_argument(
        "--autoplay-auto-restart",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="if the engine itself fails (crash or genmove timeout) during "
        "'autoplay', automatically restart it, replay the game and keep "
        "autoplaying instead of stopping (default: off) - useful for "
        "unattended stress-testing of engine stability over many games; "
        "never applies to a normal game end (resign, double pass, time "
        "forfeit) or a manual 'break'",
    )
    p.add_argument(
        "--log-file",
        default=None,
        help="path to append a plain-text copy of the log panel to (default: gotui.log); "
        "pass an empty string to disable",
    )

    tc = p.add_argument_group("time control (optional, disabled by default)")
    tc.add_argument("--main-time", type=float, default=None, help="main time per side in seconds (default: 0 = off)")
    tc.add_argument(
        "--time-system",
        choices=["japanese", "canadian", "fischer"],
        default=None,
        help="which byoyomi/overtime style to use once main time runs out (default: "
        "japanese) - 'japanese': one period, reset fresh every move, burned if a "
        "single move exceeds it; 'canadian': a shared time budget across "
        "--byoyomi-stones moves, only reset once all of them are completed within "
        "it; 'fischer': no byoyomi at all - --fischer-increment is added back to "
        "the main time budget after every completed move",
    )
    tc.add_argument("--byoyomi-time", type=float, default=None, help="seconds per byoyomi period (japanese) or per Canadian period (default: 0)")
    tc.add_argument("--byoyomi-periods", type=int, default=None, help="number of byoyomi periods per side (japanese only; default: 0)")
    tc.add_argument("--byoyomi-stones", type=int, default=None, help="moves per period (canadian only; default: 20)")
    tc.add_argument("--fischer-increment", type=float, default=None, help="seconds added back to main time after every move (fischer only; default: 0)")
    tc.add_argument("--low-time-stones", type=int, default=None, help="alert (via --notify) once down to this many stones left in a canadian period (default: 3)")
    tc.add_argument("--low-time-seconds", type=float, default=None, help="alert (via --notify) once main time drops to this many seconds (fischer), or once in the last japanese period (default: 30)")

    an = p.add_argument_group("analysis mode (KataGo, Leela Zero, Pachi)")
    an.add_argument(
        "--analyze-cmd",
        default=None,
        help="streaming analysis GTP command (KataGo: kata-analyze, Leela Zero: lz-analyze)",
    )
    an.add_argument(
        "--analyze-interval",
        type=int,
        default=None,
        help="engine-side analysis update interval in centiseconds (default: 10 = 0.1s)",
    )
    an.add_argument(
        "--analyze-duration",
        type=float,
        default=None,
        help="seconds to let analysis run before stopping and showing results (default: 3.0)",
    )
    an.add_argument(
        "--live-graph",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="show a live winrate bar/sparkline while analysis runs (default: on); "
        "toggle at runtime with the 'livegraph' command",
    )
    p.add_argument(
        "--graph",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="start with the whole-game winrate graph on, right-aligned in the "
        "analysis bar (default: off; needs --auto-analyze to have data to show); "
        "toggle at runtime with the 'graph' command",
    )
    p.add_argument(
        "--notify",
        choices=["off", "bell", "os", "both"],
        default=None,
        help="alert when it becomes your turn again (default: off) - 'bell' rings "
        "the terminal bell, 'os' shows a desktop notification (macOS/Linux/Windows, "
        "best-effort), 'both' does both; handy with a long time control where the "
        "engine might think for minutes; toggle at runtime with 'set notify <value>'",
    )
    an.add_argument(
        "--auto-analyze",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="silently analyze the position after every move (default: off) and "
        "attach a one-line winrate comment to it in the SGF export - a full "
        "post-game review instead of just a single snapshot; toggle at runtime "
        "with 'autoanalyze'",
    )
    an.add_argument(
        "--auto-analyze-duration",
        type=float,
        default=None,
        help="seconds to spend on each automatic per-move analysis (default: 0.3, "
        "shorter than --analyze-duration to keep normal play responsive)",
    )
    an.add_argument(
        "--blunder-threshold",
        type=float,
        default=None,
        help="percentage points of own-side winrate a move must cost (needs "
        "--auto-analyze) to be flagged as a Blunder (default: 20)",
    )
    an.add_argument(
        "--mistake-threshold",
        type=float,
        default=None,
        help="percentage points of own-side winrate a move must cost to be "
        "flagged as a Mistake (default: 10)",
    )
    an.add_argument(
        "--inaccuracy-threshold",
        type=float,
        default=None,
        help="percentage points of own-side winrate a move must cost to be "
        "flagged as an Inaccuracy (default: 5)",
    )
    p.add_argument(
        "--autosave",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="silently save the game to a fixed file after every move (default: "
        "off), so a crash mid-game loses nothing - independent of the manual "
        "savesgf/export; toggle at runtime with 'autosave'",
    )
    p.add_argument(
        "--autosave-file",
        default=None,
        help="path to write the autosave to (default: autosave.sgf)",
    )

    args = p.parse_args()
    if args.profile is not None:
        args.config = _profile_path(args.profile)
        if args.config is None:
            p.error(f"invalid profile name '{args.profile}' (use letters, digits, '-', '_', '.')")
        if not os.path.exists(args.config):
            known = ", ".join(_profile_names()) or "none yet"
            p.error(
                f"no profile '{args.profile}' (saved profiles: {known}). Start without "
                f"--profile and type 'saveconfig --profile {args.profile}' to create it."
            )
    warnings: list[str] = []
    if args.config is None:
        args.config = DEFAULT_CONFIG_PATH
    elif args.profile is None and not os.path.exists(args.config):
        warnings.append(f"there is no config file '{args.config}' - using the defaults")
        print(f"warning: {warnings[-1]}", file=sys.stderr)
    config = _load_config_file(args.config, warnings)
    for key in config:
        if key not in _CONFIGURABLE_DEFAULTS:
            warnings.append(f"unknown setting '{key}' in '{args.config}' is ignored")
            print(f"warning: {warnings[-1]}", file=sys.stderr)
    for name, hardcoded in _CONFIGURABLE_DEFAULTS.items():
        if getattr(args, name, None) is None:
            setattr(args, name, config.get(name, hardcoded))
    _validate_and_coerce_args(args)
    if args.time_system == "japanese" and args.byoyomi_time > 0 and args.byoyomi_periods == 0:
        warnings.append("byoyomi_time has no effect without byoyomi_periods (japanese time)")
    if not args.inaccuracy_threshold <= args.mistake_threshold <= args.blunder_threshold:
        warnings.append(
            "the thresholds should rise from inaccuracy over mistake to blunder"
        )
    args.config_warnings = warnings
    return args


def batch_review(args: argparse.Namespace) -> int:
    """--batch-review: comment saved games; the exit code."""
    engine_args = engine_options.start_args(args.engine, shlex.split(args.engine_args), args.rules, "")
    engine = GTPEngine(args.engine, engine_args)

    def classify(drop: float) -> str | None:
        for threshold, label in (
            (args.blunder_threshold, "Blunder"),
            (args.mistake_threshold, "Mistake"),
            (args.inaccuracy_threshold, "Inaccuracy"),
        ):
            if drop >= threshold:
                return label
        return None

    commands = [args.analyze_cmd] + [c for c in GoTUI.KNOWN_ANALYZE_CMDS if c != args.analyze_cmd]
    reviewer = batch.Reviewer(
        engine, commands, args.analyze_interval, args.analyze_duration,
        _INFO_RE,
        lambda value: GoTUI._winrate_to_pct(None, value, reviewer.commands[0]),
        classify, args.rules,
    )
    try:
        engine.start()
    except EngineError as exc:
        print(f"failed to start engine: {exc}")
        return 1
    try:
        return 1 if batch.run(args.batch_review, reviewer, args.batch_overwrite) else 0
    finally:
        engine.kill()


def main() -> None:
    """Entry point: parse args, build the GoTUI app, run it."""
    args = parse_args()
    if args.batch_review:
        raise SystemExit(batch_review(args))
    app = GoTUI(
        engine_path=args.engine,
        engine_args=shlex.split(args.engine_args),
        size=args.size,
        komi=args.komi,
        handicap=args.handicap,
        genmove_timeout=args.genmove_timeout,
        autoplay_auto_restart=args.autoplay_auto_restart,
        human_color=args.color,
        board_style=args.board,
        black_name=args.black_name,
        white_name=args.white_name,
        black_rank=args.black_rank,
        white_rank=args.white_rank,
        move_numbers=args.move_numbers,
        line_color=args.line_color,
        rules=args.rules,
        level=args.level,
        stats_file=args.stats_file,
        main_time=args.main_time,
        byoyomi_time=args.byoyomi_time,
        byoyomi_periods=args.byoyomi_periods,
        time_system=args.time_system,
        byoyomi_stones=args.byoyomi_stones,
        fischer_increment=args.fischer_increment,
        low_time_stones=args.low_time_stones,
        low_time_seconds=args.low_time_seconds,
        analyze_cmd=args.analyze_cmd,
        analyze_interval=args.analyze_interval,
        analyze_duration=args.analyze_duration,
        live_graph=args.live_graph,
        graph=args.graph,
        notify=args.notify,
        auto_analyze=args.auto_analyze,
        auto_analyze_duration=args.auto_analyze_duration,
        blunder_threshold=args.blunder_threshold,
        mistake_threshold=args.mistake_threshold,
        inaccuracy_threshold=args.inaccuracy_threshold,
        autosave=args.autosave,
        autosave_file=args.autosave_file,
        log_file=args.log_file or None,
        config_path=args.config,
        engine2_path=args.engine2,
        engine2_args=shlex.split(args.engine2_args) if args.engine2_args else [],
        config_warnings=args.config_warnings,
    )
    app.run()


if __name__ == "__main__":
    main()
