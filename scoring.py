"""Counting a finished game with the dead stones the player marks ('dead').

GTP has no way to tell an engine which stones are dead, so GoTUI counts
itself. That needs only captures and flood fill: the position is rebuilt from
the moves, which also gives the number of prisoners for Japanese scoring.
"""
from __future__ import annotations

from rich.markup import escape

import json
import os

COLUMNS = "ABCDEFGHJKLMNOPQRSTUVWXYZ"
Point = tuple[int, int]  # column, row counted from the top


def point(coord: str, size: int) -> Point | None:
    """"D4" -> (3, size - 4), or None if that is not on the board."""
    coord = coord.upper()
    x = COLUMNS.find(coord[:1])
    if not (0 <= x < size) or not coord[1:].isdecimal() or not 1 <= int(coord[1:]) <= size:
        return None
    return x, size - int(coord[1:])


def name(p: Point, size: int) -> str:
    return f"{COLUMNS[p[0]]}{size - p[1]}"


def _neighbors(p: Point, size: int):
    for x, y in ((p[0] - 1, p[1]), (p[0] + 1, p[1]), (p[0], p[1] - 1), (p[0], p[1] + 1)):
        if 0 <= x < size and 0 <= y < size:
            yield x, y


def region(board: dict, size: int, start: Point) -> tuple[set[Point], set[str]]:
    """The connected points holding the same as `start` (a chain of stones,
    or an empty area), and the colors bordering on it."""
    kind = board.get(start)
    found, border, todo = {start}, set(), [start]
    while todo:
        for n in _neighbors(todo.pop(), size):
            if board.get(n) == kind:
                if n not in found:
                    found.add(n)
                    todo.append(n)
            elif n in board:
                border.add(board[n])
            else:
                border.add("")  # a liberty
    return found, border


def replay(size: int, handicap: list[str], moves: list[tuple[str, str]]) -> tuple[dict, dict]:
    """(stones on the board, {color: prisoners it has taken}) after `moves`."""
    board: dict[Point, str] = {}
    prisoners = {"B": 0, "W": 0}
    for color, coord in [("B", stone) for stone in handicap] + list(moves):
        p = point(coord, size)
        if p is None:  # pass
            continue
        other = "W" if color == "B" else "B"
        board[p] = color
        for n in _neighbors(p, size):
            if board.get(n) == other:
                chain, border = region(board, size, n)
                if "" not in border:
                    prisoners[color] += len(chain)
                    for stone in chain:
                        del board[stone]
        chain, border = region(board, size, p)
        if "" not in border:  # suicide, where the rules allow it
            prisoners[other] += len(chain)
            for stone in chain:
                del board[stone]
    return board, prisoners


def count(
    board: dict, size: int, dead: set[Point], prisoners: dict, komi: float, bonus: int, rules: str,
) -> tuple[float, list[float]]:
    """(points Black is ahead, ownership per point from the top left: +1
    Black's, -1 White's, 0 neutral). "japanese" counts territory and
    prisoners, anything else the area. `bonus` are White's points for the
    handicap stones. Points in a seki are not recognized."""
    alive = {p: c for p, c in board.items() if p not in dead}
    owner: dict[Point, str] = dict(alive)
    territory = {"B": 0, "W": 0}
    for p in ((x, y) for y in range(size) for x in range(size)):
        if p in alive or p in owner:
            continue
        area, border = region(alive, size, p)
        border.discard("")
        color = border.pop() if len(border) == 1 else ""
        for q in area:
            owner[q] = color
        if color:
            territory[color] += len(area)
    if rules == "japanese":
        score = dict(territory)
        for color in ("B", "W"):
            score[color] += prisoners[color]
        for p in dead:
            score["W" if board[p] == "B" else "B"] += 1
    else:
        score = {c: territory[c] + sum(1 for v in alive.values() if v == c) for c in ("B", "W")}
    score["W"] += bonus
    values = [
        {"B": 1.0, "W": -1.0}.get(owner.get((x, y), ""), 0.0) for y in range(size) for x in range(size)
    ]
    return score["B"] - score["W"] - komi, values


