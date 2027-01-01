"""SGF as a tree: parsing with variations, and writing it back.

A node keeps every property of the file, so what GoTUI doesn't understand
(labels, marks, event, date) survives loading and saving. Nodes without a
move are folded into the node before them; only their comment matters here.
"""
from __future__ import annotations

import codecs
import re

#: One token: "(", ")", ";" or a property with all its values.
_TOKEN_RE = re.compile(r"\s*(?:([();])|([A-Za-z]+)((?:\s*\[(?:\\.|[^\]\\])*\])+))", re.DOTALL)
_VALUE_RE = re.compile(r"\[((?:\\.|[^\]\\])*)\]", re.DOTALL)


#: SGF's judgements of a move (good, bad, doubtful, interesting): one at most.
JUDGEMENTS = ("TE", "BM", "DO", "IT")


class Node:
    def __init__(self, props: dict[str, list[str]] | None = None):
        self.props: dict[str, list[str]] = props if props is not None else {}
        self.children: list[Node] = []
        #: setup nodes of the file after its first move: not shown on the
        #: board, but written back where they were (before or after this node)
        self.before: list[dict[str, list[str]]] = []
        self.after: list[dict[str, list[str]]] = []
        #: on the root only: how many of those the file has, the line where
        #: reading broke off (0 = not), and the text of further games
        self.lost_setup = 0
        self.damaged = 0
        self.rest = ""

    @property
    def move(self) -> tuple[str, str] | None:
        """("B" or "W", SGF point; "" is a pass), or None."""
        for color in ("B", "W"):
            if color in self.props:
                return color, self.props[color][0]
        return None

    @property
    def comment(self) -> str:
        return self.props.get("C", [""])[0]

    @comment.setter
    def comment(self, text: str) -> None:
        if text:
            self.props["C"] = [text]
        else:
            self.props.pop("C", None)

    def child(self, color: str, point: str) -> "Node":
        """The child playing this move, added if there is none."""
        for node in self.children:
            if node.move == (color, point):
                return node
        node = Node({color: [point]})
        self.children.append(node)
        return node

    def main_line(self) -> list["Node"]:
        """This node and its first successors down to the end."""
        line = [self]
        while line[-1].children:
            line.append(line[-1].children[0])
        return line

    def _twin(self) -> "Node":
        """This node without its children."""
        def clone(props: dict[str, list[str]]) -> dict[str, list[str]]:
            return {key: list(values) for key, values in props.items()}

        twin = Node(clone(self.props))
        twin.before = [clone(props) for props in self.before]
        twin.after = [clone(props) for props in self.after]
        twin.lost_setup, twin.damaged, twin.rest = self.lost_setup, self.damaged, self.rest
        return twin

    def copy(self) -> "Node":
        root = self._twin()
        todo = [(self, root)]  # no recursion: a game is hundreds of nodes deep
        while todo:
            old, new = todo.pop()
            for child in old.children:
                twin = child._twin()
                new.children.append(twin)
                todo.append((child, twin))
        return root


#: The charset an SGF file names for itself.
_CHARSET_RE = re.compile(rb"(?<![A-Za-z])CA\s*\[([^\]]*)\]")


def decode(data: bytes) -> tuple[str, str]:
    """(text, encoding) of the bytes of an SGF file: UTF-8, else what "CA"
    names, else Latin-1 (SGF's default). Writing the text back with that
    encoding keeps every byte. Raises ValueError if the file doesn't fit the
    charset it names."""
    if data.startswith(codecs.BOM_UTF8):
        return data.decode("utf-8-sig"), "utf-8"
    match = _CHARSET_RE.search(data)
    named = ""
    if match:
        try:
            named = codecs.lookup(match.group(1).decode("ascii").strip()).name
        except (LookupError, UnicodeDecodeError):
            pass
    # Plenty of files say Latin-1 and are UTF-8; pure ASCII may be a 7-bit
    # charset such as ISO-2022-JP, so there the name counts.
    if not named or named == "utf-8" or not data.isascii():
        try:
            return data.decode("utf-8"), "utf-8"
        except UnicodeDecodeError:
            pass
    if named and named != "utf-8":
        try:
            return data.decode(named), named
        except (UnicodeDecodeError, LookupError) as exc:
            raise ValueError(f"the file is not in the charset it names ({named}): {exc}") from exc
    return data.decode("latin-1"), "latin-1"


def read(path: str) -> tuple[str, str]:
    """(text, encoding) of the SGF file at `path`, see decode()."""
    with open(path, "rb") as f:
        return decode(f.read())


