"""The two-engine commands of spectator mode: 'compare' (both engines look at
the same position) and 'tournament' (a series of games between them).

`MatchCommands` is a part of the app class in app.py and works on its state.
"""
from __future__ import annotations

import os
from datetime import datetime

from rich.markup import escape

from gtp_engine import EngineError

#: A game is given up as unfinished after this many moves per board point.
MAX_MOVES_PER_POINT = 3


class MatchCommands:
    def _engine_names(self) -> list[str]:
        names = [os.path.basename(e.path) for e in (self.engine, self.engine2)]
        if names[0] == names[1]:
            names = [f"{names[0]} #1", f"{names[1]} #2"]
        return names

    def _needs_two_engines(self, command: str) -> bool:
        if self.engine2 is None:
            self.log_line(
                f"[yellow]'{escape(str(command))}' needs two engines - start with --engine2 "
                "(see spectator mode).[/yellow]"
            )
            return True
        return False

    # -- compare --------------------------------------------------------

    def compare_command(self, argument: str | None = None) -> None:
        """'compare' analyzes the position with both engines; 'compare auto'
        does so after every move until switched off."""
        if self._needs_two_engines("compare"):
            return
        if argument == "auto":
            self.compare_auto = not self.compare_auto
            state = "on - after every move" if self.compare_auto else "off"
            self.log_line(f"[dim]Automatic comparison turned {state}.[/dim]")
            if not self.compare_auto:
                return
        elif argument is not None:
            self.log_line("[yellow]Usage: compare [auto][/yellow]")
            return
        if self.game_over:
            self.log_line("[yellow]Game is over - nothing to compare.[/yellow]")
            return
        self.run_compare(self.analyze_duration)

    def run_compare(self, duration: float) -> None:
        color = self.side_to_move
        names = self._engine_names()
        columns: list[list[str]] = []
        winrates: list[float | None] = []  # Black's view
        for engine in (self.engine, self.engine2):
            try:
                lines = self._quick_analysis(engine, color, duration=duration)
            except EngineError as exc:
                self.log_line(f"[bold red]compare failed:[/bold red] {escape(str(exc))}")
                self.game_over = True
                self._engine_failure_pending = True
                return
            found = self.INFO_RE.findall(lines[-1])[:5] if lines else []
            column = []
            for move, visits, winrate, _score in found:
                column.append(f"{move:<4} {self._winrate_to_pct(winrate):5.1f}%  v {visits}")
            columns.append(column or ["(no analysis)"])
            if found:
                share = self._winrate_to_pct(found[0][2])
                winrates.append(share if color == "B" else 100.0 - share)
            else:
                winrates.append(None)

        ply = len(self.move_history)
        width = max(len(line) for line in columns[0] + [names[0]]) + 2
        self.log_line(f"[bold]Move {ply}, {self._color_name(color)} to play[/bold]")
        self.log_line(f"[bold]   {escape(names[0]):<{width}}| {escape(names[1])}[/bold]")
        for rank in range(max(len(c) for c in columns)):
            left, right = (c[rank] if rank < len(c) else "" for c in columns)
            self.log_line(f"{rank + 1}. {left:<{width}}| {right}")

        # One history per engine: what each said at the earlier positions of
        # the game as it is now (undone moves drop out).
        self.compare_history[(self.game_id, tuple(self.move_history))] = winrates
        shown = [
            self.compare_history[line]
            for line in ((self.game_id, tuple(self.move_history[:n])) for n in range(ply + 1))
            if line in self.compare_history
        ]
        for i, name in enumerate(names):
            values = [entry[i] for entry in shown if entry[i] is not None]
            if values:
                self.log_line(
                    f"Black winrate, {escape(name)}: {self._sparkline(values, 0, 100)} {values[-1]:.1f}%"
                )

    # -- tournament -----------------------------------------------------

    def tournament_command(self, argument: str | None) -> None:
        """'tournament <n>': n games between the two engines, colors
        alternating. 'break' stops it."""
        if self._needs_two_engines("tournament"):
            return
        if not argument or not argument.isdecimal() or not 1 <= int(argument) <= 1000:
            self.log_line("[yellow]Usage: tournament <games>, e.g. 'tournament 10'[/yellow]")
            return
        games = int(argument)
        names = self._engine_names()
        players = [self.engine, self.engine2]
        wins, draws, unfinished, played = [0, 0], 0, 0, 0
        results: list[str] = []
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        saved_players = dict(self.game_players)
        self._engine_failure_pending = False
        self._referee = players[0]  # one engine scores all games
        self._autoplay_active = True
        self._autoplay_stop_requested = False
        self.log_line(
            f"[bold]Tournament: {games} game(s), {escape(names[0])} vs. {escape(names[1])}[/bold] "
            f"- 'break' stops. {escape(names[0])} scores the games."
        )
        try:
            for number in range(games):
                first = number % 2  # who has Black
                self.engine, self.engine2 = players[first], players[1 - first]
                if not self._play_one_game(names[first], names[1 - first]):
                    break
                black_won = self._black_won()
                if black_won is None:
                    if self.game_result in ("0", "Draw"):
                        draws += 1
                        outcome = "draw"
                    else:
                        unfinished += 1
                        outcome = "no result"
                else:
                    winner = first if black_won else 1 - first
                    wins[winner] += 1
                    outcome = f"{names[winner]} wins ({self.game_result or 'on time'})"
                played += 1
                filename = f"game_{stamp}_tournament_{number + 1}.sgf"
                try:
                    with open(filename, "w", encoding="utf-8") as f:
                        f.write(self._generate_sgf())
                except OSError as exc:
                    self.log_line(f"[yellow]Could not save '{escape(str(filename))}': {escape(str(exc))}[/yellow]")
                line = f"Game {number + 1}: Black {names[first]} - {outcome}"
                results.append(line)
                self.log_line(escape(line))
        finally:
            stopped = self._autoplay_stop_requested
            failed = self._engine_failure_pending
            self._autoplay_active = False
            self._autoplay_stop_requested = False
            self._referee = None
            # Unless 'restart' has replaced the engines meanwhile.
            if {id(self.engine), id(self.engine2)} == {id(p) for p in players}:
                self.engine, self.engine2 = players
            self.game_players = saved_players
            self.game_over = True
        if failed:
            state = "aborted after an engine failure"
        else:
            state = "stopped" if stopped else "finished"
        self.log_line(f"[bold]Tournament {state}: {played} game(s).[/bold]")
        for i in (0, 1):
            self.log_line(f"  {escape(names[i])}: {wins[i]} win(s), {wins[1 - i]} loss(es)")
        if draws or unfinished:
            self.log_line(f"  draws: {draws}, without result: {unfinished}")
        if played:
            self.log_line(
                f"[dim]Games saved as game_{stamp}_tournament_<n>.sgf. 'new' starts a game again.[/dim]"
            )

    def _play_one_game(self, black: str, white: str) -> bool:
        """Play one game to its end. False if it was broken off ('break',
        'restart' or an engine failure)."""
        engines = (self.engine, self.engine2)
        self._gtp_mirrored(f"boardsize {self.board_size}")
        self._gtp_mirrored(f"komi {self.komi}")
        if self.time_control_enabled:
            self._gtp_mirrored(
                f"time_settings {int(self._initial_main_time)} "
                f"{int(self._initial_byo_time)} {self._time_settings_byo_stones()}"
            )
        self._gtp_mirrored("clear_board")
        self._reset_game_state()
        self.sgf_root = None
        self.game_players = {"PB": black, "PW": white, "BR": "", "WR": ""}
        self._place_handicap_and_set_first_mover()
        self.refresh_board()
        self._start_clock(self.side_to_move)
        limit = MAX_MOVES_PER_POINT * self.board_size ** 2
        while not self.game_over and len(self.move_history) < limit:
            if self._autoplay_stop_requested or (self.engine, self.engine2) != engines:
                return False
            if not self._genmove_for(self.side_to_move):
                break
        self._stop_clock_and_deduct()
        return not self._engine_failure_pending and (self.engine, self.engine2) == engines

    def _black_won(self) -> bool | None:
        result = (self.game_result or "").strip().upper()
        if result.startswith(("B+", "W+")):
            return result.startswith("B+")
        for color in ("B", "W"):
            if self.time_control_enabled and self.clocks[color]["time_up"]:
                return color == "W"
        return None
