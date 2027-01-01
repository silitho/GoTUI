# Changelog

All notable changes to this project are documented here. Versioning follows
[Semantic Versioning](https://semver.org/) (MAJOR.MINOR.PATCH).

## [1.64.3] - 2027-01-01

### Fixed
Findings of an OpenSpec review of GoTUI.

- SGF: stones set up in the middle of a game survive saving; a damaged file is
  reported and no longer overwritten by `--batch-overwrite`, which also keeps
  further games and the character set; other games than Go are rejected;
  `loadsgf` and `guess` use the file's handicap and check the board size first.
- Engines: a failed start, a timeout, a rejected command, a failed replay after
  `restart` and a move that arrives after time ran out no longer leave app and
  engine apart; `autoplay` gives up after three restarts in a row.
- Time control: Fischer without main time, Canadian time forfeit in main time
  and the low-time warning without byoyomi work.
- Configuration: invalid values are refused, unknown settings and unreadable
  files are reported, `//` inside strings is kept, `engine2` and `engine2_args`
  are read, and `saveconfig` quotes engine arguments.
- `undo`, `resign`, `promote`, `delete`, `setup`, `info result`, `comment -`,
  `compare`, `tournament`, `stats` and KataGo/Leela Zero winrates of `1`.
- `requirements.txt` lists `textual-serve` and `aiohttp`.

### Changed
- `delete` of more than one move takes a second `delete`.
- The clock stands still in review mode and while guessing.
- Loaded games of other players don't count in `stats`.

## [1.64.2] - 2027-01-01

### Fixed
- `dead <point>` as the first command starts from the stones the engine
  considers dead, like a bare `dead` does.

## [1.64.1] - 2027-01-01

### Fixed
- `dead`: every stone counted as dead gets its `✕`, also in neutral ground.
- `dead A²`, `numbers ²` and similar input no longer crash the app.
- `dead` without `--rules` gives White the handicap points KataGo's rules give
  (`whiteHandicapBonus`).

### Changed
- A bare `dead` no longer replaces an existing result; marking stones does, and
  `dead off` brings the previous one back.

## [1.64.0] - 2027-01-01

### Added
- `draw` marks points of the shown position (triangle, square, circle, cross,
  letter, number, own label) and `draw clear` removes them; SGF `TR`, `SQ`,
  `CR`, `MA`, `LB` are drawn on the graphic board and listed in the log with the
  classic one.

## [1.62.0] - 2027-01-01

### Added
- `info` lists the game's info (players, ranks, event, date, name, result),
  `info <field> <text|->` changes or clears it; it is saved to SGF.
- Ranks beside the players and the game's name, event and date in the box
  above the log.

## [1.61.0] - 2027-01-01

### Added
- In review mode a coordinate or `pass` adds that move as a new variation.
- `promote` (`pr`) makes the shown line the game, the old one stays as a
  variation; `delete` (`del`) removes the shown move and what follows it.

## [1.60.0] - 2027-01-01

### Added
- `loadsgf` loads set-up positions (`AB`, `AW`, `PL`), such as Go problems;
  review, guess, saving and `--batch-review` keep them.
- `setup b|w|- <points>` (`su`) sets up stones before the first move,
  `setup to b|w` says who starts, `setup clear` empties the board. `savesgf`
  writes the position, with or without moves.

### Changed
- Black stones in a file without `HA` count as a set-up position, not as
  handicap. Games from set-up positions don't count in `stats`.

## [1.59.0] - 2027-01-01

### Added
- In review mode `find <point|text>` (`fd`) jumps to the next move on a point or
  the next comment with a text, in all variations.
- `nextfork` (`nf`) and `nextcomment` (`nc`) jump to the next branch or comment,
  `first` / `last` are the long names of `bb` / `ff`.

## [1.58.4] - 2027-01-01

### Added
- In review mode `bb` jumps to the start and `ff` to the end of the shown line.

## [1.58.3] - 2027-01-01

### Added
- `v <n>` is the shorthand for `var <n>`: `v 2` follows the second variation.

## [1.58.2] - 2027-01-01

### Changed
- The game tree shows the line you are looking at instead of every line of the
  file. Where it branches, all continuations are listed; only the followed one
  is open (`▾`), `var <n>` opens another (`▸`). Nothing is indented any more.

### Fixed
- With a very large file (a joseki dictionary) the open tree made GoTUI hardly
  usable: every redraw took seconds, and live analysis blocked it.

## [1.58.1] - 2026-12-30

### Changed
- Frames, lines and title bar are light green (`#c8cea5`) instead of blue.
  `--line-color` / `"line_color"` still picks another color.
- Headings, bullets and rule in the help panel have this color too.

### Fixed
- The help panel's frame and scrollbar stay orange when clicked or under the
  mouse; they turned blue.

## [1.58.0] - 2026-12-30

### Added
- The box above the log says beside each player whose turn it is, who has
  passed and how the game ended: winner and margin, resigned, lost on time,
  forfeit or draw. The result of a loaded or reviewed game is shown too.

## [1.57.14] - 2026-12-30

### Fixed
- Swiping and dragging on a tablet work again (broken since 1.57.12).
- The scrollbar of the game tree below the log sits at the frame too.

## [1.57.13] - 2026-12-30

### Fixed
- All scrollbars sit right at their frame, like the one of the box above the
  log. Beside the log two columns stayed empty.

## [1.57.12] - 2026-12-30

### Fixed
- On an iPad the keyboard now comes up for a tap on the input line that
  already has the focus.

## [1.57.11] - 2026-12-30

### Changed
- All scrollbars are one column wide, like the one of the box above the log.

## [1.57.10] - 2026-12-30

### Fixed
- In the browser on a tablet, a tap on the input line brings the on-screen
  keyboard back after it was closed, although the line still had the focus.

## [1.57.9] - 2026-12-30

### Added
- `serve.py` starts GoTUI for the browser (textual-serve). On a tablet a
  finger swipe scrolls the panel under it and drags a scrollbar; dragging
  with the mouse does the same there.
- The tablet's on-screen keyboard only comes up for a tap on the input line.

## [1.57.8] - 2026-12-29

### Changed
- The box above the log scrolls in a small window instead of leaving the
  settings out or cutting them off.

## [1.57.7] - 2026-12-29

### Changed
- `new <size>` takes only 9, 13 and 19. Other sizes are still set with
  `set size` followed by `new`.

## [1.57.6] - 2026-12-29

### Fixed
- The scrollbars have the color of the frame around them (`--line-color`,
  orange in the help panel), slightly faded, instead of Textual's blue.
- In a window too narrow for a third box (a tablet held upright) the game
  tree no longer covers the log: it sits below it in the side column.

## [1.57.5] - 2026-12-29

### Fixed
- A click on the log or another panel no longer takes the keyboard from the
  input line. Characters typed while a panel has it (after `Tab`) go to the
  input line too; `q` no longer quits at once, type it and press `Enter`.
- After `loadsgf` of a game without player names the box shows "you" and the
  engine again, not "Black" and "White".
- The log wraps its text again when its width changes, so opening the tree no
  longer cuts lines off.

### Changed
- `analyze` writes its candidates as a short table (winrate, lead as `B+1.5`,
  visits) and shortens the expected sequences; `pv` still shows them whole.

## [1.57.4] - 2026-12-29

### Changed
- The graphic board draws the stones as emoji (⚫ ⚪). They no longer touch,
  and no grid line runs into them. The last stone is 🔴 for Black and 🟠 for
  White.

## [1.57.3] - 2026-12-29

### Added
- `--line-color` / `"line_color"`: the color of all frames, lines and the title
  bar, a name (`green`) or a value (`#2e7d32`). The help panel stays orange.

## [1.57.1] - 2026-12-29

### Added
- `new <size>` (`n 9`, `new 19`) starts a new game on that board size. Komi and
  handicap stay, and a later `new` keeps the size. A size outside 2 to 25, or
  one the engine rejects, leaves the running game alone.

## [1.57.0] - 2026-12-29

### Added
- `analyze` lists under each candidate the sequence the engine expects, and
  `pv a` ... `pv e` numbers it on the graphic board (`pv` removes it).
- `analyze on` / `analyze off`: the analysis runs until switched off and
  starts again after every move; board marks and a line under the board follow
  along. `gtp_engine.py` API version 6.
- `graph score`: the score lead over the whole game instead of the winrate
  (`graph winrate` switches back; one graph at a time). Needs `autoanalyze`
  and an engine that reports the score (KataGo).
- `heat`: on the graphic board `analyze` marks its candidates with coloured
  fields instead of the letters, ★ for the best move and the points lost
  for the others, from green to red (KataGo).

## [1.56.2] - 2026-12-29

### Fixed
- With `autoanalyze` on and an engine that can't analyze (GNU Go, for
  example), GoTUI now says so once, and the empty winrate graph names the
  reason. Before, it stayed silent.

## [1.56.1] - 2026-12-29

### Changed
- A blue bar on top of the info box shows GoTUI's version and the time.
- The box lists the settings: rules, level, handicap, auto-analyze, graph and
  autosave, plus notify when it is on. A small window leaves them out so the log keeps its room.

## [1.56.0] - 2026-12-29

### Added
- `tree` (`tr`): the game tree in a box left of the log, with the variations
  numbered as `var <n>` knows them and the shown position highlighted. In a
  narrow window it takes the log's place. Hidden while guessing.
- In review mode the graphic board numbers the continuations where the game
  branches.

## [1.55.1] - 2026-12-29

### Changed
- One more empty line between the board and the graph or analysis line under it.

## [1.55.0] - 2026-12-29

### Changed
- The game's data is in a box above the log: players (engines without their
  path), captured stones, board size, komi, clocks, version and the time of
  day. The header line, the clock line and the analysis bar are gone; the
  terminal window is titled after the game (engine, size, board view).
- The winrate graph is a five-row chart under the board that always shows the
  whole game. Without room there it is one line in the box. The live analysis
  line is under the board too.
- Captured stones are counted by GoTUI; the engine's capture lines are no
  longer shown with the board, nor are KataGo's status lines and move digits.

### Fixed
- The winrate graph wrapped out of sight after the window was made narrower.

## [1.54.1] - 2026-12-28

### Added
- GoTUI is now licensed under the GNU General Public License, version 3 or
  later (`LICENSE`).

## [1.54.0] - 2026-12-28

### Changed
- Board and log share one frame colour, and board, log and help panel one
  background. The help panel keeps its own frame colour.
- Board and log are always equally high. With the help open they are as high as
  the board needs, and the help takes the rest of the window.

## [1.53.1] - 2026-12-28

### Changed
- The candidate letters on the graphic board are blue, straight on the wood,
  instead of white on a blue field.

## [1.53.0] - 2026-12-28

### Added
- **`stats`** (`st`): results of your games against the engine, with a suggested
  handicap and komi for the next one (`stats apply`); `--stats-file`.

## [1.52.0] - 2026-12-28

