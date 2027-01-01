# GoTUI (Textual + GTP)

*[English version](./README.md)*

**Webseite:** <https://silitho.github.io/GoTUI/de/>

<p align="center"><img src="./docs/screenshot.png" width="600" alt="GoTUI im Terminal: eine 13x13-Partie in der Durchsicht auf dem grafischen Brett, mit Spielbaum und Varianten"></p>

**Version 1.64.3** — Änderungen siehe [CHANGELOG.md](./docs/CHANGELOG.md).

Eine schlanke Terminal-UI zum Go-Spielen gegen jede Engine, die das
[Go Text Protocol (GTP)](https://www.lysator.liu.se/~gunnar/gtp/) spricht:
Pachi, GNU Go, KataGo, Leela Zero, ...

Analog zu einer UCI-TUI für Schach, nur dass GTP noch einfacher ist: reines
zeilenbasiertes Text-Protokoll ohne Handshake. Die App startet die Engine als
Subprocess, spielt Kommandos per stdin/stdout aus und lässt die Engine selbst
das Board zeichnen (`showboard`) — Schlagen und Ko bleiben damit Sache der
Engine. Nur aufgebaute Stellungen, Varianten und das Zählen mit toten Steinen
berechnet GoTUI selbst.

Alle Engine-Kommunikation läuft in einem Hintergrund-Thread; die Oberfläche
(inkl. Ctrl+C zum Beenden) bleibt dadurch immer bedienbar, selbst wenn eine
Engine mal nicht antwortet.

## Setup

Du brauchst eine Go-Engine, zum Beispiel Pachi oder GNU Go (`brew install pachi` oder `brew install gnu-go`).
GoTUI selbst braucht kein Python: jedes [Release](https://github.com/silitho/GoTUI/releases/latest) enthält das
fertige Programm als einzelne Datei,
[`gotui-macos-arm64.tar.gz`](https://github.com/silitho/GoTUI/releases/latest/download/gotui-macos-arm64.tar.gz)
(Apple Silicon) und [`gotui-linux-x86_64.tar.gz`](https://github.com/silitho/GoTUI/releases/latest/download/gotui-linux-x86_64.tar.gz).

Einmal als `gotui` installieren (unter Linux die `linux-x86_64`-Namen nehmen und die `xattr`-Zeile weglassen):

```bash
tar -xzf gotui-macos-arm64.tar.gz
xattr -d com.apple.quarantine gotui-macos-arm64   # das Programm ist nicht signiert
sudo mkdir -p /usr/local/bin
sudo mv gotui-macos-arm64 /usr/local/bin/gotui
```

Danach startest du es aus jedem Ordner einfach mit `gotui`:

```bash
gotui                                              # Pachi, die Standard-Engine
gotui --engine gnugo --engine-args "--mode gtp"    # GNU Go
gotui --board graphic --size 9                     # Holzbrett, 9x9
gotui --help                                       # alle Optionen
```

### Start aus den Quellen

Statt des fertigen Programms kannst du das Repository klonen und überall, wo hier `gotui` steht,
`python app.py` verwenden:

```bash
# Python-Abhängigkeiten
pip install -r requirements.txt --break-system-packages   # oder eine venv nutzen — siehe unten
python app.py
```

Siehe [Unterstützte Engines](#unterstützte-engines) unten für GNU Go,
Pachi, KataGo und Leela Zero im Speziellen — jede andere GTP-fähige
Engine sollte auch funktionieren, nur von diesem Projekt ungetestet.

## Unterstützte Engines

Jede GTP-fähige Engine funktioniert mit dieser App, aber diese vier sind
tatsächlich getestet:

- **[Pachi](https://github.com/pasky/pachi)** (Standard, `--engine
  pachi`) — eine klassische Monte-Carlo-Baumsuche-Engine, keine GPU
  nötig. `brew install pachi` auf macOS, oder selbst aus dem Quellcode
  bauen. Unterstützt Streaming-Analyse über `lz-analyze` (nicht
  `kata-analyze` — siehe [Analyse-Modus](#analyse-modus-katago--leela-zero)).
- **[GNU Go](https://www.gnu.org/software/gnugo/)** — eine solide,
  klassische Engine, kein neuronales Netz nötig, gut als leichtgewichtiger
  Gegner oder Plausibilitätscheck. `brew install gnu-go` auf macOS;
  braucht `--engine-args "--mode gtp"` (siehe [Start](#start)).
  Unterstützt **gar keine** Streaming-Analyse.
- **[KataGo](https://github.com/lightvector/KataGo)** — aktuell die
  stärkste frei verfügbare Engine, mit ausgezeichneter Analyse-
  Unterstützung (`kata-analyze`, der Standard-`--analyze-cmd` dieser
  App). Einen vorkompilierten Build für dein System von KataGos eigener
  [Releases-Seite](https://github.com/lightvector/KataGo/releases)
  herunterladen, dazu ein neuronales Netz von
  [katagotraining.org](https://katagotraining.org/) (ein kleines/
  mittleres Netz reicht zum Einstieg — die größten brauchen eine
  leistungsfähige GPU für vernünftige Geschwindigkeit). Einmalig eine
  Config-Datei erzeugen mit `katago genconfig -model
  /pfad/zu/modell.bin.gz -output gtp.cfg`, dann starten mit:
  ```bash
  gotui --engine katago --engine-args "gtp -model /pfad/zu/modell.bin.gz -config /pfad/zu/gtp.cfg"
  ```
- **[Leela Zero](https://github.com/leela-zero/leela-zero)** — das
  Open-Source-Projekt, auf dem KataGo aufbaut; unterstützt ebenfalls
  Streaming-Analyse (`--analyze-cmd lz-analyze`). `brew install
  leela-zero` auf macOS, sonst selbst bauen. Braucht eine separat
  heruntergeladene Netzgewichte-Datei (siehe das Projekt-eigene README
  für aktuelle Download-Links, da es community-gepflegt wird und sich
  die Speicherorte ändern) — die Programmdatei heißt meist `leelaz`:
  ```bash
  gotui --engine leelaz --engine-args "--gtp -w /pfad/zu/weights.txt"
  ```

## Virtuelle Umgebung (venv) nutzen (empfohlen)

Eine virtuelle Umgebung ("venv") gibt diesem Projekt seine eigene,
isolierte Kopie der Python-Pakete, getrennt von deinem systemweiten
Python. Das bedeutet: kein `--break-system-packages`-Flag nötig, keine
Gefahr, dass sich die Abhängigkeiten dieses Projekts mit denen eines
anderen Tools in die Quere kommen, und ein sauberer Weg, später wieder
alles zu entfernen (einfach den Ordner löschen).

**Anlegen** (einmalig, aus dem Projektordner heraus):

```bash
python3 -m venv .venv
```

Das erzeugt einen `.venv`-Ordner mit einer isolierten Python- + pip-Installation.

**Aktivieren** — einmal pro Terminal-Sitzung, bevor irgendetwas
installiert oder die App gestartet wird:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows (Eingabeaufforderung)
.venv\Scripts\activate.bat

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

Die Eingabeaufforderung bekommt dann ein `(.venv)`-Präfix — das ist die
Bestätigung, dass es aktiv ist. Ab diesem Zeitpunkt beziehen sich
`python` und `pip` auf die eigenen Kopien der venv, nicht auf die
systemweiten.

**Abhängigkeiten installieren** (jetzt ohne `--break-system-packages`,
da eine venv nicht "externally managed" ist):

```bash
pip install -r requirements.txt
```

**App wie gewohnt starten**, weiterhin bei aktiver venv:

```bash
python app.py --engine pachi
```

**Deaktivieren**, wenn fertig, um zur System-Python zurückzukehren:

```bash
deactivate
```

Der `.venv`-Ordner und alles darin Installierte bleiben auf der Platte
erhalten — er muss nur einmal angelegt werden. Bei jeder neuen
Terminal-Sitzung reicht `activate` erneut, bevor die App gestartet wird;
eine Neuinstallation ist nur nötig, wenn sich `requirements.txt` ändert.

## Start

```bash
gotui --engine pachi --size 9 --komi 6.5 --color b
```

Optionen:

| Flag                | Default      | Bedeutung                                      |
|---------------------|--------------|---------------------------------------------------|
| `-h`, `--help`      | –            | Bedienung, Parameter und Beispiele ausgeben und beenden |
| `--version`         | –            | Versionsnummer ausgeben und beenden              |
| `--config`          | ~/.gotui.json| JSON-Datei mit Standardwerten für die Optionen unten (jedes CLI-Flag überschreibt sie; siehe [Konfigurationsdatei](#konfigurationsdatei)) |
| `--profile`         | –            | benanntes Einstellungsprofil `~/.gotui/<Name>.json` statt der Konfigurationsdatei nutzen (siehe [Profile](#profile)) |
| `--engine`          | pachi        | Binary-Name oder Pfad der GTP-Engine             |
| `--engine-args`     | –            | zusätzliche CLI-Argumente für die Engine, als EIN gequoteter String |
| `--engine2`         | –            | eine ZWEITE Engine für Weiß — aktiviert den Zuschauermodus (siehe [Zuschauermodus](#zuschauermodus-engine-gegen-engine)) |
| `--engine2-args`    | –            | zusätzliche CLI-Argumente für die zweite Engine    |
| `--size`            | 9            | Brettgröße                                       |
| `--komi`            | 6.5          | Komi                                             |
| `--handicap`        | 0            | Vorgabesteine für Schwarz, über `fixed_handicap` (Weiß zieht dann zuerst; siehe [Handicap](#handicap)) |
| `--genmove-timeout` | 0 (aus)      | Wartezeit auf einen einzelnen `genmove` in Sekunden, statt unbegrenzt zu warten (siehe [Umgang mit hängender Engine](#umgang-mit-hängender-engine)) |
| `--autoplay-auto-restart` | aus    | wenn die Engine während `autoplay` versagt (Absturz/Timeout), neu starten und die Partie fortsetzen statt zu stoppen (siehe [Autoplay](#autoplay)) |
| `--color`           | b            | deine Farbe (`b` oder `w`)                       |
| `--black-name`, `--white-name` | Black, White | Spielernamen im SGF-Export |
| `--black-rank`, `--white-rank` | – | Ränge der Spieler im SGF-Export, z.B. `5k` |
| `--board`           | classic      | `classic` zeigt den `showboard`-Text der Engine, `graphic` zeichnet ein Holzbrett mit Gitterlinien, runden Steinen und markiertem letztem Zug (farbiger Stein und rote Koordinaten: 🔴 ist Schwarz, 🟠 Weiß) (auch `klassisch`/`grafisch`; liest GNU Go, Pachi, KataGo und Leela Zero, sonst erscheint der Text). Auf dem grafischen Brett setzt ein Mausklick auf einen Punkt dort einen Stein |
| `--stats-file`      | `~/.gotui/stats.json` | Ergebnisse beendeter Partien für `stats`; `''` zeichnet nichts auf |
| `--batch-review`    | –            | gespeicherte Partien analysieren, ohne die App zu starten (siehe [Stapelanalyse](#stapelanalyse)) |
| `--batch-overwrite` | aus          | mit `--batch-review`: die Dateien selbst ändern statt Kopien zu schreiben |
| `--move-numbers`    | 0 (aus)      | so viele der letzten Züge auf dem Brett nummerieren; nutzt das grafische Brett (zur Laufzeit: `numbers`) |
| `--line-color`      | `#c8cea5`    | Farbe der Rahmen, Linien und des Titelbalkens, als Name (`green`) oder Wert (`#2e7d32`); die Hilfe bleibt orange. In der Konfigurationsdatei: `line_color` |
| `--rules`           | wie die Engine | `japanese` oder `chinese` (KataGo und GNU Go; siehe [Regeln und Spielstärke](#regeln-und-spielstärke)) |
| `--level`           | volle        | Spielstärke als Rang, `30k` bis `9d` (siehe [Regeln und Spielstärke](#regeln-und-spielstärke)) |
| `--log-file`        | gotui.log    | Datei, in die eine Klartext-Kopie des kompletten Log-Panels (Eingaben, Meldungen, GTP-Verkehr) angehängt wird (leerer String = deaktiviert) |
| `--main-time`       | 0 (aus)      | Grundbedenkzeit pro Seite in Sekunden            |
| `--time-system`     | japanese     | `japanese`, `canadian` oder `fischer` (siehe [Zeitkontrolle](#zeitkontrolle)) |
| `--byoyomi-time`    | 0            | Sekunden pro Byoyomi-Periode (japanese oder canadian) |
| `--byoyomi-periods` | 0            | Anzahl Byoyomi-Perioden pro Seite (nur japanese) |
| `--byoyomi-stones`  | 20           | Züge pro Periode (nur canadian)                  |
| `--fischer-increment` | 0          | Sekunden, die pro Zug zur Grundbedenkzeit addiert werden (nur fischer) |
| `--analyze-cmd`     | kata-analyze | GTP-Streaming-Analysekommando (KataGo: `kata-analyze`, Leela Zero: `lz-analyze`) |
| `--analyze-interval`| 10           | Analyse-Update-Intervall in Centisekunden (engine-seitig) |
| `--analyze-duration`| 3.0          | Sekunden, die eine Analyse läuft, bevor sie gestoppt und angezeigt wird |
| `--live-graph`      | an           | Live-Winrate-Balken/Sparkline während der Analyse (`--no-live-graph` zum Deaktivieren; Laufzeit-Umschaltung mit `livegraph`) |
| `--graph`           | aus          | mit eingeschaltetem Ganzpartie-Winrate-Graph starten, unter dem Brett (braucht `--auto-analyze`; Laufzeit-Umschaltung mit `graph`) |
| `--notify`          | off          | Benachrichtigung, wenn du wieder am Zug bist: `off`, `bell`, `os` oder `both` (siehe [Zug-Benachrichtigung](#zug-benachrichtigung)) |
| `--low-time-stones` | 3            | Benachrichtigung (via `--notify`), wenn nur noch so viele Canadian-Züge übrig sind |
| `--low-time-seconds` | 30          | Benachrichtigung (via `--notify`), wenn Grundzeit/letzte Periode auf diesen Wert sinkt |
| `--auto-analyze`    | aus          | still analysieren und jedem Zug im SGF-Export einen Winrate-Kommentar anhängen (siehe [Automatische Zuganalyse](#automatische-zuganalyse)) |
| `--auto-analyze-duration` | 0.3    | Sekunden pro automatischer Zuganalyse (kürzer als `--analyze-duration`, um flüssig zu bleiben) |
| `--blunder-threshold`    | 20     | Winrate-Punkte, die ein Zug kosten muss (braucht `--auto-analyze`), um als Blunder markiert zu werden |
| `--mistake-threshold`    | 10     | Winrate-Punkte, die ein Zug kosten muss, um als Mistake markiert zu werden |
| `--inaccuracy-threshold` | 5      | Winrate-Punkte, die ein Zug kosten muss, um als Inaccuracy markiert zu werden |
| `--autosave`        | aus          | Partie nach jedem Zug still in eine feste Datei speichern (siehe [Autosave](#autosave)) |
| `--autosave-file`   | autosave.sgf | Pfad für das Autosave |

Beispiel für GNU Go statt Pachi:

```bash
gotui --engine gnugo --engine-args "--mode gtp" --size 19 --komi 7.5
```

## Im Browser und auf dem Tablet

    pip install textual-serve
    python serve.py --host 192.168.0.10 --port 8000 -- --engine katago --board graphic

`--host` ist die Adresse dieses Rechners in deinem Netz; alles hinter `--` geht
an `app.py`. Dann `http://192.168.0.10:8000` öffnen. Auf dem Tablet scrollt ein
Wischen über einen Bereich, der Scrollbalken lässt sich ziehen, ein Tipp ist ein
Klick. Die Bildschirmtastatur kommt, wenn du die Eingabezeile antippst. Wer die Adresse erreicht, kann mitspielen, also nur im eigenen Netz.

## Bedienung

- Koordinate eingeben (z.B. `D4`) → spielt deinen Zug, Engine antwortet automatisch.
- `pass` → passen
- `undo` → letzten Zugwechsel (dein Zug + Engine-Antwort) zurücknehmen; hebt auch eine Aufgabe auf
- `resign` [`b`/`w`] → aufgeben; im Zuschauermodus die Seite angeben (`resign b` / `resign w`) - es gibt kein einzelnes "deine Seite", wenn beide nur Engines sind, die gegeneinander spielen
- `genmove` → einen Zug für die aktuell am Zug befindliche Seite spielen (nochmal eingeben für die andere Seite)
- `autoplay` → wiederholt genmove ausführen, bis die Partie endet oder `break` stoppt - die Engine spielt im Normalmodus beide Seiten, im Zuschauermodus wechseln sich beide Engines ab (siehe [Autoplay](#autoplay))
- `break` → laufendes `autoplay` stoppen, nach Abschluss des aktuellen Zugs
- `analyze` → kurze Stellungsanalyse (siehe unten; KataGo, Leela Zero und Pachi)
- `analyze on` / `analyze off` → analysieren, bis man es wieder ausschaltet (siehe [Dauerhafte Analyse](#dauerhafte-analyse))
- `analyze avoid <Punkte>` / `analyze allow <Punkte>` → ohne diese nächsten Züge analysieren, oder nur diese (KataGo; siehe [Analyse einschränken](#analyse-einschränken))
- `hint` → einen guten Zug für die Seite am Zug nennen, ohne ihn zu spielen (`reg_genmove`; bei KataGo der beste Zug einer Analyse)
- `score` → geschätzter Punktstand inklusive Komi (GNU Go und KataGo)
- `playfrom` → im [Durchsicht-Modus](#zug-für-zug-durchsicht): die Züge nach dem gezeigten verwerfen und von dort weiterspielen; die ganze alte Partie wird vorher in `game_<Zeit>_playfrom.sgf` gesichert
- `numbers` [n|off] → die letzten n Züge auf dem Brett nummerieren (Standard 5; `--move-numbers`); nutzt das grafische Brett
- `comment` [Text|-] → Kommentar des letzten Zugs (oder des in der Durchsicht gezeigten) anzeigen, schreiben oder löschen
- `setup` b|w|- <Punkte> → Steine vor dem ersten Zug aufbauen (siehe [Stellung aufbauen](#stellung-aufbauen))
- eine Koordinate oder `pass` im Durchsicht-Modus → den Zug als neue Variante probieren
- `info` [Feld Text|-] → zeigt die Partie-Infos oder ändert ein Feld (`black`, `blackrank`, `white`, `whiterank`, `event`, `date`, `name`, `result`), z. B. `info event "Vereinsabend"`; `-` löscht es. Ränge, Name, Ereignis und Datum stehen im Kasten über dem Log und werden im SGF gespeichert
- `draw` <Form> <Punkte> → Punkte der gezeigten Stellung markieren oder Markierungen entfernen (siehe [Markierungen](#markierungen))
- `promote` / `delete` → im Durchsicht-Modus: gezeigte Zugfolge zur Partie machen / gezeigten Zug löschen
- `var` / `v` <n> → im Durchsicht-Modus: Variante n folgen (siehe [SGF-Varianten, Kommentare und Raten](#sgf-varianten-kommentare-und-raten))
- `tree` → den Spielbaum links vom Verlauf öffnen oder schließen (siehe [Spielbaum](#spielbaum))
- `guess` <Datei> [b|w] → eine Partie nachspielen und jeden nächsten Zug raten
- `compare` [auto] → beide Engines analysieren dieselbe Stellung (siehe [Engines vergleichen und Turniere](#engines-vergleichen-und-turniere))
- `tournament` <n> → n Partien zwischen den beiden Engines
- `dead` [Punkte|none|off] → mit selbst markierten toten Steinen zählen (siehe [Zählen mit toten Steinen](#zählen-mit-toten-steinen))
- `nextmistake` / `prevmistake` → im Review zum nächsten oder vorigen Zug springen, den die Analyse als Inaccuracy, Mistake oder Blunder bewertet hat
- `mark` good|bad|hotspot|- → den letzten (oder gezeigten) Zug als gut `!`, schlecht `?` oder Schlüsselstelle `★` markieren (SGF `TE`, `BM`, `HO`), `-` entfernt; bei `autoanalyze` und `--batch-review` bekommen Fehler und Patzer das `?` von selbst
- `nextmark` / `prevmark` → im Review zum nächsten oder vorigen markierten Zug springen
- `stats` [apply] → Ergebnisse gegen die Engine und Vorschlag für Vorgabe und Komi (siehe [Partiestatistik](#partiestatistik))
- `territory` → geschätztes Gebiet auf dem Brett ein-/ausschalten (KataGo; siehe [Gebietsanzeige](#gebietsanzeige))
- `autoanalyze` → stille Zuganalyse als SGF-Kommentare ein-/ausschalten (siehe [Automatische Zuganalyse](#automatische-zuganalyse))
- `graph` → Ganzpartie-Graph unter dem Brett ein-/ausschalten (siehe [Winrate-Graph](#winrate-graph); braucht `autoanalyze`) - bleibt an, bis erneut ausgeschaltet
- `graph winrate` / `graph score` → dort die Winrate oder den Punktestand zeigen (Punktestand: KataGo)
- `pv` [a-e] → die erwartete Zugfolge nach einem Kandidaten (siehe [Hauptvariante](#hauptvariante))
- `heat` → farbige Felder statt der Kandidatenbuchstaben (siehe [Heatmap](#heatmap); KataGo, grafisches Brett)
- `new` / `newgame` [9|13|19] → neues Spiel starten (Brett + Uhr zurückgesetzt, gleiche Engine-Sitzung/-Einstellungen); `new 19`, `n 13` oder `n 9` wählt die Brettgröße (andere Größen: `set size`), Komi und Vorgabe bleiben; kann die Engine die Größe nicht, läuft die Partie weiter
- `restart` → Engine-Prozess neu starten (z.B. nach einem Absturz, oder wenn sie wirklich hängt), ohne die App zu beenden — funktioniert auch, wenn die App gerade "busy" meldet, da der Prozess zuerst bedingungslos gekillt wird
- `savesgf` / `export` [Dateiname] → gespielte Partie als SGF-Datei speichern (Standard: mit Zeitstempel)
- `loadsgf` / `import` <Dateiname> → SGF-Datei laden und nachspielen (gespeicherte Partie fortsetzen oder durchgehen)
- `autosave` → Speichern der Partie nach jedem Zug in eine feste Datei ein-/ausschalten (siehe [Autosave](#autosave))
- `review` [n] → nicht-destruktiv Durchsicht-Modus bei Zug n betreten (Standard: zuletzt gespielt) — siehe [Zug-für-Zug-Durchsicht](#zug-für-zug-durchsicht)
- `back` / `forward` [n] → n Halbzüge zurück-/vorblättern im Durchsicht-Modus (Standard: 1)
- `bb` / `ff` (`first` / `last`) → im Durchsicht-Modus: an den Anfang / ans Ende der gezeigten Zugfolge springen
- `find` <Punkt|Text> → im Durchsicht-Modus: nächster Zug auf diesem Punkt oder nächster Kommentar mit diesem Text
- `nextfork` / `nextcomment` → im Durchsicht-Modus: zur nächsten Verzweigung bzw. zum nächsten Kommentar
- `exitreview` → Durchsicht verlassen, zurück zum Live-Spiel
- `/<gtp-kommando>` → rohes GTP-Kommando direkt an die Engine schicken, z.B.
  `/showboard`, `/final_score`, `/komi 7.5`, `/list_commands`

- `help` / `h` → Hilfe-Panel unterhalb des Spielbereichs ein-/ausblenden. Brett
  und Log sind immer gleich hoch; bei offener Hilfe so hoch wie das Brett es
  braucht, die Hilfe nimmt den Rest des Fensters ein
- `clear` / `cls` → Log-Panel leeren
- `set` <Schlüssel> <Wert> → Einstellung für die nächste Partie ändern, z.B. `set size 19` (siehe [Konfigurationsdatei](#konfigurationsdatei))
- `saveconfig` [Dateiname] → aktuelle Einstellungen als Standardwerte für den nächsten Start speichern
- `livegraph` → Live-Winrate-Balken/Sparkline während `analyze` ein-/ausschalten
- `quit` / `q` → beenden

Kurzformen, jeweils gefolgt von `Enter`, genau wie das ausgeschriebene
Kommando:

| Kürzel | Kommando | Kürzel | Kommando |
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
| `v` | `var` | `bb` / `ff` | Anfang / Ende in der Durchsicht |

`resign` und `restart` haben absichtlich keines.

Die Kürzel werden beim Tippen ganz normal sichtbar ins Eingabefeld
geschrieben. Erst bei `Enter` entscheidet die App, was gemeint ist: Ein Kürzel
greift, wenn genau dieses im Feld steht (plus Argument nach einem Leerzeichen,
wie in `rv 12`); eine Koordinate wie `g16` oder ein Wort wie `pass` wird normal
verarbeitet. Auf das Leerzeichen achten: `b3` oder `f3` ist ein Zug, nicht
„3 zurück".

Ctrl+C beendet die App sofort, auch falls die Engine gerade nicht
antwortet. Die Footer-Leiste am unteren Bildschirmrand zeigt bewusst nur
noch "Quit" — alle anderen Kommandos findest du im Hilfe-Panel (`h`).

**Frühere Eingaben:** `Pfeil-hoch`/`Pfeil-runter` blättern wie in einer Shell
durch das, was du vorher eingegeben hast.

**Log durchscrollen:** `Bild-hoch`/`Bild-runter` scrollen das Log-Panel
direkt aus dem Eingabefeld heraus (kein Tab nötig) — praktisch, da ein
Klick auf die Scrollbar selbst in vielen Terminals unzuverlässig ist. Für
ganz nach oben/unten: Tab drücken, bis das Log-Panel fokussiert ist, dann
`Pos1`/`Ende`.
Ein Klick auf ein Panel lässt die Tastatur beim Eingabefeld, und was du
tippst, während das Log sie hat, landet ebenfalls dort.

## Zeitkontrolle

Standardmäßig aus (unbegrenzte Bedenkzeit, wie bisher). Aktivieren mit
`--main-time`, dann ein Stil mit `--time-system` wählen:

```bash
# Japanisches Byoyomi (Standard): 10 Min Grundzeit + 3x30s Perioden
gotui --engine pachi --main-time 600 --byoyomi-time 30 --byoyomi-periods 3

# Canadian Byoyomi: 20 Min Grundzeit + 25 Züge pro 10-Minuten-Periode
gotui --engine pachi --main-time 1200 --time-system canadian \
  --byoyomi-time 600 --byoyomi-stones 25

# Fischer-Zuwachs: 20 Min Grundzeit + 15s werden nach jedem Zug addiert
gotui --engine pachi --main-time 1200 --time-system fischer \
  --fischer-increment 15
```

- **`japanese`** (Standard): eine Byoyomi-Periode, die bei jedem Zug
  frisch zurückgesetzt wird. Dauert ein einzelner Zug länger als die
  Periode, wird eine Periode verbraucht; sind alle Perioden aufgebraucht,
  ist die Zeit abgelaufen.
- **`canadian`**: ein *gemeinsames* Zeitbudget über `--byoyomi-stones`
  Züge (z.B. 25 Züge in 10 Minuten) — wird erst zurückgesetzt, wenn alle
  davon fristgerecht erledigt sind. Läuft die Zeit vorher ab, ist man
  raus, egal wie viele Züge noch übrig waren.
- **`fischer`**: kein Byoyomi — `--fischer-increment` Sekunden werden
  nach jedem fristgerecht abgeschlossenen Zug zur Grundbedenkzeit
  addiert. Ein Zug, der schon für sich genommen die aktuelle Grundzeit
  überschreitet, verliert trotzdem sofort (der Zuwachs belohnt einen
  *abgeschlossenen* Zug, keinen verlorenen).

Die Uhren im Kasten über dem Log zeigen, wer gerade am Zug
ist (`*`-Markierung), das verbleibende Budget im jeweils aktiven Stil, und
wie lange er/sie schon "denkt" (`+Ns`). Die Engine wird vor jedem `genmove`
per `time_left` über ihre verbleibende Zeit informiert (Canadian nutzt dafür
den nativen `byo_yomi_stones`-Parameter des GTP-Protokolls, genau wofür der
gedacht ist), damit sie ihre Bedenkzeit selbst einteilen kann.

**Ressourcenverbrauch bei langer Bedenkzeit:** Je mehr Zeit du der Engine
gibst, desto mehr CPU/RAM wird sie verbrauchen — bei Monte-Carlo-Baumsuche-
Engines wie Pachi ist das gewolltes Verhalten (mehr Zeit = mehr Playouts =
größerer Suchbaum), keine Fehlfunktion der TUI. Bei Pachi lässt sich das
über `--engine-args` begrenzen:

```bash
gotui --engine pachi --engine-args "threads=4,max_tree_size=500" \
  --main-time 600 --byoyomi-time 30 --byoyomi-periods 3
```

`threads=N` begrenzt die genutzten CPU-Kerne, `max_tree_size=N` die
maximale Baumgröße in MB (statt unbegrenzt wachsend über die volle
Bedenkzeit).

**Verbleibende Einschränkungen** (alle drei Systeme, nicht auf die Sekunde
turnierzertifiziert, aber für Übungspartien mehr als ausreichend):
- Ein Zug, der sein Budget überzieht, wird mit Sicherheit erst beim
  Abschluss erkannt (dann abgerechnet); eine Hintergrundprüfung einmal
  pro Sekunde beendet die Partie außerdem proaktiv, falls jemand
  eindeutig das gesamte verfügbare Zeitbudget mitten im Nachdenken
  überschritten hat, ohne auf den abgeschickten Zug warten zu müssen —
  sie kann aber nicht im Voraus wissen, in genau welcher Sekunde ein
  über mehrere Züge kumuliertes Canadian-Periodenbudget aufgebraucht sein wird.
- `undo` setzt die laufende Uhr einfach neu, ohne die verbrauchte Zeit
  (bzw. den Canadian-Zugzähler) der rückgängig gemachten Züge exakt
  zurückzurechnen.

## Analyse-Modus (KataGo / Leela Zero)

`analyze` (bzw. Taste `a`) schickt ein Streaming-Analysekommando
(`kata-analyze`/`lz-analyze`) an die Engine, sammelt für `--analyze-duration`
Sekunden die laufenden Kandidatenzüge ein, unterbricht die Analyse dann
gezielt und zeigt die Top-Züge mit Winrate/Visits/Score für die aktuell
am Zug befindliche Seite (nicht fest an deine konfigurierte Farbe gebunden —
siehe [Zuschauermodus](#zuschauermodus-engine-gegen-engine), warum das wichtig ist):

```bash
gotui --engine katago --engine-args "gtp -model /pfad/zu/DEIN_MODELL.bin.gz -config /pfad/zu/DEINE_CONFIG.cfg" \
  --analyze-cmd kata-analyze --analyze-duration 4
```

Funktioniert **nicht** mit GNU Go — das unterstützt dieses
GTP-Extension-Kommando gar nicht. **Pachi unterstützt Analyse aber
durchaus** — allerdings nur unter dem Leela-Zero-Kommandonamen
`lz-analyze`, nicht unter KataGos `kata-analyze` (unserem Standardwert).
Die App probiert deshalb automatisch beide Varianten: schlägt die
konfigurierte fehl, wird die jeweils andere versucht, und die
funktionierende wird für den Rest der Sitzung gemerkt — `analyze` sollte
also bei Pachi ohne weiteres Zutun funktionieren. `--analyze-cmd
lz-analyze` explizit zu setzen spart weiterhin den einmaligen
Erkennungsschritt, sollte für die Korrektheit aber nicht mehr nötig sein
(siehe unten).

Eine frühere Version dieser App konnte einen einwandfrei funktionierenden
`lz-analyze`/`kata-analyze`-Stream fälschlich als "nicht unterstützt"
erkennen und in ein Timeout laufen — selbst bei einer Engine, die das
Kommando korrekt implementiert. Das war ein Bug in der eigenen
Antwort-Auswertung dieser App (behoben in 1.19.0), kein
engine-spezifisches Problem, das man umgehen müsste. Falls du eine ältere
Kopie hast und `analysis failed: timed out reading the engine's response`
siehst, selbst mit explizit gesetztem `--analyze-cmd lz-analyze`: sowohl
`app.py` als auch `gtp_engine.py` aktualisieren.

**Falls die Engine während der Analyse abstürzt** (kommt bei manchen
Engines/Konfigurationen vor): Die Fehlermeldung im Log enthält dann die
stderr-Ausgabe der Engine zur Diagnose, die Partie wird sofort als beendet
markiert (statt erst beim nächsten Zug zu bemerken, dass die Engine weg
ist), und die App weist dich an, `restart` einzugeben — das startet einen
frischen Engine-Prozess, ohne die App zu beenden. Die bisherige Partie
wird dort nachgespielt; die Uhren beginnen neu.

Ein konkret beobachteter Fall bei einem bestimmten Pachi-Build ("Pachi
12.90 (Jowa)" mit eingebettetem externen KataGo): ein Absturz mit
`Tree memory full, reallocating (200 -> 400 Mb)` in der stderr-Ausgabe.
Ein größeres `max_tree_size` behebt das **nicht** — Pachis eigene
Quellcode-Kommentare bestätigen, dass es nur die letztendliche
Gesamtgröße des Baums begrenzt, nicht die zwischenzeitlichen
Reallokationen beim Wachsen dorthin — dieselbe Reallokation (und derselbe
Absturz) passiert also unabhängig davon, wie hoch es gesetzt ist. Auf
einen einzigen Suchthread zu reduzieren senkt, wie oft das passiert —
das deutet auf ein echtes Nebenläufigkeitsproblem in der
Baum-Reallokation dieses Engine-Builds hin — beseitigt es aber **nicht**
vollständig: ein Bericht zeigte wiederholte Abstürze selbst mit
`threads=1`, bei ganz normalem `genmove` mit großem Zeitbudget (600s
Grundzeit), nicht nur während `analyze`/Pondern wie zunächst vermutet —
der Baum muss nur groß genug werden, egal wodurch das Wachstum ausgelöst
wurde.

```bash
gotui --engine pachi --engine-args "threads=1,max_tree_size=800" \
  --main-time 60 --byoyomi-time 15 --byoyomi-periods 1 --genmove-timeout 90
```

Ein **deutlich kleineres Zeitbudget** (zusätzlich zu `threads=1`) ist die
zuverlässigere Abhilfe als `threads=1` allein — weniger Zeit bedeutet
einen kleineren Baum pro Zug, und das scheint tatsächlich der
entscheidende Faktor für diesen Bug zu sein, nicht nur die Thread-Zahl.
`--genmove-timeout` als Sicherheitsnetz ergänzen, damit eine
außer Kontrolle geratene Suche zwangsweise beendet wird, statt dass die
App endlos wartet. Bleibt der Absturz bei deutlich kleinerem Budget aus,
bestätigt das die Baumgröße (getrieben von verfügbarer Bedenkzeit) als
Auslöser. Falls dir ein großes Zeitbudget und volle Multi-Thread-Stärke
wichtiger sind: `analyze` bei diesem Engine-Build einfach weglassen,
oder echtes KataGo separat für die Analyse nutzen (siehe
[Zuschauermodus](#zuschauermodus-engine-gegen-engine)) — das entfernt
allerdings nur `analyze`s Beitrag, nicht das eigene Risiko von `genmove`
bei großem Zeitbudget.

**Live-Winrate-Graph:** Während die Analyse läuft, aktualisiert sich eine
Zeile unter dem Brett in Echtzeit mit dem aktuellen Topzug, einem
Fortschrittsbalken, der Winrate in Prozent, der Besuchszahl und einer
Sparkline (▁▂▃▄▅▆▇█) der letzten Werte — statt nur die finalen Zahlen nach
Abschluss der Analyse zu sehen. Mit `--no-live-graph` abschaltbar, oder
jederzeit per Befehl `livegraph` umschaltbar. Die Sparkline skaliert sich
automatisch auf die tatsächlich aufgetretene Wertespanne (nicht fest auf
0–100%), damit sie auch bei realistisch kleinen Schwankungen (meist nur
wenige Prozentpunkte) empfindlich bleibt, statt diese plattzuwalzen.

### Hauptvariante

Die Tabelle von `analyze` zeigt unter jedem Kandidaten die Zugfolge, die die
Engine danach erwartet (Hauptvariante, englisch „principal variation“). `pv a`
(oder `b` ... `e`) nummeriert diese Folge im grafischen Brett in den Farben der
Spieler, bis `pv` oder der nächste Zug sie wieder wegnimmt. Mit
`--board classic` bleibt das Brett unverändert und die Folge steht im Log. Dafür
braucht es KataGo oder Leela Zero.

### Dauerhafte Analyse

`analyze on` (oder `a on`) lässt die Engine suchen, bis `analyze off` kommt.
Eine Zeile unter dem Brett zeigt die besten Züge mit Winrate und Punktestand,
und auf dem grafischen Brett laufen die Buchstaben (oder die
[Heatmap](#heatmap)) mit. Jeder eingegebene Befehl unterbricht die Suche, die
danach neu startet, sie läuft also nach jedem Zug weiter. Im Review und beim
Raten pausiert sie, ins Log schreibt sie nichts.

### Analyse einschränken

Mit KataGo lässt sich eingrenzen, welchen **nächsten Zug** die Analyse
betrachtet:

```
a avoid D4 Q16       was gibt es außer diesen beiden?
a allow A1:E5        nur Züge in diesem Rechteck
a allow C3 G7:H8     Punkte und Rechtecke lassen sich mischen
```

Punkte werden durch Leerzeichen oder Kommas getrennt; `X:Y` ist das Rechteck
zwischen zwei Ecken. Genutzt wird `avoid`/`allow` von `kata-analyze`; andere
Engines bekommen eine Meldung, dass sie das nicht können. Die automatische
Zuganalyse ist nie eingeschränkt.

### Gebietsanzeige

`territory` (oder `te`) zeigt, wem welcher Punkt voraussichtlich gehören wird,
und aktualisiert sich nach jedem Zug, bis man es wieder ausschaltet. Ein
großes Kästchen ist ein klar dieser Farbe zugeordneter Punkt, ein kleines
neigt dorthin, und `✕` markiert einen Stein, der voraussichtlich tot ist.
Dafür braucht es KataGo (`ownership` von `kata-analyze`); solange die Anzeige
an ist, wird auch bei `--board classic` das grafische Brett gezeichnet. Es ist
eine Schätzung aus einer kurzen Suche (`--auto-analyze-duration`), nicht das
Endergebnis.

### Heatmap

Mit `heat` markiert `analyze` auf dem grafischen Brett bis zu acht Kandidaten
mit farbigen Feldern statt der Buchstaben A bis E: `★` ist der beste Zug, die
Ziffer sind die Punkte, die ein Zug ihm gegenüber verliert (`+` ab zehn), und
die Farbe geht von Grün bis Rot. Die Tabelle im Log trägt dieselben Zeichen;
mit `--board classic` stehen sie nur dort.
Dafür braucht es eine Engine, die den Punktestand liefert (KataGo); ein
weiteres `heat` bringt die Buchstaben zurück.

## Automatische Zuganalyse

`analyze` ist manuell — man fragt, man bekommt eine Momentaufnahme.
`--auto-analyze` (bzw. der Befehl `autoanalyze`) führt stattdessen nach
*jedem* Zug (deinem und dem der Engine, in jedem Modus inklusive
Zuschauermodus) still eine kurze Analyse durch und hängt sie als
Kommentar an diesen Zug im SGF-Export an:

```bash
gotui --engine pachi --auto-analyze --auto-analyze-duration 2
```

Kann die Engine gar nicht analysieren (z. B. GNU Go), meldet GoTUI das
einmal im Log; `autoanalyze` und `graph` haben dann keine Daten.

Dabei erscheint sonst nichts auf dem Bildschirm — keine zusätzliche
Log-Zeile, kein Live-Balken — es passiert einfach im Hintergrund
zwischen den Zügen (außer bei einem auffällig kostspieligen Zug, siehe
unten). Die resultierende SGF-Datei in einem Go-Client, der Kommentare
anzeigt (Sabaki, GoGui, ...), öffnen, und man bekommt den
Bewertungsverlauf der Engine für die ganze Partie, nicht nur den
Moment, in dem man zufällig `analyze` gedrückt hat.
`--auto-analyze-duration` (Standard 0.3s) ist bewusst kürzer als der
Standard von `--analyze-duration`, damit sich das Spielen damit nicht
zäh anfühlt.

Unterstützt die Engine gar keine Streaming-Analyse, oder schlägt sie aus
irgendeinem Grund fehl, passiert für diesen Zug einfach nichts, statt das
Spiel zu unterbrechen oder zu beenden — das ist ein Nice-to-have, keine
Kernaktion.

**Zug-Qualitäts-Markierung:** bei aktivem `auto_analyze` wird jeder Zug
mit dem davor verglichen und markiert, wenn er die eigene Winrate zu
stark gekostet hat — inspiriert von KaTrain, eines von dessen
meistgewünschten Features:

```
Blunder: White's Q4 cost 70.0% winrate.
```

- **Blunder** (Standard: ab 20 Prozentpunkten Verlust), **Mistake**
  (ab 10), **Inaccuracy** (ab 5) — einstellbar über
  `--blunder-threshold`, `--mistake-threshold`, `--inaccuracy-threshold`
  (auch zur Laufzeit, z.B. `set blunder-threshold 15`). Züge unter allen
  drei Schwellenwerten werden gar nicht markiert — das ruft auf, was
  tatsächlich etwas gekostet hat, keine Note für jeden einzelnen Zug.
- Die Markierung wird auch an den SGF-Kommentar dieses Zugs angehängt,
  damit eine gespeicherte Partie beim späteren Durchsehen genau zeigt,
  wo es schiefging, nicht nur eine nackte Winrate-Zahl.
- Übersprungen beim ersten Zug (noch nichts zum Vergleichen) und bei
  jedem Zug, dessen Vorgänger keine Daten hat (z.B. `auto_analyze` wurde
  erst mitten in der Partie eingeschaltet) — nie geschätzt oder
  interpoliert.

## Die Spieldaten

Der Kasten über dem Log zeigt, wer Schwarz und Weiß spielt (Engines mit dem
Namen ihres Programms oder `--black-name`/`--white-name`), wie viele Steine
jede Seite geschlagen hat, Brettgröße, Komi, die Uhren und die
Einstellungen (Regeln, Stärke, Vorgabe, Autoanalyze, Graph, Autosave, dazu Notify, wenn es an ist). Neben
jedem Spieler steht, wer am Zug ist (`to move`) und wer gepasst hat (`passed`);
nach Spielende, wer gewonnen hat (`WINS`, mit Abstand) und wie der andere
verloren hat (`resigned`, `lost on time`, `forfeit`), oder `draw`. Eine
geladene oder nachgespielte Partie zeigt das Ergebnis aus ihrer Datei. In
einem kleinen Fenster scrollt der Kasten, damit dem Log sein Platz bleibt. Ein Balken darüber zeigt die
Version von GoTUI und die Uhrzeit. Die Gefangenen zählt GoTUI selbst und lässt die
Zeilen der Engine dazu aus dem Brett weg, ebenso die Statuszeilen und
Zugziffern von KataGo. Der Titel des Terminalfensters (oder Tabs) benennt
die Partie: `KataGo · 13×13 · graphic`, bei zwei Engines etwa `GNU Go vs
KataGo · 13×13 · classic`.

## Winrate-Graph

Sobald `auto_analyze` etwas Historie gesammelt hat, schaltet `graph`
einen Winrate-Verlauf der gesamten Partie unter dem Brett ein — inspiriert
von Lizzies/LizGobans Signature-Chart. Anders als `livegraph` (das nur
während einer aktiven `analyze`-Sitzung eine Rolle spielt), bleibt das an
und aktualisiert sich weiter, bis `graph` erneut eingegeben wird:

```
Winrate Black · 4 moves analyzed · now 62.0%
100%
     ⣀⠤
 50% ⠉┄
  0%
     1 4
```

Der Verlauf ist fünf Zeilen hoch, von 0 % bis 100 %, mit zwei Zügen je
Zeichen. Ist die Partie länger, als das Brettfeld breit ist, werden
benachbarte Züge gemittelt, sodass immer die ganze Partie zu sehen ist. Ist
unter dem Brett kein Platz (kleines Fenster, grafisches 19x19-Brett oder
offene Hilfe), erscheint stattdessen eine einzeilige Sparkline im Kasten
über dem Log.

Schon beim Start eingeschaltet über `--graph` (zusammen mit
`--auto-analyze` — sonst gibt es nichts anzuzeigen, bis auch das
eingeschaltet wird):

```bash
gotui --engine pachi --auto-analyze --graph
```

Immer aus **Schwarz' Perspektive** dargestellt — die Winrate, die
`auto_analyze` tatsächlich aufzeichnet, gilt jeweils für die Seite, die
als *Nächstes* am Zug ist, was bei jedem einzelnen Zug die Seite
wechselt. Würde man das unverändert darstellen, würde der Graph bei
jedem Schritt zwischen zwei unabhängigen Skalen hin- und herspringen,
statt einen einheitlichen Verlauf zu zeigen. (Die einzeilige Sparkline im
Kasten skaliert sich auf die aufgetretene Spanne, damit dort auch kleine
Schwankungen sichtbar bleiben.)

Braucht `auto_analyze` für mindestens einen Teil der Partie, um überhaupt
etwas anzuzeigen — Züge, für die es nicht lief, werden einfach
übersprungen, nicht geschätzt; schaltet man `graph` schon vorher ein,
erscheint zunächst nur ein "noch keine Daten"-Platzhalter, bis der
nächste automatisch analysierte Zug eintrifft. Funktioniert auch während
der [Zug-für-Zug-Durchsicht](#zug-für-zug-durchsicht) (rein lesend, wie
die anderen Einstellungsbefehle dort).

`graph score` zeigt stattdessen den Punktestand, `graph winrate` schaltet
zurück; es ist immer nur einer von beiden zu sehen. Die mittlere Zeile ist
Gleichstand, oben liegt Schwarz vorn, und die Skala (5, 10, 20, 50 ... Punkte)
richtet sich nach dem größten Vorsprung der Partie. Dafür braucht es eine
Engine, die den Punktestand liefert (KataGo).

## Autosave

`--autosave` (bzw. der Befehl `autosave`) schreibt die Partie nach jedem
Zug still in eine feste Datei — unabhängig vom manuellen
`savesgf`/`export` — damit ein Absturz von App oder Engine mitten in der
Partie nichts kostet:

```bash
gotui --engine pachi --autosave --autosave-file meine_laufende_partie.sgf
```

Die Datei (Standard: `autosave.sgf`) wird jedes Mal überschrieben und
enthält immer die aktuellste Stellung — inklusive Endergebnis, falls die
Partie durch Aufgabe oder doppeltes Passen endet. Ein Speicherfehler wird
geloggt (ein Sicherheitsnetz, das still aufgehört hat zu funktionieren,
sollte man wissen); ein erfolgreicher Speichervorgang nicht (das würde
das Log nach jedem Zug zuspammen).

## SGF-Export

Die gespielte Partie (Züge, Pässe, Ergebnis bei Aufgabe oder
`final_score`) wird automatisch mitverfolgt. Jederzeit speicherbar mit:

```
savesgf
savesgf meine_partie.sgf
export
```

Ohne Dateinamen wird automatisch mit Zeitstempel als
`game_YYYYMMDD_HHMMSS.sgf` im aktuellen Verzeichnis gespeichert. Die Datei
enthält Brettgröße, Komi, Spielerbezeichnungen, Vorgabesteine und das
Ergebnis (`RE[...]`), falls bekannt — Standard-SGF, öffenbar in jedem
Go-Client (Sabaki, GoGui, ...).

## SGF-Import

Eine zuvor gespeicherte Partie (aus dieser App oder anderswoher) laden und
gegen die Engine nachspielen, um sie fortzusetzen oder Zug für Zug
durchzugehen:

```
loadsgf meine_partie.sgf
import meine_partie.sgf
```

Falls die Brettgröße der Datei von der aktuellen Sitzung abweicht,
wechselt das Brett automatisch auf die passende Größe. Nachgespielt wird die
Hauptlinie; Varianten und Kommentare bleiben erhalten (siehe
[SGF-Varianten, Kommentare und Raten](#sgf-varianten-kommentare-und-raten)).
Nach dem Laden ist die Seite am Zug, die es auch tatsächlich ist — `g` drücken,
damit die Engine weiterspielt, oder selbst einen Zug eingeben.

## Stellung aufbauen

`loadsgf` lädt Dateien mit Aufbausteinen (`AB`, `AW`, `PL`), zum Beispiel
Go-Probleme (Tsumego); danach zeigt `rv 0` die Ausgangsstellung. Steine, die
mitten in der Partie gesetzt werden, erscheinen nicht auf dem Brett; GoTUI sagt
das beim Laden, und `savesgf` behält sie. Eine beschädigte Datei wird bis zur
schadhaften Stelle geladen, mit einer Warnung.

Vor dem ersten Zug kannst du selbst eine Stellung aufbauen:

```
setup b C3 D3 E3      schwarze Steine (Kommas gehen auch)
setup w C2 D2         weiße Steine
setup - E3            Steine entfernen
setup to w            Weiß beginnt
setup                 die Steine anzeigen
setup clear           leeres Brett
savesgf problem.sgf   die Stellung speichern, mit oder ohne Züge
```

Ein Stein oder eine Gruppe ohne Freiheit wird abgelehnt. Vorgabesteine werden
zu normalen Aufbausteinen, sobald du sie änderst. Die Engine zieht nach `setup`
nicht von selbst; ist sie am Zug, tippe `genmove` (`g`). Partien aus
aufgebauten Stellungen zählen nicht in `stats`.

## Markierungen

`draw` markiert Punkte der gezeigten Stellung, in der laufenden Partie und in
der Durchsicht. Die Markierungen werden aus SGF gelesen und dort gespeichert
(`TR`, `SQ`, `CR`, `MA`, `LB`).

```
draw triangle D4 F3   △ (kurz: tr); ebenso square/sq □, circle/cr ○, cross/x ✕
draw letter K10       nächster freier Buchstabe (A, B, C ...)
draw number J17       nächste freie Zahl (1, 2, 3 ...)
draw text K10 ko      eigene Beschriftung (das Brett zeigt zwei Zeichen)
draw clear D4         Markierung an D4 entfernen
draw clear            alle Markierungen dieser Stellung entfernen
draw                  Markierungen auflisten
```

Jeder Punkt hat eine Markierung; neu zeichnen ersetzt sie. Das grafische Brett
(`--board graphic`) zeichnet sie, ein markierter Stein wird dabei zu einem
eckigen Block in seiner Farbe. Das klassische Brett ist der Text der Engine,
dort stehen die Markierungen im Log. Linien und Pfeile bleiben in der Datei,
werden aber nicht angezeigt.

## Zug-für-Zug-Durchsicht

Innerhalb der Partie vor- und zurückblättern, um jede frühere Stellung
anzusehen — ohne die laufende Partie dabei anzutasten:

```
review
back
back 3
forward
exitreview
```

- `review [n]` — Durchsicht-Modus bei Zug `n` betreten (Standard: der
  zuletzt gespielte Zug).
- `back [n]` / `forward [n]` — `n` Halbzüge zurück-/vorblättern
  (Standard: 1).
- `bb` / `ff` — an den Anfang / ans Ende der gezeigten Zugfolge springen (eine mit `var` gewählte Variante bleibt erhalten). `first` / `last` tun dasselbe.
- `find <Punkt>` / `find <Text>` — zum nächsten Zug auf diesem Punkt oder zum nächsten Kommentar mit diesem Text springen (Groß-/Kleinschreibung egal). Durchsucht alle Varianten und beginnt am Ende wieder vorn; `find` allein sucht weiter.
- `nextfork` / `nextcomment` — vorwärts zum nächsten Zug mit mehreren Fortsetzungen bzw. mit Kommentar springen.
- `exitreview` — Durchsicht verlassen, zurück zum Live-Spiel, genau dort
  wo man es verlassen hat.

Dafür wird eine komplett separate, wegwerfbare Engine-Instanz genutzt —
die Engine und der Zustand der laufenden Partie werden dabei nie
angetastet, da diese App grundsätzlich nie eigene Go-Regeln
implementiert und sich immer auf das `showboard` einer echten Engine
verlässt. Jeder Navigationsschritt baut die Stellung dieser
Wegwerf-Engine komplett neu auf (leeren + nachspielen), was unabhängig
davon korrekt bleibt, wie viele Halbzüge übersprungen werden oder in
welche Richtung. Hat ein Zug einen `auto_analyze`-Kommentar, wird er
zusammen mit dem Brett angezeigt, sobald man dort ankommt.

Während der Durchsicht sind normale Spielbefehle (Zug spielen, `pass`,
`undo`, `genmove`, `analyze`, ...) blockiert, mit einem Hinweis, zuerst
`exitreview` zu nutzen. Eine andere Zugfolge probierst du mit Koordinaten aus
(siehe [Varianten bearbeiten](#varianten-bearbeiten)). Einstellungen, `help`
und `clear` funktionieren weiterhin normal. Die Uhr steht, bis du die
Durchsicht verlässt.

## Handicap

```bash
gotui --engine pachi --handicap 4 --komi 0.5 --color w
```

Platziert N Vorgabesteine für Schwarz über das engine-eigene
`fixed_handicap`-GTP-Kommando beim Spielstart (und erneut bei
`new`/`restart`), und setzt danach korrekt Weiß als ziehende Seite, da
Schwarz ja bereits den Ausgleich bekommen hat. Traditionell wird bei
Handicap-Partien ein deutlich kleineres Komi verwendet (oft 0.5) —
`--komi` wird nicht automatisch angepasst, also selbst wie oben setzen.
Vorgabesteine werden im SGF-Export als `HA[N]`/`AB[...]`-Properties
mitgeschrieben und über `loadsgf` korrekt wiederhergestellt.

## Umgang mit hängender Engine

`restart` (siehe oben) killt und startet den Engine-Prozess neu, und
funktioniert auch dann, wenn die App gerade "busy" meldet — meist also
der schnellste Weg zur Wiederherstellung, schneller als die ganze App per
Strg+C zu beenden. Aber dafür musst du erst *bemerken*, dass sie hängt,
was bei einem einzelnen sehr langen Rechenschritt nicht immer offensichtlich
ist (eine starke Engine mit großem Zeitbudget kann durchaus legitim mehrere
Minuten brauchen).

Falls die App stattdessen automatisch aufgeben soll, setze eine feste
Obergrenze pro Zug:

```bash
gotui --engine pachi --main-time 600 --byoyomi-time 30 --byoyomi-periods 3 \
  --genmove-timeout 700
```

(Etwas oberhalb des tatsächlichen Zeitbudgets ansetzen — hier 600s
Grundbedenkzeit + 3×30s Byoyomi = bis zu ~690s — damit es nur greift,
wenn wirklich etwas nicht stimmt, nicht bei einem legitim langen letzten
Byoyomi-Zug.) Manche Engines wurden schon dabei beobachtet, gelegentlich
weit über ihr eigenes konfiguriertes Zeitbudget hinaus nachzudenken, oder
ganz zu hängen — unabhängig davon, was diese App ihnen schickt. Sobald
das Zeitlimit greift, endet die Partie, und die App weist dich an,
`restart` einzugeben: Nach einem Timeout könnte die (sehr späte) Antwort
des alten Prozesses noch eintreffen und den *nächsten* Lesevorgang
durcheinanderbringen — deshalb wird die Verbindung als beeinträchtigt
behandelt statt stillschweigend weiterzumachen.

Auch zur Laufzeit einstellbar (`set genmove-timeout 700`, wirkt sofort)
und über `saveconfig` dauerhaft speicherbar.

`restart` spielt standardmäßig die bisherige Partie in den frisch
gestarteten Prozess nach, statt neu zu beginnen — ein Absturz oder
Timeout soll nicht die ganze Partie kosten. Falls stattdessen lieber
neu begonnen werden soll (z.B. bei Verdacht, der Absturz hänge an genau
dieser Stellung), gibt es dafür kein eigenes Flag über die Eingabezeile —
`new`/`newgame` nach `restart` eingeben, um statt der nachgespielten
Partie ein leeres Brett zu bekommen.

## Konfigurationsdatei

Statt bei jedem Start dieselben CLI-Flags erneut zu tippen, können
Standardwerte in einer JSON-Datei hinterlegt werden (Standardpfad:
`~/.gotui.json`, oder `--config <Pfad>` für einen anderen). Kommentare
sind erlaubt (`//`-Zeilenkommentare werden vor dem Parsen entfernt, da
reines JSON keine eigene Kommentar-Syntax hat):

```json
{
  // Engine und ihre Argumente
  "engine": "pachi",
  "engine_args": "threads=4,max_tree_size=500",
  "size": 19,
  "komi": 6.5,
  "main_time": 600,
  "byoyomi_time": 30,
  "byoyomi_periods": 3
}
```

Eine vollständig kommentierte Vorlage für jede Einstellung liegt als
[`gotui.example.json`](./gotui.example.json) bei — nach `~/.gotui.json`
kopieren und nach Belieben anpassen:

```bash
cp gotui.example.json ~/.gotui.json
```

Mit allem in der Konfigurationsdatei reduziert sich der Start auf:

```bash
gotui
```

— keine Flags mehr nötig, außer man will für einen einzelnen Lauf etwas
gezielt überschreiben.

Ausgelassene Schlüssel fallen auf den eingebauten Standardwert zurück;
jedes CLI-Flag, das du *doch* angibst, überschreibt die Konfigurationsdatei
für diesen einen Lauf. Die Schlüssel entsprechen den langen Flag-Namen mit
Unterstrich statt Bindestrich (z.B. `--byoyomi-time` → `byoyomi_time`).

Zwei In-App-Befehle verwalten das, ohne JSON von Hand zu bearbeiten:
- `set <Schlüssel> <Wert>` ändert eine Einstellung dieser Sitzung (z.B.
  `set size 19`, `set komi 0.5`, `set main-time 600`, `set notify bell`).
  `size`, `komi`, `handicap` und die Zeitkontrolle gelten ab der nächsten Partie (`new`); die
  laufende Partie und ihr SGF bleiben unverändert, auch über ein `restart`.
- `saveconfig [Dateiname]` schreibt die aktuellen Sitzungseinstellungen in
  die Konfigurationsdatei (Standardpfad, oder der angegebene Dateiname),
  sodass sie beim nächsten Start ohne passende CLI-Flags als Standard
  gelten. Dabei werden Kommentare nicht erhalten (die Datei wird
  überschrieben) — also eine Kopie von `gotui.example.json` aufheben,
  falls die Kommentare später wieder gebraucht werden.

`--engine2`/`--engine2-args` (Zuschauermodus) werden dabei bewusst
**nicht** mitgespeichert, damit eine einmalige Zuschauer-Sitzung nicht
versehentlich zum Standard wird, wenn man beim nächsten Mal eigentlich
selbst spielen möchte. Von Hand in die Datei geschriebene `engine2` und
`engine2_args` werden verwendet und bleiben erhalten. Über unbekannte
Einstellungen warnt GoTUI.

## Profile

Um zwischen ganzen Aufbauten zu wechseln („schnelle Pachi-Partie", „starkes
KataGo"), jeden als benanntes Profil speichern und beim Start auswählen:

```bash
# in der laufenden App
saveconfig --profile katago19
# später
gotui --profile katago19
```

Ein Profil ist eine gewöhnliche Konfigurationsdatei unter
`~/.gotui/<Name>.json` und lässt sich auch von Hand bearbeiten. Es gilt
*anstelle von* `~/.gotui.json`, CLI-Flags haben weiterhin Vorrang, und
`saveconfig` ohne Namen schreibt in das Profil zurück, mit dem du gestartet
hast. `--profile` und `--config` schließen sich aus.

## Zug-Benachrichtigung

Bei langer Zeitkontrolle kann eine Engine durchaus mehrere Minuten
nachdenken — leicht aus den Augen zu verlieren, wenn man nebenbei etwas
anderes macht. Benachrichtigung, sobald man wieder am Zug ist:

```bash
gotui --engine pachi --main-time 600 --byoyomi-time 30 --byoyomi-periods 3 --notify bell
```

`--notify` akzeptiert:
- `off` (Standard) — keine Benachrichtigung
- `bell` — Terminal-Klingelton (funktioniert, falls dein Terminal einen
  aktiviert hat; manche Terminals stummschalten ihn standardmäßig)
- `os` — Desktop-Benachrichtigung (macOS über `osascript`, Linux über
  `notify-send`, Windows über eine PowerShell-Sprechblase — jeweils
  best-effort; ist das jeweilige Werkzeug nicht verfügbar, passiert
  einfach nichts, statt abzustürzen)
- `both` — beides zusammen

Sie feuert genau dann, wenn die Engine ihren Zug beendet hat und die
Kontrolle wieder an dich zurückgibt — nicht, wenn du per `g` selbst einen
Stein setzt, und nicht im Zuschauermodus (dort gibt es kein echtes "du
bist dran"). Jederzeit per `set notify <Wert>` umschaltbar, mit
`saveconfig` dauerhaft speicherbar.

**Niedrig-Zeit-Warnung:** Derselbe `--notify`-Mechanismus feuert auch
unabhängig bei schrumpfendem Zeitbudget, nicht nur bei Zugwechsel —
nützlich, da eine reine Zugwechsel-Benachrichtigung nichts darüber
aussagt, wie *knapp* es gerade wird:

```bash
gotui --engine pachi --main-time 600 --byoyomi-time 30 --byoyomi-periods 3 \
  --notify bell --low-time-seconds 60
```

- Japanese: feuert, sobald nur noch die letzte Byoyomi-Periode übrig ist.
- Canadian: feuert, sobald nur noch `--low-time-stones` (Standard 3)
  Züge in der aktuellen Periode übrig sind.
- Fischer und jede Zeitkontrolle ohne Byoyomi (nur Grundzeit): feuert, sobald
  die Grundzeit auf `--low-time-seconds` (Standard 30) sinkt.

Feuert einmal pro Niedrig-Zeit-Episode — verlässt die Uhr den
Niedrig-Zustand wieder (z.B. Reset einer Canadian-Periode mit frischem
Zugzähler), feuert eine spätere Episode erneut. Zur Laufzeit einstellbar
mit `set low-time-stones <n>` / `set low-time-seconds <n>`.

## Zuschauermodus (Engine gegen Engine)

Zwei *unterschiedliche* Engines gegeneinander spielen lassen, statt einer
Engine gegen sich selbst über `g`:

```bash
gotui --engine pachi --engine2 katago \
  --engine2-args "gtp -model /pfad/zu/DEIN_MODELL.bin.gz -config /pfad/zu/DEINE_CONFIG.cfg"
```

⚠️ `/pfad/zu/DEIN_MODELL.bin.gz` und `/pfad/zu/DEINE_CONFIG.cfg` durch
deine tatsächlichen, echten Dateien ersetzen — das sind Platzhalter,
keine irgendwo existierenden Dateinamen. Startet man den Befehl mit den
Platzhaltern unverändert, beendet sich KataGo sofort mit einem Fehler
(lehnt den ungültigen Pfad ab), noch bevor die Partie überhaupt beginnen
kann; die App erkennt das und meldet es klar, aber es ist einfacher,
gleich echte Pfade einzusetzen.

`--engine` spielt Schwarz, `--engine2` spielt Weiß — zwei komplett
getrennte Prozesse. `g` drücken lässt die jeweils am Zug befindliche
Seite ihren nächsten Zug generieren (nochmal drücken für die andere
Seite, wie gewohnt); du bist eher Schiedsrichter als Spieler, wobei auch
das manuelle Eingeben einer Koordinate weiterhin funktioniert, falls du
einen Zug selbst überschreiben willst. Beide Engines werden automatisch
synchron gehalten (jeder Aufbau-/Zug-/Undo-Befehl wird an beide
gespiegelt; der jeweils eigene Zug wird der anderen Engine mitgeteilt,
damit beide internen Bretter übereinstimmen), und alles Weitere —
Zeitkontrolle, Handicap, Analyse, SGF-Export/-Import, `restart` bei einem
Absturz — funktioniert genauso wie in einer normalen Partie, mit einer
Ausnahme: `resign` braucht eine explizite Seite (`resign b` / `resign
w`), da es kein einzelnes "deine Seite" gibt, wenn beide Seiten nur
Engines sind, die gegeneinander spielen. Der Kasten über dem Log zeigt
beide Engine-Namen.

## Autoplay

Statt für jeden einzelnen Zug `g` zu drücken, läuft `autoplay` von
alleine weiter:

```
> autoplay
Autoplay started - use 'break' to stop.
...
> break
Stopping autoplay after the current move finishes...
```

- **Normalmodus**: die Engine spielt *beide* Seiten kontinuierlich —
  praktisch, um einfach zuzusehen, wie eine ganze Partie abläuft, oder
  um über eine Eröffnung hinweg vorzuspulen, die man nicht selbst
  spielen möchte.
- **Zuschauermodus**: beide Engines wechseln sich von alleine ab, statt
  für jeden Halbzug `g` drücken zu müssen.

Läuft, bis die Partie von selbst endet (Aufgabe, doppeltes Passen,
Zeitüberschreitung), oder bis `break` stoppt — was erst nach Abschluss
des gerade laufenden Zugs greift, nicht sofort, da eine Engine mitten im
Nachdenken zu unterbrechen nicht sicher wäre. Zug-Benachrichtigungen
(`--notify`) werden während `autoplay` unterdrückt, da man nicht wirklich
"auf seinen Zug wartet", wenn `autoplay` ihn gleich für einen mitspielt.

**Falls Züge zunehmend langsamer wirken**, zeigt `autoplay` die
tatsächliche Dauer jedes `genmove` direkt in der Log-Zeile an (z.B.
"White plays D6. (0.3s)"), damit man selbst sieht, ob das wirklich
passiert und in welchem Ausmaß — eine bekannte Ursache bei Pachi
speziell: dessen `lz-analyze`-Kommando läuft intern über denselben
Mechanismus wie Pondering, sodass bei gleichzeitig aktivem
`--auto-analyze` jeder einzelne Zug das auslöst, was mit einem
Baum-Reallokations-Problem dieser Engine schlecht zusammenspielen kann
(siehe [Analyse-Modus](#analyse-modus-katago--leela-zero)), wenn das bei
jedem Zug in schneller Folge passiert. Bei diesem Verdacht lohnt es sich,
`--auto-analyze` testweise auszuschalten.

**Engine-Stabilität stresstesten:** `--autoplay-auto-restart` lässt
`autoplay` auch über Engine-Ausfälle hinweg weiterlaufen, statt beim
ersten zu stoppen — stürzt `genmove` ab oder läuft in ein Timeout
(siehe [Umgang mit hängender Engine](#umgang-mit-hängender-engine)),
startet die Engine neu (mit der bisherigen Partie nachgespielt, genau
wie bei manuellem `restart` — keine neue Partie) und `autoplay` setzt
automatisch fort, ohne manuelles `restart` + `autoplay` nach jedem
einzelnen Ausfall:

```bash
gotui --engine pachi --engine-args "threads=1,max_tree_size=800" \
  --genmove-timeout 30 --autoplay-auto-restart
```

Die abschließende "Autoplay stopped"-Meldung zeigt, wie viele
automatische Neustarts dabei passiert sind — für einen schnellen
Blick auf die Ausfallrate: z.B. eine Weile unbeaufsichtigt laufen
lassen, dann `break`, und sehen ob "0 auto-restarts" oder
"14 auto-restarts" über die gelaufenen Partien steht. Greift nie bei
einem normalen Spielende (Aufgabe, doppeltes Passen,
Zeitüberschreitung) oder einem manuellen `break` — nur bei einem
echten Engine-Ausfall.

## Ohne installierte Engine testen

- `testing/mock_engine.py` — Spielzeug-Engine (zufällige, nicht
  regelkonforme Züge), reicht zum Ausprobieren des normalen
  Spielflusses, der Zeitkontrolle und Handicap.
- `testing/mock_engine2.py` — identische zweite Kopie, zum Ausprobieren
  des Zuschauermodus (`--engine2`) ohne zwei echte Engines installieren
  zu müssen.
- `testing/fake_katago.py` — zusätzlich mit einer Fake-`kata-analyze`-/
  `lz-analyze`-Implementierung (jeweils korrektes Winrate-Format), zum
  Ausprobieren des Analyse-Modus ohne echtes KataGo/Leela Zero.

```bash
python app.py --engine python3 --engine-args "testing/mock_engine.py"
python app.py --engine python3 --engine-args "testing/fake_katago.py" --analyze-duration 2
python app.py --engine python3 --engine-args "testing/mock_engine.py" \
  --engine2 python3 --engine2-args "testing/mock_engine2.py"
```

## Regeln und Spielstärke

`--rules japanese|chinese` legt die Regeln fest: KataGo bekommt sie über GTP,
GNU Go auf der Kommandozeile. Andere Engines bleiben bei ihren Regeln, und das
Komi ändert sich dadurch nicht (mit `--komi` nach Wunsch setzen). Die Regeln
stehen auch im SGF (`RU`).

`--level 10k` (30k bis 9d) begrenzt die Spielstärke:

- **KataGo** ahmt einen Menschen dieses Rangs nach. Dafür braucht es KataGos
  Human-Modell in `--engine-args`: `-human-model b18c384nbt-humanv0.bin.gz`
  (aus dem
  [Release v1.15.0](https://github.com/lightvector/KataGo/releases/tag/v1.15.0)).
- **GNU Go** bekommt `level 1..10`. Nur grob passend: Level 10 ist etwa 9k.
- **Pachi** bekommt weniger Playouts (`-t`, unter 2k auch `--nodcnn`). Eine
  grobe Schätzung, nicht mit echtem Pachi ausprobiert.

Beides lässt sich mit `saveconfig` speichern, zum Beispiel in einem Profil.

## SGF-Varianten, Kommentare und Raten

`loadsgf` liest den ganzen Spielbaum. Nachgespielt wird die Hauptlinie; die
anderen Varianten, die Kommentare und weitere Eigenschaften (Ereignis, Datum,
Markierungen) bleiben erhalten und werden von `savesgf` und Autosave wieder
geschrieben. Die gespielte Partie ist immer die Hauptlinie der gespeicherten
Datei.

In der Durchsicht erscheinen die Kommentare zu ihren Zügen. Wo eine Partie
verzweigt, werden die Fortsetzungen aufgelistet, `var 2` folgt der zweiten;
`playfrom` spielt von dort weiter. `comment <Text>` schreibt einen Kommentar zum
letzten Zug (oder zum in der Durchsicht gezeigten), `comment -` löscht ihn.

`guess profipartie.sgf` spielt eine Partie nach, während du jeden nächsten Zug
rätst, und zählt die Treffer; `guess profipartie.sgf b` fragt nur nach den
schwarzen Zügen. Deine laufende Partie bleibt unberührt, `exitreview` kehrt zu
ihr zurück.

### Spielbaum

`tree` (`tr`) öffnet den Spielbaum in einem eigenen Kasten links vom Verlauf und
schließt ihn wieder. Jede Zeile ist ein Zug der Folge, die du gerade ansiehst. Wo
sich die Partie verzweigt, stehen alle Fortsetzungen untereinander, so nummeriert,
wie `var <n>` sie kennt; die verfolgte ist aufgeklappt (`▾`), die anderen sind
zugeklappt (`▸`) und lassen sich im Durchsicht-Modus mit `var <n>` öffnen. So
bleiben auch große Dateien wie ein Joseki-Lexikon kurz und schnell. Die
Stellung auf dem Brett ist hervorgehoben und läuft beim Blättern mit, `✎` zeigt
einen Kommentar, und der Kasten lässt sich mit dem Mausrad scrollen. Ist das
Fenster für einen dritten Kasten zu schmal, teilt er sich die Seitenspalte mit dem
Verlauf und steht darunter, bis du ihn schließt. Beim Raten bleibt er verdeckt.

Im Durchsicht-Modus zeigt das grafische Brett diese Nummern auch auf den
Punkten, an denen die Fortsetzungen gespielt werden.

### Varianten bearbeiten

Im Durchsicht-Modus spielst du mit einer Koordinate (oder `pass`) von der
gezeigten Stellung aus weiter. Ein neuer Zug wird zur Variante; einem schon
vorhandenen wird einfach gefolgt. Die Farbe wechselt sich ab; besetzte Punkte
und von der Engine abgelehnte Züge werden zurückgewiesen. `savesgf` speichert
alle Varianten. Achtung: `b3` ist ein Zug, `b 3` blättert zurück.

- `promote` (`pr`) macht die gezeigte Zugfolge zur Partie und zur Hauptlinie
  der Datei. Die alte Partie bleibt als Variante erhalten. Wie bei `playfrom`
  geht es nach `exitreview` am Ende dieser Zugfolge weiter.
- `delete` (`del`) löscht den gezeigten Zug und alles danach; ist das mehr als
  ein Zug, tippe es ein zweites Mal. Züge der
  laufenden Partie lassen sich nicht löschen; mach eine andere Zugfolge zur
  Partie oder nimm `playfrom`.

## Engines vergleichen und Turniere

Beides braucht den Zuschauermodus (`--engine2`).

`compare` lässt beide Engines die aktuelle Stellung analysieren und stellt ihre
fünf besten Züge nebeneinander, dazu für jede Engine den Verlauf der
Winrate von Schwarz über die bisher verglichenen Stellungen. `compare auto` tut
das nach jedem Zug (mit `--auto-analyze-duration`). Engines ohne Analyse zeigen
"(no analysis)".

`tournament 10` spielt zehn Partien, nach jeder tauschen die Engines die Farbe,
und zählt Siege und Niederlagen. Die erste Engine (`--engine`) wertet alle
Partien aus. Brettgröße, Komi, Vorgabe und Zeitkontrolle gelten für jede
Partie, jede wird als `game_<Zeit>_tournament_<n>.sgf` gespeichert, und eine
Partie ohne Ende wird nach drei Zügen je Punkt abgebrochen. `break` hält nach
dem laufenden Zug an.

## Zählen mit toten Steinen

Nach zweimal Passen nennt die Engine das Ergebnis. Bist du bei toten Steinen
anderer Meinung, zeigt `dead` das Brett mit den laut Engine toten Steinen (`✕`)
und dem Gebiet und zählt es. `dead D4` markiert die Gruppe bei D4 als tot (oder
wieder als lebendig), `dead none` löscht alle Markierungen, `dead off` blendet
sie aus. Ein bloßes `dead` zeigt nur die Zählung und lässt ein vorhandenes
Ergebnis stehen. Nach zweimal Passen wird deine Zählung zum Ergebnis der Partie
(auch im SGF und in der Statistik), sobald du Steine markierst (`dead <Punkt>`
oder `dead none`), oder gleich, wenn es noch kein Ergebnis gibt. `dead off` holt
das vorherige Ergebnis zurück.

Hier zählt GoTUI selbst, nach `--rules` oder sonst so wie die Engine (GNU Go:
Gebiet plus Gefangene; die meisten anderen: Fläche). Mit `--rules chinese` bekommt Weiß je Vorgabestein einen Punkt; ohne `--rules`
entscheidet KataGos Einstellung (keinen, je Stein, oder je Stein außer dem
ersten). Seki
wird nicht erkannt: Augen im Seki zählen als Gebiet.

## Stapelanalyse

```bash
gotui --engine katago --engine-args "gtp -model MODELL.bin.gz -config CONFIG.cfg" \
  --analyze-duration 1 --batch-review partie1.sgf partie2.sgf
```

Analysiert jeden Zug der Hauptlinie jeder Datei mit `--analyze-duration`
Sekunden und schreibt dieselben Kommentare wie `autoanalyze` (mit
Blunder/Mistake/Inaccuracy) nach `partie1_review.sgf`, mit `--batch-overwrite`
in die Datei selbst. Varianten und vorhandene Kommentare bleiben erhalten,
Kommentare einer früheren Analyse werden ersetzt. Die Engine braucht
`kata-analyze` oder `lz-analyze`.

## Aus Fehlern lernen

Auf dem grafischen Brett markiert `analyze` die besten Kandidaten (bis zu fünf)
mit den Buchstaben A bis E, passend zur Liste im Log; mit dem nächsten Zug
verschwinden sie. Ist `autoanalyze` an und dein Zug ein Blunder, bietet GoTUI
nach der Antwort der Engine an, ihn mit `undo` zurückzunehmen. Im Review springen
`nextmistake` (`nm`) und `prevmistake` (`pm`) zwischen den markierten Zügen.

## Partiestatistik

Jede zu Ende gespielte Partie gegen die Engine wird in `~/.gotui/stats.json`
festgehalten (Aufgabe, zweimal Passen oder Zeit). `stats` zeigt die Bilanz, die
letzten fünf Partien und einen Vorschlag für die nächste; `stats apply`
übernimmt ihn. Nicht gezählt werden Zuschauerpartien und Partien, in denen die
Engine für dich gezogen hat (`genmove`, `autoplay`), ebenso geladene Partien
anderer Spieler. Nimmst du nach Spielende
mit `undo` oder `playfrom` zurück, fällt das Ergebnis wieder heraus.

Der Vorschlag gilt für dieselbe Engine, Spielstärke und Brettgröße: Nach drei
Siegen oder drei Niederlagen in Folge bei gleicher Vorgabe und gleichem Komi
geht es eine Stufe schwerer oder leichter. Die Stufen aus Sicht von Schwarz
sind: zusätzliches Komi für Weiß (je 7 Punkte), 6,5 Komi, 0,5 Komi, dann zwei
und mehr Vorgabesteine.

## Tests

```bash
python -m unittest discover -s tests -t .
```

Die Tests starten die App ohne Oberfläche gegen die Fake-Engines in
`testing/`, es braucht also keine Go-Engine. Auf GitHub führt der Workflow
"tests" sie aus, wenn man ihn von Hand startet.

## Aufbau

```
GoTUI/
├── app.py                  die Textual-App
├── gtp_engine.py            minimaler GTP-Client
├── sgf_tree.py              SGF mit Varianten
├── tree_view.py             der Spielbaum-Bereich (`tree`)
├── matches.py               compare und tournament
├── stats.py                 Partiestatistik
├── scoring.py               Zählen mit toten Steinen
├── editing.py               Suchen, Stellung aufbauen, Varianten
├── panels.py                Infokasten, Winrate-Graph
├── drag_scroll.py           Bereiche durch Ziehen scrollen (im Browser)
├── serve.py                 GoTUI im Browser, mit Fingerbedienung
├── batch.py                 --batch-review
├── engine_options.py        --rules / --level je Engine
├── board_view.py            grafische Brettansicht (--board graphic)
├── help.md                  Inhalt des In-App-Hilfe-Panels
├── gotui.example.json       kommentierte Konfigurationsdatei-Vorlage
├── requirements.txt         die eine Python-Abhängigkeit (textual)
├── .gitignore
├── docs/
│   └── CHANGELOG.md
├── tests/                   Unit-Tests (python -m unittest)
└── testing/
    ├── mock_engine.py
    ├── mock_engine2.py
    ├── fake_katago.py
    └── noisy_engine.py
```

- `gtp_engine.py` — minimaler GTP-Client (Subprocess-Wrapper,
  Request/Response-Parsing, plus Streaming-Analyse-Unterstützung für
  kata-analyze/lz-analyze)
- `app.py` — Textual-App: Board-Panel (zeigt `showboard`-Output),
  Log-Panel, Eingabezeile; Engine-I/O läuft in einem Worker-Thread
- `help.md` — Inhalt des In-App-Hilfe-Panels (Befehlsübersicht), beim
  Start geladen; diese Datei bearbeiten, um den Hilfetext ohne
  Code-Änderung anzupassen
- `testing/mock_engine.py` / `testing/mock_engine2.py` / `testing/fake_katago.py` — Fake-Engines für Tests ohne echte Go-Engine
- `docs/CHANGELOG.md` — Änderungshistorie nach Version, [Keep a Changelog](https://keepachangelog.com/)/
  [SemVer](https://semver.org/)-Konvention (MAJOR.MINOR.PATCH)
- `requirements.txt` — die eine Python-Abhängigkeit (`textual`)
- `gotui.example.json` — vollständig kommentierte Konfigurationsdatei-
  Vorlage (siehe [Konfigurationsdatei](#konfigurationsdatei)); nach
  `~/.gotui.json` kopieren, um sie zu nutzen
- `.gitignore` — schließt `.venv/`, Caches, zur Laufzeit erzeugte Logs/
  SGF-Exporte/Konfiguration sowie Editor-/OS-Datenmüll von der
  Versionskontrolle aus

**Wichtig:** die Python-Dateien gehören zusammen (`app.py`, `gtp_engine.py`,
`board_view.py`, `engine_options.py`, `matches.py`, `sgf_tree.py`,
`tree_view.py`,
`scoring.py`, `batch.py`,
`stats.py`): immer alle
zusammen aktualisieren, am besten mit `git pull`. Ein nicht passendes
`gtp_engine.py` wird beim Start gemeldet. `help.md` sollte ebenfalls zusammen
mit `app.py` aktuell gehalten werden, ist aber eine weiche Abhängigkeit: fehlt
sie, zeigt das Hilfe-Panel nur eine kurze Ausweichmeldung statt der
vollständigen Befehlsübersicht, statt abzustürzen.

## Nächste Ausbaustufen (falls gewünscht)

Lücken gegenüber [Sabaki](https://github.com/SabakiHQ/Sabaki) (verglichen mit
Version 0.60.3 am 29.12.2026), nichts davon ist fest geplant:

- Stellungen aufbauen und Setup-Steine (`AB`/`AW`) aus SGF laden
- SGF-Markierungen (Zeichen, Beschriftungen, Linien) zeigen und setzen
- Züge selbst bewerten und Schlüsselstellen markieren
- Varianten im Review anlegen und bearbeiten
- Suche und Sprungbefehle im Review
- Partie-Informationen zeigen und bearbeiten
- SGF-Dateien mit mehreren Partien öffnen
- SGF-Dateien in anderen Zeichensätzen als UTF-8 lesen
- NGF-, GIB- und UGF-Partien importieren
- SGF und Brettdiagramme über die Zwischenablage kopieren
- eine geladene Partie automatisch abspielen
- Brett drehen oder spiegeln, Koordinatenart wählen
- beim Zählen einzelne Gebietspunkte korrigieren

## Lizenz

Copyright (C) 2026 silitho

GoTUI ist freie Software: Du kannst es unter den Bedingungen der GNU General
Public License, wie von der Free Software Foundation veröffentlicht,
weitergeben und/oder ändern, entweder nach Version 3 der Lizenz oder (nach
deiner Wahl) jeder späteren Version. Es wird in der Hoffnung verbreitet, dass
es nützlich ist, aber OHNE JEDE GEWÄHRLEISTUNG, auch ohne die implizite
Gewährleistung der MARKTFÄHIGKEIT oder EIGNUNG FÜR EINEN BESTIMMTEN ZWECK. Den
vollständigen (englischen) Text enthält [LICENSE](./LICENSE).

Die angebundenen Go-Engines sind eigene Programme mit eigenen Lizenzen.
