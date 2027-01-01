"""The box with the game's data above the log, and what is shown under the
board: the live analysis line and the winrate graph of the whole game."""
from __future__ import annotations

import os
import re
import sys
import time

from rich.markup import escape
from rich.text import Text
from textual.css.query import NoMatches
from textual.widgets import Static

from scoring import replay

#: Capture counts as the engines print them in `showboard`: GNU Go, Pachi,
#: Leela Zero and (on lines of their own) KataGo. GoTUI shows its own count.
_CAPTURES_RE = re.compile(
    r"\s*(?:(?:WHITE|BLACK) \([OX]\) has captured \d+ stones?"
    r"|(?:WHITE|BLACK) \([OX]\) Prisoners: *\d+"
    r"|Captures B: *\d+ W: *\d+"
    r"|^[BW] stones captured: *\d+)",
    re.IGNORECASE,
)

#: What KataGo's `showboard` says besides the board and the capture counts.
_KATAGO_LINE_RE = re.compile(
    r"^(?:MoveNum: \d+ )?HASH: |^(?:Next player|Game phase|Rules|Handicap bonus score): "
)

#: Programs whose name is written differently from their file.
_PROGRAM_NAMES = {"katago": "KataGo", "gnugo": "GNU Go", "pachi": "Pachi", "leelaz": "Leela Zero"}

#: Dots of a braille cell, by row (top first): (left column, right column).
_DOTS = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))


def strip_engine_info(board_text: str) -> str:
    """`showboard` output without what GoTUI shows itself or nobody needs:
    the capture counts, and KataGo's lines and its 1, 2, 3 at the stones of
    the last three moves."""
    text = board_text.split("\n")
    if any(_KATAGO_LINE_RE.match(line) for line in text):
        text = [
            re.sub(r"(?<=[XO])[123]", " ", line).rstrip()
            for line in text if not _KATAGO_LINE_RE.match(line)
        ]
    lines = []
    for line in text:
        stripped = _CAPTURES_RE.sub("", line)
        if stripped != line:
            if not stripped.strip():
                continue
            stripped = stripped.rstrip()
        lines.append(stripped)
    return "\n".join(lines).rstrip()


def score_text(score: float) -> str:
    """A score lead from Black's point of view, such as "B+3.5"."""
    return f"{'B' if score >= 0 else 'W'}+{abs(score):.1f}"


#: How the loser lost, by what follows "B+" or "W+" in a result.
_LOSSES = {"R": "resigned", "RESIGN": "resigned", "T": "lost on time", "TIME": "lost on time",
           "F": "forfeit", "FORFEIT": "forfeit"}


def result_tags(result: str) -> dict[str, str]:
    """What a game's result (the SGF's RE) says about "B" and "W", as markup;
    nothing about a result it can't read."""
    result = result.strip().upper()
    if result in ("0", "DRAW", "JIGO", "VOID"):
        word = "void" if result == "VOID" else "draw"
        return dict.fromkeys("BW", f"[#e5a04b]{word}[/]")
    if not result.startswith(("B+", "W+")):
        return {}
    winner, how = result[0], result[2:]
    margin = f" +{how}" if how.replace(".", "", 1).isdigit() else ""
    tags = {winner: f"[bold black on #e5c04b] WINS{margin} [/]"}
    if how in _LOSSES:
        tags["W" if winner == "B" else "B"] = f"[#e5a04b]{_LOSSES[how]}[/]"
    return tags


def score_limit(scores: list[float]) -> int:
    """The lead at the top and bottom of the score graph."""
    widest = max(abs(score) for score in scores)
    return next((limit for limit in (5, 10, 20, 50, 100, 200) if widest <= limit), 400)


