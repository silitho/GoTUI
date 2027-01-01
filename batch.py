"""--batch-review: write analysis comments into saved games, without the TUI."""
from __future__ import annotations

import os
import re

import sgf_tree
from gtp_engine import EngineError, GTPEngine

COLUMNS = "ABCDEFGHJKLMNOPQRSTUVWXYZ"
#: Lines an earlier review (or 'autoanalyze') wrote - replaced, not repeated.
_OLD_LINE_RE = re.compile(r"^(kata|lz)-analyze: .* winrate .*$\n?", re.MULTILINE)


def _coord(point: str, size: int) -> str:
    if not point:
        return "pass"
    x, y = ord(point[0]) - ord("a"), ord(point[1]) - ord("a")
    return f"{COLUMNS[x]}{size - y}"


def _number(root: sgf_tree.Node, key: str, kind, default):
    try:
        return kind(root.props.get(key, [""])[0].split(":")[0])
    except ValueError:
        return default


class Reviewer:
    def __init__(self, engine: GTPEngine, commands, interval: int, duration: float,
                 info_re, to_pct, classify, rules: str = ""):
        """`info_re`, `to_pct` and `classify` are the app's own ways to read an
        analysis line and to grade a move."""
        self.engine, self.commands = engine, list(commands)
        self.interval, self.duration = interval, duration
        self.info_re, self.to_pct, self.classify = info_re, to_pct, classify
        self.rules = rules

    def _send(self, command: str) -> None:
        answer = self.engine.send(command)
        if not answer.ok:
            raise EngineError(f"engine rejected '{command}': {answer.text}")

    def _analyze(self, color: str):
        """(move, visits, winrate %, score lead) of the best move for `color`."""
        for command in self.commands:
            lines, supported, _ = self.engine.stream_analyze(
                f"{command} {color} {self.interval}", self.duration,
            )
            if supported:
                self.commands = [command]
                found = self.info_re.findall(lines[-1]) if lines else []
                if not found:
                    return None
                move, visits, winrate, score = found[0]
                return move, visits, self.to_pct(winrate), score
        raise EngineError("this engine has no analysis (kata-analyze / lz-analyze)")

    def review(self, root: sgf_tree.Node, progress=lambda done, total: None) -> int:
        """Comment the main line of `root` in place; returns the move count."""
        size = _number(root, "SZ", int, 19)
        self._send(f"boardsize {size}")
        self._send(f"komi {_number(root, 'KM', float, 6.5)}")
        self._send("clear_board")
        if self.rules:
            self.engine.send(f"kata-set-rules {self.rules}")
        for color in ("B", "W"):
            for point in root.props.get("A" + color, []):
                self._send(f"play {color} {_coord(point, size)}")
        nodes = root.main_line()[1:]
        before = None  # winrate of the side about to move
        if nodes:
            found = self._analyze(nodes[0].move[0])
            before = found[2] if found else None
        def place(setups: list) -> None:
            """Stones set in the middle of the game, as far as GTP can."""
            for props in setups:
                for color in ("B", "W"):
                    for point in props.get("A" + color, []):
                        self.engine.send(f"play {color} {_coord(point, size)}")

        for number, node in enumerate(nodes, start=1):
            color, point = node.move
            place(node.before)
            self._send(f"play {color} {_coord(point, size)}")
            place(node.after)
            found = self._analyze("W" if color == "B" else "B")
            if found:
                move, visits, winrate, score = found
                note = ""
                if before is not None:
                    drop = before - (100.0 - winrate)
                    quality = self.classify(drop)
                    if quality:
                        note = f" [{quality}, -{drop:.1f}%]"
                extra = f", scoreLead {score}" if score else ""
                line = f"{self.commands[0]}: {move} winrate {winrate:.1f}% visits {visits}{extra}{note}"
                kept = _OLD_LINE_RE.sub("", node.comment).strip()
                node.comment = "\n".join(filter(None, [kept, line]))
                judged = any(prop in node.props for prop in sgf_tree.JUDGEMENTS)
                if note.startswith((" [Mistake", " [Blunder")) and not judged:
                    node.props["BM"] = ["1"]
            before = found[2] if found else None
            progress(number, len(nodes))
        return len(nodes)


def run(files: list[str], reviewer: Reviewer, overwrite: bool, out=print) -> int:
    """Review each file; returns the number of files that failed."""
    failed = 0
    for path in files:
        try:
            text, encoding = sgf_tree.read(path)
            root = sgf_tree.parse(text)
            game = root.props.get("GM", ["1"])[0].strip()
            if game not in ("", "1"):
                raise ValueError(f"not a Go game (GM[{game}])")
            if root.damaged:
                if overwrite:
                    raise ValueError(
                        f"the file is damaged at line {root.damaged} - not overwritten, "
                        "or the rest of it would be lost"
                    )
                out(f"  {path}: damaged at line {root.damaged}, only the part before it is reviewed")

            def progress(done: int, total: int) -> None:
                if done % 20 == 0 or done == total:
                    out(f"  {path}: {done}/{total} moves")

            moves = reviewer.review(root, progress)
            if encoding == "utf-8":
                root.props["CA"] = ["UTF-8"]
            stem, extension = os.path.splitext(path)
            target = path if overwrite else f"{stem}_review{extension or '.sgf'}"
            # In the file's own charset, with further games as they were.
            result = sgf_tree.serialize(root) + (root.rest + "\n" if root.rest else "")
            data = result.encode(encoding)  # before the file is touched
            with open(target, "wb") as f:
                f.write(data)
            if root.rest.startswith("("):
                out(f"  {path}: only the first game is reviewed, the others are kept unchanged")
            out(f"{path}: {moves} moves reviewed -> {target}")
        except (OSError, ValueError, IndexError, EngineError) as exc:
            failed += 1
            out(f"{path}: failed - {exc}")
            if not reviewer.engine.is_alive():
                break
    return failed
