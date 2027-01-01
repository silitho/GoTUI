"""Graphical board view (`--board graphic`): turns the engine's `showboard`
text into a coloured board with grid lines and round stones.

GoTUI has no Go rules of its own, so the position still comes from the
engine - this module only reads it back out of the text. The layouts of
GNU Go, Pachi, KataGo and Leela Zero are understood; anything else makes
`render()` return None, and the caller shows the engine's text unchanged.
"""

from __future__ import annotations

import re

from rich.cells import cell_len, set_cell_size
from rich.text import Text

_LETTERS = "ABCDEFGHJKLMNOPQRSTUVWXYZ"  # Go skips the letter I

_HEADER_RE = re.compile(r"^\s*A( [B-HJ-Z])+\s*(?:A( [B-HJ-Z])+\s*)?$")
_ROW_START_RE = re.compile(r"^\s*(\d+)\s*\|?")
# One point: empty ('.', GNU Go's star point '+', KataGo's marked point '@')
# or a stone, plus whatever an engine puts around it to mark recent moves:
# "(X)" (GNU Go, Leela Zero), "X)" (Pachi), "X1" (KataGo).
_CELL_RE = re.compile(r"[ (]*([XO.+@])[)1-9]?")

WOOD = "#b58a50"
LINE = "#4a3218"
STAR = "●"  # hoshi, drawn in the line colour and smaller than a stone
BLACK = "#000000"
WHITE = "#ffffff"
# Stones are emoji: two columns wide by definition, so a terminal neither lets
# them touch nor draws a grid line into them. They can't be tinted, so the last
# stone played is a different emoji: red is Black's, orange is White's. Its
# coordinates are labelled in MARK_LABEL.
STONES = {"X": "⚫", "O": "⚪"}
LAST_STONES = {"X": "🔴", "O": "🟠"}
MARK_LABEL = "bold #ff5a4a"
# Territory estimate: from |ownership| SURE a point counts as clearly
# someone's (large square), from LIKELY as leaning that way (small square).
SURE = 0.6
LIKELY = 0.3
DEAD = "✕"  # a stone expected to end up as the other side's territory
MARK = "bold #7a0a6e"  # a mark or label of the game record, on the wood
CANDIDATE = "bold #0b3d91"  # blue, straight on the wood  # letter of a move 'analyze' suggests


def _fit(label: str) -> str:
    """`label` cut to the two columns a point has."""
    return label if cell_len(label) <= 2 else set_cell_size(label, 2)


def point_at(column: int, line: int, size: int) -> str | None:
    """The GTP coordinate drawn at text position (column, line) of what
    `render()` returns for a board of `size`, or None beside the grid. A
    point is two columns wide: the line on its left, then the crossing."""
    x, y = (column - 4) // 2, line - 2  # row numbers and margin; letters and edge
    if 0 <= x < size and 0 <= y < size:
        return f"{_LETTERS[x]}{size - y}"
    return None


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


def _find(move: str | None, rows: list[list[str]]) -> tuple[int, int] | None:
    """(column, row from the top) of the stone at GTP coordinate `move`, or
    None for "pass", no move, or a point without a stone."""
    size = len(rows)
    for y, row in enumerate(rows):
        for x, cell in enumerate(row):
            if cell != "." and move == f"{_LETTERS[x]}{size - y}":
                return x, y
    return None


def _append_letters(out: Text, size: int, marked: int | None) -> None:
    out.append("    ", "dim")
    for x in range(size):
        out.append(" ")
        out.append(_LETTERS[x], MARK_LABEL if x == marked else "dim")


def _append_edge(out: Text, size: int, half_block: str) -> None:
    """Half a line of wood above or below the grid (▄ or ▀)."""
    out.append("   ")
    out.append(half_block * (2 * size + 3), WOOD)
    out.append("\n")


