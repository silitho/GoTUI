"""Graphical board view (`--board graphic`): turns the engine's `showboard`
text into a coloured board with grid lines and round stones.

GoTUI has no Go rules of its own, so the position still comes from the
engine - this module only reads it back out of the text. The layouts of
GNU Go, Pachi, KataGo and Leela Zero are understood; anything else makes
`render()` return None, and the caller shows the engine's text unchanged.
"""

from __future__ import annotations

import re

from rich.text import Text

_LETTERS = "ABCDEFGHJKLMNOPQRSTUVWXYZ"  # Go skips the letter I

_HEADER_RE = re.compile(r"^\s*A( [B-HJ-Z])+\s*(?:A( [B-HJ-Z])+\s*)?$")
_ROW_START_RE = re.compile(r"^\s*(\d+)\s*\|?")
# One point: empty ('.', GNU Go's star point '+', KataGo's marked point '@')
# or a stone, plus whatever an engine puts around it to mark recent moves:
# "(X)" (GNU Go, Leela Zero), "X)" (Pachi), "X1" (KataGo).
_CELL_RE = re.compile(r"[ (]*([XO.+@])[)1-9]?")

WOOD = "#b58a50"
LAST_MOVE_BG = "#e6c985"
LINE = "#4a3218"
BLACK = "#000000"
WHITE = "#ffffff"


def parse(text: str) -> tuple[list[list[str]], list[str]] | None:
    """Return (rows from top to bottom, extra info lines), each row a list of
    'X' (black), 'O' (white) or '.' (empty) - or None if `text` isn't a
    complete, square board in a known layout. The info lines are the capture
    counts, which some engines print above, beside or below the grid."""
    size = 0
    rows: dict[int, list[str]] = {}
    info: list[str] = []
    for line in text.split("\n"):
        rest = line
        if not size:
            if _HEADER_RE.match(line):
                # Pachi may print a second board alongside: count one only.
                letters = line.split()
                size = letters.index("A", 1) if "A" in letters[1:] else len(letters)
        else:
            start = _ROW_START_RE.match(line)
            number = int(start.group(1)) if start else 0
            if 1 <= number <= size and number not in rows:
                pos, cells = start.end(), []
                while len(cells) < size:
                    cell = _CELL_RE.match(line, pos)
                    if not cell:
                        break
                    cells.append(cell.group(1) if cell.group(1) in "XO" else ".")
                    pos = cell.end()
                if len(cells) == size:
                    rows[number] = cells
                    rest = re.sub(rf"^[\s|]*(?:{number}\b)?", "", line[pos:])
        if "captur" in rest.lower():
            info.append(rest.strip())
    if size < 2 or len(rows) != size:
        return None
    return [rows[n] for n in range(size, 0, -1)], info


def _star_points(size: int) -> set[tuple[int, int]]:
    """(column, row) pairs, 0-based, of the hoshi on a board of `size`."""
    if size < 7:
        return set()
    edge = 2 if size < 13 else 3
    lines = [edge, size - 1 - edge]
    if size % 2:
        lines.append(size // 2)
    points = {(x, y) for x in lines for y in lines}
    if size < 13:  # small boards: corners and centre, no side points
        points = {(x, y) for x, y in points if (x == size // 2) == (y == size // 2)}
    return points


def _grid_char(x: int, y: int, size: int) -> str:
    """Box-drawing character of an empty point, x/y counted from top left."""
    top, bottom, left, right = y == 0, y == size - 1, x == 0, x == size - 1
    if top:
        return "┌" if left else "┐" if right else "┬"
    if bottom:
        return "└" if left else "┘" if right else "┴"
    return "├" if left else "┤" if right else "┼"


def render(text: str, last_move: str | None = None) -> Text | None:
    """Draw the board found in `showboard` output `text`, highlighting
    `last_move` (a GTP coordinate such as "D4"; "pass" or None highlight
    nothing). Returns None if the text can't be read - see `parse()`."""
    parsed = parse(text)
    if parsed is None:
        return None
    rows, info = parsed
    size = len(rows)
    stars = _star_points(size)
    letters = " ".join(_LETTERS[:size])
    out = Text(no_wrap=True)
    out.append(f"    {letters}\n", "dim")
    for y, row in enumerate(rows):
        number = size - y
        out.append(f"{number:>2} ", "dim")
        # Every point is two columns wide: the line coming from the left, then
        # the crossing. A stone takes both, because most fonts draw the big
        # circle wider than one column: starting it left of the crossing keeps
        # it close to centred, and the blank gives it room on the right.
        for x, cell in enumerate(row):
            if cell == ".":
                glyph = "╋" if (x, y) in stars else _grid_char(x, y, size)
                out.append(("─" if x else " ") + glyph, f"{LINE} on {WOOD}")
            else:
                marked = last_move == f"{_LETTERS[x]}{number}"
                back = LAST_MOVE_BG if marked else WOOD
                out.append("⬤ ", f"{BLACK if cell == 'X' else WHITE} on {back}")
        out.append(" ", f"on {WOOD}")
        out.append(f" {number}\n", "dim")
    out.append(f"    {letters}", "dim")
    for line in info:
        out.append(f"\n{line}", "dim")
    return out