def condense(values: list[float], count: int) -> list[float]:
    """At most `count` values, each the average of a stretch of `values`."""
    if len(values) <= count:
        return list(values)
    parts = [values[i * len(values) // count:(i + 1) * len(values) // count] for i in range(count)]
    return [sum(part) / len(part) for part in parts]


def line_chart(values: list[float], width: int, rows: int) -> list[str]:
    """A 0-100% line in braille characters, two values per character, in at
    most `width` characters. The 50% row is dashed where the line is not."""
    values = condense(values, width * 2)
    dots = rows * 4
    cells = [[0] * ((len(values) + 1) // 2) for _ in range(rows)]
    previous = None
    for x, value in enumerate(values):
        y = round((100 - min(100.0, max(0.0, value))) / 100 * (dots - 1))
        start = y if previous is None else previous
        for dot in range(min(start, y), max(start, y) + 1):
            cells[dot // 4][x // 2] |= _DOTS[dot % 4][x % 2]
        previous = y
    middle = rows // 2
    return [
        "".join(chr(0x2800 + cell) if cell else ("┄" if number == middle else " ") for cell in row)
        for number, row in enumerate(cells)
    ]


class GamePanels:
    """Mixin for the app."""

    GRAPH_ROWS = 5
    #: rows the log keeps before the list of settings is left out
    MIN_LOG_ROWS = 10
    #: and the box above it, however small the window
    MIN_BOX_ROWS = 6
    #: empty lines between the board and what is shown under it
    BOARD_GAP = 2
    #: whether the terminal has been asked to remember its old title
    _title_saved = False
    GRAPH_MIN_WIDTH = 30
    _GRAPH_LABEL = 5

    def _player_name(self, color: str) -> str:
        configured = self.game_players.get("PB" if color == "B" else "PW")
        if configured:
            return configured
        if self.spectator_mode:
            engine = self.engine if color == "B" else self.engine2
        elif color == self.human_color:
            return "you"
        else:
            engine = self.engine
        name = os.path.basename(engine.path)
        if name.lower().startswith("python") and engine.args:
            name = os.path.basename(engine.args[0])
        return _PROGRAM_NAMES.get(os.path.splitext(name)[0].lower(), name)

    def _window_title(self) -> str:
        """What tells this game apart from one in another tab."""
        if self.spectator_mode:
            players = f"{self._player_name('B')} vs {self._player_name('W')}"
        else:
            players = self._player_name(self.engine_color)
        size = self._shown_game()[0]
        return f"{players} · {size}×{size} · {self.board_style}"

    def _shown_game(self) -> tuple[int, float, list[str], list[tuple[str, str]]]:
        """(size, komi, handicap stones, moves) of the position on the board."""
        if self.review_mode:
            size, komi, handicap = self.review_setup[:3]
            return size, komi, handicap, self._review_moves()[:self.review_ply]
        return self.board_size, self.komi, self.handicap_stones, list(self.move_history)

    def _shown_result(self, moves: list[tuple[str, str]]) -> str:
        """The result of the game shown on the board, "" while it has none."""
        if self.review_mode:
            if moves != self._review_moves():  # not at the end yet
                return ""
            if self.guess is not None or moves != self.move_history:
                return self.review_path[0].props.get("RE", [""])[0]
        if self.game_over and self.game_result:
            return self.game_result
        if self.loaded_result and self.loaded_result[0] == self.move_history:
            return self.loaded_result[1]
        return ""

    def _player_tags(self, handicap: int, moves: list[tuple[str, str]]) -> dict[str, str]:
        """What stands beside each player: how the game ended for them, or
        whose turn it is and who has passed."""
        tags = result_tags(self._shown_result(moves))
        if tags:
            return tags
        last = dict(moves)  # each color's latest move
        tags = {color: "[#e5a04b]passed[/]" for color, move in last.items() if move == "pass"}
        if self.review_mode:
            first = self.review_setup[4]
            turn = ("W" if moves[-1][0] == "B" else "B") if moves else first
        else:
            turn = None if self.game_over else self.side_to_move
        if turn:
            tags[turn] = "[bold #7fd37f]◀ to move[/]"
        return tags

    def _info_text(self, graph_in_box: bool) -> str:
        width = self.query_one("#info", Static).content_region.width or 30
        size, komi, handicap, moves = self._shown_game()
        setup = self.review_setup[3] if self.review_mode else self.setup_stones
        _, prisoners = replay(size, handicap, setup + moves)
        names = {color: self._player_name(color) for color in ("B", "W")}
        ranks = {color: self.game_players.get(color + "R", "")[:8] for color in ("B", "W")}
        rank_room = max(len(rank) for rank in ranks.values())
        rank_room += 1 if rank_room else 0
        room = width - 9 - rank_room  # "● Black  " is nine columns
        for color, name in names.items():
            if len(name) > room:
                names[color] = name[:max(1, room - 1)] + "…"
        widest = max(len(name) for name in names.values())
        #: the capture counts beside the names, or each on a line of its own
        beside = 9 + widest + rank_room + 2 + len("captured 000") <= width
        tags = self._player_tags(len(handicap), moves)
        lines = []
        for color, stone in (("B", "●"), ("W", "○")):
            line = f"{stone} {self._color_name(color)}  [bold]{escape(names[color])}[/bold]"
            taken = f"[dim]captured {prisoners[color]}[/dim]"
            pad = " " * (widest - len(names[color]))
            if ranks[color]:
                line += f"{pad} [{self.line_hex}]{escape(ranks[color])}[/]"
                pad = " " * (rank_room - 1 - len(ranks[color]))
            elif rank_room:
                pad += " " * rank_room
            if beside:
                lines.append(f"{line}{pad}  {taken}")
            else:
                lines += [line, f"  {taken}"]
            if color in tags:  # behind the captures, or below where too narrow
                tag = Text.from_markup(tags[color])
                if Text.from_markup(lines[-1]).cell_len + 2 + tag.cell_len <= width:
                    lines[-1] += f"  {tags[color]}"
                else:
                    lines.append(f"  {tags[color]}")
        # Name, event and date of the game, if it has them; not while
        # guessing, which shows another game than they belong to.
        about = [] if self.guess is not None else [
            escape(" ".join(value.split()))
            for value in map(self.info_value, ("GN", "EV", "DT")) if value
        ]
        lines += ["", *about, f"{size}×{size} · komi {komi}", self._clock_text()]
        lines += [""] + self._settings_lines(len(handicap))
        more: list[str] = []
        if self._analysis_left_text and graph_in_box:
            more += ["", self._analysis_left_text]
        if self.graph_enabled and graph_in_box:
            score = self.graph_kind == "score"
            values = self._black_perspective_scores() if score else self._black_perspective_winrates()
            if values:
                limit = score_limit(values) if score else None
                spark = self._sparkline(
                    condense(values, max(4, min(20, width - 14))),
                    *((-limit, limit) if score else ()),
                )
                now = score_text(values[-1]) if score else f"{values[-1]:.1f}%"
                more += ["", f"{'Score' if score else 'Black'} {spark} {now}"]
            else:
                more += ["", f"[dim]graph: no data yet ({self._no_graph_reason()})[/dim]"]
        return "\n".join(lines + more)

    def _settings_lines(self, handicap: int) -> list[str]:
        def switch(on: bool) -> str:
            return "on" if on else "off"

        settings = (
            ("rules", self.rules or "engine's"),
            ("level", self.level or "full"),
            ("handicap", handicap or "none"),
            ("auto-analyze", switch(self.auto_analyze)),
            ("graph", "score" if self.graph_enabled and self.graph_kind == "score"
             else switch(self.graph_enabled)),
            ("autosave", switch(self.autosave)),
        )
        if self.live_analysis:
            settings += (("analyze", "on"),)
        if self.notify != "off":
            settings += (("notify", self.notify),)
        return [f"[dim]{name:<14}[/dim]{escape(str(value))}" for name, value in settings]

    def _update_box(self, graph_in_box: bool) -> None:
        """The title bar and the game's data under it."""
        bar = self.query_one("#titlebar", Static)
        name, now = f"GoTUI {self.version}", time.strftime("%H:%M")
        gap = max(1, bar.content_region.width - len(name) - len(now))
        bar.update(f"{name}{' ' * gap}{now}")
        self.query_one("#info", Static).update(self._info_text(graph_in_box))
        room = self.query_one("#side").content_region.height
        if room:  # title bar and the blank under it: 2 rows
            self.query_one("#info-box").styles.max_height = max(
                self.MIN_BOX_ROWS, room - 2 - self.MIN_LOG_ROWS)

    def _no_graph_reason(self) -> str:
        if self._cannot_analyze:
            return "engine can't analyze"
        if self.graph_kind == "score" and self._black_perspective_winrates():
            return "engine reports no score"
        return "needs autoanalyze"

    def _graph_text(self, width: int) -> Text:
        score = self.graph_kind == "score"
        values = self._black_perspective_scores() if score else self._black_perspective_winrates()
        name = "Score" if score else "Winrate"
        if not values:
            return Text(f"{name} graph: no data yet ({self._no_graph_reason()})", style="dim")
        if score:  # even in the middle, the widest lead sets the scale
            limit = score_limit(values)
            points = [50 + value * 50 / limit for value in values]
            top, middle, bottom = f"B+{limit}", "   0", f"W+{limit}"
            now = score_text(values[-1])
        else:
            points = values
            top, middle, bottom = "100%", " 50%", "  0%"
            now = f"{values[-1]:.1f}%"
        chart = line_chart(points, width - self._GRAPH_LABEL, self.GRAPH_ROWS)
        labels = {0: top, self.GRAPH_ROWS // 2: middle, self.GRAPH_ROWS - 1: bottom}
        text = Text()
        text.append(f"{name} Black · {len(values)} moves analyzed · now {now}")
        for number, row in enumerate(chart):
            text.append(f"\n{labels.get(number, ''):<{self._GRAPH_LABEL}}{row}")
        axis = "1"
        if len(values) > 1:  # where the line begins and ends
            last = str(len(values))
            axis += f"{last:>{max(len(chart[0]) - 1, len(last) + 1)}}"
        text.append(f"\n{'':<{self._GRAPH_LABEL}}{axis}", style="dim")
        return text

    def _draw_panels(self) -> None:
        """Show the board with what goes under it, and the box beside it.
        What finds no room under the board goes into the box. Must run on
        the main thread."""
        try:
            board = self.query_one("#board", Static)
            help_open = self.query_one("#help-panel").display
        except NoMatches:
            return
        under: list[Text] = []
        graph_in_box = True
        if self._board_drawing is not None:
            width, height = board.content_region.width, board.content_region.height
            content = self._board_drawing.copy()
            if not help_open and width >= self.GRAPH_MIN_WIDTH:
                used = len(content.plain.split("\n"))
                if self._analysis_left_text:
                    under.append(Text.from_markup(self._analysis_left_text))
                if self.graph_enabled:
                    under.append(self._graph_text(width))
                gaps = [self.BOARD_GAP] + [1] * (len(under) - 1)
                needed = sum(len(part.plain.split("\n")) + gap for part, gap in zip(under, gaps))
                if used + needed <= height:
                    graph_in_box = False
                    for part, gap in zip(under, gaps):
                        content.append("\n" * (gap + 1))
                        content.append_text(part)
            board.update(content)
        self._graph_in_box = graph_in_box
        title = self._window_title()
        if title != self.title:
            self.title = title
            self._set_terminal_title(title)
        self._update_box(graph_in_box)
        self._draw_tree()

    def _set_terminal_title(self, title: str | None) -> None:
        """Name the terminal window, or (None) give it back its old name."""
        driver = self._driver
        if driver is None or self.is_headless or sys.platform == "win32":
            return
        if title is None:
            if not self._title_saved:
                return
            driver.write("\x1b[23;0t")
        else:
            save = "" if self._title_saved else "\x1b[22;0t"
            driver.write(f"{save}\x1b]0;{title}\x07")
        self._title_saved = title is not None
        driver.flush()
