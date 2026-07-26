#!/usr/bin/env python3
"""A second toy GTP engine, identical to mock_engine.py, for smoke-testing
spectator mode (--engine2) without needing two real engines installed.

Implements just enough of GTP to be a plausible sparring partner: boardsize,
komi, clear_board, showboard (fake ASCII board), play, genmove (returns a
pseudo-random legal-looking coordinate), undo, final_score, quit.
"""
import random
import sys

size = 9
komi = 6.5
moves: list[tuple[str, str]] = []  # (color, coord) incl. "pass"


def showboard() -> str:
    """Render the current position as a simple ASCII board (X=Black,
    O=White) - just enough to visually sanity-check the TUI, not a real
    rules-aware renderer."""
    letters = "ABCDEFGHJKLMNOPQRST"[:size]
    lines = ["   " + " ".join(letters)]
    occ = {}
    for color, coord in moves:
        if coord != "pass":
            occ[coord] = color
    for row in range(size, 0, -1):
        cells = []
        for col in letters:
            c = f"{col}{row}"
            cells.append({"B": "X", "W": "O"}.get(occ.get(c), "."))
        lines.append(f"{row:>2} " + " ".join(cells))
    return "\n".join(lines)


def random_coord() -> str:
    """Pick a random not-yet-played coordinate (or "pass" if none found
    within a few tries) - no rule-checking at all, so illegal-looking
    positions (e.g. suicide, ko) are entirely possible; this engine only
    needs to be a plausible GTP conversation partner, not a legal one."""
    letters = "ABCDEFGHJKLMNOPQRST"[:size]
    taken = {c for _, c in moves}
    for _ in range(50):
        coord = f"{random.choice(letters)}{random.randint(1, size)}"
        if coord not in taken:
            return coord
    return "pass"


def handle(line: str) -> str:
    """Process one GTP command line and return the raw response text
    (without the trailing blank-line terminator - `main()` adds that)."""
    global size, komi, moves
    parts = line.strip().split()
    if not parts:
        return "?"
    cmd, *args = parts
    cmd = cmd.lower()

    if cmd == "boardsize":
        size = int(args[0])
        moves = []
        return "="
    if cmd == "komi":
        komi = float(args[0])
        return "="
    if cmd == "clear_board":
        moves = []
        return "="
    if cmd == "showboard":
        return "=\n" + showboard()
    if cmd == "fixed_handicap":
        n = int(args[0])
        letters = "ABCDEFGHJKLMNOPQRST"[:size]
        pool = [f"{letters[2]}{3}", f"{letters[-3]}{size-2}", f"{letters[2]}{size-2}", f"{letters[-3]}{3}"]
        stones = pool[: min(n, len(pool))]
        for s in stones:
            moves.append(("B", s))
        return "= " + " ".join(stones)
    if cmd == "play":
        color, coord = args[0].upper(), args[1].upper()
        moves.append((color, coord))
        return "="
    if cmd == "genmove":
        color = args[0].upper()
        coord = random_coord() if len(moves) < size * size - 2 else "pass"
        moves.append((color, coord))
        return f"= {coord}"
    if cmd in ("time_settings", "time_left"):
        return "="
    if cmd == "undo":
        if moves:
            moves.pop()
        return "="
    if cmd == "final_score":
        return "= 0.5"
    if cmd == "quit":
        return "="
    return "?"


def main() -> None:
    """Standard GTP request/response loop: one command per line in,
    response (plus the required blank-line terminator) out."""
    for line in sys.stdin:
        result = handle(line)
        sys.stdout.write(result + "\n\n")
        sys.stdout.flush()
        if line.strip().lower() == "quit":
            break


if __name__ == "__main__":
    main()