def parse(text: str) -> Node:
    """The first game tree in `text`. Raises ValueError if there is none."""
    start = text.find("(")
    if start < 0:
        raise ValueError("not an SGF file")
    root: Node | None = None
    current: Node | None = None  # the node the next one hangs below
    open_nodes: list[Node | None] = []  # where each "(" branched off
    pending: Node | None = None  # node being read
    position = start
    waiting: list[dict[str, list[str]]] = []  # mid-game setup for the next move
    closed = False  # the game tree ended as it should

    def flush() -> None:
        """Setup nodes with no move after them stay behind the current one."""
        if waiting and current is not None:
            current.after.extend(waiting)
            waiting.clear()

    def close_node() -> None:
        nonlocal root, current, pending
        if pending is None:
            return
        for color in ("B", "W"):
            if pending.props.get(color) == ["tt"]:  # the old way to write a pass
                pending.props[color] = [""]
        if root is None:
            move = pending.move
            if move:  # a move in the first node: give it a node of its own
                root = Node({k: v for k, v in pending.props.items() if k not in ("B", "W", "C")})
                pending.props = {k: v for k, v in pending.props.items() if k in ("B", "W", "C")}
                root.children.append(pending)
                current = pending
            else:
                root = current = pending
            _add_setup(root, dict(root.props))
        elif not pending.move and {"AB", "AW", "AE"} & pending.props.keys():
            if current is root and not root.children:
                _add_setup(root, pending.props)
                if pending.comment:
                    root.comment = "\n".join(filter(None, [root.comment, pending.comment]))
            else:  # stones set in the middle of a game: kept, not shown
                root.lost_setup += 1
                waiting.append(pending.props)
        elif pending.move:
            pending.before = list(waiting)
            waiting.clear()
            current.children.append(pending)
            current = pending
        elif pending.comment:
            current.comment = "\n".join(filter(None, [current.comment, pending.comment]))
        pending = None

    while True:
        match = _TOKEN_RE.match(text, position)
        if not match:
            break
        position = match.end()
        mark, name, values = match.groups()
        if mark == ";":
            close_node()
            pending = Node()
        elif mark == "(":
            close_node()
            flush()
            open_nodes.append(current)
        elif mark == ")":
            close_node()
            flush()
            current = open_nodes.pop() if open_nodes else None
            if not open_nodes:
                closed = True
                break
        elif pending is not None:
            name = "".join(c for c in name if c.isupper())  # old files: "Black[..]"
            pending.props.setdefault(name, []).extend(
                re.sub(r"\\(\r\n|\n|\r)|\\(.)", lambda m: m.group(2) or "", value, flags=re.DOTALL)
                for value in _VALUE_RE.findall(values)
            )
    close_node()
    flush()
    if root is None:
        raise ValueError("not an SGF file")
    if closed:
        root.rest = text[position:].strip()
    else:
        root.damaged = text.count("\n", 0, position) + 1
    return root


def _points(values: list[str]) -> list[str]:
    """Point values with the compressed rectangles ("aa:cc") written out."""
    points = []
    for value in values:
        first, _, last = value.partition(":")
        if len(first) != 2 or len(last) != 2:
            points.append(value)
            continue
        points += [
            chr(x) + chr(y)
            for y in range(ord(first[1]), ord(last[1]) + 1)
            for x in range(ord(first[0]), ord(last[0]) + 1)
        ]
    return points


def _add_setup(root: Node, props: dict[str, list[str]]) -> None:
    """Apply the setup stones of a node to those of the root: AB and AW add
    or recolor stones, AE removes them."""
    stones = {point: color for color in ("AB", "AW") for point in _points(root.props.pop(color, []))}
    for point in _points(props.get("AE", [])):
        stones.pop(point, None)
    for color in ("AB", "AW"):
        stones.update({point: color for point in _points(props.get(color, []))})
    for color in ("AB", "AW"):
        points = [point for point, owner in stones.items() if owner == color]
        if points:
            root.props[color] = points
    if "PL" in props:
        root.props["PL"] = props["PL"]


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("]", "\\]")


def serialize(root: Node) -> str:
    """The tree as SGF text, variations in parentheses."""
    out = ["("]
    todo: list[Node | str] = [root]
    while todo:
        item = todo.pop()
        if isinstance(item, str):
            out.append(item)
            continue
        out.append("".join(
            ";" + "".join(
                key + "".join(f"[{_escape(value)}]" for value in values)
                for key, values in props.items()
            )
            for props in (*item.before, item.props, *item.after)
        ))
        if len(item.children) == 1:
            todo.append(item.children[0])
        else:
            for child in reversed(item.children):
                todo.extend([")", child, "("])
    out.append(")\n")
    return "".join(out)
