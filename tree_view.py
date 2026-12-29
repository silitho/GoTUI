"""The game tree as text, for the panel that 'tree' opens left of the log:
one move per line, variations indented and numbered as 'var <n>' knows them."""
from __future__ import annotations

from typing import Callable

from rich.text import Text

import sgf_tree

#: Behind a move that has a comment.
COMMENT = "✎"


def render(
    root: "sgf_tree.Node",
    current: "sgf_tree.Node",
    coord: Callable[[str], str],
) -> tuple[Text, int]:
    """The tree below `root` (which holds no move itself) and the line that
    shows `current`, highlighted (-1 if it is the root). `coord` turns an SGF
    point into the name of the point."""
    lines: list[Text] = []
    found = -1
    #: (node, move number, text before its line, text before what follows).
    #: A stack instead of recursion: a game is hundreds of moves deep.
    todo: list[tuple[sgf_tree.Node, int, Text, str]] = []

    def follow(node: "sgf_tree.Node", number: int, indent: str) -> None:
        """Put the moves after `node` on the stack, the first one on top."""
        children = node.children
        if len(children) == 1:
            todo.append((children[0], number, Text(indent), indent))
            return
        for i in range(len(children), 0, -1):
            last = i == len(children)
            head = Text(indent + ("└ " if last else "├ "))
            head.append(f"{i})", "bold")
            head.append(" ")
            todo.append((children[i - 1], number, head, indent + ("     " if last else "│    ")))

    #: move numbers are padded to the width of the last one
    length, level = 0, root.children
    while level:
        length, level = length + 1, [child for node in level for child in node.children]
    pad = len(str(length))
    follow(root, 1, "")
    while todo:
        node, number, line, indent = todo.pop()
        color, point = node.move
        line.append(f"{number:>{pad}} {'●' if color == 'B' else '○'} {coord(point)}")
        if node.comment:
            line.append(f" {COMMENT}")
        if node is current:
            found = len(lines)
            line.stylize("reverse")
        lines.append(line)
        follow(node, number + 1, indent)
    text = Text("\n", no_wrap=True).join(lines) if lines else Text("No moves yet.", style="dim")
    text.no_wrap = True
    return text, found