class ScoringCommands:
    """The 'dead' command; part of the app class in app.py."""

    def _counting_rules(self) -> tuple[str, int]:
        """(how to count, White's points for the handicap stones): --rules,
        else what the engine scores by: GNU Go counts territory by default,
        KataGo says, everything else is taken to count area."""
        stones = len(self.handicap_stones)
        if self.rules:
            return self.rules, stones if self.rules == "chinese" else 0
        if "gnugo" in os.path.basename(self.engine.path).lower():
            return "japanese", 0
        try:
            answer = json.loads(self.gtp("kata-get-rules", quiet=True) or "")
            scoring, bonus = answer.get("scoring"), answer.get("whiteHandicapBonus")
        except (ValueError, AttributeError):
            scoring = bonus = None
        points = {"N": stones, "N-1": max(stones - 1, 0)}.get(bonus, 0)
        return "japanese" if scoring == "TERRITORY" else "chinese", points

    def _scoring_values(self) -> list[float] | None:
        """Ownership to draw, while the counted position is still current."""
        if self.scoring is None or self.scoring[0] != tuple(self.move_history):
            return None
        return self.scoring[2]

    def dead_command(self, argument: str | None = None) -> None:
        """'dead': count the board. 'dead <points>' marks the chains there as
        dead (or alive again), 'dead none' unmarks all, 'dead off' ends it.
        After two passes a marked count becomes the game's result; a bare
        'dead' only does so where there is none yet."""
        size = self.board_size
        if argument == "off":
            self.scoring = None
            self._restore_result()
            self.refresh_board()
            return
        board, prisoners = replay(size, self.handicap_stones, self.setup_stones + self.move_history)
        marked = self.scoring is not None and self.scoring[0] == tuple(self.move_history)
        dead: set[Point] = set(self.scoring[1]) if marked else set()
        if argument == "none":
            dead = set()
        elif not marked:
            # Start from what the engine thinks, where it can say.
            answer = self.gtp("final_status_list dead", quiet=True) or ""
            dead = {p for p in (point(w, size) for w in answer.split()) if p in board}
        if argument and argument != "none":
            for word in argument.replace(",", " ").split():
                p = point(word, size)
                if p is None or p not in board:
                    self.log_line(f"[yellow]No stone at '{escape(str(word))}'. Usage: dead [points|none|off][/yellow]")
                    return
                chain, _ = region(board, size, p)
                dead = dead - chain if p in dead else dead | chain

        rules, bonus = self._counting_rules()
        lead, values = count(board, size, dead, prisoners, self.komi, bonus, rules)
        self.scoring = (tuple(self.move_history), dead, values)
        self.refresh_board()
        stones = " ".join(sorted(name(p, size) for p in dead)) or "none"
        result = "0" if lead == 0 else f"{'B' if lead > 0 else 'W'}+{abs(lead):g}"
        how = "territory" if rules == "japanese" else "area"
        self.log_line(f"Dead stones: {stones}")
        self.log_line(f"[bold]Result by your marks: {result}[/bold] ({how} scoring, komi {self.komi:g})")
        if self.pass_streak >= 2:
            current = self._current_result()
            if argument or not current:
                self._adopt_result(result)
            elif current != result:
                self.log_line(
                    f"[dim]The game's result stays {escape(current)} until you mark "
                    f"stones ('dead <point>' or 'dead none').[/dim]"
                )
        self.log_line("[dim]'dead <point>' changes a group, 'dead off' hides the marks.[/dim]")

    def _current_result(self) -> str | None:
        """The game's result, from playing it or from the loaded file."""
        if self.game_result:
            return self.game_result
        if self.loaded_result and self.loaded_result[0] == self.move_history:
            return self.loaded_result[1]
        return None

    def _replaced_result_applies(self) -> bool:
        """Whether the result now standing is a count that replaced another
        one in this very position (undo or a new game end that)."""
        saved = self._replaced_result
        return (
            saved is not None and saved[0] == (self.game_id, tuple(self.move_history))
            and saved[1] == self.game_result
        )

    def _adopt_result(self, result: str) -> None:
        """Make the count the game's result, remembering what it replaces."""
        if self._replaced_result_applies():
            before = self._replaced_result[2]
        else:
            before = (self.game_result,) if self._current_result() else None
        self._replaced_result = ((self.game_id, tuple(self.move_history)), result, before)
        self._store_result(result)

    def _restore_result(self) -> None:
        """'dead off': the result from before the count applies again."""
        if not self._replaced_result_applies() or self._replaced_result[2] is None:
            return
        (previous,) = self._replaced_result[2]  # None: the loaded file's
        self._replaced_result = None
        self._store_result(previous)
        self.log_line(f"Result restored: {escape(self._current_result() or '')}")

    def _store_result(self, result: str | None) -> None:
        self.game_result = result
        self._record_result()
        if self.autosave:
            self._autosave_game()