### Added
- `analyze` marks its candidates on the graphic board with the letters A to E.
- After a blunder of yours (with `autoanalyze`) GoTUI offers to take it back.
- `nextmistake` (`nm`) and `prevmistake` (`pm`) jump between marked moves in
  review mode.

## [1.51.0] - 2026-12-28

### Added
- A mouse click on the graphic board plays at that point.
- Up/Down in the input line bring back earlier input.

## [1.50.0] - 2026-12-28

### Fixed
- Japanese byoyomi: every period a move runs over is used up, and the loss on
  time is noticed while the player is still thinking.
- A loss on time is written to the SGF (`RE[W+T]`).
- `loadsgf` keeps the result of the file until the game is played on.
- `undo` after the engine resigned takes back only your move, so it is your
  turn again.
- `restart` keeps a finished game and its result.
- `set` rejects invalid values (board size 2 to 25) and works in review mode.

## [1.49.0] - 2026-12-28

### Fixed
- An engine that writes much to stderr no longer hangs: the output is read all
  the time, and its last lines are shown when the engine fails.
- Input, engine answers and file names with square brackets (e.g. `[/]`) are
  shown as they are instead of ending the app.
- A review engine that dies no longer ends the app: review mode is left and
  the running game goes on.
- `set` of a time control value takes effect with the next game; it no longer
  causes an instant loss on time.

## [1.48.0] - 2026-12-28

### Added
- **`dead`** (`dd`): count the game with the dead stones you mark.
- **`--batch-review`**: write analysis comments into saved games without the
  TUI.

## [1.47.0] - 2026-12-28

### Added
- **`compare [auto]`** (`cp`): both engines of spectator mode analyze the same
  position, side by side, with a winrate history per engine.
- **`tournament <n>`** (`to`): a series of games between the two engines with
  alternating colors, a tally and one SGF file per game.

## [1.46.0] - 2026-12-28

### Added
- **SGF variations**: `loadsgf` keeps the whole game tree, `savesgf` writes it
  back; in review mode `var <n>` follows a variation.
- **Comments**: shown in review and after loading; `comment <text>` (`cm`)
  writes one.
- **`guess <file> [b|w]`** (`gu`): replay a game and guess each next move.

### Changed
- `playfrom` keeps the dropped moves as a variation of the game.

### Fixed
- Loading an SGF file with variations replayed all branches one after another.

## [1.45.0] - 2026-12-28

### Added
- **Move numbers** on the graphic board: `numbers [n|off]` (`mn`),
  `--move-numbers`.
- **`--rules japanese|chinese`** for KataGo and GNU Go, written to the SGF.
- **`--level <rank>`**: playing strength for KataGo (needs its human model),
  GNU Go and Pachi (both approximate).

### Changed
- `autosave.sgf` is ignored by git.
- The GitHub Actions workflow is only started by hand for now.

## [1.44.0] - 2026-12-28

### Added
- **`hint`** (`ht`): names a good move without playing it.
- **`score`** (`so`): estimated score right now (GNU Go, KataGo).
- **`playfrom`** (`pf`): continue from the position shown in review mode; the
  old game is saved to an SGF file first.
- **Unit tests** in `tests/`, run by GitHub Actions on every push.

## [1.43.0] - 2026-12-28

### Added
- **Territory estimate on the board**: `territory` (`te`) shows who is likely
  to own which point and which stones look dead, updated after every move
  (KataGo).
- **Restricted analysis**: `analyze avoid <points>` and `analyze allow
  <points>`, with rectangles such as `A1:E5` (KataGo).

### Fixed
- **Analysis could time out with KataGo** ("engine process may have died"):
  when no output was in flight at the moment the analysis was stopped, the
  app took the board for KataGo's empty closing line and waited for a second
  response.

## [1.42.2] - 2026-12-28

### Fixed
- **`docs/Feature_request.md` listed features as missing that exist**: the
  graphic board, player names/ranks and named profiles.

## [1.42.1] - 2026-12-28

### Changed
- **Shorthands renamed**: `ex` (instead of `sgf`) for savesgf / export and
  `im` (instead of `lo`) for loadsgf / import. The old two are gone.

## [1.42.0] - 2026-12-28

### Added
- **Shorthands for more commands**: `ap` autoplay, `br` break, `aa`
  autoanalyze, `gr` graph, `lg` livegraph, `sgf` savesgf, `lo` loadsgf, `as`
  autosave, `rv` review, `er` exitreview, `sc` saveconfig. The help now also
  lists `b` / `f` for back / forward.

## [1.41.0] - 2026-12-28

### Added
- **Named profiles**: `--profile <name>` reads `~/.gotui/<name>.json`,
  `saveconfig --profile <name>` writes it.
- **Player names and ranks in the SGF**: `--black-name`, `--white-name`,
  `--black-rank`, `--white-rank` (also as config keys). `loadsgf` keeps the
  names and ranks of the loaded file.

### Fixed
- Outdated statements in help texts and READMEs: analysis also works with
  Pachi, `restart` replays the game, the default analyze interval is 10, and
  `CLAUDE.md` is not part of the repository.

## [1.40.1] - 2026-12-28

### Changed
- **Faster play with `autoanalyze`:** the automatic per-move analysis now takes
  0.3s instead of 2.0s (`--auto-analyze-duration`), and `--analyze-interval`
  defaults to 10 instead of 50 centiseconds. Winrates get somewhat less precise.

## [1.40.0] - 2026-12-28

### Fixed
- **`undo` after `resign` kept the result**, which then ended up as `RE[...]`
  in the SGF. `undo` now revokes it (and rewrites the autosave file).
- **`set size` / `set komi` changed the running game's SGF and autosave**
  (wrong `SZ`, `KM` and coordinates). They now apply when the next game
  starts, as does `set handicap`: a `restart` that preserves the game keeps
  its size, komi and handicap stones.
- **`quit` during `autoplay` (or while the engine was thinking) logged an
  engine error**, and with `--autoplay-auto-restart` even started a new
  engine while shutting down.
- **`loadsgf` of a game without handicap stones kept those of the previous
  game** in later SGF exports.

## [1.39.5] - 2026-12-28

### Changed
- **`graph` works while the engine is busy**, including during `autoplay`.

## [1.39.4] - 2026-12-28

### Changed
- **`h` / `help` works while the engine is busy**, including during
  `autoplay`, instead of answering "Engine is still busy".

## [1.39.3] - 2026-12-28

### Fixed
- **Crash (IndexError) when `autoanalyze` was turned on in the middle of a
  game**: the winrate of the previous move was read before the list had been
  filled up to the current move.
- **`undo` left the analysis of the undone moves behind**, so the winrate
  graph and SGF comments could be shifted afterwards.

## [1.39.2] - 2026-12-28

### Fixed
- **Lower border of the input line was hidden behind the footer**: both
  were docked to the bottom edge and overlapped.

## [1.39.1] - 2026-12-28

### Fixed
- **Star points on the graphic board looked like crosses**: they are now
  drawn as dots.

## [1.39.0] - 2026-12-28

### Added
- **`--board graphic`** draws the board as a wooden board with grid lines,
  star points, round stones and the last move highlighted (the stone in dark red for
  Black or salmon for White, its coordinates in red). The position is
  still read from the engine's `showboard` output (new module
  `board_view.py`); if that output can't be read, the text is shown as
  before. Default stays `classic`. Also settable as `"board"` in the config
  file and written by `saveconfig`.

### Fixed
- **No winrate graph, move rating or formatted `analyze` table with current
  KataGo versions**: KataGo sends `edgeVisits` and `utility` between
  `visits` and `winrate`, which the parser didn't allow for, so analysis
  results were silently discarded.

## [1.38.0] - 2026-07-24

### Changed
- **Project directory renamed from `pachi-tui` to `GoTUI`**, matching
  the application's own name (already used consistently in the title
  bar, both READMEs' headers, and elsewhere since the 1.32.1 naming
  pass) - the folder name itself was the one place still lagging
  behind. Both READMEs' project layout directory-tree diagrams updated
  accordingly. No code paths depend on the directory's name (all
  internal file references are relative to `app.py`'s own location or
  the current working directory), so this is a pure rename with no
  functional impact - verified the app still imports and runs correctly
  from the renamed directory.

## [1.37.2] - 2026-07-24

