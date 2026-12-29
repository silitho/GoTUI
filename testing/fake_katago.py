#!/usr/bin/env python3
"""Fake KataGo-ish GTP engine, just to smoke-test the analysis feature.

Implements the bare minimum plus a toy kata-analyze that streams a couple of
info lines every ~0.2s until interrupted by any further input, exactly like
real KataGo/Leela Zero do. It also understands kata-analyze's
`ownership true`, `avoid` and `allow`, with made-up values.
"""
import sys
import threading
import time

size = 9
komi = 6.5
moves = []
_stop_analysis = threading.Event()


COLUMNS = "ABCDEFGHJKLMNOPQRSTUVWXYZ"


def stones() -> dict[tuple[int, int], str]:
    """(column, row from the top) -> "X" or "O" for every move played. No
    rules: nothing is ever captured."""
    found = {}
    for color, vertex in moves:
        x, number = COLUMNS.find(vertex[:1].upper()), vertex[1:]
        if number.isdigit() and 0 <= x < size and 1 <= int(number) <= size:
            found[(x, size - int(number))] = "X" if color.lower().startswith("b") else "O"
    return found


KNOWN = ("boardsize", "komi", "clear_board", "play", "genmove", "reg_genmove", "undo", "showboard")


def free_point() -> str:
    """The toy engine's "best" move."""
    taken = stones()
    free = [f"{COLUMNS[x]}{size - y}" for y in range(size) for x in range(size) if (x, y) not in taken]
    return "Q4" if "Q4" in free else free[len(free) // 2] if free else "pass"


def showboard() -> str:
    """A plain KataGo-like grid."""
    board = stones()
    lines = [f"(fake board, {len(moves)} moves played)", "   " + " ".join(COLUMNS[:size])]
    for y in range(size):
        lines.append(f"{size - y:>2} " + " ".join(board.get((x, y), ".") for x in range(size)))
    return "\n".join(lines)


def ownership(color: str) -> str:
    """Toy estimate from the distance to all stones, row by row from the top
    left and, like KataGo, from the view of `color`."""
    board = stones()
    sign = 1 if color.lower().startswith("b") else -1
    values = []
    for y in range(size):
        for x in range(size):
            pull = sum(
                (1 if stone == "X" else -1) * 0.5 ** (abs(x - sx) + abs(y - sy))
                for (sx, sy), stone in board.items()
            )
            values.append(f"{sign * max(-1.0, min(1.0, 1.6 * pull)):.3f}")
    return " ".join(values)


def candidates(args: list[str]) -> list[str]:
    """The two moves to report, honoring `avoid`/`allow <color> <points>`."""
    for mode in ("avoid", "allow"):
        if mode in args:
            points = args[args.index(mode) + 2].upper().split(",")
            if mode == "allow":
                return points[:2]
            every = ["D4", "Q16"] + [f"{COLUMNS[x]}{y + 1}" for x in range(size) for y in range(size)]
            return [move for move in dict.fromkeys(every) if move not in points][:2]
    return ["D4", "Q16"]


def analyze_loop(color: str, cmd_name: str, args: list[str]):
    """Background thread started by a `kata-analyze`/`lz-analyze` command
    (see `handle()`): streams a fake but format-correct "info move ..."
    update roughly every 0.2s until `_stop_analysis` is set, at which
    point `main()`'s loop closes out the interrupted response."""
    tick = 0
    while not _stop_analysis.is_set():
        tick += 1
        winrate_d4 = 0.50 + tick * 0.001
        winrate_q16 = 0.40 + tick * 0.001
        if cmd_name == "lz-analyze":
            # lz-analyze: winrate is 10000x the fraction, as an integer.
            wr_d4 = int(winrate_d4 * 10000)
            wr_q16 = int(winrate_q16 * 10000)
        else:
            # kata-analyze: winrate is a plain float in [0, 1].
            wr_d4 = round(winrate_d4, 4)
            wr_q16 = round(winrate_q16, 4)
        first, *others = candidates(args)
        info_content = (
            f"info move {first} visits {tick * 50} edgeVisits {tick * 50} utility 0.1 winrate {wr_d4} scoreLead {0.1 * tick:.2f} pv {first} C3 G7"
            + "".join(
                f" info move {move} visits {tick * 30} edgeVisits {tick * 30} utility 0.1 winrate {wr_q16} scoreLead {-0.05 * tick:.2f}"
                for move in others
            )
        )
        if "rootInfo" in args:
            info_content += f" rootInfo visits {tick * 80} winrate {wr_d4} scoreLead 3.5"
        if "ownership" in args:
            info_content += " ownership " + ownership(color)
        # Per KataGo's own GTP extension spec, only the VERY FIRST streamed
        # line carries the standard "=" GTP-success marker (the whole
        # thing is still framed as one ongoing GTP response); subsequent
        # lines are just the raw "info ..." content. Getting this exactly
        # right matters: an earlier bug in the app's detection logic
        # treated that leading "=" as "this is a short, complete,
        # non-streaming response" and misidentified a perfectly working
        # analysis as unsupported - this fake engine used to (incorrectly)
        # never send that leading marker at all, which is exactly why that
        # bug went unnoticed until it showed up against real engines.
        line = f"= {info_content}" if tick == 1 else info_content
        sys.stdout.write(line + "\n")
        sys.stdout.flush()
        time.sleep(0.2)


def handle(line: str) -> str | None:
    """Process one GTP command line. Returns None specifically for
    `kata-analyze`/`lz-analyze` - unlike every other command, these don't
    get an immediate response; `main()`'s loop handles interrupting the
    background `analyze_loop()` thread separately, right before
    processing whatever command actually follows."""
    global size, komi, moves
    parts = line.strip().split()
    if not parts:
        return "?"
    cmd, *args = parts
    cmd = cmd.lower()

    if cmd == "boardsize":
        size = int(args[0])
        return "="
    if cmd == "komi":
        komi = float(args[0])
        return "="
    if cmd == "clear_board":
        moves = []
        return "="
    if cmd in ("time_settings", "time_left"):
        return "="
    if cmd == "showboard":
        return "=\n" + showboard()
    if cmd == "play":
        moves.append((args[0], args[1]))
        return "="
    if cmd == "genmove":
        move = free_point()
        moves.append((args[0], move))
        return f"= {move}"
    if cmd == "known_command":
        return "= " + ("true" if args[0] in KNOWN else "false")
    if cmd == "reg_genmove":
        return "= " + free_point()
    if cmd == "undo":
        if moves:
            moves.pop()
        return "="
    if cmd == "final_score":
        return "= 0.5"
    if cmd in ("kata-analyze", "lz-analyze"):
        _stop_analysis.clear()
        t = threading.Thread(target=analyze_loop, args=(args[0] if args else "b", cmd, args), daemon=True)
        t.start()
        _stop_analysis._thread = t  # stash for joining later
        return None  # no normal response: this "hangs" until interrupted
    if cmd == "quit":
        return "="
    return "?"


def main() -> None:
    """GTP request/response loop, with the added wrinkle of interrupting
    a running `analyze_loop()` thread (if any) before processing the next
    command - mirroring how a real streaming-analysis engine treats any
    further input as the signal to stop analyzing and answer normally."""
    for raw_line in sys.stdin:
        if _stop_analysis._thread is not None if hasattr(_stop_analysis, "_thread") else False:  # type: ignore[attr-defined]
            _stop_analysis.set()
            _stop_analysis._thread.join(timeout=1)  # type: ignore[attr-defined]
            del _stop_analysis._thread  # type: ignore[attr-defined]
            # Like KataGo, close the pending analyze command with nothing but
            # the blank line.
            sys.stdout.write("\n")
            sys.stdout.flush()

        result = handle(raw_line)
        if result is not None:
            sys.stdout.write(result + "\n\n")
            sys.stdout.flush()
        if raw_line.strip().lower() == "quit":
            break


if __name__ == "__main__":
    main()
