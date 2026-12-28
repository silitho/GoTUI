# Feature request: comparison against other Go GUIs

Zweiter, erweiterter Feature-Abgleich (24.07.2026) — diesmal zusätzlich zu
Sabaki/KaTrain/GoGUI (siehe CHANGELOG 1.28.1 für die erste Runde) auch
gegen **Lizzie**, **LizGoban**, **LizzieYzy** (ein Lizzie-Fork) und
**q5Go** geprüft. Ergebnis: eine eigenständige Datei statt weiterer
README-Einträge, da diese Runde eher grundsätzliche
Architektur-Überlegungen aufwirft als einzelne kleine Ergänzungen.

## Kontext: was diese App bewusst NICHT sein will

Diese App ist eine schlanke Terminal-TUI zum Spielen/Zuschauen, kein
vollwertiger SGF-Editor oder Analyse-Werkzeug wie die unten verglichenen
GUIs. Viele ihrer Kernfeatures (grafische Bretter mit Stein-Overlays,
Datenbank-/Pattern-Suche, Online-Server-Anbindung) passen nicht zum
Terminal-Format oder zum Umfang dieses Projekts. Die Tabelle unten
markiert das entsprechend — es geht hier nicht darum, jedes Feature
nachzubauen, sondern die *relevanten* Lücken zu identifizieren.

## Vergleichstabelle

| Feature | Sabaki | KaTrain | GoGUI | Lizzie/LizGoban | q5Go | GoTUI |
|---|---|---|---|---|---|---|
| Live-Winrate-Balken/Sparkline (eine Analyse) | ❌ | ✅ | ❌ | ✅ | ✅ | ✅ |
| **Winrate-/Score-Graph über die ganze Partie** | ❌ | ✅ | ❌ | ✅ (Kernfeature) | ✅ | ✅ (`graph`, seit 1.32.0) |
| Zug-Qualitäts-Einstufung (Blunder/Mistake) | ❌ | ✅ | ❌ | ✅ (LizzieYzy: "Hawk Eye") | teilweise | ✅ (seit 1.35.0) |
| SGF-Varianten/Spielbaum | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ (bereits TODO) |
| Spielernamen/Ränge im SGF | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ (seit 1.41.0) |
| Zwei-/Mehr-Engine-Analyse-Vergleich | ❌ | ❌ | ✅ | ✅ ("watch two engines... real-time comparison") | ✅ (separate Graphen pro Engine/Komi) | ❌ (bereits TODO) |
| **Zug-Einschränkung für Analyse** (nur Region/bestimmte Züge betrachten) | ❌ | ✅ (seit 1.7) | ❌ | ✅ (Alt+Drag Region) | ❌ | ✅ (`analyze avoid/allow`, seit 1.43.0) |
| **Benannte Engine-/Einstellungs-Profile** (schnell wechseln) | teilweise | ✅ | ❌ | ✅ ("configurable presets") | teilweise | ✅ (`--profile`, seit 1.41.0) |
| Territorium-/Besitz-Overlay | ✅ | ✅ | teilweise | ✅ (KataEstimate) | teilweise | ✅ (`territory`, seit 1.43.0) |
| Turnier-/Batch-Runner | ❌ | ❌ | ✅ (`gogui-twogtp`) | teilweise (Batch Analyze) | ✅ (Batch-Analyse mehrerer SGFs) | ❌ (bereits TODO) |
| Interaktive Zählung (tote Steine markieren) | ✅ | ✅ | teilweise | ✅ | ✅ | ❌ (bereits TODO) |
| Eigenes Board-Rendering (Grafik) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ (`--board graphic`, seit 1.39.0) |
| Datenbank-/Pattern-Suche | ❌ | ❌ | ❌ | ❌ | ✅ | — (außerhalb des Projektumfangs) |
| Online-Server-Client (IGS etc.) | ❌ | ❌ | ❌ | ❌ | ✅ | — (außerhalb des Projektumfangs) |
| Zeitkontrolle (Byoyomi-Stile) | teilweise | ❌ | ✅ | ✅ | ✅ (inkl. Canadian-Durchschnittszeit-Warnung) | ✅ (bereits umgesetzt, 1.28.0) |

## Was die anderen GUIs explizit NICHT haben

Umgekehrter Blick auf dieselbe Vergleichstabelle: pro Tool, welche der
verglichenen Features dort explizit fehlen (❌ in der Tabelle oben) —
nützlich, um echte Lücken bei anderen von bloß fehlenden/teilweisen
Funktionen zu unterscheiden, und um zu sehen, wo GoTUI bereits (oder
potenziell) einen Vorteil hat.