### Fixed
- **`graph`'s "no data yet" placeholder wasn't right-aligned when
  started via `--graph`** on the command line - it landed somewhere in
  the middle of the bar instead of at the right edge. Root cause:
  `on_mount()` called `_refresh_analysis_bar()` immediately, before
  Textual's first layout pass had run, so `#analysis-bar`'s width was
  still 0 at that point - the padding calculation fell back to a
  hardcoded 80 columns instead of the terminal's actual width, so
  anything wider than 80 columns left the text looking left-shifted
  rather than flush with the right edge. Fixed by deferring that one
  startup call with `call_after_refresh()`, so it runs after layout has
  actually settled and the bar's real width is known. Verified correct
  alignment at several terminal widths (80, 100, 150, 200 columns) and
  confirmed manually toggling `graph` after startup (unaffected by this
  bug, since the bar's width is already known well past that point) still
  works correctly too.

## [1.37.1] - 2026-07-24

### Fixed
- **`CLAUDE.md` moved back to the project root**, undoing part of the
  1.36.1 directory restructuring - it had been moved into `docs/` along
  with `CHANGELOG.md`/`Feature_request.md`, but that breaks its actual
  purpose: Claude Code (and similar tools reading an `AGENTS.md`) only
  auto-load these files from the project root (or by walking up from
  wherever they're invoked) at session start; a copy in a subdirectory
  like `docs/` is only pulled in on demand, if the tool happens to read
  a file in that specific subtree during the session - which rarely
  happens for a docs folder that isn't otherwise edited. Confirmed via
  Anthropic's own documentation before making this correction, rather
  than assuming. `CHANGELOG.md` and `Feature_request.md` stay in
  `docs/` - only `CLAUDE.md` needed to move back, since it's the one
  file meant for automatic tool discovery. Both READMEs' project layout
  sections and `CLAUDE.md`'s own architecture notes updated accordingly,
  with an explanation of why it's kept at the root (and the same advice
  for anyone adding an `AGENTS.md` for a different AI coding tool -  the
  two can coexist at the root without conflict, since Claude Code
  specifically falls back to reading `AGENTS.md` only when no
  `CLAUDE.md` is present in a given directory).

## [1.37.0] - 2026-07-24

### Changed
- **`restart` now preserves the game by default** instead of starting a
  brand new one - a crash or timeout shouldn't cost the whole game.
  `restart_engine()` gained a `preserve_game` parameter (default
  `True`): the move history (and `move_analysis`/`move_winrates`, so
  `graph` and SGF comments stay intact too) is saved before the reset,
  handicap stones are re-placed as usual, and then every move is
  replayed into the freshly started process via `play <color> <coord>`
  before autoplay/normal play resumes - added in response to a user
  stress-testing `--autoplay-auto-restart` (see 1.36.0) who wanted the
  game to keep going after a restart rather than restarting from an
  empty board every time.
  - If the replay itself fails (e.g. the same crash recurs immediately),
    falls back to a fresh game rather than getting stuck - checks
    whether the engine is actually still alive first, so a fresh crash
    during replay is correctly reported as game-over rather than
    misleadingly claimed as "continuable."
  - `new`/`newgame` after `restart` still gives a clean board, for
    anyone who deliberately wants to start over (e.g. suspecting the
    crash is tied to the exact position).
  - Verified: a plain manual `restart` preserves move history exactly;
    `move_analysis`/`move_winrates` are preserved too; handicap stones
    are correctly re-placed before the regular moves are replayed on
    top (order matters); and the full `--autoplay-auto-restart` flow
    correctly accumulates the game across many consecutive
    crash-and-resume cycles (tested to 27 restarts) rather than
    resetting each time, with the final summary count still accurate.

## [1.36.1] - 2026-07-24

### Changed
- **Directory structure introduced**, on request, to reduce root-level
  clutter now that the project has grown to 13 files:
  - `docs/` — `CHANGELOG.md`, `CLAUDE.md`, `Feature_request.md` (planning
    and meta-documentation, not needed to just run the app)
  - `testing/` — `mock_engine.py`, `mock_engine2.py`, `fake_katago.py`
    (test fixtures, not part of the app itself)
  - Everything actually needed to run the app stays at the root:
    `app.py`, `gtp_engine.py`, `help.md` (loaded via a path relative to
    `app.py`, unaffected by this), `gotui.example.json`,
    `requirements.txt`, `.gitignore`, and both READMEs (kept at root -
    the conventional location GitHub/GitLab expect for automatic
    rendering).
  - All internal cross-references updated accordingly: both READMEs'
    `--engine-args` examples now point at `testing/...`, the CHANGELOG
    link now points at `./docs/CHANGELOG.md`, and the Project layout
    section gained a directory tree diagram alongside the existing
    per-file descriptions. `Feature_request.md`'s own link back to the
    README (`../README.md#winrate-graph`) was already written assuming
    a one-level-deep location - this move makes that link correct
    rather than just prescient.
  - Confirmed first that every existing file is still in active use
    (nothing to actually delete) before deciding how to organize them:
    all three test fixtures are referenced 11+ times across both
    READMEs' "Testing without an installed engine" sections.
  - Verified all three test engines and spectator mode still work
    correctly from their new `testing/` location, and that `help.md`/
    `gotui.example.json` still load correctly (both stayed at root,
    unaffected).

## [1.36.0] - 2026-07-24

### Added
- **`--autoplay-auto-restart`**: if the engine itself fails (crash or
  `genmove_timeout`) during `autoplay`, automatically restart it with a
  fresh game and keep autoplaying, instead of stopping - added in
  response to a user stress-testing a known Pachi engine issue (see
  1.35.1) who wanted to gather more failure-rate data without manually
  restarting after every single crash. Never applies to a normal game
  end (resign, double pass, time forfeit) or a manual `break` - a new
  `_engine_failure_pending` flag, set specifically when `gtp()` catches
  an `EngineError` and reset at the top of every `_genmove_for()` call,
  distinguishes "the engine itself failed" from the other reasons
  `game_over` can become true (which don't set this flag).
  - The final "Autoplay stopped" message now also reports how many
    auto-restarts happened along the way, for a quick failure-rate
    read at a glance.
  - Verified with a deliberately flaky test engine (fails on a fixed
    schedule): the restart count is accurate, `break` correctly
    interrupts mid-restart-cycle even after many rapid restarts, and a
    normal game end with a stable engine does *not* trigger any
    auto-restart.
  - Settable via CLI flag, config file, and `saveconfig`.
  `gotui.example.json` updated with the new setting.

## [1.35.2] - 2026-07-24

### Added
- **`--graph`**: start with the whole-game winrate graph already on
  (right-aligned in the analysis bar), instead of only being toggleable
  via the in-app `graph` command. Matches the existing `--live-graph`
  flag's pattern (`BooleanOptionalAction`, config-file key, `saveconfig`
  round-trip). The analysis bar now also refreshes once on startup, so
  starting with `--graph` on shows the "no data yet" placeholder
  immediately rather than staying blank until the first toggle or
  `auto_analyze` update. `gotui.example.json` updated with the new
  setting.

## [1.35.1] - 2026-07-24

### Fixed
- **Corrected README guidance on the known Pachi 12.90 (Jowa) +
  embedded-KataGo tree-reallocation crash**, based on a user-submitted
  `gotui.log` showing 21 occurrences of `Tree memory full, reallocating`
  across a session. Previous wording claimed "normal play via genmove/g
  isn't affected" and that the crash happened "right after Starting to
  ponder" - both incomplete: the log showed the crash recurring during
  plain `genmove` calls (not just `analyze`/pondering) with a large time
  budget (600s main time), and recurring even with `threads=1` already
  set (previously documented as "what did work"). Updated guidance now
  recommends pairing `threads=1` with a **much smaller time budget**
  (tree size, driven by available thinking time, appears to be the
  actual trigger - not thread count alone) plus `--genmove-timeout` as a
  safety net, and clarifies that skipping `analyze` alone does not
  remove genmove's own risk at large time budgets. Documentation-only,
  no code changes.

## [1.35.0] - 2026-07-24

### Added
- **Move-quality classification** (Blunder/Mistake/Inaccuracy,
  KaTrain-inspired - one of its most-requested features): with
  `auto_analyze` on, every move is now compared against the one before
  it, using the winrate history `auto_analyze` already collects - no new
  engine calls needed. Flagged moves are logged distinctly (e.g.
  "Blunder: White's Q4 cost 70.0% winrate.") and the tag is appended to
  the move's SGF comment, turning "here's the number" into "here's what
  actually went wrong, and where."
  - Configurable thresholds (percentage points of the *mover's own*
    winrate lost): `--blunder-threshold` (default 20), `--mistake-threshold`
    (default 10), `--inaccuracy-threshold` (default 5) - also settable at
    runtime (`set blunder-threshold <n>`, etc.) and persisted via
    `saveconfig`.
  - The tricky part: `move_winrates` stores each move's winrate from
    whichever side is *next* to move, which alternates every ply - to
    correctly measure a move's own cost, the "before" value (the
    previous entry, already in the mover's own perspective by
    construction) is compared against the "after" value (this move's own
    perspective, requiring inversion of the freshly computed winrate).
    Verified this is mathematically correct with hand-crafted scenarios
    in both directions (a genuine 70-point blunder correctly flagged; a
    move that actually improved its side's winrate correctly NOT
    flagged) before relying on it with real engine output.
  - Skipped for the first move (no "before" to compare against) or any
    move whose predecessor has no data (e.g. `auto_analyze` was only
    just turned on mid-game) - never guessed or interpolated.
  - `gotui.example.json` updated with the three new settings.

## [1.34.2] - 2026-07-24

### Added
- `Feature_request.md`: new "Was die anderen GUIs explizit NICHT haben"
  section - the reverse of the existing gap analysis, listing per-tool
  what each compared GUI (Sabaki, KaTrain, GoGUI, Lizzie/LizGoban, q5Go)
  explicitly lacks, extracted from the existing comparison table.
  Notable findings: database/pattern search and online-server client are
  missing from four of the five (only q5Go has both, and both are
  already out of scope for GoTUI anyway); KaTrain notably has no real Go
  time control despite being otherwise feature-rich; no single compared
  feature is missing from *all five* tools simultaneously - every gap in
  one tool is covered by at least one of the others. Also notes GoTUI's
  own standing advantage none of the five share: being terminal-native
  rather than a graphical desktop app. Documentation-only, no code
  changes.

## [1.34.1] - 2026-07-24

### Added
- **Per-move timing shown during `autoplay`**: the actual `genmove`
  duration is now appended to each move/pass log line while autoplay is
  running (e.g. "White plays D6. (0.3s)") - added in response to a
  report that the second and later moves seemed to take much longer
  than the first with Pachi specifically. Not shown during normal
  single-move play, where the clock's own live "+Ns" counter already
  covers this; this is specifically for autoplay, where there's no
  equivalent per-move visibility otherwise.