def render(
    text: str,
    last_move: str | None = None,
    ownership: list[float] | None = None,
    numbers: dict[str, int] | None = None,
    letters: dict[str, str] | None = None,
    heat: dict[str, tuple[str, str]] | None = None,
    variation: dict[str, tuple[int, str]] | None = None,
    marks: dict[str, str] | None = None,
    dead_points: set[tuple[int, int]] | None = None,
) -> Text | None:
    """Draw the board found in `showboard` output `text`, highlighting
    the stone at `last_move` (a GTP coordinate such as "D4"; "pass" or None highlight
    nothing). `ownership` adds a territory estimate: one value per point, row
    by row from the top left, +1 meaning Black's and -1 White's. `dead_points`
    (column, row from the top) names the dead stones; without it they are
    guessed from `ownership`. `numbers`
    maps coordinates to move numbers, written on those stones, `letters`
    empty points to the letter marking them, `heat` to (mark, colour) of a
    coloured field on the crossing, `variation` to (number, "B" or "W") of the
    move an expected sequence plays there, `marks` points to the symbol or
    label drawn there (a marked stone becomes a block in its colour, since
    nothing can be written on the round one). Returns None if the text can't be read -
    see `parse()`."""
    parsed = parse(text)
    if parsed is None:
        return None
    rows, _ = parsed
    size = len(rows)
    stars = _star_points(size)
    mark_x, mark_y = _find(last_move, rows) or (None, None)
    out = Text(no_wrap=True)
    _append_letters(out, size, mark_x)
    out.append("\n")
    _append_edge(out, size, "▄")
    for y, row in enumerate(rows):
        number = size - y
        label = MARK_LABEL if y == mark_y else "dim"
        out.append(f"{number:>2}", label)
        out.append(" ")
        out.append(" ", f"on {WOOD}")  # side margin
        # Every point is two columns wide: the line coming from the left, then
        # the crossing. A stone takes both, so it sits half a column left of
        # the crossing.
        for x, cell in enumerate(row):
            owner = ownership[y * size + x] if ownership else 0.0
            step = variation.get(f"{_LETTERS[x]}{number}") if variation else None
            if cell == "." and step:  # a numbered block in the mover's colour
                color, ink = (BLACK, WHITE) if step[1] == "B" else (WHITE, BLACK)
                out.append(f"{step[0]:>2}", f"bold {ink} on {color}")
            elif cell == ".":
                glyph = STAR if (x, y) in stars else _grid_char(x, y, size)
                color = LINE
                if abs(owner) >= LIKELY:
                    glyph = "■" if abs(owner) >= SURE else "▪"
                    color = BLACK if owner > 0 else WHITE
                style = f"{color} on {WOOD}"
                sign = _fit(marks.get(f"{_LETTERS[x]}{number}", "")) if marks else ""
                if sign:
                    glyph, style = sign, f"{MARK} on {WOOD}"
                letter = letters.get(f"{_LETTERS[x]}{number}") if letters else None
                if letter:
                    glyph, style = letter, f"{CANDIDATE} on {WOOD}"
                field = heat.get(f"{_LETTERS[x]}{number}") if heat else None
                if field:  # one column only, so it can't touch a stone
                    glyph, style = field[0], f"bold {WHITE} on {field[1]}"
                if cell_len(glyph) < 2:  # a label of two takes the line's column too
                    out.append("─" if x else " ", f"{LINE} on {WOOD}")
                out.append(glyph, style)
            else:
                last = (x, y) == (mark_x, mark_y)
                color = BLACK if cell == "X" else WHITE
                move = numbers.get(f"{_LETTERS[x]}{number}") if numbers else None
                if dead_points is not None:  # counted: neutral ground owns no stone
                    dead = (x, y) in dead_points
                else:
                    dead = (owner <= -SURE) if cell == "X" else (owner >= SURE)
                sign = _fit(marks.get(f"{_LETTERS[x]}{number}", "")) if marks else ""
                if sign and not dead:
                    ink = WHITE if cell == "X" else BLACK
                    out.append(" " * (2 - cell_len(sign)) + sign, f"bold {ink} on {color}")
                elif move and not dead:
                    # A block in the stone's colour with the number on it,
                    # its last digit on the crossing.
                    ink = WHITE if cell == "X" else BLACK
                    out.append(f"{move % 100:>2}", f"bold {ink} on {color}")
                elif dead:
                    out.append(f"{DEAD} ", f"bold {color} on {WOOD}")
                else:
                    stone = (LAST_STONES if last else STONES)[cell]
                    out.append(stone, f"on {WOOD}")
        out.append("  ", f"on {WOOD}")  # room for the last stone, and margin
        out.append(" ")
        out.append(f"{number}", label)
        out.append("\n")
    _append_edge(out, size, "▀")
    _append_letters(out, size, mark_x)
    return out
