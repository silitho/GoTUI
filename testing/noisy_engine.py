#!/usr/bin/env python3
"""A talkative engine: 5 KB on stderr per command. With the argument
"die-on-showboard" it exits at 'showboard' instead, if --die-marker's file
exists (so that only a later, second instance can be made to die)."""
import os
import sys

die_marker = sys.argv[1] if len(sys.argv) > 1 else ""
dies = bool(die_marker) and os.path.exists(die_marker)

for line in sys.stdin:
    words = line.split()
    if not words:
        continue
    if words[0] == "quit":
        break
    if words[0] == "showboard" and dies:
        sys.stderr.write("out of [memory]\n")
        sys.exit(3)
    if die_marker:
        open(die_marker, "a").close()
    else:
        for i in range(50):
            sys.stderr.write(f"noise {i:03d} " + "x" * 90 + "\n")
        sys.stderr.flush()
    answer = {"genmove": "pass", "showboard": "[/] board"}.get(words[0], "")
    print(f"= {answer}\n", flush=True)