- Likely explanation for the reported slowdown (not yet confirmed by the
  reporting user, who wasn't sure of their exact setup): Pachi's own
  source documents that `pondering` defaults to off, and that a plain
  move otherwise takes "a little under 10 seconds" (fixed) regardless of
  time control - but Pachi's `lz-analyze` GTP command is implemented
  internally via the same pondering mechanism ("Start pondering and
  output stats..."), so if `--auto-analyze` is also enabled alongside
  `autoplay`, every move now triggers a Pachi-side pondering cycle -
  plausibly interacting with the already-documented tree-reallocation
  thread-safety issue in this engine (see the 1.24.1/1.28.0 entries) if
  it happens on every single move in rapid succession instead of only
  on occasional manual `analyze` calls. Not a bug in `autoplay` itself as
  far as could be determined - this timing addition is meant to let the
  reporting user (and others) confirm or rule this out directly.

## [1.34.0] - 2026-07-24

### Changed
- **`graph` redesigned**: no longer a one-shot log-panel dump - it's now
  a persistent toggle, shown right-aligned in the analysis bar, that
  keeps updating as `auto_analyze` collects more data over the rest of
  the game, until `graph` is typed again to turn it off. The bar's
  left-hand side (whatever `analyze`/`livegraph` is currently showing)
  and the right-hand whole-game graph now share one line - the same
  place `livegraph`'s output already lived, left-aligned - composed with
  padding sized to the bar's actual width, measuring visible text length
  rather than raw string length so Rich markup tags (e.g. `[bold]`)
  don't throw off the alignment.
  - `_run_auto_analysis()` now refreshes the bar after every move if
    `graph` is on, which is what makes it keep updating continuously
    through the whole game rather than only reflecting a single moment.
  - Verified: toggling on before any data exists shows a "no data yet"
    placeholder; the graph grows correctly move by move; both sides
    render together correctly (left-aligned live analysis + right-aligned
    game graph, in the right order) when `analyze` runs while `graph` is
    already on; toggling off clears it. Old log-panel-based
    `show_game_graph()` removed entirely, replaced by `toggle_game_graph()`.

## [1.33.0] - 2026-07-24

### Added
- **`autoplay` / `break`**: repeatedly genmove for whoever's currently to
  move - in normal mode the engine plays *both* sides continuously (the
  human isn't manually moving during autoplay); in spectator mode, both
  engines just keep alternating without needing `g` pressed for every
  single move. Runs until the game ends naturally, or `break` stops it.
  The same underlying loop (`_genmove_for(self.side_to_move)`) already
  routes to the correct engine in both modes, so no separate normal/
  spectator logic was needed. Turn notifications are suppressed while
  autoplay is running, since the human isn't really "waiting for their
  turn" when autoplay is about to play it for them too - without this
  it would fire spuriously on every single cycle.
  - `break` is special-cased to bypass the engine lock entirely (the
    same way `restart` already does), since `autoplay` holds that lock
    for its *entire* running duration - one continuous operation, not
    one per move - so waiting for the lock would mean waiting for
    autoplay to finish on its own, defeating the point of being able to
    interrupt it. It just sets a flag the autoplay loop polls between
    moves; the in-flight move (if any) still completes normally first.
  - Verified with an artificially slow test engine that `break` actually
    interrupts a still-running autoplay (not just one that had already
    ended naturally) in both normal and spectator mode, and that
    starting `autoplay` a second time while already running, or using
    `break` with nothing running, are both handled with a clear message
    rather than silently doing nothing or erroring.

## [1.32.3] - 2026-07-24

### Fixed
- **`gotui.example.json` was missing several newer settings**:
  `low_time_stones`, `low_time_seconds`, `auto_analyze`,
  `auto_analyze_duration`, `autosave`, `autosave_file` - the example
  config template was never updated when those features were added in
  earlier versions. Added, with the same annotation style as the rest of
  the file, and verified the extended file still loads correctly.

### Verified (no changes needed)
- Requested audit of both READMEs, `CHANGELOG.md`, `Feature_request.md`,
  and `help.md` for the `graph` command specifically and general
  completeness/consistency. `graph` itself was already correctly present
  everywhere checked (both READMEs' command lists and dedicated
  "Winrate graph" sections, `help.md`, `CHANGELOG.md`, and
  `Feature_request.md`). Cross-checked CLI flags, config-file keys
  (`save_config` output, `set` command's known-settings list, and the
  example config - which is what turned up the actual gap above),
  markdown table structure, and the project layout listing against the
  actual bundled files - all otherwise consistent.

## [1.32.2] - 2026-07-24

### Added
- **New "Supported engines" section** in both READMEs, right after
  Setup: GNU Go, Pachi, KataGo, and Leela Zero were previously only
  mentioned in passing (Pachi/GNU Go had brief Homebrew install
  commands; KataGo/Leela Zero only appeared in later usage examples with
  no install guidance at all). Now each has its own entry: what it is,
  install/build pointers, whether it supports streaming analysis, and a
  concrete example invocation - including, for the first time, actual
  setup guidance for Leela Zero specifically (`brew install leela-zero`,
  the `leelaz --gtp -w <weights>` invocation pattern, and a pointer to
  its own README for current network download links, since those change
  over time and are community-maintained).

### Changed
- `Feature_request.md` updated: item 1 (whole-game winrate graph) marked
  as implemented (delivered as `graph` in 1.32.0), comparison table and
  prioritization section updated accordingly.

## [1.32.1] - 2026-07-24

### Changed
- **Application name made consistent as "GoTUI"** (no space) everywhere:
  the title bar (previously "Go TUI vX.Y.Z"), OS notification messages,
  both READMEs' main headers, `CLAUDE.md`, and `gotui.example.json`'s
  comment header all previously said "Go TUI" with a space. Also renamed
  the underlying identifiers this was inconsistent with: the default log
  filename (`go_tui.log` → `gotui.log`, in the config defaults,
  constructor signature, `--log-file`'s help text, both READMEs'
  options tables, `gotui.example.json`, and `.gitignore`) and the SGF
  export's `AP[]` application-identifier property (`go-tui:version` →
  `gotui:version`). Historical CHANGELOG entries describing past
  versions are left as-is, since they document what was actually true
  at the time rather than the current state. Verified: title bar, SGF
  export, and the default log file all now consistently say "GoTUI"/
  "gotui".

## [1.32.0] - 2026-07-24

### Added
- **`graph`**: shows the whole game's winrate history so far as a text
  sparkline in the log panel, using the winrate data `auto_analyze`
  already collects per move - Lizzie/LizGoban's signature whole-game
  winrate chart, adapted to a single text line. Reuses the existing
  `_sparkline()` helper (adaptive min/max scaling), so real fluctuations
  stay visible rather than being flattened by a fixed 0-100% range.
  Normalizes every move to Black's perspective before charting - the
  winrate `auto_analyze` records is *for whoever is about to move next*,
  which alternates color every single move, so charting it as stored
  would flip between two unrelated scales each step instead of showing
  one consistent trend; verified this normalization is mathematically
  correct with hand-crafted values. Requires `auto_analyze` to have been
  on for at least part of the game; moves it wasn't running for are
  skipped rather than interpolated. Also usable during review mode
  (read-only, doesn't touch the live game).

### Changed
- Documented in `README.md`/`README_de.md`, `help.md`, `--help`, and the
  module docstring. `Feature_request.md` updated to mark this idea as
  implemented.

## [1.31.1] - 2026-07-24

### Added
- `Feature_request.md`: a second, expanded feature-gap comparison, this
  time against Lizzie, LizGoban, LizzieYzy, and q5Go in addition to the
  first round's Sabaki/KaTrain/GoGUI. Kept as a standalone file rather
  than more README entries, since this round's findings lean more
  architectural (a whole-game winrate/score chart, named engine/settings
  profiles, restricting analysis to specific moves/regions, batch review
  of saved games) than small additions. Documentation-only, no behavior
  change.

## [1.31.0] - 2026-07-24

### Changed
- **`resign` generalized to spectator mode.** Previously it always
  resigned as `human_color` unconditionally, including in spectator mode
  - where that's a meaningless attribution, since neither side is
  actually "the human" and `human_color` there is just whatever default
  happened to be configured. `resign` now requires an explicit side in
  spectator mode (`resign b` / `resign w`), with a clear message if none
  is given, rather than silently crediting an arbitrary color. Normal
  (non-spectator) mode is unaffected - a bare `resign` still resigns as
  `human_color`, exactly as before.

## [1.30.2] - 2026-07-24

### Fixed
- **The help panel's border gave no visible indication when it had
  keyboard focus** (needed to scroll it with arrow keys/PageUp/
  PageDown) - it kept the same `round` border regardless of focus state,
  unlike the log panel, which already switches to a `heavy` border via
  `:focus-within` the moment it or its content gets focus. Added the
  same `round` → `heavy` border highlight for the help panel on
  `:focus`/`:focus-within`, verified via the actual computed border
  style differing between the two states.

## [1.30.1] - 2026-07-24

### Changed
- Added docstrings to `_fresh_clock()` and `_as_bool()`, two small
  helpers added during the time-system work that were missed by the
  earlier full-documentation pass. All five code files are once again
  verified (via AST) to have a docstring on every function/method/class.
  Documentation-only, no behavior change.

## [1.30.0] - 2026-07-24

### Changed
- **Help panel content moved to `help.md`**, an external Markdown file
  (next to `app.py`), instead of being hardcoded as a hand-aligned text
  table built in Python (`_help_text()`, now removed). Rendered with
  Textual's `Markdown` widget. Falls back to a short inline message
  rather than crashing if the file is missing.
- **Help panel is now scrollable** (`VerticalScroll` instead of a plain
  `Static`) and **sized so it can never cover the board/log area**: its
  own height is capped at 50% of the terminal (rather than a manually-
  maintained fixed line count that needed bumping by hand every time a
  command was added), and the board/log area (`#body`) now has a
  `min-height` of 10, guaranteeing it stays visible and usable even on a
  small terminal or if help.md's content grows substantially in the
  future.

## [1.29.0] - 2026-07-24

### Added
- **Low-time warning**: alerts (via the existing `--notify` bell/os/both
  mechanism) on a shrinking time budget, independent of the turn
  notification (which only fires on an actual turn change). Fires once
  per low-time episode - resets automatically if the clock leaves the
  low state again (e.g. a Canadian period just reset with fresh stones),
  so a later low episode still alerts. Per system: Japanese fires on the
  last remaining byoyomi period; Canadian fires once down to
  `--low-time-stones` (default 3) stones left in the current period;
  Fischer fires once main time drops to `--low-time-seconds` (default
  30). Checked both after every move and once a second during a long
  think, matching the existing sudden-death detection's approach.
  Settable at runtime via `set low-time-stones <n>` / `set
  low-time-seconds <n>`, persisted via `saveconfig`.
- **Review mode** (`review [n]` / `back`/`forward [n]` / `exitreview`):
  non-destructively step back and forth through the game's move history
  to look at any earlier position, without touching the live game at
  all. Uses a completely separate, throwaway engine instance spun up
  just for this purpose (rebuilt from scratch on every navigation step,
  for correctness regardless of how many plies are skipped or in which
  direction) - the live game's own engine and state are never touched,
  consistent with the app's principle of never reimplementing Go rules
  itself. Shows the position's board, the last move played to reach it,
  and its `auto_analyze` comment if one exists. All normal gameplay
  commands are blocked while reviewing (a clear message points to
  `exitreview`); settings, help, and clearing the log remain available.
  The review engine is killed on `exitreview`, and also on quit/Ctrl+C
  if the app is closed mid-review, to avoid leaking an orphaned process.

## [1.28.2] - 2026-07-24

### Removed
- `GTPEngine.close()` (graceful "quit" + terminate() shutdown), which
  `app.py` never called - it always uses `kill()` for instant,
  unconditional shutdown from any thread, including the main thread on
  Ctrl+C. Keeping `close()` around as unused dead code also carried a
  real behavioral risk directly at odds with that design: it could block
  for up to 2 seconds if an engine ignored "quit" and didn't respond to
  `terminate()` either - exactly the scenario `kill()` exists to avoid.
  Removed rather than wired up, since using it anywhere would reintroduce
  that risk. `gtp_engine.py`'s `API_VERSION` bumped to 5 accordingly.

## [1.28.1] - 2026-07-24

### Added
- Compared this app's feature set against Sabaki, KaTrain, and GoGUI to
  identify gaps, and added four new entries to "Possible next steps":
  move-quality/blunder flagging using the existing `auto_analyze`
  winrate history (KaTrain's signature feature - explicitly one of its
  most-requested per its own issue tracker); SGF variations/game-tree
  support (`loadsgf` currently only replays the main line - a real gap
  next to Sabaki/GoGUI, though a bigger change than it sounds given how
  much of the app assumes a single linear game); player names/ranks in
  the SGF export (currently hardcoded `PB[Black]`/`PW[White]`); and a
  twin-engine analysis comparison on the same position, distinct from
  spectator mode's play dynamic (inspired by GoGUI). Documentation-only
  change - no code behavior affected.

## [1.28.0] - 2026-07-23

### Added
- **`--time-system {japanese,canadian,fischer}`**: two new tournament-
  style time controls alongside the existing Japanese byoyomi (still the
  default, unchanged behavior).
  - **`canadian`** (`--byoyomi-stones N`, default 20): a *shared* time
    budget across N moves, only reset once all of them are completed
    within it - unlike Japanese, where every move gets its own fresh
    period. Uses GTP's native `byo_yomi_stones` parameter (set to N) for
    `time_settings`/`time_left`, which is exactly what it's for.
  - **`fischer`** (`--fischer-increment SECONDS`): no byoyomi at all -
    the increment is added back to main time after every move actually
    completed within budget (a move that itself overruns the current
    main time still loses immediately, without the increment).
  - Both settable at runtime via `set time-system <value>`, `set
    byoyomi-stones <n>`, `set fischer-increment <seconds>`, and
    persisted via `saveconfig`.
  - The clock bar shows the right format per system (period count for
    Japanese, remaining stones for Canadian, per-move increment for
    Fischer).

### Fixed
- `time_control_enabled` only considered `byoyomi_periods`, which
  Canadian mode doesn't use at all (it uses `byoyomi_time` +
  `byoyomi_stones` instead) - time control was silently inactive in
  Canadian mode until this was caught in testing while implementing it.
  Now computed per time system, in both the constructor and `set`.

## [1.27.1] - 2026-07-23

### Fixed
- **`--notify bell` didn't actually ring the bell.** `_notify_turn()`
  (and therefore `self.bell()`) is always called from a worker thread
  (from `_genmove_for`), but `App.bell()` writes directly to the
  terminal driver - the same category of "must run on the main thread"
  operation as any widget update elsewhere in this app, which is exactly
  why `self._ui(...)` exists. This one call was overlooked when the
  feature was added. Fixed by routing it through `self._ui()` like
  everything else; verified the call now actually lands on the main
  thread.
- **`--notify os` generated invalid AppleScript/PowerShell, silently
  failing every time.** Both scripts embedded the title/message using
  Python's `repr()`, whose choice of single vs. double quotes depends on
  the string's own content - fine for Python, but AppleScript has no
  single-quoted string form at all (`with title 'Your turn'` is a syntax
  error), and PowerShell's single-quoted strings don't use backslash-
  escaping the way `repr()` produces it. Since stderr is discarded (by
  design, to stay silent on a missing tool), the resulting failures were
  never visible. Fixed with dedicated escaping helpers that always
  produce valid syntax for each shell language, regardless of the
  message's content.

## [1.27.0] - 2026-07-23

### Added
- **`--auto-analyze` / `autoanalyze`**: silently analyze the position
  after every move (both human's and engine's, in any mode including
  spectator) and attach a one-line winrate/visits/scoreLead comment to
  that move in the SGF export (`C[...]` property) - a full post-game
  review of how the evaluation evolved, instead of only a single
  snapshot from manually pressing `analyze`. Completely silent: no log
  output, no live bar, and any failure (unsupported command, crash,
  timeout) is swallowed without disrupting play or ending the game -
  this is a background nicety, not a core action. Uses the same
  auto-fallback/remembering behavior as the interactive `analyze` for
  picking between `kata-analyze`/`lz-analyze`. Duration configurable
  separately via `--auto-analyze-duration` (default 2.0s, shorter than
  the interactive default to keep normal play responsive).
- **`--autosave` / `autosave`**: silently write the game so far to a
  fixed file (default `autosave.sgf`, overwritten after every move) -
  independent of the manual `savesgf`/`export`, so a crash of the app or
  engine mid-game loses nothing. Also captures the final state after a
  resignation or double-pass game end. A save failure IS logged (a
  broken safety net is worth knowing about), unlike a successful save
  (would spam the log after every single move). Path configurable via
  `--autosave-file`.
- Both new settings are configurable via the config file, settable at
  runtime via their toggle commands, and persisted via `saveconfig`.

### Changed
- **Help panel and `--help` reorganized**: commands now grouped into
  game/engine-related (moves, pass/undo/resign, genmove, analyze,
  autoanalyze, new, restart, SGF export/import, autosave, raw GTP) and
  application/settings (clear, set, saveconfig, livegraph, notify, help,
  quit), separated by a blank line, instead of one long undifferentiated
  list.

## [1.26.2] - 2026-07-23

### Added
- `CLAUDE.md`: a running project summary (goal, architecture, completed
  milestones, key design decisions and why they were made, open TODOs) -
  meant to be updated on every future development pass, so context
  carries forward without needing to re-derive it from the full
  CHANGELOG each time.

## [1.26.1] - 2026-07-23

### Changed
- Documentation-only pass across all five code files (`app.py`,
  `gtp_engine.py`, `mock_engine.py`, `mock_engine2.py`, `fake_katago.py`):
  added a docstring to every function, method, and class that was
  missing one (roughly 70 additions in total), explaining what each does
  and, where relevant, *why* it works the way it does (e.g. why certain
  logic runs on a worker thread, why a check is ordered the way it is).
  No behavior changes; verified with the full test suite after every
  batch of edits.

## [1.26.0] - 2026-07-23

### Added
- **Config file comments.** The config file can now be JSONC (JSON with
  `//` line comments) instead of plain JSON, which has no comment syntax
  of its own. Comments are stripped before parsing (guarding against
  mistaking a URL like `http://...` inside a value for the start of a
  comment). `saveconfig` still writes plain JSON (comments aren't
  preserved through a save), so keep a copy of the annotated template if
  you want its comments back later.
- **`gotui.example.json`**: a fully annotated example config file
  covering every setting, meant to be copied to `~/.gotui.json` and
  edited to taste.
- **`--notify {off,bell,os,both}`**: alert when it becomes your turn
  again - handy with a long time control where the engine might think
  for minutes. `bell` rings the terminal bell; `os` shows a best-effort
  desktop notification (macOS via `osascript`, Linux via `notify-send`,
  Windows via a PowerShell balloon tip - silently does nothing if the
  relevant tool isn't available, never crashes the app); `both` does
  both. Fires exactly when the engine finishes its move and hands
  control back to the human - not when `g` is used to play the human's
  own stone, and not in spectator mode (there's no real "your turn"
  there). Also settable at runtime via `set notify <value>` (with
  choices validation) and persisted via `saveconfig`.

## [1.25.2] - 2026-07-23

### Removed
- `sgf` as a save-game command alias, at the user's request. `savesgf`
  and `export` remain as the two names for saving.

## [1.25.1] - 2026-07-23

### Added
- `.gitignore`: excludes virtual environments (`.venv/`, `venv/`, `env/`),
  Python bytecode caches (`__pycache__/`, `*.pyc`), runtime-generated
  files from this app (`go_tui.log` and other `*.log` files,
  auto-timestamped `game_*.sgf` exports, a project-local `.gotui.json`
  config), common editor/IDE folders (`.vscode/`, `.idea/`), OS cruft
  (`.DS_Store`, `Thumbs.db`), and build artifacts.

## [1.25.0] - 2026-07-23

### Removed
- `--ascii-sparkline` and the `asciisparkline` command, added in 1.23.0
  as a suspected fix for a "solid bar" sparkline symptom. Removed at the
  user's request. (The actual root cause of that symptom turned out to
  be the winrate units mismatch fixed in 1.24.0 - the sparkline always
  uses Unicode block characters again now, with the adaptive min/max
  scaling from 1.24.1 retained.)

## [1.24.1] - 2026-07-23

### Fixed
- **The winrate sparkline stayed visually flat at a constant height even
  while the winrate was genuinely changing.** Cause: it scaled against a
  fixed 0-100% range (the full theoretical winrate span), but real
  fluctuations during a single short analysis are typically just a few
  percentage points - with 8 possible characters spanning 100 points,
  each one represented ~12.5 points, swallowing smaller genuine swings
  entirely. Now auto-scales to the observed values' own min/max by
  default (a sparkline's job is showing relative trend, not absolute
  position - unlike the separate winrate progress bar, which correctly
  keeps the fixed 0-100% scale since it shows a specific value). Verified
  with a narrow, realistic 44-48% fluctuation: previously collapsed to a
  single repeated character, now uses the full range of characters.

### Investigated
- Confirmed report: a repeated Pachi crash ("Tree memory full,
  reallocating (200 -> 400 Mb)" during `analyze`/pondering) persisted
  even with `max_tree_size=800` explicitly set, which had been the
  previously-suggested mitigation. Checked Pachi's own source: comments
  there ("When reallocating tree Pachi can temporarily use more memory")
  confirm `max_tree_size` caps the eventual total but does not prevent
  intermediate reallocation events while growing toward it - the earlier
  suggested workaround did not actually address the crash's real trigger.
  Setting `threads=1` (eliminating any multi-threaded access during the
  reallocation) resolved it for the reporting user, consistent with this
  being a concurrency bug in that specific Pachi build's tree
  reallocation - not something fixable from this app's side, and not
  addressed by tree size alone.

## [1.24.0] - 2026-07-23

### Fixed
- **Winrate units mismatch causing absurd values like "511600.0%" and a
  saturated, unmoving winrate bar/sparkline.** Per KataGo's own GTP
  extension spec, `kata-analyze` reports winrate as a float in [0,1],
  but `lz-analyze` reports the *same quantity* as an integer in [0,10000]
  (10000x the fraction) - a different scale entirely. The app always
  assumed the kata-analyze float scale and multiplied by 100 regardless
  of which command actually answered - against an engine that only
  implements `lz-analyze` (e.g. Pachi), a winrate of "5116" (meaning
  51.16%) became `5116 * 100` = "511600.0%". Since the winrate bar clamps
  its fill to 100%, this saturated it completely (reported as "a
  continuous bar"), and every history value fed to the sparkline clamped
  to its densest character for the same reason (reported as a solid run
  of `@` in ASCII mode). Fixed by detecting the actual scale from the
  value itself (anything > 1 can't be a valid [0,1] fraction) rather than
  assuming one format universally. `fake_katago.py` was also using the
  kata-analyze float format for *both* command names, which is exactly
  why this went unnoticed in testing - fixed to emit the correct format
  per command, and the fix was verified against it in the `lz-analyze`
  case specifically.
- **The board/log panels visibly jumped up and down every time `analyze`
  started or stopped.** Cause: the analysis bar was hidden via
  `display: none` between analyses, which removes it from the layout
  entirely (zero height) rather than just leaving it blank - so its
  appearance/disappearance resized the panels below it. The bar's row is
  now always reserved (a blank line when not analyzing) instead of being
  added and removed from the layout; verified the board and log panel's
  screen regions are now pixel-identical before, during, and after
  `analyze`.

## [1.23.1] - 2026-07-23

### Fixed
- **A permanent request/response desync could follow `analyze`, corrupting
  every subsequent command for the rest of the session.** Reported
  symptom: right after playing a manually-typed move following `analyze`,
  the main board panel showed `(engine does not support showboard)` while
  the actual board text appeared in the *log* panel instead; the next
  engine-generated move then displayed correctly, but the board after
  *that* was wrong again. Root cause: `stream_analyze()`'s handshake
  after interrupting the stream guessed whether a second read was needed
  based on whether the first one came back blank - but per KataGo's own
  GTP extension spec, interrupting a stream always produces exactly two
  responses (the analyze command's own closing acknowledgment, then the
  interrupting command's own separate response), regardless of whether
  that closing acknowledgment happens to be blank. Whenever it wasn't
  (observed with a real engine), the heuristic stopped one read short,
  leaving the true board response sitting unread in the queue - to be
  wrongly consumed by whichever command happened to be sent next (here:
  the human's own move, whose logged "response" turned out to actually be
  the board text; then the following `showboard` call read yet another
  stale fragment). Fixed by always reading both responses unconditionally,
  matching the documented protocol exactly instead of guessing from
  content. Reproduced and verified end-to-end (analyze → manual move →
  board display → engine reply → board display) against a fake engine
  with a deliberately non-empty closing acknowledgment - the exact
  condition the old heuristic mishandled.
- This was missed in the previous deep-audit pass because `stream_analyze`
  had only been tested in isolation against compliant fake engines that
  happened to always send a blank closing acknowledgment, and the app-
  level analyze tests checked that results were shown, not the specific
  cross-feature sequence of a manual move immediately following analyze.

## [1.23.0] - 2026-07-23

### Added
- **`--ascii-sparkline`**: use plain ASCII density characters (` .-:=+*#%@`)
  for the live-analysis winrate sparkline instead of the Unicode eighth-
  height block characters (▁▂▃▄▅▆▇█). Reported: a user saw the sparkline
  render as one continuous solid bar instead of varying height. The
  underlying logic was verified correct (varied input does produce
  varied characters); this is very likely a terminal font limitation -
  many fonts lack distinct glyphs for the seven partial-height blocks and
  fall back to rendering them all as a solid block, while the full block
  (█, used elsewhere for the winrate progress bar) is far more broadly
  supported on its own - consistent with the reported symptom. ASCII
  density characters render identically in any monospace font. Default
  remains Unicode (off). Also toggleable at runtime with the
  `asciisparkline` command and persisted via `saveconfig`.

## [1.22.0] - 2026-07-23

### Changed
- **SGF save/load command naming was inconsistent**: saving offered
  `sgf`/`export` (two names, one pattern) while loading only offered
  `loadsgf` (a different pattern) - neither name paired with the other.
  Added `savesgf` (pairs with `loadsgf`) and `import` (pairs with
  `export`), so both naming conventions now work consistently: `sgf` /
  `export` / `savesgf` all save, `loadsgf` / `import` both load.

## [1.21.1] - 2026-07-23

### Fixed
- **A crash mid-analysis reported no stderr diagnostic** if the engine
  died specifically between the collection window ending and the
  follow-up "interrupt" command being sent - the error surfaced as a bare
  `failed writing to engine: [Errno 32] Broken pipe` instead of the usual
  full crash report. Cause: `_write()`'s own failure path raised a plain
  `EngineError` directly, never going through `_crash_error()` - the only
  place that actually attaches stderr - unlike every *read*-side failure,
  which already did. A broken pipe on write is just as strong evidence
  the process died as an empty read is; now handled the same way.
  Reproduced and verified against a process killed just before a write
  attempt: the error now correctly includes the engine's stderr, letting
  this be diagnosed the same way as the (likely related) Pachi tree-
  reallocation crash documented in earlier versions.

## [1.21.0] - 2026-07-23

### Fixed
- **An engine that spawns successfully as a process but then exits almost
  immediately** (e.g. KataGo rejecting a bad/placeholder model or config
  path in `--engine2-args`) went undetected: `GTPEngine.start()` only
  catches the binary itself not existing, not this. The app would
  silently continue and send `boardsize`/`komi`/`clear_board`, each
  separately (and confusingly) failing with a bare "error: engine is not
  running" - three near-identical, uninformative messages - before still
  announcing the game/spectator-mode as ready, even though it wasn't.
  Reported from a real case: `--engine2 katago --engine2-args "gtp
  -model model.bin.gz -config gtp.cfg"` (the literal placeholder paths
  from this README's own example, copy-pasted without substituting real
  files) died in exactly this way. Now, after starting, the app gives the
  process a brief moment to actually run, then verifies it's still alive
  before sending any commands - if not, a single clear message names
  which engine (`--engine` or `--engine2`), the exit code, a nudge to
  check for leftover placeholder paths, and the engine's own stderr for
  diagnosis, instead of the previous pile of generic errors.
- `GTPEngine` gained a public `read_stderr()` helper (previously only
  available internally via `_crash_error()`) so `app.py` can pull
  diagnostic stderr for cases like this that aren't a mid-command crash.

## [1.20.1] - 2026-07-23

Requested review of `CHANGELOG.md` and both READMEs for errors and
inconsistencies, plus a new section on using a Python virtual environment.

### Fixed
- Analysis-mode docs still said `analyze` shows results "for your color"
  - stale since 1.20.0 made it follow whoever is actually to move
    instead. Updated in both READMEs.
- `CHANGELOG.md` itself checked for version-number ordering/duplication,
  and both READMEs checked for unbalanced code fences and internal anchor
  links (`#config-file`, `#handicap`, etc.) actually resolving to a
  matching header - no issues found beyond the one above.

### Added
- A dedicated "Using a virtual environment" section in both READMEs:
  creating a `.venv`, activating it (macOS/Linux and both Windows
  shells), installing dependencies without `--break-system-packages`,
  running the app, and deactivating when done.

## [1.20.0] - 2026-07-23

A requested deep audit of both `app.py` and `gtp_engine.py` for hidden
bugs turned up several genuine, previously-unreported issues, on top of a
follow-up fix to 1.19.0's analysis-detection fix.

### Fixed
- **Security/safety: global keybindings bypassed the deliberate "type +
  Enter" design.** `g`/`p`/`u`/`a`/`n`/`c` were bound both as App-level
  key bindings *and* handled via the input field's text-command
  dispatch - the two were never reconciled after the 1.5.0 redesign that
  made shortcut letters type visibly and only act on Enter (specifically
  to avoid a bare keystroke misfiring, since these letters are also valid
  board columns). Whenever focus was anywhere other than the input field
  (e.g. the log panel, reached via Tab to scroll with Home/End), a
  *single keypress* would fire the action instantly, completely
  bypassing that protection - worst case, a stray `n` silently starting
  a new game and discarding the one in progress. Removed the global
  bindings entirely (dead code now, since they were only reachable this
  way); `h` and `q`/Ctrl+C remain, as they're safe (a harmless panel
  toggle and the intentional emergency-exit shortcut).
- **`stream_analyze`'s "supported" detection made more robust.** The
  1.19.0 fix assumed the leading GTP "=" marker and the first "info ..."
  content always share one line - true for at least one real engine
  tested, but not verified as universal. Now handles either wire shape:
  "= info move ..." combined on one line, or a bare "=" line followed by
  a separate "info move ..." line, reclassifying from "looks like a
  short response" to "active stream" the moment "info " content is seen,
  rather than committing to one interpretation from the first line alone.
- **Config file values were never validated**, unlike CLI flags (which
  argparse validates automatically) - a typo or wrong type in
  `~/.gotui.json` (e.g. `"color": "x"`) would silently misbehave deep in
  the app instead of failing clearly. Added type coercion and range/
  choices validation for every config-file-backed setting, run right
  after resolving CLI flags against the config file.
- **`COORD_RE` only accepted board columns A-T (19x19 max)**, while the
  SGF conversion code already supported the full 25-letter GTP alphabet
  (A-H, J-Z). A configured board size above 19x19 would have made valid
  coordinates on columns U-Z unplayable. Widened to match.
- **`human_undo()` always forced `side_to_move` to `human_color`**,
  which only happened to be correct in the specific case where undo is
  invoked right after a normal human-move-triggers-auto-engine-reply
  round completed. Whenever `g` was used to make an extra move manually
  (in either normal or spectator mode) and `undo` followed, this landed
  on the **wrong side to move** - verified with a reproduction. Now
  computed from the actual remaining move count's parity, correctly
  accounting for handicap games (where White moves first).
- **Spectator-mode manual override only worked for one color.** The
  README already claimed "typing a coordinate yourself still works if
  you want to override a move" without qualification, but `human_move`/
  `human_pass` were hardcoded to `human_color` - overriding the *other*
  side was rejected as "not your turn". Fixed to allow overriding
  whichever side is actually to move when in spectator mode (unchanged
  outside it); after an override, spectator mode now waits for `g` again
  rather than auto-continuing, consistent with its normal step-by-step
  pacing.
- **`analyze` was hardcoded to `human_color`** for both which color's
  perspective to analyze from and (implicitly) always used the primary
  engine - meaningless in spectator mode (where `human_color` is
  arbitrary) and potentially wrong even in normal mode if analysis is
  requested when it isn't actually the human's turn. Now analyzes from
  whoever is actually to move, using the engine responsible for that
  color.
- A stale binding description ("Play both sides once" for `g`) left over
  from before the 1.16.0 change to single-half-move semantics.

## [1.19.0] - 2026-07-23

### Fixed
- **Root cause found for repeated "analysis failed: timed out reading the
  engine's response" errors, including against `lz-analyze` directly (not
  just the `kata-analyze` auto-fallback path).** Per KataGo's own GTP
  extension spec, a *working* analysis stream's very first line is still
  framed as a normal GTP response - it starts with the standard "="
  success marker, immediately followed by the first "info move ..."
  content on the *same* line (e.g. "= info move D4 visits ..."). The
  previous detection logic checked only "does the first line start with
  = or ?" to decide whether an engine supports the command at all - but a
  genuinely *unsupported* command's response also starts that way, so
  this could never actually tell the two cases apart. A perfectly
  working analysis stream could be (and evidently was, against a real
  Pachi engine using `lz-analyze` directly) misidentified as
  "unsupported", causing the code to wait for a short-response blank-line
  terminator that would never come until the stream was manually
  interrupted much later - producing exactly the observed timeout.
  Fixed by checking for actual "info " content instead, which is the
  real defining feature of a working stream per the spec, regardless of
  any leading GTP status marker; that marker is now stripped from the
  first line rather than misread as "this is the whole response".
- `fake_katago.py`'s simulated analyze stream didn't include this leading
  "=" marker on its first line either, which is exactly why this bug went
  unnoticed in testing - fixed to match the real protocol, and the
  now-corrected logic was verified against it (previously would have
  falsely reported "unsupported" and taken a full `ANALYZE_HANDSHAKE_TIMEOUT`
  instead of the ~1s the analysis window actually needed).

## [1.18.2] - 2026-07-23

### Fixed
- `stream_analyze()`'s "this engine doesn't support the command" detection
  path (triggered when the configured `--analyze-cmd`, e.g. `kata-analyze`,
  isn't implemented) could take up to *two* full `ANALYZE_HANDSHAKE_TIMEOUT`
  windows (16s with the 8s default) instead of one: the initial peek and
  the subsequent "read the rest of the normal response" loop each got
  their own fresh deadline. Observed in practice: an engine's reply to an
  unsupported command failed to arrive promptly a few moves into a game
  (after working fine on a fresh board earlier), producing a confusing
  "timed out reading the engine's response" a full 8s later than
  expected. Both reads now share a single overall deadline, halving the
  worst case - a clean "unsupported command" response should complete
  near-instantly regardless, so there was never a good reason for this
  detection step alone to need up to 16 seconds.

## [1.18.1] - 2026-07-23

### Changed
- If the engine dies during `analyze` (crash or a stream-interrupt
  timeout), the app now immediately marks the game as over and tells you
  to `restart`, instead of only discovering the dead engine on your next
  move. Both failure modes leave the engine's pipe in a state where an
  abandoned response could still arrive later and confuse the next read,
  so treating it as compromised right away - rather than waiting for the
  next command to fail with "engine is not running" - is more honest
  about what actually happened and saves a confusing extra step.
- Reproduced the same Pachi-internal crash a second time (tree
  reallocation 200→400 MB while starting to ponder for `analyze`), on the
  same specific build ("Pachi 12.90 (Jowa)" with an embedded external
  KataGo engine). The app's own crash detection continues to work
  correctly (clean report with full stderr, no hang); this looks like a
  genuine thread-safety issue in that particular engine build during
  concurrent tree reallocation while analyzing/pondering, not something
  fixable from this app's side. Documented a practical mitigation in the
  README: set a larger `max_tree_size` up front (e.g. 800+) so a short
  analysis window doesn't trigger a reallocation at all.

## [1.18.0] - 2026-07-23

### Added
- **`--genmove-timeout SECONDS`**: gives up waiting for a single `genmove`
  after this many seconds instead of waiting forever (default: 0 =
  disabled/unbounded, unchanged behavior). For engines that occasionally
  think far past their own configured time budget, or hang outright -
  observed with a specific Pachi build (12.90 "Jowa" with an embedded
  external KataGo engine) thinking 1555s despite a ~690s configured
  budget (600s main + 3×30s byoyomi). After a timeout, the engine is
  treated as compromised (its abandoned response could still arrive
  later and confuse the next read) and the game ends, prompting the
  person to `restart` before continuing - which is much faster than
  losing the whole session to Ctrl+C. Also settable at runtime via `set
  genmove-timeout <seconds>` and persisted via `saveconfig`.
- `GTPEngine.send()` gained an optional `timeout` parameter (default
  `None` = unbounded, matching prior behavior for every other call site).

### Changed
- `gtp_engine.py`'s `API_VERSION` bumped to 3 (app.py now depends on
  `send()`'s new `timeout` parameter) - the version-consistency check
  added in 1.14.3 will catch a mismatched pair of files as usual.

## [1.17.0] - 2026-07-23

Implements the four "next steps" suggested in the README's previous
version, in full.

### Added
- **SGF import (`loadsgf <filename>`).** Reads board size, komi, handicap,
  and the move sequence from an SGF file and replays it against the
  engine - resume a saved game or step through it move by move. A
  deliberately simple linear-mainline reader (no variation/branch
  support), which is exactly what this app's own export produces and
  covers typical single-line game records generally.
- **Handicap stones (`--handicap N`).** Places N fixed handicap stones for
  Black via the engine's `fixed_handicap` GTP command at game start (and
  on `new`/`restart`), and correctly sets White to move first afterward.
  Recorded in SGF export as `HA[N]`/`AB[...]` properties, and round-trips
  correctly through `loadsgf`.
- **Config file (`--config`, default `~/.gotui.json`).** Any of the
  regular CLI options (engine, engine-args, size, komi, handicap, color,
  time control, analysis settings, log file, live-graph) can be given a
  default via a JSON config file instead of retyping them every launch;
  an explicit CLI flag always overrides the config file. New in-app
  commands: `set <key> <value>` changes a setting for the next `new`/
  `restart` (e.g. `set size 19`), and `saveconfig [filename]` writes the
  current session's settings to the config file for next time.
- **Engine-vs-engine spectator mode (`--engine2`, `--engine2-args`).**
  Runs a second, independent engine process playing White (the first
  plays Black), so you can watch two different engines play each other
  (e.g. Pachi vs. KataGo) instead of one engine playing itself via `g`.
  Both engine processes are kept in sync via mirrored setup/play/undo
  commands; `genmove`/`time_left` are routed to whichever engine is
  responsible for the color to move, and its resulting move is relayed to
  the other engine so both maintain matching internal boards. Works with
  all existing features (time control, handicap, SGF export/import,
  restart-on-crash) - the title bar shows both engines' names while
  active.

### Changed
- `new_game()` now resends `boardsize`/`komi`/`time_settings` (previously
  only `restart_engine()` did) - otherwise a `set size`/`set komi`/time-
  control change would silently not take effect on the next `new`.

### Testing
- `mock_engine.py` now supports `fixed_handicap`, so handicap games can be
  tried out without a real engine.
- New `mock_engine2.py`, an identical copy for trying out spectator mode
  (`--engine2`) without needing two real engines installed.

## [1.16.1] - 2026-07-23

### Fixed
- **`restart` couldn't actually recover from a truly stuck engine
  operation** - the exact situation it exists for. Cause: `restart` was
  dispatched through the same lock-gated worker path as every other
  command, so if some other operation was genuinely hung (holding the
  engine lock forever), `restart` would just report "still busy" forever
  too, instead of ever running. Fixed by giving `restart` its own
  dispatch: it now kills the engine process immediately and
  unconditionally, bypassing the lock entirely - this is what actually
  unblocks the stuck operation (its blocked read gets EOF and lets it
  finish, releasing the lock) - and only then waits briefly for that
  release before running the actual reinitialization under the lock as
  normal. Verified against a genuinely-hung fake engine: restart now
  recovers in ~2 seconds instead of hanging forever.

## [1.16.0] - 2026-07-23

### Changed
- `g` (genmove) now only plays a single half-move (ply) for whoever is
  currently to move, instead of automatically chaining into the other
  side's reply too. Press `g` again if you also want the engine to play
  the other color. This reverts the "full round" behavior from 1.5.0/
  1.15.0, based on feedback that it was confusing when the second,
  automatically-chained genmove took a long time and looked like a hang.
  `force_full_round()` renamed to `force_genmove()` accordingly.

## [1.15.0] - 2026-07-23

### Changed
- Clarified what `g` (force_full_round) actually does: it plays a move for
  *both* sides in one action, holding the engine lock for the whole thing.
  If pressed while it's still the human's own turn (e.g. right at game
  start), this generates the human's move too, then immediately starts
  generating the other side's move as well - which can look like a hang
  if the second `genmove` also takes a long time (the engine lock is
  legitimately still held). The app now logs a status line before each
  half of the round, and the "still busy" message explains this
  possibility instead of just saying "please wait".

## [1.14.3] - 2026-07-23

### Added
- A version-consistency check between `app.py` and `gtp_engine.py`: if the
  two files ever get out of sync (e.g. only one was replaced when
  updating - which caused a real `TypeError: stream_analyze() got an
  unexpected keyword argument 'on_info'` crash for one user, since their
  `app.py` was new but `gtp_engine.py` was an older copy), the app now
  exits immediately with a clear message telling you to re-download both
  files together, instead of crashing deep inside a worker thread with a
  confusing traceback.

## [1.14.2] - 2026-07-23

### Changed
- README "next steps" section: removed the live winrate graph and SGF
  export entries (both implemented in 1.14.0), replaced with fresh
  suggestions - SGF import/`loadsgf`, handicap stones, per-move analysis
  comments in SGF export, a config file for defaults, and an engine-vs-
  engine spectator mode with two different engines.

## [1.14.1] - 2026-07-23

### Changed
- Reordered the help panel and `--help` command list: `/<gtp-command>` now
  appears right after the coordinate/move row, since it's conceptually the
  other "type anything" entry (a move vs. a raw protocol command) rather
  than grouped with the named commands further down.

## [1.14.0] - 2026-07-23

### Added
- **Live winrate graph during analysis.** A bar (`#analysis-bar`, above the
  board) now updates in real time while `analyze` runs, showing the top
  move, a filled/empty progress bar, the current winrate percentage,
  visit count, and a Unicode sparkline (▁▂▃▄▅▆▇█) of recent winrate
  values - instead of only seeing the final numbers once analysis stops.
  Toggleable via `--live-graph`/`--no-live-graph` (default: on) or the
  `livegraph` command at runtime. Implemented by adding an `on_info`
  callback to `GTPEngine.stream_analyze()`, invoked for each streamed
  "info ..." line as it arrives.
- **SGF export.** The played game (moves, passes, and the result on
  resign/final_score) is now tracked and can be saved as a standard SGF
  file with `sgf` / `export` (optionally followed by a filename; default
  is an auto-timestamped `game_YYYYMMDD_HHMMSS.sgf`). Includes board
  size, komi, player labels, and the result (`RE[...]`) when known.
  Coordinate conversion (GTP letters, which skip "I", to SGF's sequential
  a-z indexing) is handled internally.

## [1.13.0] - 2026-07-23

### Changed
- Help shortcut changed from `?` to `h`. Since `H` is also a valid board
  column, `h` now behaves exactly like the other letter shortcuts (types
  visibly, fires only when submitted alone via Enter) instead of the
  special instant-fire handling `?` had - `?` is now just a normal,
  literal character again. `help` (the full word) is unaffected.

## [1.12.1] - 2026-07-23

### Changed
- Focused log panel border color changed from `$accent` (orange) to
  `$border` (blue), matching the focused input field's color instead of
  clashing with it.

## [1.12.0] - 2026-07-23

### Added
- Board display: some engines (e.g. Pachi) print a status line like
  "Move: 5  Komi: 6.5  Handicap: 0  ..." directly above the coordinate
  header with no separating blank line, reading as one cramped block. A
  blank line is now inserted between them automatically for readability,
  detected by the presence of "Komi" on the line immediately before what
  looks like the header row; boards without such a status line are left
  untouched.

## [1.11.1] - 2026-07-23

### Fixed
- The log panel's border didn't visibly change when it had focus (e.g.
  after Tab). Cause: the border is drawn on the wrapping container
  (`#side`), but focus lives on the `RichLog` widget inside it - a plain
  `:focus` rule on the container never matched. Added a `:focus-within`
  rule instead, with a clearly distinct heavier, accent-colored border
  while focus is anywhere inside the panel.

## [1.11.0] - 2026-07-23

### Added
- `PageUp`/`PageDown` now scroll the log panel directly from the input
  field, without needing to Tab away first. Clicking the scrollbar thumb
  itself is unreliable in many terminal emulators (needs full mouse-
  tracking support that isn't always forwarded, especially over SSH), so
  this gives a reliable keyboard path. `Home`/`End` still jump within the
  typed text as before; use Tab + Home/End on the log panel itself to jump
  to the very top/bottom of the log.

## [1.10.0] - 2026-07-23

### Added
- `--help`/`-h` (already provided automatically by argparse) now also
  prints an epilog covering in-app usage - the full command/shortcut
  reference and several example invocations (basic game, GNU Go, time
  control with resource limits, KataGo analysis, testing without a real
  engine) - not just the CLI parameter list, before exiting.

## [1.9.1] - 2026-07-23

### Changed
- Log file: multi-line entries (e.g. a raw `/showboard` dump) now get a
  timestamp only on the first physical line, with continuation lines
  indented instead of left ambiguously attached after a single timestamp.
  (Confirmed, on request: the log file already captured everything shown
  in the log panel - typed input echoes, GoTUI's own status messages, and
  the raw GTP exchange - since it all funnels through one central
  `log_line()` call; this was a formatting improvement, not a missing-
  content fix.)

## [1.9.0] - 2026-07-23

Full review pass across `gtp_engine.py` and `app.py`; several real bugs
found and fixed, none previously reported.

### Fixed
- **Critical regression from 1.8.0's reader-thread rewrite:** any *normal*
  command (`send()`, used for every ordinary GTP command - not just
  analysis) would hang forever, undetected, if the engine process died
  while a response was pending. Cause: the background reader thread's
  natural termination on EOF was never actually communicated through the
  queue, so an unbounded `queue.get()` (the default for normal commands)
  had nothing to wake it up. Fixed by posting an EOF sentinel when the
  reader loop ends, which each reader re-posts after consuming so any
  number of current or future callers all observe it correctly.
- Crash detection had a race: it required both "reader hit EOF" and
  "process not alive" to report a crash, but `Popen.poll()` can lag
  fractionally behind the pipe actually closing, so a genuine crash
  sometimes still reported as a generic timeout instead of including the
  stderr diagnostic. Now EOF alone is treated as sufficient evidence.
- `engine.start()` failures (e.g. binary not found) were unhandled in both
  `start_game()` and `restart_engine()` - they'd surface as an opaque
  worker-thread exception instead of a clear message in the log panel.
- Help panel was missing the newly-added `q` shortcut on the `quit` row
  (added in 1.8.0's Footer cleanup, but the help panel itself wasn't
  updated to match).
- Broadened a couple of log-file exception handlers from `OSError` to
  `Exception`, since a logging failure should never be able to crash the
  app regardless of the exact exception type involved.

### Changed
- The module-level docstring/usage summary at the top of `app.py` was out
  of date (missing `restart`, `clear`/`cls`, `help`/`?`, `q`); updated to
  match the current command set.

## [1.8.0] - 2026-07-23

### Fixed
- **Analysis could hang indefinitely against some engines (e.g. Pachi).**
  Root cause was two-fold:
  1. The previous fix for engine-crash detection used a fresh reader
     thread per bounded read attempt to implement timeouts. If a read
     timed out, that thread kept blocking on the real, blocking
     `readline()` in the background; a subsequent read attempt then
     spawned *another* concurrent reader on the same stream, and the two
     raced for whatever data arrived next - silently corrupting/
     reordering the protocol stream instead of just timing out cleanly.
  2. There was no bounded wait around the handshake after interrupting a
     stream at all in some code paths, so a genuine protocol mismatch
     (e.g. an engine not answering the interrupt the way KataGo/Leela Zero
     do) could block forever.
  Rewrote `gtp_engine.py`'s line-reading around a single persistent
  background reader thread per engine process (started once, for the
  whole lifetime of the process) feeding a thread-safe queue; all reads -
  bounded or unbounded - just pull from that one queue. This eliminates
  the race entirely, and every wait during analysis start/stop is now
  bounded, so a mismatched protocol produces a clear timeout error instead
  of hanging the app.

### Added
- `q` now works as a shorthand for `quit` (typed + Enter), alongside the
  existing `quit`/`exit`.

### Changed
- Cleaned up the Footer: it used to show every shortcut (`g`, `p`, `u`,
  `a`, `n`, `c`, `?`) in addition to the dedicated help panel already
  covering them. Now it only shows `Quit`, since that's the one thing
  that's always safe to keep visible regardless of context.

### Fixed
- Help panel wording: "clear this log panel" → "clear the log panel".

## [1.7.0] - 2026-07-23

### Added
- `--log-file` option: appends a plain-text copy of everything shown in the
  log panel to a file (default: `go_tui.log`; pass an empty string to
  disable). Each session is separated by a header line with the timestamp,
  engine, and board size. Markup is stripped for readability.

### Changed
- Cleaned up redundant, partially-duplicated UI text now that the help
  panel exists: the input placeholder and the hint bar above it used to
  each list a different subset of commands/shortcuts. Both now just point
  to the help panel (`? for help`) instead of repeating its contents.

## [1.6.0] - 2026-07-23

### Added
- `restart` command: kills the current engine process (if still around)
  and starts a completely fresh one, resending boardsize/komi/
  time_settings and clearing the board - lets you recover from an engine
  crash (e.g. some engines are known to crash during analysis) without
  quitting the whole app. Deliberately has no single-letter shortcut,
  like `resign`, since it's destructive enough to not want it firing from
  a stray keypress.

### Fixed
- The "engine terminated during analysis" error (raised when the engine
  process itself dies, e.g. crashes) didn't include the engine's stderr
  output, unlike the equivalent error for normal commands - made it hard
  to tell why the engine actually died. Now includes stderr consistently
  everywhere the engine process can be detected as gone.

## [1.5.0] - 2026-07-23

### Changed
- Simplified the single-letter shortcuts (`g`/`p`/`u`/`a`/`n`/`c`): they now
  type visibly into the input field like any other character, instead of
  being held in an invisible "pending" state while waiting for a follow-up
  key. Whether a submitted single letter should be treated as the shorthand
  is now decided at Enter, once the full text is known. This removes an
  entire class of edge cases from the previous debounce-based approach, and
  fixes the underlying complaint that pressing a shortcut with nothing
  after it gave no visible feedback at all.
- Every submitted command (typed word, coordinate, or single-letter
  shorthand) is now echoed into the log panel (`> ...`) as soon as it's
  submitted, so it's always clear that an input was actually registered.

### Documented
- Noted that high CPU/RAM usage with long time controls against Monte-
  Carlo engines like Pachi is expected engine behavior (more thinking time
  = a bigger search tree), not a TUI issue, and documented Pachi's
  `threads=`/`max_tree_size=` engine options (via `--engine-args`) to cap it.

## [1.4.0] - 2026-07-23

### Added
- Automatic fallback between the two known streaming-analysis command
  names (`kata-analyze` / `lz-analyze`): if the configured one isn't
  supported, the app now automatically tries the other before giving up,
  and remembers the working one for the rest of the session. This fixes
  `analyze` working with Pachi out of the box - Pachi implements
  `lz-analyze` (the Leela Zero format), not `kata-analyze` (our default),
  so it previously always reported "not supported" against Pachi even
  though Pachi does have an analysis mode.

## [1.3.1] - 2026-07-23

### Fixed
- The 1.3.0 board-alignment normalization was too aggressive: it rewrote
  the row-number prefix unconditionally, which broke already-correctly-
  aligned output from engines using a different (but internally
  consistent) convention than assumed - this regressed Pachi's board
  display (header and top/bottom border shifted right) even though only
  GNU Go's output was actually inconsistent. Normalization now only
  touches the text when a genuine inconsistency is detected (row prefixes
  differing from each other, or from the header's indent); already-
  consistent output - whatever its convention - is left completely
  untouched.

## [1.3.0] - 2026-07-23

### Fixed
- Board coordinate header row could still misalign relative to the stone
  rows for engines that format single- vs double-digit row numbers
  inconsistently in their own `showboard` output (a real quirk in some
  engines, not something we can rely on them getting right). The app now
  normalizes the row-number prefix width itself before displaying the
  board, regardless of what the engine sends.
- Typing a coordinate that starts with a shortcut letter (`a1`, `g16`,
  `p5`, `n3`, `c10`, ...) could misfire as the shortcut action instead of
  being typed, if there was any pause before the next character (e.g.
  while thinking of the digit). Root cause: the shortcut debounce used a
  fixed timer, which is fundamentally unreliable since normal typing
  pauses can easily exceed any reasonable timeout. Removed the timer
  entirely - the app now waits for whatever key actually comes next
  (Enter fires the shortcut; a digit or letter continues the word/
  coordinate) instead of guessing based on elapsed time.
- Pressing `analyze`/`a` against an engine that doesn't support streaming
  analysis (e.g. GNU Go, Pachi) permanently hung the engine lock, making
  the app unusable until quit. Cause: such engines answer the analyze
  command like any other unknown command (a normal, single response) -
  not with a stream of `info ...` lines - which broke the assumption that
  a `follow_up` command was needed to interrupt an ongoing stream. The app
  now detects this case up front and shows a clear "not supported" message
  instead of hanging.

## [1.2.0] - 2026-07-23

### Added
- English `README.md` (previously German-only)
- German README moved to `README_de.md`; both are now maintained in
  parallel going forward, with a language-switch link at the top of each

## [1.1.0] - 2026-07-23

### Added
- `--version` CLI flag to print the app version and exit
- Version number shown in the title bar next to the app name
- This CHANGELOG.md

### Fixed
- The board's coordinate header row (`A B C D E F G H ...`) was misaligned
  relative to the stone rows below it, shifted left. Cause: the GTP client
  applied a blanket `.strip()` to the full multi-line response text, which
  ate the meaningful leading whitespace of the first content line (the
  header) while leaving the internal rows untouched. Now only stray
  leading/trailing newlines are trimmed, not spaces.

## [1.0.0] - 2026-07-23

Initial release: a Textual TUI for playing Go against any GTP engine
(Pachi, GNU Go, KataGo, Leela Zero, ...).

### Added
- Board display via the engine's own `showboard` output, so the app never
  has to reimplement Go rules (captures, ko, scoring) itself
- Time control: main time + Japanese byoyomi, with a live clock bar showing
  whose turn it is and how long they've been thinking
- Analysis mode for KataGo/Leela Zero (`kata-analyze` / `lz-analyze`),
  showing top candidate moves with winrate/visits/score
- Commands: play a move by coordinate, `pass`, `undo`, `resign`,
  `genmove`/`g` (play one full round for both sides), `analyze`/`a`,
  `new`/`newgame`/`n`, `clear`/`cls`/`c`, `help`/`?`, raw GTP via a leading
  `/`, and `quit`
- Single-letter shortcuts (`g p u a n c ?`) work directly in the input
  field without needing to Tab away first, with debounce logic so typing
  words like "pass", "undo", "analyze" (which start with the same letters)
  still works normally
- Toggleable help panel below the play area
- Persistent shortcut hint bar (accurate regardless of input focus, unlike
  Textual's Footer which only reflects the currently-focused widget)
- Mock engines (`mock_engine.py`, `fake_katago.py`) for trying the app out
  without a real Go engine installed

### Fixed (accumulated during development)
- Engine communication runs in a background thread with a lock, so the UI
  - including Ctrl+C - always stays responsive even if the engine hangs or
  two actions would otherwise race on the same engine process
- Ctrl+C/quit forcibly kills the engine process instead of waiting on it
- Sending an empty raw GTP command (a bare `/`) no longer hangs the app
- Board panel no longer word-wraps mid-character on wide boards (19x19,
  or Pachi's parenthesized last-move marker); it clips cleanly instead
- Log panel no longer needs a horizontal scrollbar or clips text: fixed
  `RichLog`'s `min_width` default (78) forcing wrapping wider than the
  actual panel
- Disabled `RichLog`'s automatic `ReprHighlighter`, which was recoloring
  quoted substrings and punctuation inside our own status messages