**Sabaki fehlt:**
- Live-Winrate-Balken/Sparkline während einer Analyse
- Winrate-/Score-Graph über die ganze Partie
- Zug-Qualitäts-Einstufung (Blunder/Mistake)
- Zwei-/Mehr-Engine-Analyse-Vergleich
- Zug-Einschränkung für Analyse (Region/bestimmte Züge)
- Turnier-/Batch-Runner
- Datenbank-/Pattern-Suche
- Online-Server-Client

**KaTrain fehlt:**
- Zwei-/Mehr-Engine-Analyse-Vergleich
- Turnier-/Batch-Runner
- Datenbank-/Pattern-Suche
- Online-Server-Client
- **Echte Go-Zeitkontrolle** (Byoyomi-Stile) — bemerkenswert, da KaTrain
  sonst sehr feature-reich ist; als reines Trainings-/Analyse-Tool
  konzipiert, nicht für turniergerechtes Spielen mit Uhr

**GoGUI fehlt:**
- Live-Winrate-Balken/Sparkline während einer Analyse
- Winrate-/Score-Graph über die ganze Partie
- Zug-Qualitäts-Einstufung
- Zug-Einschränkung für Analyse
- Benannte Engine-/Einstellungs-Profile
- Datenbank-/Pattern-Suche
- Online-Server-Client

**Lizzie/LizGoban fehlt** (insgesamt am wenigsten Lücken in unserer
Tabelle — sehr funktionsreich):
- Datenbank-/Pattern-Suche
- Online-Server-Client

**q5Go fehlt** (ebenfalls sehr funktionsreich):
- Zug-Einschränkung für Analyse (nur Region/bestimmte Züge betrachten)

**Auffällig über alle fünf hinweg:** Datenbank-/Pattern-Suche und
Online-Server-Anbindung fehlen bei vier von fünf Tools (nur q5Go hat
beides) — beides ohnehin bewusst außerhalb des Umfangs von GoTUI (siehe
Kontext-Abschnitt oben). Kein einzelnes verglichenes Feature fehlt
durchgängig bei *allen* fünf Tools gleichzeitig — jede Lücke bei den
anderen ist von mindestens einem der übrigen bereits geschlossen.

**Wo GoTUI bereits einen Vorteil hat, den keines der fünf verglichenen
Tools bietet:** Terminal-natives Interface selbst — alle fünf sind
grafische Desktop-Anwendungen, keine davon läuft in einer reinen
Text-Konsole/über SSH ohne grafische Oberfläche. Das ist kein Punkt in
der Tabelle oben (da kein "Feature" im engeren Sinn), aber die
grundsätzliche Nische, in der sich dieses Projekt bewegt.



Diese standen schon vor dieser Runde in der README unter "Possible next
steps" — durch diesen Abgleich zusätzlich bestätigt, aber nicht neu
(Zug-Qualitäts-Einstufung, Spielernamen/Ränge und eigenes Board-Rendering
inzwischen umgesetzt, siehe oben in der Tabelle). Offen sind noch:
SGF-Varianten, Zwei-Engine-Vergleich, Turnier-Runner,
interaktive Zählung.

## Neue Vorschläge aus dieser Runde

### 1. ~~Winrate-/Score-Verlauf über die ganze Partie (Lizzies Kernfeature)~~ — UMGESETZT (1.32.0)

Aktuell zeigt `analyze`/`autoanalyze` immer nur den *aktuellen* Moment.
Lizzie und LizGoban stellen den Winrate-/Score-Verlauf als durchgehenden
Graphen über die **gesamte** Partie dar — genau das Element, das eine
Partie im Nachhinein lesbar macht ("wo genau kippte die Stellung?").

**Für GoTUI:** Ein neuer Befehl (z.B. `graph`), der aus der bereits
vorhandenen `move_analysis`-Historie (befüllt durch `autoanalyze`) eine
Text-/ASCII-Sparkline über die ganze Partie im Log-Panel rendert —
technisch nah an der bereits vorhandenen `_sparkline()`-Funktion, nur
über `move_analysis` statt der Live-Session einer einzelnen Analyse.
Baut direkt auf vorhandener Infrastruktur auf, kein neuer Engine-Bedarf.

