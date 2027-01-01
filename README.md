# GoTUI (Textual + GTP)

*[Deutsche Version](./README_de.md)*

**Website:** <https://silitho.github.io/GoTUI/>

<p align="center"><img src="./docs/screenshot.png" width="600" alt="GoTUI in the terminal: a 13x13 game in review on the graphic board, with the game tree and its variations"></p>

**Version 1.64.3** — see [CHANGELOG.md](./docs/CHANGELOG.md) for changes.

A lightweight terminal UI for playing Go against any engine that speaks the
[Go Text Protocol (GTP)](https://www.lysator.liu.se/~gunnar/gtp/): Pachi,
GNU Go, KataGo, Leela Zero, ...

Similar in spirit to a UCI TUI for chess, except GTP is even simpler: a
plain line-based text protocol with no handshake. The app starts the engine
as a subprocess, plays out commands over stdin/stdout, and lets the engine
draw the board itself (`showboard`) — so captures and ko are left to the
engine. Only set-up positions, variations and counting with dead stones are
worked out by GoTUI itself.

All engine communication runs on a background thread; the UI (including
Ctrl+C to quit) always stays responsive, even if the engine doesn't
respond.

## Setup

You need a Go engine, for example Pachi or GNU Go (`brew install pachi` or `brew install gnu-go`).
GoTUI itself needs no Python: every [release](https://github.com/silitho/GoTUI/releases/latest) has the
finished program as a single file,
[`gotui-macos-arm64.tar.gz`](https://github.com/silitho/GoTUI/releases/latest/download/gotui-macos-arm64.tar.gz)
(Apple silicon) and [`gotui-linux-x86_64.tar.gz`](https://github.com/silitho/GoTUI/releases/latest/download/gotui-linux-x86_64.tar.gz).

Install it once as `gotui` (on Linux use the `linux-x86_64` names and leave out the `xattr` line):

```bash
tar -xzf gotui-macos-arm64.tar.gz
xattr -d com.apple.quarantine gotui-macos-arm64   # the program is not signed
sudo mkdir -p /usr/local/bin
sudo mv gotui-macos-arm64 /usr/local/bin/gotui
```

From then on you start it from any folder with just `gotui`:

```bash
gotui                                              # Pachi, the default engine
gotui --engine gnugo --engine-args "--mode gtp"    # GNU Go
gotui --board graphic --size 9                     # wooden board, 9x9
gotui --help                                       # all options
```

### Running from the sources

Instead of the finished program you can clone the repository and use `python app.py`
wherever this text says `gotui`:

```bash
# Python dependencies
pip install -r requirements.txt --break-system-packages   # or use a venv instead - see below
python app.py
```

See [Supported engines](#supported-engines) below for GNU Go, Pachi,
KataGo, and Leela Zero specifically - any other GTP-speaking engine
should work too, just untested by this project.

## Supported engines

Any engine that speaks GTP works with this app, but these four are the
ones it's actually been tested against:

- **[Pachi](https://github.com/pasky/pachi)** (the default, `--engine
  pachi`) - a classical Monte-Carlo tree-search engine, no GPU needed.
  `brew install pachi` on macOS, or build from source. Supports
  streaming analysis via `lz-analyze` (not `kata-analyze` - see
  [Analysis mode](#analysis-mode-katago--leela-zero)).
- **[GNU Go](https://www.gnu.org/software/gnugo/)** - a solid, classic
  engine, no neural network needed, good for a lightweight opponent or a
  sanity check. `brew install gnu-go` on macOS; needs `--engine-args
  "--mode gtp"` (see [Start](#start)). Does **not** support streaming
  analysis at all.
- **[KataGo](https://github.com/lightvector/KataGo)** - currently the
  strongest freely available engine, with excellent analysis support
  (`kata-analyze`, this app's default `--analyze-cmd`). Download a
  precompiled binary for your platform from KataGo's own [releases
  page](https://github.com/lightvector/KataGo/releases), plus a neural
  network from [katagotraining.org](https://katagotraining.org/) (a
  small/medium network is enough to get started - the largest ones need
  a capable GPU to run at a reasonable speed). Generate a config file
  once with `katago genconfig -model /path/to/model.bin.gz -output
  gtp.cfg`, then run with:
  ```bash
  gotui --engine katago --engine-args "gtp -model /path/to/model.bin.gz -config /path/to/gtp.cfg"
  ```
- **[Leela Zero](https://github.com/leela-zero/leela-zero)** - the
  open-source project KataGo built on; also supports streaming analysis
  (`--analyze-cmd lz-analyze`). `brew install leela-zero` on macOS, or
  build from source elsewhere. Needs a separately-downloaded network
  weights file (see the project's own README for current download
  links, since it's community-maintained and locations change over
  time) - the binary is usually called `leelaz`:
  ```bash
  gotui --engine leelaz --engine-args "--gtp -w /path/to/weights.txt"
  ```

## Using a virtual environment (recommended)

A virtual environment ("venv") gives this project its own isolated copy of
Python packages, separate from your system-wide Python. That means no
`--break-system-packages` flag, no risk of this project's dependencies
clashing with some other tool's, and an easy, clean way to remove
everything later (just delete the folder).

**Create one** (once, from inside the project folder):

```bash
python3 -m venv .venv
```

This creates a `.venv` folder holding an isolated Python + pip.

**Activate it** - do this once per terminal session, before installing
anything or running the app:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows (Command Prompt)
.venv\Scripts\activate.bat

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

Your prompt gets a `(.venv)` prefix once it's active - that's the
confirmation. From this point on, `python` and `pip` refer to the venv's
own copies, not the system ones.

**Install dependencies** (now no `--break-system-packages` needed, since a
venv isn't "externally managed"):

```bash
pip install -r requirements.txt
```

**Run the app** as usual, while still active:

```bash
python app.py --engine pachi
```

**Deactivate it** when you're done, to return your shell to the system Python:

```bash
deactivate
```

The `.venv` folder and everything installed into it persist on disk - you
only need to create it once. Every new terminal session, just `activate`
again before running the app; no need to reinstall anything unless you
change `requirements.txt`.

## Start

```bash
gotui --engine pachi --size 9 --komi 6.5 --color b
```

Options:

| Flag                | Default      | Meaning                                        |
|---------------------|--------------|---------------------------------------------------|
| `-h`, `--help`      | –            | print usage, parameters, and examples, then exit |
| `--version`         | –            | print the version number and exit                |
| `--config`          | ~/.gotui.json| JSON file providing defaults for the options below (any CLI flag overrides it; see [Config file](#config-file)) |
| `--profile`         | –            | use the named settings profile `~/.gotui/<name>.json` instead of the config file (see [Profiles](#profiles)) |
| `--engine`          | pachi        | engine binary name or path                       |
| `--engine-args`     | –            | extra CLI args for the engine, as ONE quoted string |
| `--engine2`         | –            | a SECOND engine to play White - enables spectator mode (see [Spectator mode](#spectator-mode-engine-vs-engine)) |
| `--engine2-args`    | –            | extra CLI args for the second engine               |
| `--size`            | 9            | board size                                       |
| `--komi`            | 6.5          | komi                                             |
| `--handicap`        | 0            | handicap stones for Black, via `fixed_handicap` (White moves first when set; see [Handicap](#handicap)) |
| `--genmove-timeout` | 0 (off)      | give up on a single `genmove` after N seconds instead of waiting forever (see [Recovering from a stuck engine](#recovering-from-a-stuck-engine)) |
| `--autoplay-auto-restart` | off    | if the engine fails (crash/timeout) during `autoplay`, restart it and keep the game going instead of stopping (see [Autoplay](#autoplay)) |
| `--color`           | b            | your color (`b` or `w`)                          |
| `--black-name`, `--white-name` | Black, White | player names in the SGF export |
| `--black-rank`, `--white-rank` | – | player ranks in the SGF export, e.g. `5k` |
| `--board`           | classic      | `classic` shows the engine's `showboard` text, `graphic` draws a wooden board with grid lines, round stones and the last move highlighted (coloured stone and red coordinates: 🔴 is Black, 🟠 is White) (understands GNU Go, Pachi, KataGo and Leela Zero; otherwise the text is shown). On the graphic board a mouse click on a point plays there |
| `--stats-file`      | `~/.gotui/stats.json` | results of finished games, for `stats`; `''` records nothing |
| `--batch-review`    | –            | analyze saved games without starting the app (see [Batch review](#batch-review)) |
| `--batch-overwrite` | off          | with `--batch-review`: change the files instead of writing copies |
| `--move-numbers`    | 0 (off)      | number this many of the latest moves on the board; uses the graphic board (runtime: `numbers`) |
| `--line-color`      | `#c8cea5`    | color of the frames, lines and title bar, a name (`green`) or a value (`#2e7d32`); the help panel stays orange. In the config file: `line_color` |
| `--rules`           | engine's own | `japanese` or `chinese` (KataGo and GNU Go; see [Rules and playing strength](#rules-and-playing-strength)) |
| `--level`           | full         | playing strength as a rank, `30k` to `9d` (see [Rules and playing strength](#rules-and-playing-strength)) |
| `--log-file`        | gotui.log    | file to append a plain-text copy of the whole log panel to (your input, GoTUI's own messages, and the raw GTP exchange - empty string = disabled) |
| `--main-time`       | 0 (off)      | main time per side, in seconds                   |
| `--time-system`     | japanese     | `japanese`, `canadian`, or `fischer` (see [Time control](#time-control)) |
| `--byoyomi-time`    | 0            | seconds per byoyomi period (japanese or canadian) |
| `--byoyomi-periods` | 0            | number of byoyomi periods per side (japanese only) |
| `--byoyomi-stones`  | 20           | moves per period (canadian only)                 |
| `--fischer-increment` | 0          | seconds added back to main time per move (fischer only) |
| `--analyze-cmd`     | kata-analyze | GTP streaming-analysis command (KataGo: `kata-analyze`, Leela Zero: `lz-analyze`) |
| `--analyze-interval`| 10           | analysis update interval in centiseconds (engine-side) |
| `--analyze-duration`| 3.0          | seconds an analysis runs before it's stopped and shown |
| `--live-graph`      | on           | show a live winrate bar/sparkline during analysis (`--no-live-graph` to disable; toggle at runtime with `livegraph`) |
| `--graph`           | off          | start with the whole-game winrate graph on, under the board (needs `--auto-analyze`; toggle at runtime with `graph`) |
| `--notify`          | off          | alert when it becomes your turn again: `off`, `bell`, `os`, or `both` (see [Turn notification](#turn-notification)) |
| `--low-time-stones` | 3            | alert (via `--notify`) once this few canadian stones remain |
| `--low-time-seconds` | 30          | alert (via `--notify`) once main time/last period drops this low |
| `--auto-analyze`    | off          | silently analyze and attach a winrate comment to every move in the SGF export (see [Automatic per-move analysis](#automatic-per-move-analysis)) |
| `--auto-analyze-duration` | 0.3    | seconds per automatic per-move analysis (shorter than `--analyze-duration` to stay responsive) |
| `--blunder-threshold`    | 20     | winrate points a move must cost (needs `--auto-analyze`) to be flagged as a Blunder |
| `--mistake-threshold`    | 10     | winrate points a move must cost to be flagged as a Mistake |
| `--inaccuracy-threshold` | 5      | winrate points a move must cost to be flagged as an Inaccuracy |
| `--autosave`        | off          | silently save the game to a fixed file after every move (see [Autosave](#autosave)) |
| `--autosave-file`   | autosave.sgf | path to write the autosave to |

Example for GNU Go instead of Pachi:

```bash
gotui --engine gnugo --engine-args "--mode gtp" --size 19 --komi 7.5
```

## In the browser and on a tablet

    pip install textual-serve
    python serve.py --host 192.168.0.10 --port 8000 -- --engine katago --board graphic

`--host` is the address of this computer in your network; everything after
`--` goes to `app.py`. Then open `http://192.168.0.10:8000`. On a tablet, swipe
a panel to scroll it or drag its scrollbar; a tap is a click. The on-screen keyboard
comes up when you tap the input line. Anyone who can
reach that address can play, so keep it to your own network.

## Usage

- Type a coordinate (e.g. `D4`) → plays your move, the engine replies automatically.
- `pass` → pass
- `undo` → undo the last exchange (your move + the engine's reply); also revokes a resignation
- `resign` [`b`/`w`] → resign; in spectator mode, specify which side (`resign b` / `resign w`) - there's no single "your side" when both are just engines playing each other
- `genmove` → play one move for whoever is currently to move (press again for the other side)
- `autoplay` → repeatedly genmove until the game ends or `break` stops it - the engine plays both sides in normal mode, both engines alternate in spectator mode (see [Autoplay](#autoplay))
- `break` → stop a running autoplay, after the current move finishes
- `analyze` → a short position analysis (see below; KataGo, Leela Zero and Pachi)
- `analyze on` / `analyze off` → keep analyzing until switched off (see [Continuous analysis](#continuous-analysis))
- `analyze avoid <points>` / `analyze allow <points>` → analyze without these next moves, or only these (KataGo; see [Restricting the analysis](#restricting-the-analysis))
- `hint` → name a good move for whoever is to move, without playing it (`reg_genmove`; with KataGo the best move of an analysis)
- `score` → estimated score right now, komi included (GNU Go and KataGo)
- `playfrom` → in [review mode](#review-mode): drop the moves after the one shown and play on from there; the whole old game is first saved to `game_<time>_playfrom.sgf`
- `numbers` [n|off] → number the last n moves on the board (default 5; `--move-numbers`); uses the graphic board
- `comment` [text|-] → show, write or delete the comment of the last move, or of the move shown in review
- `info` [field text|-] → show the game's info or change one field (`black`, `blackrank`, `white`, `whiterank`, `event`, `date`, `name`, `result`), e.g. `info event "Club night"`; `-` clears it. Ranks, name, event and date appear in the box above the log and are saved to SGF
- `draw` <shape> <points> → mark points of the shown position or remove marks (see [Marks and labels](#marks-and-labels))
- `setup` b|w|- <points> → set up stones before the first move (see [Setting up a position](#setting-up-a-position))
- a coordinate or `pass` in review mode → try that move as a new variation
- `promote` / `delete` → in review mode: make the shown line the game / delete the shown move
- `var` / `v` <n> → in review mode: follow variation n (see [SGF variations, comments and guessing](#sgf-variations-comments-and-guessing))
- `tree` → open or close the game tree left of the log (see [Game tree](#game-tree))
- `guess` <file> [b|w] → replay a game and guess each next move
- `compare` [auto] → both engines analyze the same position (see [Comparing two engines and tournaments](#comparing-two-engines-and-tournaments))
- `tournament` <n> → n games between the two engines
- `dead` [points|none|off] → count with the dead stones you mark (see [Counting with dead stones](#counting-with-dead-stones))
- `nextmistake` / `prevmistake` → in review mode, jump to the next or previous move the analysis found to be an inaccuracy, mistake or blunder
- `mark` good|bad|hotspot|- → mark the last (or reviewed) move (see [Marking moves](#marking-moves))
- `nextmark` / `prevmark` → in review mode, jump to the next or previous marked move
- `stats` [apply] → results against the engine and suggested handicap and komi (see [Statistics](#statistics))
- `territory` → toggle the estimated territory on the board (KataGo; see [Territory estimate](#territory-estimate))
- `autoanalyze` → toggle silent per-move analysis saved as SGF comments (see [Automatic per-move analysis](#automatic-per-move-analysis))
- `graph` → toggle the whole-game graph under the board (see [Winrate graph](#winrate-graph); needs `autoanalyze`) - stays on until toggled off again
- `graph winrate` / `graph score` → show the winrate or the score lead there (score: KataGo)
- `pv` [a-e] → the sequence the engine expects after a candidate (see [Principal variation](#principal-variation))
- `heat` → coloured fields instead of the candidate letters (see [Heatmap](#heatmap); KataGo, graphic board)
- `new` / `newgame` [9|13|19] → start a new game (board + clock reset, same engine session/settings); `new 19`, `n 13` or `n 9` picks the board size (other sizes: `set size`), komi and handicap stay; a size the engine can't play leaves the running game alone
- `restart` → restart the engine process (e.g. after it crashed, or even if it's genuinely stuck/hung), without quitting the app - works even while the app shows "busy", since it kills the process first, unconditionally
- `savesgf` / `export` [filename] → save the game so far as an SGF file (default: auto-timestamped)
- `loadsgf` / `import` <filename> → load an SGF file and replay it (resume a saved game or step through it)
- `autosave` → toggle saving the game to a fixed file after every move (see [Autosave](#autosave))
- `review` [n] → non-destructively enter review mode at move n (default: latest) - see [Review mode](#review-mode)
- `back` / `forward` [n] → step n plies back/forward while in review mode (default: 1)
- `bb` / `ff` (`first` / `last`) → in review mode: jump to the start / end of the shown line
- `find` <point|text> → in review mode: the next move on that point, or the next comment with that text
- `nextfork` / `nextcomment` → in review mode: jump to the next branch or comment
- `exitreview` → leave review mode, back to live play
- `/<gtp-command>` → send a raw GTP command straight to the engine, e.g.
  `/showboard`, `/final_score`, `/komi 7.5`, `/list_commands`

- `help` / `h` → show/hide the help panel below the play area. Board and log are
  always equally high; with the help open they are as high as the board needs and
  the help takes the rest of the window
- `clear` / `cls` → clear the log panel
- `set` <key> <value> → change a setting for the next game, e.g. `set size 19` (see [Config file](#config-file))
- `saveconfig` [filename] → save current settings as defaults for next launch
- `livegraph` → toggle the live winrate bar/sparkline shown during `analyze`
- `quit` / `q` → exit

Shorthands, each followed by `Enter`, exactly like the full word:

| Shorthand | Command | Shorthand | Command |
|---|---|---|---|
| `p` | `pass` | `aa` | `autoanalyze` |
| `u` | `undo` | `gr` | `graph` |
| `g` | `genmove` | `lg` | `livegraph` |
| `ap` | `autoplay` | `ex` | `savesgf` / `export` |
| `br` | `break` | `im` | `loadsgf` / `import` |
| `a` | `analyze` | `as` | `autosave` |
| `n` | `new` | `rv` | `review` |
| `c` | `clear` | `b` / `f` | `back` / `forward` |
| `h` | `help` | `er` | `exitreview` |
| `q` | `quit` | `sc` | `saveconfig` |
| `te` | `territory` | `ht` | `hint` |
| `so` | `score` | `pf` | `playfrom` |
| `mn` | `numbers` | `cm` | `comment` |
| `gu` | `guess` | `cp` | `compare` |
| `to` | `tournament` | `dd` | `dead` |
| `nm` | `nextmistake` | `pm` | `prevmistake` |
| `st` | `stats` | `tr` | `tree` |
| `fd` | `find` | `nf` / `nc` | `nextfork` / `nextcomment` |
| `mk` | `mark` | `nk` / `pk` | `nextmark` / `prevmark` |
| `su` | `setup` | `pr` / `del` | `promote` / `delete` |
| `v` | `var` | `bb` / `ff` | start / end in review |

`resign` and `restart` deliberately have none.

They type visibly into the input field like any other text. The app only
decides what you meant once you press `Enter`: a shorthand fires when the
field contains exactly that (plus its argument, after a space, as in `rv 12`),
while a coordinate like `g16` or a word like `pass` is handled normally. Mind
the space: `b3` or `f3` is a move, not "back 3".

`Ctrl+C` quits immediately, even if the engine isn't responding. The
Footer bar at the bottom of the screen deliberately only shows "Quit" -
everything else lives in the help panel (`h`).

**Earlier input:** `Up`/`Down` step through what you entered before, as in a
shell.

**Scrolling the log:** `PageUp`/`PageDown` scroll the log panel directly
from the input field (no Tab needed) - handy since clicking the scrollbar
itself is unreliable in many terminal emulators. To jump all the way to
the top/bottom: Tab until the log panel is focused, then `Home`/`End`.
A click on a panel leaves the keyboard with the input field, and whatever you
type while the log has it goes to the input field too.

## Time control

Off by default (unlimited thinking time, as before). Enable it with
`--main-time`, then pick a style with `--time-system`:

```bash
# Japanese byoyomi (default): 10 minutes main + 3x30s periods
gotui --engine pachi --main-time 600 --byoyomi-time 30 --byoyomi-periods 3

# Canadian byoyomi: 20 minutes main + 25 moves per 10-minute period
gotui --engine pachi --main-time 1200 --time-system canadian \
  --byoyomi-time 600 --byoyomi-stones 25

# Fischer increment: 20 minutes main + 15s added back after every move
gotui --engine pachi --main-time 1200 --time-system fischer \
  --fischer-increment 15
```

- **`japanese`** (default): one byoyomi period, reset fresh on every
  move. If a single move takes longer than the period, that period is
  burned; run out of periods and you're out of time.
- **`canadian`**: a *shared* time budget across `--byoyomi-stones` moves
  (e.g. 25 moves in 10 minutes) - only reset once all of them are
  completed within that budget. Run out of time before finishing them
  and you're out, regardless of how many stones you had left.
- **`fischer`**: no byoyomi at all - `--fischer-increment` seconds are
  added back to your main time after every move you actually complete in
  time. A move that itself exceeds your current main time still loses
  immediately (the increment rewards a *completed* move, not a
  forfeited one).

The clocks in the box above the log show whose turn it is (`*` marker),
their remaining budget in whichever style is active, and how long
they've been "thinking" (`+Ns`). The engine is told its remaining time
via `time_left` before every `genmove` (Canadian mode uses GTP's own
`byo_yomi_stones` parameter for this, which is exactly what it's for),
so it can budget its own thinking time too.

**Resource usage with long time controls:** the more time you give an
engine, the more CPU/RAM it'll use - for Monte-Carlo tree-search engines
like Pachi that's expected behavior (more time = more playouts = a bigger
search tree), not a TUI malfunction. For Pachi, you can cap this via
`--engine-args`:

```bash
gotui --engine pachi --engine-args "threads=4,max_tree_size=500" \
  --main-time 600 --byoyomi-time 30 --byoyomi-periods 3
```

`threads=N` limits the CPU cores used, `max_tree_size=N` caps the search
tree at N megabytes (instead of growing unbounded over the full thinking
time).

**Remaining limitations** (all three systems, not tournament-certified
down to the second, but should hold up fine for practice games):
- A move that overruns its budget is only detected for certain the
  moment it completes (deducted then); a background check once a second
  also proactively ends the game if someone's clearly blown *all*
  available time mid-think, without needing to wait for their move - but
  it can't know in advance exactly which second a Canadian period's
  cumulative budget across several moves will run out.
- `undo` simply restarts the running clock, without precisely
  reconstructing the time (or Canadian stone count) already spent on the
  undone moves.

## Analysis mode (KataGo / Leela Zero)

`analyze` (or the `a` key) sends a streaming analysis command
(`kata-analyze`/`lz-analyze`) to the engine, collects the running candidate
moves for `--analyze-duration` seconds, then deliberately interrupts the
analysis and shows the top moves with winrate/visits/score for whoever is
currently to move (not tied to your configured color - see
[Spectator mode](#spectator-mode-engine-vs-engine) for why that matters):

```bash
gotui --engine katago --engine-args "gtp -model /path/to/YOUR_MODEL.bin.gz -config /path/to/YOUR_CONFIG.cfg" \
  --analyze-cmd kata-analyze --analyze-duration 4
```

**Does not work** with GNU Go — it doesn't support this GTP extension
command at all. **Pachi does support analysis**, though - just under the
Leela Zero command name `lz-analyze`, not KataGo's `kata-analyze` (our
default). The app automatically tries both: if the configured one fails,
it falls back to the other, and remembers whichever one worked for the
rest of the session - so `analyze` should just work against Pachi out of
the box. Setting `--analyze-cmd lz-analyze` explicitly still saves the
one-time detection step, but shouldn't be necessary for correctness (see
below).

A previous version of this app could misidentify a perfectly working
`lz-analyze`/`kata-analyze` stream as "unsupported" and time out, even
when talking to a real engine correctly implementing the command - this
was a bug in this app's own response parsing (fixed in 1.19.0), not
something engine-specific to work around. If you're on an older copy and
see `analysis failed: timed out reading the engine's response` even with
`--analyze-cmd lz-analyze` set explicitly, update both `app.py` and
`gtp_engine.py`.

**If the engine crashes during analysis** (happens with some engines/
configurations): the error message in the log includes the engine's
stderr output for diagnosis, the game is marked over immediately (rather
than waiting for your next move to discover the engine is gone), and the
app tells you to `restart` - which starts a fresh engine process without
quitting the app. The game so far is replayed into it; the clocks start
fresh.

One specific case observed with a particular Pachi build ("Pachi 12.90
(Jowa)" with an embedded external KataGo engine): a crash with `Tree
memory full, reallocating (200 -> 400 Mb)` in the stderr. A larger
`max_tree_size` does **not** fix this - Pachi's own source comments
confirm it only caps the eventual total tree size, not intermediate
reallocation events while growing toward it, so the same reallocation
(and the same crash) happens regardless of how high it's set. Dropping
to a single search thread reduces how often this happens, pointing to a
genuine concurrency bug in that engine build's tree reallocation - but
does **not** eliminate it entirely: one report showed it recurring
repeatedly even with `threads=1`, during plain `genmove` calls with a
large time budget (600s main time), not only during `analyze`/pondering
as first suspected - the tree just needs to grow large enough,
regardless of what triggered the growth.

```bash
gotui --engine pachi --engine-args "threads=1,max_tree_size=800" \
  --main-time 60 --byoyomi-time 15 --byoyomi-periods 1 --genmove-timeout 90
```

A **much smaller time budget** (alongside `threads=1`) is the more
reliable mitigation than `threads=1` alone: less time means a smaller
tree per move, which is what actually seems to matter for triggering
this bug, not just thread count. Pair it with `--genmove-timeout` as a
safety net regardless, so a runaway search gets forcibly ended rather
than the app waiting indefinitely. If the crash stops happening with a
much smaller budget, that confirms tree size (driven by available
thinking time) as the trigger. If you'd rather keep a large time budget
and full multi-threaded strength, consider skipping `analyze` with this
engine build entirely, or using a separate, real KataGo for analysis
instead (see [Spectator mode](#spectator-mode-engine-vs-engine)) - though
note this only removes analyze's contribution, not genmove's own risk
at large time budgets.

**Live winrate graph:** while analysis runs, a line under the board updates
in real time with the current top move, a filled progress bar, the
winrate percentage, visit count, and a sparkline (▁▂▃▄▅▆▇█) of recent
values - instead of only the final numbers once analysis stops. Turn it
off with `--no-live-graph`, or toggle it anytime with the `livegraph`
command. The sparkline auto-scales to whatever range of values actually
occurred (not a fixed 0-100%), so it stays sensitive to realistic small
fluctuations (typically just a few percentage points) instead of
flattening them out.

### Continuous analysis

`analyze on` (or `a on`) keeps the engine searching until `analyze off`. One
line under the board shows the best moves with winrate and score, and on the
graphic board the letters (or the [heatmap](#heatmap)) follow along. Every
command you type interrupts the search, which starts again afterwards, so it
goes on after each move. It pauses in review mode and while guessing, and
writes nothing into the log.

### Principal variation

The table of `analyze` shows under each candidate the sequence the engine
expects after it. `pv a` (or `b` ... `e`) numbers that sequence on the graphic
board, in the colours of the players, until `pv` or the next move removes it.
With `--board classic` the board stays as it is and the sequence is in the log.
It needs KataGo or Leela Zero.

### Restricting the analysis

With KataGo you can narrow down which **next move** the analysis looks at:

```
a avoid D4 Q16       what else is there besides these two?
a allow A1:E5        only moves in this rectangle
a allow C3 G7:H8     points and rectangles can be mixed
```

Points are separated by spaces or commas; `X:Y` is the rectangle between two
corners. This uses `kata-analyze`'s `avoid`/`allow`; other engines get a
message saying they can't do it. The automatic per-move analysis is never
restricted.

### Territory estimate

`territory` (or `te`) shows who is likely to end up with which point, and
updates after every move until you switch it off. A large square is a point
that clearly belongs to that colour, a small one leans that way, and `✕` marks
a stone expected to be dead. It needs KataGo (`ownership` of `kata-analyze`)
and always draws the graphic board while it is on, even with `--board classic`.
It is an estimate from a short search (`--auto-analyze-duration`), not the
final score.

### Heatmap

With `heat` on, `analyze` marks up to eight candidates on the graphic board
with coloured fields instead of the letters A to E: `★` is the best move, the
digit is the number of points a move loses against it (`+` for ten or more),
and the colour runs from green to red. The table in the log carries the same
marks; with `--board classic` they are only there. It needs an engine that reports the score (KataGo); `heat` again brings
the letters back.

## Automatic per-move analysis

`analyze` is manual - you ask, you get one snapshot. `--auto-analyze` (or
the `autoanalyze` command) instead runs a short analysis silently after
*every* move (yours and the engine's, in any mode including spectator)
and attaches it as a comment to that move in the SGF export:

```bash
gotui --engine pachi --auto-analyze --auto-analyze-duration 2
```

An engine without an analysis command (GNU Go, for example) is reported
once in the log; `autoanalyze` and `graph` then have no data.

Nothing else shows on screen while this runs - no extra log line, no
live bar - it just happens in the background between moves (except a
notably costly move, see below). Open the resulting SGF in any Go
client that shows comments (Sabaki, GoGui, ...) and you get the
engine's evaluation trend for the whole game, not just whatever moment
you happened to press `analyze` at. `--auto-analyze-duration` (default
0.3s) is deliberately shorter than the interactive `--analyze-duration`
default, so playing doesn't feel sluggish with this on.

If the engine doesn't support streaming analysis at all, or it fails for
any reason, this silently does nothing for that move rather than
disrupting play or ending the game - it's a nicety, not a core action.

**Move-quality flagging:** with `auto_analyze` on, every move is
compared against the one before it and flagged if it cost its own
side's winrate too much - inspired by KaTrain, one of its most-requested
features:

```
Blunder: White's Q4 cost 70.0% winrate.
```

- **Blunder** (default: 20+ percentage points lost), **Mistake** (10+),
  **Inaccuracy** (5+) - configurable via `--blunder-threshold`,
  `--mistake-threshold`, `--inaccuracy-threshold` (also settable at
  runtime, e.g. `set blunder-threshold 15`). Moves under all three
  thresholds aren't flagged at all - this calls out what actually cost
  something, not a grade for every single move.
- The tag is also appended to that move's SGF comment, so a saved game
  shows exactly where things went wrong when reviewed later, not just a
  bare winrate number.
- Skipped for the first move (nothing to compare against yet) and for
  any move whose predecessor has no data (e.g. `auto_analyze` was only
  just turned on mid-game) - never guessed or interpolated.

## The game's data

The box above the log shows who plays Black and White (engines by the name
of their program, or `--black-name`/`--white-name`), the stones each side
has captured, board size, komi, the clocks and the settings (rules, level,
handicap, auto-analyze, graph, autosave, and notify when it is on). Beside
each player it says whose turn it is (`to move`) and who has `passed`; when the
game is over, who `WINS` (with the margin) and how the other side lost
(`resigned`, `lost on time`, `forfeit`), or `draw`. A loaded or reviewed game
shows the result stored in its file. In a small window the box scrolls, so that the
log keeps its room. A
bar on top carries GoTUI's version and the time of day. GoTUI counts the captures itself and leaves the engine's own capture
lines out of the board, as well as the status lines and move digits KataGo
adds. The terminal window (or tab) is titled after the game: `KataGo · 13×13
· graphic`, or `GNU Go vs KataGo · 13×13 · classic` for two engines.

## Winrate graph

Once `auto_analyze` has collected some history, `graph` toggles a
whole-game winrate chart on, shown under the board - inspired by
Lizzie/LizGoban's signature chart. Unlike `livegraph` (which only matters
during an active `analyze`), this stays on and keeps updating as the game
continues, until `graph` is typed again to turn it off:

```
Winrate Black · 4 moves analyzed · now 62.0%
100%
     ⣀⠤
 50% ⠉┄
  0%
     1 4
```

The chart is five rows high, from 0% to 100%, with two moves per character.
When a game is longer than the board panel is wide, neighbouring moves are
averaged, so the whole game always stays visible. If there is no room under
the board (a small window, a 19x19 graphic board, or the help open), the
graph becomes a single sparkline in the box above the log.

Start with it already on via `--graph` (combine with `--auto-analyze` -
otherwise there's nothing to show until you turn that on too):

```bash
gotui --engine pachi --auto-analyze --graph
```

Always shown from **Black's perspective** - the winrate `auto_analyze`
actually records is for whoever is about to move *next*, which
alternates side every single move, so charting it as-is would flip
between two unrelated scales each step instead of showing one
consistent trend. (The one-line sparkline in the box scales to the range
that occurred, so small swings stay visible there too.)

Needs `auto_analyze` to have been on for at least part of the game to
have anything to show - moves it wasn't running for are simply skipped,
not guessed at; turning `graph` on before that just shows a "no data
yet" placeholder until the next auto-analyzed move arrives. Also works
during [review mode](#review-mode) (it's read-only, like the other
settings commands there).

`graph score` shows the score lead instead, and `graph winrate` goes back;
only one of the two is shown. The middle row is an even game, the top Black
ahead, and the scale (5, 10, 20, 50 ... points) follows the widest lead of
the game. It needs an engine that reports the score (KataGo).

## Autosave

`--autosave` (or the `autosave` command) silently writes the game to a
fixed file after every move - independent of the manual
`savesgf`/`export` - so a crash of the app or the engine mid-game costs
you nothing:

```bash
gotui --engine pachi --autosave --autosave-file my_ongoing_game.sgf
```

The file (default `autosave.sgf`) is overwritten each time, always
holding the latest position - including the final result if the game
ends via resignation or a double pass. A save failure is logged (a
safety net that silently stopped working would be worth knowing about);
a successful save isn't (that would spam the log after every move).

## SGF export

The played game (moves, passes, and the result on resign or
`final_score`) is tracked automatically. Save it anytime with:

```
savesgf
savesgf my_game.sgf
export
```

Without a filename, it's saved as an auto-timestamped
`game_YYYYMMDD_HHMMSS.sgf` in the current directory. The file includes
board size, komi, player labels, handicap stones, and the result
(`RE[...]`) when known - standard SGF, openable in any Go client (Sabaki,
GoGui, ...).

## SGF import

Load a previously saved game (from this app or elsewhere) and replay it
against the engine, to resume it or step through it move by move:

```
loadsgf my_game.sgf
import my_game.sgf
```

If the file's board size differs from the current session, the board
switches size to match. The main line is replayed; variations and comments are kept (see
[SGF variations, comments and guessing](#sgf-variations-comments-and-guessing)).
After loading, it's whoever's turn it naturally is - press `g` to let the
engine continue, or type your own move.

## Setting up a position

`loadsgf` loads files with set-up stones (`AB`, `AW`, `PL`), such as Go problems
(tsumego); after that `rv 0` shows the start position. Stones set up in the
middle of a game are not shown on the board, and GoTUI says so when it loads
such a file; `savesgf` keeps them. A damaged file is loaded up to the damage,
with a warning.

Before the first move you can build a position yourself:

```
setup b C3 D3 E3      black stones (commas work too)
setup w C2 D2         white stones
setup - E3            remove stones
setup to w            White moves first
setup                 show the stones
setup clear           empty board
savesgf problem.sgf   save the position, with or without moves
```

A stone or group without a liberty is refused. Handicap stones become ordinary
set-up stones once you edit them. The engine does not move by itself after
`setup`; type `genmove` (`g`) if it is its turn. Games from set-up positions
don't count in `stats`.

## Marks and labels

`draw` marks points of the shown position, in the running game and in review
mode. The marks are read from and saved to SGF (`TR`, `SQ`, `CR`, `MA`, `LB`).

```
draw triangle D4 F3   △ (short: tr); also square/sq □, circle/cr ○, cross/x ✕
draw letter K10       the next free letter (A, B, C ...)
draw number J17       the next free number (1, 2, 3 ...)
draw text K10 ko      your own label (the board shows two characters)
draw clear D4         remove the mark on D4
draw clear            remove all marks of this position
draw                  list the marks
```

A point has one mark; drawing again replaces it. The graphic board
(`--board graphic`) draws them, and a marked stone becomes a square block in its
colour. The classic board is the engine's own text, so there the marks are
listed in the log. Lines and arrows are kept in the file but not shown.

## Review mode

Step back and forth through the game's move history to look at any
earlier position - without touching the live game at all:

```
review
back
back 3
forward
exitreview
```

- `review [n]` - enter review mode at move `n` (default: the latest
  move played so far).
- `back [n]` / `forward [n]` - step `n` plies back/forward (default: 1).
- `bb` / `ff` - jump to the start / end of the shown line (a variation picked with `var` stays selected). `first` / `last` do the same.
- `find <point>` / `find <text>` - jump to the next move on that point, or the next comment containing the text (case does not matter). All variations are searched and the search wraps around; `find` alone repeats it.
- `nextfork` / `nextcomment` - jump forward to the next move with several continuations, or with a comment.
- `exitreview` - leave review mode, back to live play exactly where you
  left it.

This uses a completely separate, throwaway engine instance just for
review - the live game's own engine and state are never touched, since
this app never reimplements Go rules itself and always defers to an
actual engine's `showboard`. Each navigation step rebuilds that
throwaway engine's position from scratch (clear + replay), which stays
correct regardless of how many plies you skip or which direction you go.
If a move has an `auto_analyze` comment attached, it's shown alongside
the board when you land on it.

While reviewing, normal gameplay commands (playing a move, `pass`,
`undo`, `genmove`, `analyze`, ...) are blocked with a reminder to
`exitreview` first. To try another line, type coordinates (see
[Editing variations](#editing-variations)). Settings, `help`, and `clear` still
work normally. The clock stands still until you leave review mode.

## Handicap

```bash
gotui --engine pachi --handicap 4 --komi 0.5 --color w
```

Places N fixed handicap stones for Black via the engine's own
`fixed_handicap` GTP command at game start (and again on `new`/`restart`),
and correctly sets White to move first afterward, since Black already got
the compensation stones. Traditionally handicap games use a much smaller
komi (often 0.5) - `--komi` isn't adjusted automatically, so set it
yourself as shown above. Handicap stones are recorded in SGF export
(`HA[N]`/`AB[...]`) and round-trip correctly through `loadsgf`.

## Recovering from a stuck engine

`restart` (see above) kills and re-launches the engine process, and works
even while the app shows "busy" - so it's almost always the fastest way
to recover, faster than Ctrl+C-ing the whole app. But you first have to
*notice* it's stuck, which for a single very long think isn't always
obvious (a strong engine with a large time budget can legitimately take
minutes).

If you'd rather the app give up automatically, set a hard ceiling per
move:

```bash
gotui --engine pachi --main-time 600 --byoyomi-time 30 --byoyomi-periods 3 \
  --genmove-timeout 700
```

(Set it a bit above your actual time budget - here 600s main + 3×30s
byoyomi = up to ~690s - so it only fires when something is genuinely
wrong, not on a legitimately long last-period think.) Some engines have
been observed to occasionally think far past their own configured time
budget, or hang outright - independent of anything this app sends them.
Once the timeout fires, the game ends and the app tells you to `restart`:
after a timeout, the old process's eventual (very late) response could
still arrive and confuse the *next* read, so the connection is treated as
compromised rather than silently continued.

Also settable at runtime (`set genmove-timeout 700`, takes effect
immediately) and persisted via `saveconfig`.

`restart` replays the game so far into the freshly restarted process by
default, rather than starting over - a crash or timeout shouldn't cost
the whole game. If you'd rather start fresh instead (e.g. you suspect
the crash is tied to this exact position), that's the one thing `restart`
doesn't expose a flag for from the input line - use `new`/`newgame`
after `restart` if you want a clean board instead of the replayed one.

## Config file

Instead of retyping the same CLI flags every launch, put your defaults in
a JSON file (default path: `~/.gotui.json`, or `--config <path>` for a
different one). Comments are allowed (`//` line comments are stripped
before parsing, since plain JSON has no comment syntax of its own):

```json
{
  // engine and its arguments
  "engine": "pachi",
  "engine_args": "threads=4,max_tree_size=500",
  "size": 19,
  "komi": 6.5,
  "main_time": 600,
  "byoyomi_time": 30,
  "byoyomi_periods": 3
}
```

A fully annotated template covering every setting is bundled as
[`gotui.example.json`](./gotui.example.json) - copy it to `~/.gotui.json`
and edit it to taste:

```bash
cp gotui.example.json ~/.gotui.json
```

With everything in the config file, launching becomes just:

```bash
gotui
```

- no flags needed at all, unless you want to override something for one
particular run.

Any key you omit falls back to the built-in default; any CLI flag you
*do* pass always overrides the config file for that one run. The keys
match the long-form flag names with dashes replaced by underscores (e.g.
`--byoyomi-time` → `byoyomi_time`).

Two in-app commands manage this without hand-editing JSON:
- `set <key> <value>` changes a setting in this session (e.g. `set size 19`,
  `set komi 0.5`, `set main-time 600`, `set notify bell`). `size`, `komi`,
  `handicap` and the time control apply to the next game (`new`); the running game and its SGF
  stay as they are, also across a `restart`.
- `saveconfig [filename]` writes the current session's settings to the
  config file (default path, or the filename you give), so they become
  the defaults next time you launch without matching CLI flags. This
  overwrites the file without preserving comments, so keep a copy of
  `gotui.example.json` around if you want its annotations back later.

`--engine2`/`--engine2-args` (spectator mode) are deliberately **not**
saved this way, so a one-off spectator session never silently becomes
your default the next time you just want to play yourself. If you write
`engine2` and `engine2_args` into the file by hand, they are used and kept.
GoTUI warns about settings it doesn't know.

## Profiles

To switch between whole setups ("quick Pachi game", "strong KataGo"), save
each one as a named profile and pick it at launch:

```bash
# in the running app
saveconfig --profile katago19
# later
gotui --profile katago19
```

A profile is an ordinary config file at `~/.gotui/<name>.json`, so you can
also edit it by hand. It is used *instead of* `~/.gotui.json`, CLI flags
still override it, and `saveconfig` without a name writes back to the
profile you started with. `--profile` and `--config` exclude each other.

## Turn notification

With a long time control, an engine can legitimately think for minutes -
easy to lose track of while doing something else. Get alerted the moment
it's your turn again:

```bash
gotui --engine pachi --main-time 600 --byoyomi-time 30 --byoyomi-periods 3 --notify bell
```

`--notify` accepts:
- `off` (default) - no alert
- `bell` - rings the terminal bell (works if your terminal has one
  enabled; some terminals mute it by default)
- `os` - a desktop notification (macOS via `osascript`, Linux via
  `notify-send`, Windows via a PowerShell balloon tip - each best-effort;
  if the relevant tool isn't available, nothing happens rather than
  crashing)
- `both` - both of the above

It fires exactly when the engine finishes its move and hands control
back to you - not when you use `g` to play your own stone, and not in
spectator mode (there's no real "your turn" there). Toggle it anytime
with `set notify <value>`, and persist your choice with `saveconfig`.

**Low-time warning:** the same `--notify` mechanism also fires
independently on a shrinking time budget, not just a turn change -
useful since a turn-only alert says nothing about how *close* you are to
running out:

```bash
gotui --engine pachi --main-time 600 --byoyomi-time 30 --byoyomi-periods 3 \
  --notify bell --low-time-seconds 60
```

- Japanese: fires once down to your last remaining byoyomi period.
- Canadian: fires once down to `--low-time-stones` (default 3) stones
  left in the current period.
- Fischer, and any time control without byoyomi (main time only): fires once
  main time drops to `--low-time-seconds` (default 30).

Fires once per low episode - if the clock leaves the low state again
(e.g. a Canadian period just reset with a fresh stone count), a later
low episode still alerts. Settable at runtime with `set low-time-stones
<n>` / `set low-time-seconds <n>`.

## Spectator mode (engine vs. engine)

Watch two *different* engines play each other instead of one engine
playing itself via `g`:

```bash
gotui --engine pachi --engine2 katago \
  --engine2-args "gtp -model /path/to/YOUR_MODEL.bin.gz -config /path/to/YOUR_CONFIG.cfg"
```

⚠️ Replace `/path/to/YOUR_MODEL.bin.gz` and `/path/to/YOUR_CONFIG.cfg`
with your actual, real files - these are placeholders, not filenames
that exist anywhere. Running the command with placeholder paths left in
will make KataGo exit immediately with an error (rejecting the bad
path) before the game can even start; the app detects this and tells
you clearly, but it's simpler to just substitute real paths up front.

`--engine` plays Black, `--engine2` plays White - two completely separate
processes. Press `g` to have whichever side is to move generate its next
move (press again for the other side, same as normal); you're the
referee rather than a player, though typing a coordinate yourself still
works if you want to override a move. Both engines are kept in sync
automatically (every setup/play/undo command is mirrored to both; each
one's own move is relayed to the other so their internal boards match),
and everything else - time control, handicap, analysis, SGF export/
import, `restart` on a crash - works the same as in a normal game, with
one exception: `resign` needs an explicit side (`resign b` / `resign
w`), since there's no single "your side" to resign as when both sides
are just engines playing each other. The box above the log shows both
engines' names.

## Autoplay

Instead of pressing `g` for every single move, `autoplay` keeps going on
its own:

```
> autoplay
Autoplay started - use 'break' to stop.
...
> break
Stopping autoplay after the current move finishes...
```

- **Normal mode**: the engine plays *both* sides continuously - handy to
  just watch it play out a whole game, or fast-forward past an opening
  you don't want to play by hand.
- **Spectator mode**: both engines keep alternating on their own,
  instead of needing `g` pressed for every ply.

Runs until the game ends on its own (resignation, double pass, time
forfeit), or until `break` stops it - which takes effect after
whichever move is currently in progress finishes, not instantly, since
interrupting an engine mid-think isn't safe. Turn notifications
(`--notify`) are suppressed while autoplay is running, since you're not
really "waiting for your turn" when autoplay is about to play it for
you too.

**If moves seem to get progressively slower**, autoplay shows the
actual time each `genmove` took right on its log line (e.g. "White plays
D6. (0.3s)"), so you can see directly whether that's really happening
and by how much - one known cause with Pachi specifically: its
`lz-analyze` command runs internally via the same mechanism as
pondering, so having `--auto-analyze` on at the same time means every
single move now triggers that, which can interact poorly with a
tree-reallocation issue in that engine (see [Analysis
mode](#analysis-mode-katago--leela-zero)) if it happens on every move in
rapid succession. Worth testing with `--auto-analyze` off if you hit this.

**Stress-testing engine stability:** `--autoplay-auto-restart` keeps
autoplay going through engine failures instead of stopping at the first
one - if `genmove` crashes or times out (see [Recovering from a stuck
engine](#recovering-from-a-stuck-engine)), the engine restarts (with the
game so far replayed into it, same as a manual `restart` - not a brand
new game) and autoplay resumes automatically, no manual `restart` +
`autoplay` needed after every single failure:

```bash
gotui --engine pachi --engine-args "threads=1,max_tree_size=800" \
  --genmove-timeout 30 --autoplay-auto-restart
```

The final "Autoplay stopped" message reports how many auto-restarts
happened along the way, for a quick failure-rate read at a glance - e.g.
run this unattended for a while, then `break`, and see whether it says
"0 auto-restarts" or "14 auto-restarts" over however many games that
covered. This never kicks in for a normal game end (resignation, double
pass, time forfeit) or a manual `break` - only a genuine engine failure.

## Testing without an installed engine

- `testing/mock_engine.py` — a toy engine (random, non-rule-conforming
  moves), enough to try out the normal game flow, time control, and
  handicap.
- `testing/mock_engine2.py` — an identical second copy, for trying out
  spectator mode (`--engine2`) without needing two real engines installed.
- `testing/fake_katago.py` — additionally implements a fake
  `kata-analyze`/`lz-analyze` (correct winrate format for each), for
  trying out analysis mode without a real KataGo/Leela Zero installed.

```bash
python app.py --engine python3 --engine-args "testing/mock_engine.py"
python app.py --engine python3 --engine-args "testing/fake_katago.py" --analyze-duration 2
python app.py --engine python3 --engine-args "testing/mock_engine.py" \
  --engine2 python3 --engine2-args "testing/mock_engine2.py"
```

## Rules and playing strength

`--rules japanese|chinese` sets the rules: KataGo is told over GTP, GNU Go on
its command line. Other engines keep their own rules, and komi is not changed
with them (set `--komi` as you like it). The rules also go into the SGF (`RU`).

`--level 10k` (30k to 9d) limits the playing strength:

- **KataGo** imitates a human of that rank. It needs KataGo's human model in
  `--engine-args`: `-human-model b18c384nbt-humanv0.bin.gz` (from KataGo's
  [v1.15.0 release](https://github.com/lightvector/KataGo/releases/tag/v1.15.0)).
- **GNU Go** gets `level 1..10`. Only a rough match: level 10 is about 9k.
- **Pachi** gets fewer playouts (`-t`, and `--nodcnn` below 2k). A rough
  estimate that has not been tried against a real Pachi.

Both can also be stored with `saveconfig`, for example in a profile.

## SGF variations, comments and guessing

`loadsgf` reads the whole game tree. It replays the main line; the other
variations, the comments and further properties (event, date, labels) are kept
and written again by `savesgf` and autosave. The game you play is always the
main line of the saved file.

In review mode, comments are shown with their moves. Where a game branches, the
continuations are listed and `var 2` follows the second one; `playfrom` then
plays on from there. `comment <text>` writes a comment on the last move (or the
move shown in review), `comment -` deletes it.

`guess pro_game.sgf` replays a game while you guess each next move and counts
your hits; `guess pro_game.sgf b` asks for Black's moves only. Your running
game is not touched; `exitreview` returns to it. It needs no rules knowledge
beyond what the engine shows on the board.

### Game tree

`tree` (`tr`) opens the game tree in a box left of the log, and closes it
again. It has one move per line along the line you are looking at. Where the game
branches, all continuations are listed and numbered as `var <n>` knows them; the
one the line follows is open (`▾`), the others are closed (`▸`) and open with
`var <n>` in review mode. This keeps large files such as a joseki dictionary
short and fast. The position on the board is
highlighted and followed while you step through, `✎` marks a comment, and the
box scrolls with the mouse wheel. If the window is too narrow for a third box,
the tree shares the side column and sits below the log until you close it. While guessing it stays
hidden.

In review mode the graphic board also shows these numbers on the points where
the continuations are played.

## Comparing two engines and tournaments

Both need spectator mode (`--engine2`).

`compare` lets both engines analyze the current position and lists their five
best moves side by side, plus Black's winrate as each engine saw it at the
positions compared so far. `compare auto` does that after every move (with
`--auto-analyze-duration`). Engines without analysis show "(no analysis)".

`tournament 10` plays ten games, the engines swapping colors after each, and
counts wins and losses. The first engine (`--engine`) scores all games. Board
size, komi, handicap and time control apply to every game, each is saved as
`game_<time>_tournament_<n>.sgf`, and a game without end is given up after
three moves per point. `break` stops after the current move.

## Counting with dead stones

After two passes the engine names the result. If you disagree about dead
stones, `dead` shows the board with the engine's dead stones marked `✕` and the
territory, and counts it. `dead D4` marks the group at D4 dead (or alive
again), `dead none` clears all marks, `dead off` hides them. A bare `dead` only
shows the count and leaves an existing result alone. After two passes your count
becomes the game's result (also in the SGF and the statistics) once you mark
stones (`dead <point>` or `dead none`), or at once if there is no result yet.
`dead off` brings the previous result back.

GoTUI counts itself here, by `--rules` or else by what the engine uses (GNU Go:
territory plus prisoners; most others: area). With `--rules chinese` White gets a point per handicap
stone; without `--rules`, KataGo's own setting decides (none, one per stone, or
one per stone but the first). Seki is not recognized: eyes in a seki are counted as territory.

### Editing variations

In review mode, type a coordinate (or `pass`) to play from the shown position.
A new move becomes a variation; a move that is already there is simply followed.
The color alternates, and occupied points and moves the engine rejects are
refused. `savesgf` writes all variations. Note that `b3` is a move, while `b 3`
steps back.

- `promote` (`pr`) makes the shown line the game and the main line of the file.
  The old game stays as a variation. As with `playfrom`, you go on from the end
  of this line after `exitreview`.
- `delete` (`del`) removes the shown move and everything after it; where that
  is more than one move, type it a second time. Moves of the
  running game can't be deleted; promote another line or use `playfrom`.


```bash
gotui --engine katago --engine-args "gtp -model MODEL.bin.gz -config CONFIG.cfg" \
  --analyze-duration 1 --batch-review game1.sgf game2.sgf
```

Analyzes every move of each file's main line with `--analyze-duration` seconds
and writes the same comments as `autoanalyze` (with Blunder/Mistake/Inaccuracy)
into `game1_review.sgf`, or into the file itself with `--batch-overwrite`.
Variations and existing comments are kept; comments of an earlier review are
replaced. The engine needs `kata-analyze` or `lz-analyze`.

## Learning from mistakes

On the graphic board `analyze` marks the best candidates (up to five) with the
letters A to E, matching the list in the log; they disappear with the next move.
With `autoanalyze` on, if your move is a blunder GoTUI offers, after the
engine's reply, to take it back with `undo`. In review mode `nextmistake` (`nm`)
and `prevmistake` (`pm`) jump between the marked moves.

## Marking moves

`mark good`, `mark bad` and `mark hotspot` judge the last move, or the one
shown in review. The game tree shows `!`, `?` or `★` behind it, and the SGF
file keeps them as `TE`, `BM` and `HO`, which other editors read too. A move
is good or bad, and can be a hotspot as well; `mark -` removes the marks,
`mark` alone shows them. In review mode `nextmark` (`nk`) and `prevmark`
(`pk`) jump between marked moves. With `autoanalyze` on (and in
`--batch-review`) mistakes and blunders get the `?` by themselves.

## Statistics

Every game against the engine that is played to its end (resignation, two
passes or time) is recorded in `~/.gotui/stats.json`. `stats` shows the tally,
the last five games and a suggestion for the next one; `stats apply` takes it
over. Spectator games and games in which the engine moved for you (`genmove`,
`autoplay`) don't count, nor do loaded games of other players. If you take moves back after the end with `undo` or
`playfrom`, the result is removed again.

The suggestion is for the same engine, level and board size: after three wins or
three losses in a row at the same handicap and komi it goes one step harder or
easier. The steps, seen from Black, are: more komi for White (7 points each),
6.5 komi, 0.5 komi, then two or more handicap stones.

## Tests

```bash
python -m unittest discover -s tests -t .
```

The tests run the app headless against the fake engines in `testing/`, so no
Go engine is needed. On GitHub the workflow "tests" runs them when started by hand.

## Project layout

```
GoTUI/
├── app.py                  the Textual app
├── gtp_engine.py            minimal GTP client
├── sgf_tree.py              SGF with variations
├── tree_view.py             the game tree panel (`tree`)
├── matches.py               compare and tournament
├── stats.py                 game statistics
├── scoring.py               counting with dead stones
├── editing.py               find, set up positions, edit variations
├── panels.py                info box, winrate graph
├── drag_scroll.py           drag a panel to scroll it (in the browser)
├── serve.py                 GoTUI in the browser, with touch
├── batch.py                 --batch-review
├── engine_options.py        --rules / --level per engine
├── board_view.py            graphic board view (--board graphic)
├── help.md                  in-app help panel content
├── gotui.example.json       annotated config file template
├── requirements.txt         the one Python dependency (textual)
├── .gitignore
├── docs/
│   └── CHANGELOG.md
├── tests/                   unit tests (python -m unittest)
└── testing/
    ├── mock_engine.py
    ├── mock_engine2.py
    ├── fake_katago.py
    └── noisy_engine.py
```

- `gtp_engine.py` — minimal GTP client (subprocess wrapper,
  request/response parsing, plus streaming-analysis support for
  kata-analyze/lz-analyze)
- `app.py` — the Textual app: board panel (shows `showboard`
  output), log panel, input line; engine I/O runs on a worker thread
- `help.md` — the in-app help panel's content (command reference),
  loaded at startup; edit this file to customize the help text without
  touching any code
- `testing/mock_engine.py` / `testing/mock_engine2.py` / `testing/fake_katago.py` — fake engines for testing without a real Go engine
- `docs/CHANGELOG.md` — change history by version, following the
  [Keep a Changelog](https://keepachangelog.com/) / [SemVer](https://semver.org/)
  convention (MAJOR.MINOR.PATCH)
- `requirements.txt` — the one Python dependency (`textual`)
- `gotui.example.json` — fully annotated config file template (see
  [Config file](#config-file)); copy to `~/.gotui.json` to use
- `.gitignore` — excludes `.venv/`, caches, runtime-generated logs/SGF
  exports/config, and editor/OS cruft from version control

**Important:** the Python files belong together (`app.py`, `gtp_engine.py`,
`board_view.py`, `engine_options.py`, `matches.py`, `sgf_tree.py`,
`tree_view.py`,
`scoring.py`, `batch.py`,
`stats.py`): update
them all at once, best with `git pull`. A mismatched `gtp_engine.py` is
reported at startup. `help.md` should be kept alongside `app.py` too, though
it's a soft dependency: if it's missing, the help panel just shows a short
fallback message instead of the full command reference, rather than crashing.

## Possible next steps (if wanted)

Gaps against [Sabaki](https://github.com/SabakiHQ/Sabaki) (compared with its
version 0.60.3 on 2026-12-29), none of them planned for certain:

- set up positions, and load setup stones (`AB`/`AW`) from SGF
- show and set SGF markup (marks, labels, lines)
- rate moves yourself and mark key positions
- create and edit variations in review mode
- search and jump commands in review mode
- show and edit the game information
- open SGF files with several games
- read SGF files in other encodings than UTF-8
- import NGF, GIB and UGF games
- copy SGF and board diagrams via the clipboard
- play a loaded game back automatically
- rotate or flip the board, choose the coordinate style
- correct single territory points when scoring

## License

Copyright (C) 2026 silitho

GoTUI is free software: you can redistribute it and/or modify it under the
terms of the GNU General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option) any later
version. It is distributed in the hope that it will be useful, but WITHOUT ANY
WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A
PARTICULAR PURPOSE. See [LICENSE](./LICENSE) for the full text.

The Go engines you connect are separate programs under their own licenses.
