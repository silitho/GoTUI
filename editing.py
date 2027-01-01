"""Finding things in a reviewed game, setting up positions and the game's
info; part of the app class."""
from __future__ import annotations

from datetime import datetime

from rich.markup import escape

import sgf_tree
import tree_view
from scoring import name, point, region, replay

#: The SGF properties that mark a point, and the sign each one shows as.
MARK_SHAPES = {"TR": "△", "SQ": "□", "CR": "○", "MA": "✕"}
_SHAPE_WORDS = {
    "triangle": "TR", "tr": "TR", "square": "SQ", "sq": "SQ",
    "circle": "CR", "cr": "CR", "cross": "MA", "x": "MA",
}

#: What 'info' shows and changes, and the SGF property behind each field.
INFO_FIELDS = {
    "black": "PB", "blackrank": "BR", "white": "PW", "whiterank": "WR",
    "event": "EV", "date": "DT", "name": "GN", "result": "RE",
}
#: The fields under which the SGF property names work too.
_INFO_ALIASES = {prop.lower(): field for field, prop in INFO_FIELDS.items()}


class SgfCommands:
    """'find', 'nextfork', 'nextcomment', 'draw', 'setup' and editing
    variations."""

    def find_command(self, query: str | None) -> None:
        """'find <point|text>': the next move on that point, or the next
        comment containing the text, anywhere in the tree. 'find' repeats."""
        if not self._in_review():
            return
        query = query or self._find_query
        if not query:
            self.log_line("[yellow]Usage: find <point|text>, e.g. 'find D4' or 'find ko'.[/yellow]")
            return
        self._find_query = query
        size = self.review_setup[0]
        point = query.upper()
        letters, number = point[:1], point[1:]
        is_point = (
            letters in self._SGF_GTP_COLS[:size] and number.isascii() and number.isdigit()
            and 1 <= int(number) <= size
        )

        def matches(node) -> bool:
            if is_point:
                return bool(node.move and node.move[1]) and self._sgf_to_coord(node.move[1], size).upper() == point
            return query.casefold() in node.comment.casefold()

        current = self.review_path[self.review_ply]
        found = []  # the paths to the matching nodes, in the order of the file
        before = 0  # how many of them come up to the shown move
        path: list = []
        todo = [(self.review_path[0], 0)]  # no recursion: a game is hundreds of nodes deep
        while todo:
            node, depth = todo.pop()
            del path[depth:]
            path.append(node)
            if matches(node):
                found.append(list(path))
            if node is current:
                before = len(found)
            todo.extend((child, depth + 1) for child in reversed(node.children))
        what = f"move on {point}" if is_point else f"comment with '{escape(str(query))}'"
        if not found:
            self.log_line(f"[yellow]No {what} in this game.[/yellow]")
            return
        index = before % len(found)
        hit = found[index]
        self.review_path = hit + hit[-1].main_line()[1:]
        self.log_line(f"[green]Found {what}: {index + 1} of {len(found)}.[/green]")
        self._review_goto(len(hit) - 1)

    def jump_ahead(self, what: str) -> None:
        """'nextfork' and 'nextcomment', along the shown line."""
        if not self._in_review():
            return
        for ply in range(self.review_ply + 1, len(self.review_path)):
            node = self.review_path[ply]
            if len(node.children) > 1 if what == "fork" else node.comment:
                self._review_goto(ply)
                return
        name = "branch" if what == "fork" else "comment"
        self.log_line(f"[yellow]No later {name} on this line.[/yellow]")

    # -- marks ----------------------------------------------------------------

    MARK_USAGE = "Usage: mark good|bad|hotspot, 'mark -' removes the marks."
    _MARK_PROPS = {"good": "TE", "bad": "BM", "hotspot": "HO"}

    def mark_command(self, word: str | None) -> None:
        """'mark': show, set or ('-') remove the marks of the last move, or
        of the move shown in review mode."""
        if word is not None and word != "-" and word not in self._MARK_PROPS:
            self.log_line(f"[yellow]{self.MARK_USAGE}[/yellow]")
            return
        if self.review_mode:
            moves = self._review_moves()[: self.review_ply]
            node = self.review_path[self.review_ply]
            size = self.review_setup[0]
        else:
            moves = list(self.move_history)
            node = self._game_tree()[1][-1]
            size = self.board_size
        if not moves:
            self.log_line("[yellow]There is no move to mark here.[/yellow]")
            return
        color, coord = moves[-1]
        move = f"Move {len(moves)}: {self._color_name(color)} {coord}"
        if word is None:
            found = self._mark_text(node)
            self.log_line(f"{move} - {found}" if found else f"[dim]No mark here. {self.MARK_USAGE}[/dim]")
            return
        kept = self._kept_node(moves, size)
        for each in (node, kept):
            # A good move can't be a bad one too; a hotspot goes with either.
            gone = sgf_tree.JUDGEMENTS if word in ("good", "bad", "-") else ()
            for prop in gone + (("HO",) if word == "-" else ()):
                each.props.pop(prop, None)
            if word != "-":
                each.props[self._MARK_PROPS[word]] = ["1"]
        if word != "hotspot":
            self._judged.add(tuple(moves))  # the analysis leaves it alone now
        self._ui(self._draw_panels)
        if word == "-":
            self.log_line(f"[dim]{move}: marks removed.[/dim]")
        else:
            prop = self._MARK_PROPS[word]
            sign, what, style = next(m[1:] for m in tree_view.MARKS if m[0] == prop)
            self.log_line(f"{move} marked [{style}]{sign} {what}[/].")
        if self.autosave and not self.review_mode:
            self._autosave_game()

    @staticmethod
    def _mark_text(node: "sgf_tree.Node") -> str:
        return ", ".join(f"[{style}]{sign} {what}[/]" for sign, what, style in tree_view.marks(node))

    def jump_to_mark(self, step: int) -> None:
        """'nextmark'/'prevmark': the next (step 1) or previous (-1) marked
        move of the shown line."""
        if not self._in_review():
            return
        ply = self.review_ply + step
        while 0 < ply < len(self.review_path):
            if tree_view.marks(self.review_path[ply]):
                self._review_goto(ply)
                return
            ply += step
        where = "later" if step > 0 else "earlier"
        self.log_line(f"[yellow]No {where} marked move on this line.[/yellow]")

    # -- game info ------------------------------------------------------------

    def info_value(self, prop: str) -> str:
        """The game's value of an SGF property, "" if it has none."""
        if prop in self.game_players:
            return self.game_players[prop]
        if prop == "RE":
            if self.game_result:
                return self.game_result
            if self.loaded_result and self.loaded_result[0] == self.move_history:
                return self.loaded_result[1]
            return ""
        root = self.sgf_root.props if self.sgf_root is not None else {}
        return root.get(prop, [""])[0].strip()

    def info_command(self, words: list[str]) -> None:
        """'info': list the game's info; 'info <field> <text|->' changes one."""
        if self.guess is not None:
            self.log_line("[yellow]Not while guessing - 'exitreview' first.[/yellow]")
            return
        if not words:
            self.log_line(f"[bold {self.line_hex}]Game info[/]")
            for field, prop in INFO_FIELDS.items():
                self.log_line(f"  [dim]{field:<11}[/dim]{escape(self.info_value(prop)) or '[dim]-[/dim]'}")
            self.log_line('Change with [bold]info <field> "..."[/bold]')
            return
        field = words[0].lower()
        field = _INFO_ALIASES.get(field, field)
        if field not in INFO_FIELDS:
            self.log_line(f"[yellow]Usage: info <field> <text|->, fields: {', '.join(INFO_FIELDS)}.[/yellow]")
            return
        prop = INFO_FIELDS[field]
        if len(words) == 1:
            self.log_line(f"{field}: {escape(self.info_value(prop)) or '-'}")
            return
        value = words[1].strip()
        if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1].strip()
        if value == "-":
            value = ""
        self._set_info(prop, value)
        what = f"{field} set to [bold]{escape(value)}[/bold]" if value else f"{field} cleared"
        self.log_line(f"[green]{what[0].upper()}{what[1:]}.[/green]")

    def _set_info(self, prop: str, value: str) -> None:
        if prop in self.game_players:
            self.game_players[prop] = value
        elif prop == "RE":
            ended = bool(self.game_result) and self.game_over
            if self.game_result:
                self.game_result = value or None
            self.loaded_result = (list(self.move_history), value) if value else None
            if ended:  # the statistics follow the correction
                if value:
                    self._record_result()
                else:
                    self._forget_result()
        if self.sgf_root is None:
            self.sgf_root = sgf_tree.Node()
        # Into what the game keeps, and into the reviewed copy of it, which
        # replaces that on the next edit of a variation. An old value from a
        # loaded file must not come back either.
        roots = [self.sgf_root] + ([self.review_path[0]] if self.review_mode else [])
        for root in roots:
            if value:
                root.props[prop] = [value]
            else:
                root.props.pop(prop, None)
        self._ui(self._draw_panels)
        if self.autosave:
            self._autosave_game()

    # -- marks and labels -----------------------------------------------------

    DRAW_USAGE = (
        "Usage: draw triangle|square|circle|cross|letter|number <points>, "
        "draw text <point> <label>, draw clear [points]."
    )

    def _marks_of(self, node, size: int) -> dict[str, tuple[str, str]]:
        """The marks of a node: coordinate -> (SGF property, sign or label)."""
        marks = {}
        for prop in (*MARK_SHAPES, "LB"):
            values = node.props.get(prop, [])
            if prop != "LB":
                values = sgf_tree._points(values)
            for value in values:
                sgf_point, _, label = value.partition(":")
                if len(sgf_point) != 2:
                    continue
                coord = self._sgf_to_coord(sgf_point, size)
                sign = MARK_SHAPES.get(prop) or " ".join(label.split())
                if coord != "pass" and sign and sign.isprintable():
                    marks[coord] = (prop, sign)
        return marks

    def _board_marks(self) -> dict[str, str]:
        """Coordinate -> sign of the position on the board."""
        if self.review_mode:
            node, size = self.review_path[self.review_ply], self.review_setup[0]
        else:
            node, size = self.sgf_root, self.board_size
            for color, coord in self.move_history:
                if node is None:
                    break
                move = (color, self._coord_to_sgf(coord))
                node = next((child for child in node.children if child.move == move), None)
        if node is None:
            return {}
        return {coord: sign for coord, (_, sign) in self._marks_of(node, size).items()}

    def _marks_text(self, node, size: int) -> str:
        """The marks of a node in one line, e.g. "△ D4 F3 · A K10"."""
        points: dict[str, list[str]] = {}
        for coord, (_, sign) in self._marks_of(node, size).items():
            points.setdefault(sign, []).append(coord)
        return " · ".join(f"{sign} {' '.join(found)}" for sign, found in points.items())

    def _log_marks(self, node, size: int = 0) -> None:
        """Name the marks in the log where the board can't show them."""
        if self._graphic_board():
            return
        text = self._marks_text(node, size or self.review_setup[0])
        if text:
            self.log_line(f"Board marks: {escape(text)}")

    def draw_command(self, words: list[str]) -> None:
        """'draw': set or remove marks and labels of the shown position."""
        if self.guess is not None:
            self.log_line("[yellow]Not while guessing - 'exitreview' first.[/yellow]")
            return
        if self.review_mode:
            size, node = self.review_setup[0], self.review_path[self.review_ply]
            moves = self._review_moves()[: self.review_ply]
        else:
            size, moves = self.board_size, self.move_history
            node = self._game_tree()[1][-1]
        if not words:
            self.log_line(f"Board marks: {escape(self._marks_text(node, size) or '-')}")
            self.log_line(f"[dim]{escape(self.DRAW_USAGE)}[/dim]")
            return
        what, rest = words[0].lower(), words[1:]
        label = ""
        if what == "text":
            rest, label = rest[:1], " ".join(rest[1:]).strip("\"'").strip()
        coords = []
        for word in (word for arg in rest for word in arg.split(",") if word):
            p = point(word, size)
            if p is None:
                self.log_line(f"[yellow]'{escape(str(word))}' is not a point on this board.[/yellow]")
                return
            coords.append(name(p, size))
        known = what in _SHAPE_WORDS or what in ("letter", "number", "text", "clear")
        if not known or (not coords and what != "clear") or (what == "text" and not label):
            self.log_line(f"[yellow]{escape(self.DRAW_USAGE)}[/yellow]")
            return
        marks = self._marks_of(node, size)
        if what == "clear":
            gone = [coord for coord in (coords or marks) if marks.pop(coord, None)]
            if not gone:
                self.log_line("[dim]No mark there.[/dim]")
                return
        for coord in coords if what != "clear" else []:
            marks.pop(coord, None)  # one mark to a point
            if what in _SHAPE_WORDS:
                prop = _SHAPE_WORDS[what]
                marks[coord] = (prop, MARK_SHAPES[prop])
            elif what == "text":
                marks[coord] = ("LB", label)
            else:
                used = {sign for _, sign in marks.values()}
                free = (
                    (chr(c) for c in range(ord("A"), ord("Z") + 1)) if what == "letter"
                    else (str(n) for n in range(1, 400))
                )
                sign = next((sign for sign in free if sign not in used), None)
                if sign is None:
                    self.log_line("[yellow]No letter left at this position.[/yellow]")
                    return
                marks[coord] = ("LB", sign)
        props: dict[str, list[str]] = {}
        for coord, (prop, sign) in marks.items():
            value = self._coord_to_sgf(coord, size)
            props.setdefault(prop, []).append(f"{value}:{sign}" if prop == "LB" else value)
        # Into the shown node and into what the game keeps.
        for target in (node, self._kept_node(moves, size)):
            for prop in (*MARK_SHAPES, "LB"):
                target.props.pop(prop, None)
            target.props.update({prop: list(values) for prop, values in props.items()})
        if self.autosave:
            self._autosave_game(even_if_empty=True)
        if self.review_mode:
            self._review_show(self.review_ply)
        else:
            self.refresh_board()
        self.log_line(f"[green]Board marks: {escape(self._marks_text(node, size) or '-')}[/green]")
        if what == "text" and len(label) > 2 and self._graphic_board():
            self.log_line("[dim]The board shows the first two characters.[/dim]")

    # -- variations -----------------------------------------------------------

    def play_variation(self, coord: str) -> None:
        """A coordinate or 'pass' typed in review mode: follow that move,
        adding it to the tree if it is new."""
        size, _, handicap, setup, first = self.review_setup
        ply = self.review_ply
        node = self.review_path[ply]
        color = ("W" if node.move[0] == "B" else "B") if ply else first
        coord = coord.upper()
        if coord == "PASS":
            coord, sgf_point = "pass", ""
        else:
            p = point(coord, size)
            if p is None:
                self.log_line(f"[yellow]'{escape(str(coord))}' is not a point on this board.[/yellow]")
                return
            coord = name(p, size)
            board, _ = replay(size, handicap, setup + self._review_moves()[:ply])
            if p in board:
                self.log_line(f"[yellow]There is a stone on {coord} already.[/yellow]")
                return
            sgf_point = self._coord_to_sgf(coord, size)
        new = not any(child.move == (color, sgf_point) for child in node.children)
        if new:
            # The review engine stands at this position: let it judge the move.
            answer = self.review_engine.send(f"play {color} {coord}")
            if not answer.ok:
                self.log_line(f"[yellow]Illegal move {coord}: {escape(answer.text)}[/yellow]")
                return
        child = node.child(color, sgf_point)
        self.review_path = self.review_path[: ply + 1] + child.main_line()
        if new:
            self._keep_review_tree()
        self._review_goto(ply + 1)

    def delete_variation(self) -> None:
        """'delete': remove the shown move and everything after it. Where
        that is more than one move, it takes a second 'delete'."""
        if not self._may_edit():
            return
        ply = self.review_ply
        if not ply:
            self.log_line("[yellow]Step to the move you want to delete.[/yellow]")
            return
        if self._review_moves()[:ply] == self.move_history[:ply]:
            self.log_line(
                "[yellow]That move is part of the game. 'promote' another line first, "
                "or use 'playfrom' to drop the later moves.[/yellow]"
            )
            return
        coord = self._review_moves()[ply - 1][1]
        shown = self.review_path[ply]
        if shown.children and self._delete_asked is not shown:
            self._delete_asked = shown
            self.log_line(
                f"[yellow]This deletes {coord} and everything that follows it, and there is "
                "no way back. Type 'delete' again to do it.[/yellow]"
            )
            return
        self._delete_asked = None
        parent = self.review_path[ply - 1]
        parent.children.remove(self.review_path[ply])
        self.review_path = self.review_path[: ply - 1] + parent.main_line()
        self._keep_review_tree()
        self.log_line(f"[green]Deleted {coord} and what followed it.[/green]")
        self._review_goto(ply - 1)

    def promote_variation(self) -> None:
        """'promote': the shown line becomes the game and the main line."""
        if not self._may_edit():
            return
        moves = self._review_moves()
        # A result doesn't survive another line: keep the game as it was.
        backup = ""
        if moves != self.move_history and self.info_value("RE"):
            backup = f"game_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_promote.sgf"
            try:
                with open(backup, "w", encoding="utf-8") as f:
                    f.write(self._generate_sgf())
            except OSError as exc:
                self.log_line(f"[bold red]Could not save the old game, nothing changed:[/bold red] {escape(str(exc))}")
                return
        for parent, node in zip(self.review_path, self.review_path[1:]):
            parent.children.remove(node)
            parent.children.insert(0, node)
        self._keep_review_tree()
        if moves == self.move_history:
            self.log_line("[dim]This line is the game already.[/dim]")
            return
        if self._take_over(moves, backup) is None:
            return
        self._keep_review_tree()
        self._start_clock(self.side_to_move)
        self._ui(self._draw_panels)
        self.log_line(
            f"[green]The shown line is the game now ({len(moves)} moves); the old one is a "
            f"variation. {self._color_name(self.side_to_move)} to move after 'exitreview'.[/green]"
        )
        if backup:
            self.log_line(f"[dim]The game with its result is in '{escape(backup)}'.[/dim]")

    def _may_edit(self) -> bool:
        if self.guess is not None:
            self.log_line("[yellow]Not while guessing - 'exitreview' first.[/yellow]")
            return False
        return self._in_review()

    def _keep_review_tree(self) -> None:
        """The reviewed tree, a copy of the game's, becomes what the game
        keeps and saves."""
        self.sgf_root = self.review_path[0]
        self._ui(self._draw_panels)
        if self.autosave:
            self._autosave_game(even_if_empty=True)

    # -- set-up positions -----------------------------------------------------

    SETUP_USAGE = (
        "Usage: setup b|w|- <points> (e.g. 'setup b D4 E5'), 'setup to b|w', 'setup clear'."
    )

    def _initial_stones(self) -> list[tuple[str, str]]:
        """What is on the board before the first move, as (color, point)."""
        return [("B", stone) for stone in self.handicap_stones] + self.setup_stones

    def _first_color(self) -> str:
        return self.first_to_move or ("W" if self.handicap_stones else "B")

    def _start_color(self, parsed: dict, handicap: list[str]) -> str:
        """Who moves first in a loaded file: "PL", else its first move. Black
        stones alone look like handicap stones, so White starts then."""
        if parsed["first"]:
            return parsed["first"]
        if parsed["moves"]:
            return parsed["moves"][0][0]
        only_black = parsed["setup"] and all(color == "B" for color, _ in parsed["setup"])
        return "W" if handicap or only_black else "B"

    def setup_command(self, words: list[str]) -> None:
        """'setup': add ('b', 'w') or remove ('-') stones, or say who starts."""
        size = self.board_size
        if not words:
            for color, label in (("B", "Black"), ("W", "White")):
                points = [coord for owner, coord in self._initial_stones() if owner == color]
                self.log_line(f"{label}: {' '.join(points) or '-'}")
            self.log_line(f"{self._color_name(self._first_color())} starts. {self.SETUP_USAGE}")
            return
        if self.move_history or self.game_over:
            self.log_line("[yellow]Stones can only be set up before the first move - 'new' starts over.[/yellow]")
            return
        stones = {coord: color for color, coord in self._initial_stones()}
        # Handicap stones turn into set-up stones; White keeps the first move.
        first = self._first_color() if self.handicap_stones else self.first_to_move
        what, rest = words[0], [word for arg in words[1:] for word in arg.split(",") if word]
        if what == "clear" and not rest:
            stones, first = {}, ""
        elif what == "to" and rest in (["b"], ["w"]):
            first = rest[0].upper()
        elif what in ("b", "w", "-") and rest:
            for word in rest:
                p = point(word, size)
                if p is None:
                    self.log_line(f"[yellow]'{escape(str(word))}' is not a point on this board.[/yellow]")
                    return
                if what == "-":
                    stones.pop(name(p, size), None)
                else:
                    stones[name(p, size)] = what.upper()
        else:
            self.log_line(f"[yellow]{self.SETUP_USAGE}[/yellow]")
            return
        board = {point(coord, size): color for coord, color in stones.items()}
        dead = [coord for coord in stones if "" not in region(board, size, point(coord, size))[1]]
        if dead:
            self.log_line(
                f"[yellow]Nothing changed: {' '.join(dead)} would have no liberty left.[/yellow]"
            )
            return
        self._stop_clock_and_deduct()
        previous = self._initial_stones()
        placed = [(color, coord) for coord, color in stones.items()]
        self._gtp_mirrored("clear_board")
        if not all(self._gtp_mirrored(f"play {color} {coord}") is not None for color, coord in placed):
            self._gtp_mirrored("clear_board")
            for color, coord in previous:
                self._gtp_mirrored(f"play {color} {coord}")
            self.log_line("[yellow]The engine rejected a stone - nothing changed.[/yellow]")
            self.game_over = False
        else:
            changed = (placed, first) != (previous, self.first_to_move)
            if changed and self.sgf_root is not None and self.sgf_root.children:
                # Moves taken back belong to the old start position.
                self.sgf_root.children = []
                self.sgf_root.after = []
                self.log_line("[dim]The moves that were taken back are dropped from the game.[/dim]")
            self.handicap_stones, self.setup_stones, self.first_to_move = [], placed, first
            self.loaded_result, self.scoring = None, None
        self.side_to_move = self._first_color()
        self.refresh_board()
        self._update_territory()
        self._start_clock(self.side_to_move)
        black = sum(color == "B" for color, _ in self._initial_stones())
        self.log_line(
            f"[dim]Setup: {black} black, {len(self._initial_stones()) - black} white. "
            f"{self._color_name(self.side_to_move)} to move.[/dim]"
        )
        if not self.spectator_mode and self.side_to_move != self.human_color:
            self.log_line("[dim]'genmove' (g) lets the engine start.[/dim]")
        if self.autosave:
            self._autosave_game(even_if_empty=True)

    def _in_review(self) -> bool:
        if not self.review_mode:
            self.log_line("[yellow]Not in review mode - use 'review' first.[/yellow]")
        return self.review_mode
