"""The game tree as text, for the panel that 'tree' opens left of the log:
one move per line along the line being looked at. Where it branches, all
continuations are listed, numbered as 'var <n>' knows them; only the one
the line follows is open (▾), the others are closed (▸). So a file with
thousands of variations stays as short and narrow as one game."""
from __future__ import annotations

from typing import Callable, Sequence

from rich.text import Text

import sgf_tree

#: Behind a move that has a comment.
COMMENT = "✎"


#: One move of the line shown: the moves that could be played there, which of
#: them the line follows, and whether there is a note on it from elsewhere.
Step = tuple[Sequence["sgf_tree.Node"], int, bool]


def steps_along(path: Sequence["sgf_tree.Node"]) -> list[Step]:
    """The steps of `path`, a line of nodes that starts at the root."""
    return [
        (parent.children, next(i for i, child in enumerate(parent.children) if child is node), False)
        for parent, node in zip(path, path[1:])
    ]


def render(steps: Sequence[Step], ply: int, coord: Callable[[str], str]) -> tuple[Text, int]:
    """The line made of `steps` and the row that shows its move number `ply`,
    highlighted (-1 if that is 0, the position before the first move). `coord`
    turns an SGF point into the name of the point."""
    lines: list[Text] = []
    found = -1
    #: move numbers are padded to the width of the last one
    pad = len(str(len(steps)))
    most = max((len(choices) for choices, _, _ in steps), default=0)
    digits = len(str(most))
    #: the column left of the moves, only needed if the line branches
    margin = " " * (digits + 3) if most > 1 else ""
    for number, (choices, chosen, noted) in enumerate(steps, start=1):
        for i, node in enumerate(choices):
            if len(choices) > 1:
                line = Text("▾" if i == chosen else "▸")
                line.append(f"{i + 1:>{digits}})", "bold" if i == chosen else "dim")
                line.append(" ")
            else:
                line = Text(margin)
            color, point = node.move
            line.append(f"{number:>{pad}} {'●' if color == 'B' else '○'} {coord(point)}")
            if node.comment or (noted and i == chosen):
                line.append(f" {COMMENT}")
            if number == ply and i == chosen:
                found = len(lines)
                line.stylize("reverse")
            lines.append(line)
    text = Text("\n", no_wrap=True).join(lines) if lines else Text("No moves yet.", style="dim")
    text.no_wrap = True
    return text, found
