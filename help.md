Type a command below and press Enter. The letters in parentheses are a
shorthand for the full word - it also needs Enter, it doesn't fire on
its own (see the README for why).

## Starting

- **gotui** - the finished program needs no Python (from the sources: `python app.py`)
- **gotui --engine gnugo --engine-args "--mode gtp"** - another engine than Pachi
- **gotui --board graphic --size 9** - wooden board, 9x9
- **gotui --help** - all options

## Game

- **D4, G16, ...** - play a move at that coordinate
- **pass** (p) - pass
- **undo** (u) - undo the last exchange (also revokes a resignation)
- **resign** *[b|w]* - resign the game (no shortcut - can't resign by accident); in spectator mode, specify which side ("resign b" / "resign w")
- **genmove** (g) - play one move for whoever is to move (press again for the other side)
- **autoplay** (ap) - repeatedly genmove until the game ends or `break` stops it (both sides in normal mode, alternating engines in spectator mode)
- **break** (br) - stop a running autoplay after the current move finishes
- **analyze** (a) - short position analysis (KataGo, Leela Zero, Pachi)
- **analyze on / off** (a on) - keep analyzing until switched off, restarting after every move; the board marks and one line under the board stay up to date
- **analyze avoid / allow** *<points>* - analyze without these next moves, or only these (KataGo), e.g. `a avoid D4 E5`, `a allow A1:E5`
- **hint** (ht) - name a good move for whoever is to move, without playing it
- **score** (so) - estimated score right now (GNU Go, KataGo)
- **playfrom** (pf) - in review mode: drop the later moves and play on from there (the old game is saved first)
- **comment** (cm) *[text|-]* - show, write or delete the comment of the last move (or the one shown in review)
- **info** *[field text|-]* - show the game's info or change it, e.g. `info event "Club night"`; fields: black, blackrank, white, whiterank, event, date, name, result
- **setup** (su) *b|w|- <points>* - set up black or white stones, or remove them, before the first move; **setup to** *b|w* says who starts, **setup clear** empties the board
- **draw** *triangle|square|circle|cross|letter|number <points>* - mark points of the shown position, e.g. `draw tr D4 F3`; **draw text** *<point> <label>* labels one, **draw clear** *[points]* removes marks
- a **coordinate** or **pass** in review mode adds that move as a new variation
- **promote** (pr) - in review: make the shown line the game; the old one stays as a variation
- **delete** (del) - in review: delete the shown move and all that follows it (type it twice if that is more than one move)
- **var** (v) *<n>* - in review mode: follow variation n of a loaded SGF
- **tree** (tr) - open or close the game tree left of the log (below it in a narrow window); it shows the line you are looking at, where it branches all continuations are numbered as `var` knows them (open ▾, closed ▸), and in review mode the graphic board shows the numbers too
- **guess** (gu) *<file> [b|w]* - replay a game and guess each next move; `exitreview` stops
- **compare** (cp) *[auto]* - both engines analyze the position, side by side with a winrate history each (spectator mode)
- **tournament** (to) *<n>* - n games between the two engines with alternating colors and a tally (spectator mode); `break` stops
- **dead** (dd) *[points|none|off]* - count the board with the dead stones you mark: each point toggles its group; after two passes a marked count is the result, `off` restores the old one
- **nextmistake** (nm) / **prevmistake** (pm) - in review mode: jump to the next or previous move the analysis found to be an inaccuracy, mistake or blunder
- **mark** (mk) *good|bad|hotspot|-* - mark the last move (or the one shown in review) as good `!`, bad `?` or hotspot `★`, shown in the tree; `-` removes the marks
- **nextmark** (nk) / **prevmark** (pk) - in review mode: jump to the next or previous marked move
- **stats** (st) *[apply]* - results of your games against the engine and a suggested handicap and komi for the next one; `apply` takes it over
- **numbers** (mn) *[n|off]* - number the last n moves on the board (default 5)
- **territory** (te) - toggle who is likely to own which point, drawn on the board and updated after every move (KataGo)
- **autoanalyze** (aa) - toggle silent analysis after every move, saved as SGF comments; also flags costly moves (Blunder/Mistake/Inaccuracy); needs an engine that can analyze (KataGo, Leela Zero)
- **graph** (gr) - toggle the whole-game graph, shown under the board, or in the box above the log if there is no room (needs autoanalyze); stays on and keeps updating until toggled off again
- **graph winrate** / **graph score** - show the winrate or the score lead (KataGo); one at a time
- **pv** *[a-e]* - the sequence the engine expects after that candidate of `analyze`, numbered on the graphic board and written to the log; `pv` alone or the next move removes it (KataGo, Leela Zero)
- **heat** - on the graphic board `analyze` shows coloured fields instead of letters: ★ best move, digit = points lost, + ten or more (KataGo)
- **new / newgame** (n) *[9|13|19]* - start a fresh game (board + clock reset); `new 19`, `n 13` or `n 9` picks the board size
- **restart** - restart the engine process (if it crashed; no shortcut), replaying the game so far (not a new game)
- **savesgf / export** (ex) - save the game so far as an SGF file (optional filename arg)
- **loadsgf / import** (im) *<file>* - load an SGF file and replay it (resume or step through a game)
- **autosave** (as) - toggle saving the game to a fixed file after every move
- **review** (rv) *[n]* - enter review mode at move n (default: the latest), non-destructively
- **back / forward** (b / f) *[n]* - step n plies back/forward while in review mode (default: 1)
- **bb / ff** (first / last) - jump to the start / end of the shown line while in review mode
- **find** (fd) *<point|text>* - in review: next move on that point, or next comment with that text, in all variations; **find** alone goes on
- **nextfork** (nf) / **nextcomment** (nc) - in review: jump to the next branch or comment
- **exitreview** (er) - leave review mode, back to live play
- **/&lt;gtp-command&gt;** - send a raw GTP command, e.g. `/showboard`, `/final_score`

## Application

- **clear / cls** (c) - clear the log panel
- **set** *<key> <val>* - change a setting for the next game, e.g. `set size 19`
- **saveconfig** (sc) - save current settings as defaults for next launch
- **saveconfig --profile** *<name>* - save them as a named profile (start with `--profile <name>`)
- **livegraph** (lg) - toggle the live winrate bar/sparkline during analyze
- **set notify** *<val>* - alert when it's your turn again: off/bell/os/both
- **help** (h) - toggle this panel
- **quit** (q) - exit (Ctrl+C always works too, even if the engine hangs)

---

*Up/Down bring back earlier input. On the graphic board (`--board graphic`)
a mouse click on a point plays there, and `analyze` marks its candidates
with the letters A to E. With `autoanalyze` on, a blunder of yours comes with
the offer to `undo` it.*

*Frames, lines and title bar are light green (`#c8cea5`); start with
`--line-color blue` (or a value like `#2e7d32`), or set `"line_color"` in
`~/.gotui.json`, for another color. This help panel stays orange.*

*Tip: PageUp/PageDown scroll the log panel right from this input field
(clicking the scrollbar itself is unreliable in many terminals). This
help panel scrolls too, if it doesn't all fit at once. In the browser
(`serve.py`) you can swipe a panel or drag its scrollbar. It fills the room the
board leaves free, so it is higher on 9x9 than on 19x19. A click on a panel
leaves the keyboard with the input line.*

---

*GoTUI is free software under the GNU GPL, version 3 or later, without any
warranty (see LICENSE).*
