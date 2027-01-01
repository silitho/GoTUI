#!/usr/bin/env python3
"""fake_katago.py that misbehaves on demand, for the tests.

--reject PREFIX  answer commands starting with it with an error
--die PREFIX     exit on such a command
--slow SECONDS   think that long about every 'genmove'
"""
import os
import sys
import time

import fake_katago

args = sys.argv[1:]


def values(name: str) -> list[str]:
    return [args[i + 1] for i, word in enumerate(args) if word == name]


reject, die = values("--reject"), values("--die")
slow = float((values("--slow") or ["0"])[0])
handle_normally = fake_katago.handle


def handle(line: str) -> str | None:
    command = line.strip()
    if any(command.startswith(prefix) for prefix in die):
        os._exit(3)
    if any(command.startswith(prefix) for prefix in reject):
        return "? rejected"
    if command.startswith("genmove"):
        time.sleep(slow)
    return handle_normally(line)


fake_katago.handle = handle
fake_katago.main()
