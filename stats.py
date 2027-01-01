"""Results of the games against the engine, and what they suggest for the
next one ('stats'). Kept as JSON, by default in ~/.gotui/stats.json."""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime

from rich.markup import escape

#: How many games in a row, all won or all lost at the same handicap and
#: komi, it takes before a change is suggested.
STREAK = 3
EVEN_KOMI = 6.5


def load(path: str) -> list[dict]:
    """The recorded games. Raises ValueError/OSError on a file that can't
    be read, so that it never gets overwritten."""
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list) or not all(isinstance(g, dict) for g in data):
        raise ValueError("not a list of games")
    return data


def save(path: str, games: list[dict]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    temporary = f"{path}.tmp"
    with open(temporary, "w", encoding="utf-8") as f:
        json.dump(games, f, indent=1)
    os.replace(temporary, path)


def outcome(result: str | None, color: str) -> str | None:
    """"win", "loss" or "draw" for the player of `color`, else None."""
    result = (result or "").strip().upper()
    if result in ("0", "DRAW", "JIGO"):
        return "draw"
    if result.startswith(("B+", "W+")):
        return "win" if result[0] == color else "loss"
    return None


def max_handicap(size: int) -> int:
    """What GTP's fixed_handicap can place."""
    if size < 7:
        return 0
    return 4 if size == 7 or size % 2 == 0 else 9


def advantage(handicap: int, komi: float) -> int:
    """Black's head start in steps: 0 an even game, 1 no komi, 2 and more
    the handicap stones, below 0 extra komi for White."""
    if handicap >= 2:
        return handicap
    if komi < 3:
        return 1
    return -max(0, round((komi - EVEN_KOMI) / 7))


def settings(steps: int, size: int) -> tuple[int, float]:
    """(handicap, komi) for `advantage()` steps, as far as the board allows."""
    if steps >= 2 and max_handicap(size) >= 2:
        return min(steps, max_handicap(size)), 0.5
    if steps >= 1:
        return 0, 0.5
    return 0, EVEN_KOMI - 7 * steps


def suggest(games: list[dict], size: int) -> tuple[int, float, str] | None:
    """(handicap, komi, why) for the next game, from `games` (oldest first)
    of one opponent on one board size. None without any such game."""
    if not games:
        return None
    last = games[-1]
    color = last["color"]
    steps = advantage(last["handicap"], last["komi"])
    recent = []
    for game in reversed(games):
        if game["color"] != color or advantage(game["handicap"], game["komi"]) != steps:
            break
        recent.append(game["outcome"])
    recent = recent[:STREAK]
    change = 0
    if len(recent) == STREAK and len(set(recent)) == 1:
        change = {"win": -1, "loss": 1, "draw": 0}[recent[0]]
    if not change:
        why = f"keep it: a change takes {STREAK} wins or {STREAK} losses in a row"
    else:
        why = f"you {'won' if change < 0 else 'lost'} the last {STREAK}"
    if not change:  # really keep it, also a komi the steps don't know
        return last["handicap"], last["komi"], why
    # More for Black is more for the player only if the player is Black.
    steps += change if color == "B" else -change
    handicap, komi = settings(steps, size)
    if change and (handicap, komi) == settings(advantage(last["handicap"], last["komi"]), size):
        why = "this board size allows no further step"
    return handicap, komi, why


class StatsCommands:
    """'stats' and the recording of results; part of the app class."""

    def _record_result(self) -> None:
        """Write the finished game to the statistics, replacing what was
        written for it before. Only games the player played to the end."""
        if (
            not self.stats_file or self.spectator_mode or self._engine_played_for_human
            or self.setup_stones or self._foreign_game
        ):
            return
        result = outcome(self.game_result, self.human_color)
        if result is None or not self.game_over:
            return
        if not any(color == self.human_color for color, _ in self.move_history):
            return
        path = os.path.expanduser(self.stats_file)
        try:
            games = [g for g in load(path) if g.get("id") != self.game_id]
            games.append({
                "id": self.game_id,
                "date": datetime.now().isoformat(timespec="seconds"),
                "engine": os.path.basename(self.engine.path),
                "level": self.level,
                "size": self.board_size,
                "komi": self.komi,
                "handicap": len(self.handicap_stones),
                "color": self.human_color,
                "result": self.game_result,
                "outcome": result,
                "moves": len(self.move_history),
            })
            save(path, games)
        except (OSError, ValueError) as exc:
            self.log_line(f"[yellow]Could not record the result in '{escape(path)}': {escape(str(exc))}[/yellow]")

    def _forget_result(self) -> None:
        """The game goes on after all (undo, playfrom)."""
        if not self.stats_file:
            return
        path = os.path.expanduser(self.stats_file)
        try:
            games = load(path)
            kept = [g for g in games if g.get("id") != self.game_id]
            if len(kept) != len(games):
                save(path, kept)
        except (OSError, ValueError):
            pass  # reported when a result is recorded

    def new_game_id(self) -> None:
        self.game_id = uuid.uuid4().hex

    def stats_command(self, argument: str | None = None) -> None:
        """'stats': results and a suggestion for the next game; 'stats
        apply' takes the suggestion over."""
        if not self.stats_file:
            self.log_line("[yellow]Statistics are off (--stats-file is empty).[/yellow]")
            return
        path = os.path.expanduser(self.stats_file)
        try:
            games = load(path)
            opponent = [
                g for g in games
                if g["engine"] == os.path.basename(self.engine.path) and g.get("level", "") == self.level
                and g["size"] == self.next_board_size
            ]
            suggestion = suggest(opponent, self.next_board_size)
            if argument == "apply":
                if suggestion is None:
                    self.log_line("[yellow]No games yet to base a suggestion on.[/yellow]")
                    return
                self.handicap, self.next_komi = suggestion[0], suggestion[1]
                self.log_line(
                    f"[dim]Handicap {self.handicap}, komi {self.next_komi:g} set for the next game ('new').[/dim]"
                )
                return
            if not games:
                self.log_line("[dim]No finished games yet.[/dim]")
                return

            def tally(some: list[dict]) -> str:
                count = {o: sum(g["outcome"] == o for g in some) for o in ("win", "loss", "draw")}
                draws = f", {count['draw']} drawn" if count["draw"] else ""
                return f"{len(some)} game(s): {count['win']} won, {count['loss']} lost{draws}"

            self.log_line(f"[bold]All games against engines[/bold] - {tally(games)}")
            for size in sorted({g["size"] for g in games}):
                self.log_line(f"  {size}x{size}: {tally([g for g in games if g['size'] == size])}")
            for g in games[-5:]:
                self.log_line(
                    f"[dim]  {g['date'][:10]}  {g['size']}x{g['size']}  {escape(g['engine'])} "
                    f"H{g['handicap']} komi {g['komi']:g}  {g['color']}  {escape(g['result'])} "
                    f"({g['outcome']})[/dim]"
                )
            if suggestion is None:
                self.log_line("[dim]No games yet against this engine at this board size and level.[/dim]")
            else:
                handicap, komi, why = suggestion
                self.log_line(
                    f"Suggestion for the next game: [bold]handicap {handicap}, komi {komi:g}[/bold] "
                    f"({why}). 'stats apply' takes it over."
                )
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.log_line(f"[yellow]Could not read the statistics in '{escape(path)}': {escape(str(exc))}[/yellow]")
