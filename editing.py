"""Finding things in a reviewed game; part of the app class."""
from __future__ import annotations

from rich.markup import escape


class SgfCommands:
    """'find', 'nextfork' and 'nextcomment'."""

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

    def _in_review(self) -> bool:
        if not self.review_mode:
            self.log_line("[yellow]Not in review mode - use 'review' first.[/yellow]")
        return self.review_mode