**Umsetzung:** Als `graph`-Befehl implementiert (siehe
[Winrate graph](../README.md#winrate-graph) im README, CHANGELOG 1.32.0).
Dabei musste die pro Zug wechselnde Perspektive der gespeicherten Winrate
(mal Schwarz, mal Weiß, je nachdem wer als Nächstes am Zug ist) auf eine
einheitliche Perspektive normalisiert werden, sonst wäre der Graph bei
jedem Zug zwischen zwei unabhängigen Skalen gesprungen — mit
handgefertigten Werten mathematisch verifiziert.

### 2. ~~Zug-Einschränkung für Analyse (KataGo `avoid`/`allow`)~~ — UMGESETZT (1.43.0)

KaTrain und LizGoban erlauben, die Analyse auf eine Region oder
bestimmte Kandidatenzüge zu beschränken (bzw. andere auszuschließen) —
nützlich, um gezielt "was, wenn nicht X?" zu fragen, ohne die ganze
Suchtiefe auf irrelevante Bereiche zu verschwenden.

**Für GoTUI:** `analyze` könnte optional Koordinaten zum Ausschließen
akzeptieren (z.B. `analyze avoid D4 Q16`), die KataGos native
`avoidMoves`-Erweiterung von `kata-analyze` nutzen (falls vom Engine
unterstützt) — mit klarer Fehlermeldung, falls die Engine dieses
GTP-Detail nicht unterstützt.

### 3. ~~Benannte Engine-/Einstellungs-Profile~~ — UMGESETZT (1.41.0)

KaTrain und Lizzie erlauben, mehrere komplette Konfigurationen
("schnelle Pachi-Analyse", "starkes KataGo", "9x9-Übungspartie") anzulegen
und per Namen schnell zu wechseln. Aktuell hat GoTUI nur *eine* aktive
Konfigurationsdatei (`~/.gotui.json`).

**Für GoTUI:** `--profile <name>` liest statt der Standarddatei
`~/.gotui/<name>.json` (oder ähnlich); `saveconfig --profile <name>`
speichert dorthin. Baut auf der bereits vorhandenen JSONC-Config-
Infrastruktur auf, keine grundlegend neue Mechanik nötig — im Kern nur
eine andere Pfadauflösung.

### 4. Präzisierung des Zwei-Engine-Vergleichs (bereits als TODO gelistet)

q5Go und LizGoban bestätigen, dass dies ein real genutztes Feature ist,
und liefern eine wichtige Verfeinerung: **separate, dauerhaft mitgeführte
Bewertungsgraphen pro Engine/Einstellung**, nicht nur ein einmaliger
Seite-an-Seite-Blick. Sollte die Idee unter Punkt 4 der bestehenden
"Zwei-Engine-Analyse-Vergleich"-TODO in der README umgesetzt werden,
lohnt es sich, das gleich mit einer PERSISTENTEN Historie pro Engine zu
bauen (analog zu Vorschlag 1 oben), statt nur eine einmalige Momentaufnahme.

### 5. Batch-Analyse mehrerer gespeicherter Partien

q5Go kann eine Warteschlange von SGF-Dateien automatisiert analysieren
lassen (Bewertungen/Varianten werden automatisch eingefügt). Verwandt
mit, aber unterschieden vom bereits gelisteten Turnier-Runner (der NEUE
Partien spielt, nicht vorhandene auswertet).

**Für GoTUI:** Ein CLI-Modus (z.B. `--batch-review datei1.sgf datei2.sgf
...`), der `autoanalyze`-artige Kommentare in jede Datei einfügt und
sie überschreibt oder als Kopie speichert, ohne die interaktive TUI zu
starten — eher ein CLI-Utility-Modus als ein In-App-Befehl.

## Priorisierungsvorschlag (subjektiv, nicht bindend)

Vorschlag 1 (Winrate-/Score-Verlauf) ist inzwischen als `graph`-Befehl
umgesetzt (siehe oben). Am ehesten als Nächstes lohnend, da es ebenfalls
auf bereits vorhandener Infrastruktur aufbaut:

1. ~~Benannte Engine-/Einstellungs-Profile (Vorschlag 3)~~ — umgesetzt (1.41.0)
2. ~~Zug-Einschränkung für Analyse (Vorschlag 2)~~ — umgesetzt (1.43.0)

Der übrige (Batch-Review) ist sinnvoll, aber mit
mehr Abhängigkeit von Engine-seitiger Unterstützung bzw. eigenem
CLI-Modus verbunden.
