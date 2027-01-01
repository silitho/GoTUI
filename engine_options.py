"""--rules and --level: what GoTUI has to tell each kind of engine.

KataGo takes both over GTP, GNU Go takes the level over GTP and the rules on
its command line, Pachi takes the strength on its command line only.
"""
from __future__ import annotations

import json
import os
import re

from gtp_engine import GTPEngine

_RANK_RE = re.compile(r"(\d{1,2})([kd])")


def parse_rank(rank: str) -> int | None:
    """"10k" -> 10, "1d" -> 0, "2d" -> -1 (kyu steps, weaker is larger), or
    None for anything outside 30k to 9d."""
    match = _RANK_RE.fullmatch(rank.strip().lower())
    if not match:
        return None
    number = int(match.group(1))
    if match.group(2) == "k":
        return number if 1 <= number <= 30 else None
    return 1 - number if 1 <= number <= 9 else None


def _is(path: str, name: str) -> bool:
    return name in os.path.basename(path).lower()


def start_args(path: str, args: list[str], rules: str, level: str) -> list[str]:
    """`args` plus the command line options needed for `rules` and `level`."""
    args = list(args)
    if rules and _is(path, "gnugo"):
        args.append(f"--{rules}-rules")
    if level and _is(path, "pachi") and "-t" not in args:
        args = _pachi_strength(parse_rank(level)) + args
    return args


def _pachi_strength(rank: int) -> list[str]:
    """Rough fixed strength by playouts per move, from the figures in Pachi's
    README (5000 playouts: 3d with its neural network, 2k without)."""
    if rank <= -2:
        return ["-t", "=5000:15000"]
    if rank <= 0:
        return ["-t", "=2000"]
    playouts = max(50, int(5000 * 2 ** (-max(0, rank - 2) / 2.5)))
    return ["--nodcnn", "-t", f"={playouts}"]


def _gnugo_level(rank: int) -> int:
    """GNU Go plays about 8k-10k at its highest level (10)."""
    return max(1, min(10, 19 - rank))


def apply(engine: GTPEngine, rules: str, level: str) -> list[str]:
    """Send `rules` and `level` to a running engine and return the lines to
    show in the log."""
    if not rules and not level:
        return []

    def knows(command: str) -> bool:
        answer = engine.send(f"known_command {command}")
        return answer.ok and answer.text.strip().lower() == "true"

    messages = []
    if rules:
        if knows("kata-set-rules") and engine.send(f"kata-set-rules {rules}").ok:
            messages.append(f"[dim]Rules: {rules}.[/dim]")
        elif _is(engine.path, "gnugo"):
            messages.append(f"[dim]Rules: {rules}.[/dim]")
        else:
            messages.append(
                "[yellow]This engine can't be told the rules (only KataGo and GNU Go) "
                "- it plays by its own.[/yellow]"
            )
    if level:
        rank = parse_rank(level)
        if knows("kata-set-param"):
            messages.append(_katago_level(engine, level))
        elif _is(engine.path, "gnugo") and knows("level"):
            engine.send(f"level {_gnugo_level(rank)}")
            messages.append(f"[dim]Strength: GNU Go level {_gnugo_level(rank)} (roughly {level}).[/dim]")
        elif _is(engine.path, "pachi") and (
            "-t" in getattr(engine, "args", [])
            and engine.args[:len(_pachi_strength(rank))] != _pachi_strength(rank)
        ):
            messages.append(
                "[yellow]--level has no effect: the engine arguments set the strength "
                "themselves ('-t').[/yellow]"
            )
        elif _is(engine.path, "pachi"):
            messages.append(f"[dim]Strength: fewer or more playouts (roughly {level}).[/dim]")
        else:
            messages.append(
                "[yellow]Don't know how to set the strength of this engine - use "
                "--engine-args.[/yellow]"
            )
    return messages


def _katago_level(engine: GTPEngine, level: str) -> str:
    """Make KataGo imitate a human of rank `level`. Needs its human model."""
    answer = engine.send("kata-get-models")
    try:
        human = any(model.get("usesHumanSLProfile") for model in json.loads(answer.text))
    except (ValueError, AttributeError, TypeError):
        human = False
    if not human:
        return (
            "[yellow]KataGo needs its human model for --level: add "
            "'-human-model b18c384nbt-humanv0.bin.gz' to --engine-args. "
            "Playing at full strength.[/yellow]"
        )
    # The settings of KataGo's gtp_human5k_example.cfg that matter for this.
    for name, value in (
        ("humanSLProfile", f"rank_{level}"),
        ("humanSLChosenMoveProp", "1.0"),
        ("humanSLChosenMoveIgnorePass", "true"),
        ("humanSLChosenMovePiklLambda", "100000000"),
        ("maxVisits", "40"),
    ):
        result = engine.send(f"kata-set-param {name} {value}")
        if not result.ok:
            return f"[yellow]KataGo rejected {name}: {result.text}[/yellow]"
    return f"[dim]Strength: KataGo plays like a human {level}.[/dim]"
