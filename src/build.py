#!/usr/bin/env python3
"""Build the GoTUI website (EN + DE) in the structure of silitho.github.io/BenchLab.

Usage: build.py <repo checkout> <output dir> <asset dir>
Docs and install pages are rendered from README.md / README_de.md.
"""
import html
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote

from markdown_it import MarkdownIt

repo, out, assets = (Path(p) for p in sys.argv[1:4])
GH = "https://github.com/silitho/GoTUI"
SITE = "https://silitho.github.io/GoTUI/"
DL = GH + "/releases/latest/download/gotui-"
MAC, LINUX = DL + "macos-arm64.tar.gz", DL + "linux-x86_64.tar.gz"
VERSION = re.search(r'__version__ = "([^"]+)"', (repo / "app.py").read_text()).group(1)

# ---- logo: a small wooden Go board: grid with a margin, stones on the crossings ----
LOGO = (
    '<rect width="48" height="48" rx="5" fill="#eab366"/><g transform="translate(24 24) scale(1.09375) translate(-24 -24)"><path d="M16 8v32M24 8v32M32 8v32M8 16h32M8 24h32M8 32h32" stroke="#111" stroke-width=".549"/><path d="M8 8h32v32H8z" fill="none" stroke="#111" stroke-width=".549"/><circle cx="24" cy="24" r="1.3" fill="#111"/><circle cx="16" cy="16" r="5.6" fill="#111"/><circle cx="32" cy="32" r="5.6" fill="#111"/><circle cx="32" cy="16" r="5.6" fill="#fff"/><circle cx="16" cy="32" r="5.6" fill="#fff"/></g>'
)

GITHUB = ('<svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8z"/></svg>')

NAV = [("install", "Install", "Installieren"), ("news", "News", "Neuigkeiten"),
       ("features", "Features", "Funktionen"), ("docs", "Docs", "Doku"),
       ("contribute", "Contribute", "Mitmachen"), ("about", "About", "Über")]

TAGLINE = {"en": "Play Go in your terminal against Pachi, GNU Go, KataGo or any other GTP engine. Free and open source.",
           "de": "Spiel Go im Terminal gegen Pachi, GNU Go, KataGo oder jede andere GTP-Engine. Kostenlos und quelloffen."}


def switch(de, other):
    """EN / DE in a drop-down (no script needed), the current one filled."""
    here = lambda code: f'<span class="cur" aria-current="true">{code}</span>'
    link = lambda lang, code, name: f'<a lang="{lang}" hreflang="{lang}" href="{other}" title="{name}">{code}</a>'
    pair = link("en", "EN", "English") + here("DE") if de else here("EN") + link("de", "DE", "Deutsch")
    label = "Sprache" if de else "Language"
    return (f'<details id="sw"><summary aria-label="{label}">{"DE" if de else "EN"}</summary>'
            f'<div>{pair}</div></details>')


def shell(lang, page, title, head_html, body, hero=False):
    de = lang == "de"
    root = "../" if de else ""
    nav = "".join(
        f'<a href="{p}.html"{" aria-current=page" if p == page else ""}>{d if de else e}</a>'
        for p, e, d in NAV)
    other = f"../{page}.html" if de else f"de/{page}.html"
    url = SITE + ("de/" if de else "") + ("" if page == "index" else page + ".html")
    full = "GoTUI" if page == "index" else f"GoTUI {title}"
    foot = (f'<div class="band dark foot"><footer><div><h3>GoTUI</h3><p class="plain">'
            f'{"Go im Terminal. Kostenlos und quelloffen unter der GPL-3." if de else "Go in your terminal. Free and open source under GPL-3."}</p></div>'
            f'<ul><li><span class="social"><a href="{GH}" aria-label="GitHub" title="GitHub">{GITHUB}</a></span></li>'
            f'<li><a href="{GH}/wiki{"/Startseite" if de else ""}">Wiki</a></li>'
            f'<li><a href="{GH}/blob/main/LICENSE">{"Lizenz" if de else "Licence"}</a></li>'
            f'<li><a href="https://silitho.github.io/">{"Mehr von Silitho" if de else "More from Silitho"}</a></li></ul></footer></div>')
    cls = "band dark hero" + ("" if hero else " sub page")
    doc = f'''<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><title>{full}</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{TAGLINE[lang]}">
<link rel="canonical" href="{url}"><link rel="alternate" hreflang="{"en" if de else "de"}" href="{other}">
<meta property="og:type" content="website"><meta property="og:site_name" content="GoTUI"><meta property="og:title" content="{full}"><meta property="og:description" content="{TAGLINE[lang]}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}img/graphic.png">
<link rel="icon" type="image/svg+xml" href="{root}favicon.svg"><link rel="stylesheet" href="{root}style.css"></head><body>
<header class="{cls}"><nav><a class="logo" href="index.html"><svg aria-hidden="true" viewBox="0 0 48 48">{LOGO}</svg>GoTUI</a>{nav}{switch(de, other)}</nav>
{head_html}</header>
{body}
{foot}
</body></html>
'''
    if 'class="copy"' in doc:
        doc = doc.replace("</body>", SCRIPT + "\n</body>")
    target = out / ("de" if de else "") / f"{page}.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(doc)


# the usual "copy" symbol (two sheets), a check mark after copying
COPY = ('<button type="button" class="copy" title="{0}" aria-label="{0}">'
        '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>'
        '<svg class="ok" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg></button>')
SCRIPT = ("<script>for(const b of document.querySelectorAll('.copy'))b.onclick=async()=>{"
          "const c=b.previousElementSibling.textContent.replace(/\\n$/,'');"
          "try{await navigator.clipboard.writeText(c)}catch{return}"
          "b.classList.add('done');setTimeout(()=>b.classList.remove('done'),1500)}</script>")


def copyable(body, lang):
    button = COPY.format("Kopieren" if lang == "de" else "Copy")
    body = re.sub(r"<pre>.*?</pre>", lambda m: f'<div class="code">{m[0]}{button}</div>', body, flags=re.S)
    return body


# name, page, brew formula, sentence (en, de), network download
ENGINES = [
    ("GNU Go", "https://www.gnu.org/software/gnugo/", "gnu-go",
     ("A light opponent without a neural network. No analysis.", "Ein leichter Gegner ohne neuronales Netz. Keine Analyse."), None),
    ("Pachi", "https://github.com/pasky/pachi", "pachi",
     ("The default. No GPU needed, with analysis.", "Der Standard. Braucht keine GPU, mit Analyse."), None),
    ("KataGo", "https://github.com/lightvector/KataGo", "katago",
     ("The strongest, with the fullest analysis. Needs a network file; Homebrew installs one.",
      "Die stärkste, mit der umfangreichsten Analyse. Braucht eine Netzdatei; Homebrew bringt eine mit."),
     "https://katagotraining.org/networks/"),
    ("Leela Zero", "https://github.com/leela-zero/leela-zero", "leela-zero",
     ("With analysis. Needs a weights file; Homebrew installs one.",
      "Mit Analyse. Braucht eine Gewichtsdatei; Homebrew bringt eine mit."),
     "https://zero.sjeng.org/best-network"),
]


def engine_cards(lang):
    de = lang == "de"
    cells = ""
    for name, url, formula, text, net in ENGINES:
        link = ""
        if net:
            label = ("Netzdatei herunterladen" if name == "KataGo" else "Gewichtsdatei herunterladen") if de else (
                "Download network file" if name == "KataGo" else "Download weights file")
            link = f'<p><a href="{net}">{label}</a></p>'
        cells += (f'<div><h3><a href="{url}">{name}</a></h3><pre><code>brew install {formula}</code></pre>'
                  f'<p>{text[de]}</p>{link}</div>')
    head = "Eine Engine holen (macOS)" if de else "Get an engine (macOS)"
    return f'<h2 id="engines">{head}</h2><div class="engines">{copyable(cells, lang)}</div>'


# ---- README -> sections ----
def slug(text):
    return re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")


def sections(lang):
    text = (repo / ("README_de.md" if lang == "de" else "README.md")).read_text()
    parts, current, fence = [], None, False
    for line in text.splitlines():
        if line.startswith("```"):
            fence = not fence
        if not fence and line.startswith("## "):
            current = [line[3:].strip(), [line]]
            parts.append(current)
        elif current:
            current[1].append(line)
    return [(t, "\n".join(b)) for t, b in parts]


md = MarkdownIt("commonmark").enable("table")


def render(chunks, here, anchors):
    """chunks -> HTML; anchors maps a README anchor to the page that holds it."""
    body = md.render("\n\n".join(chunks))
    body = re.sub(r"<(h[234])>(.*?)</\1>",
                  lambda m: f'<{m[1]} id="{slug(html.unescape(re.sub("<[^>]+>", "", m[2])))}">{m[2]}</{m[1]}>', body)

    def link(m):
        href = unquote(m[1])
        if href.startswith("#"):
            page = anchors.get(href[1:], "docs")
            return f'href="{"" if page == here else page + ".html"}{href}"'
        if href.startswith("./") or not re.match(r"[a-z]+:", href):
            return f'href="{GH}/blob/main/{href.removeprefix("./")}"'
        return m[0]

    body = re.sub(r'href="([^"]*)"', link, body)
    return body.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")


def readme_pages(lang):
    secs = sections(lang)
    titles = [t for t, _ in secs]
    start = titles.index("Start")
    stop = titles.index("Tests")
    inst, docs = [s for s in secs[:start] if s[0] != "Setup"], secs[start:stop]
    anchors = {}
    for page, group in (("install", inst), ("docs", docs)):
        for _, body in group:
            for h in re.findall(r"^#{2,4} (.+)$", body, re.M):
                anchors[slug(h.replace("`", ""))] = page
    de = lang == "de"
    lead = ("Du brauchst eine GTP-Engine. Das fertige Programm läuft ohne Python." if de
            else "You need a GTP engine. The finished program runs without Python.")
    name = "Installieren" if de else "Install"
    clone = f'<h2 id="get">{"Aus den Quellen starten" if de else "Run from the sources"}</h2><pre><code>git clone {GH}.git\ncd GoTUI</code></pre>'
    load = (f'<h2 id="download">{"Herunterladen" if de else "Download"}</h2><p>'
            f'<a href="{MAC}">{"macOS 11 oder neuer (Apple Silicon)" if de else "macOS 11 or later (Apple silicon)"}</a> · <a href="{LINUX}">Linux (x86_64)</a></p>'
            '<pre><code>tar -xzf gotui-macos-arm64.tar.gz\n'
            'xattr -d com.apple.quarantine gotui-macos-arm64\n'
            'sudo mkdir -p /usr/local/bin\n'
            'sudo mv gotui-macos-arm64 /usr/local/bin/gotui</code></pre>'
            + (f'<p>Unter Linux die Namen mit <code>linux-x86_64</code> nehmen und die <code>xattr</code>-Zeile weglassen. <a href="{GH}/releases">Alle Releases</a></p>' if de
               else f'<p>On Linux use the <code>linux-x86_64</code> names and leave out the <code>xattr</code> line. <a href="{GH}/releases">All releases</a></p>')
            + f'<p>{"Danach aus jedem Ordner starten:" if de else "Then start it from any folder:"}</p>'
            '<pre><code>gotui --engine gnugo --engine-args "--mode gtp" --board graphic</code></pre>')
    shell(lang, "install", name, f'<h1>{name}</h1><p class="lead">{lead}</p>',
          f'<section class="band"><div class="prose">{engine_cards(lang)}{copyable(load + clone + render([b for _, b in inst], "install", anchors), lang)}</div></section>')
    toc = "".join(f'<a href="#{slug(t)}">{html.escape(t)}</a>' for t, _ in docs)
    name = "Dokumentation" if de else "Documentation"
    shell(lang, "docs", name, f"<h1>{name}</h1>",
          f'<section class="band"><div class="docs"><aside class="toc">{toc}</aside><div class="prose">'
          f'{copyable(render([b for _, b in docs], "docs", anchors), lang)}</div></div></section>')


# ---- hand-written pages ----
def cards(items):
    return "".join(f"<div><h3>{h}</h3><p>{p}</p></div>" for h, p in items)


def marked(items):
    return "".join(f'<div><div class="mark"></div><h3>{h}</h3><p>{p}</p></div>' for h, p in items)


NEWS = [
    ("binary", "2026-12-30", "30 December 2026", "30. Dezember 2026",
     ("GoTUI 1.58.0, now without Python", f'Every release now has the finished program for macOS and Linux. <a href="{GH}/releases/latest">Download it</a>, unpack it and start.'),
     ("GoTUI 1.58.0, jetzt ohne Python", f'Jedes Release enthält nun das fertige Programm für macOS und Linux. <a href="{GH}/releases/latest">Herunterladen</a>, entpacken, starten.')),
    ("views", "2026-12-30", "30 December 2026", "30. Dezember 2026",
     ("Info box, game tree and more analysis", "The game’s data sits in a box beside the board. New are the game tree, continuous analysis, a score graph, a heatmap and the browser mode for tablets."),
     ("Infokasten, Spielbaum und mehr Analyse", "Die Daten der Partie stehen in einem Kasten neben dem Brett. Neu sind der Spielbaum, die laufende Analyse, ein Punktegraph, eine Heatmap und der Browser-Modus fürs Tablet.")),
    ("public", "2026-12-28", "28 December 2026", "28. Dezember 2026",
     ("GoTUI is public and free software", "The source is on GitHub under the GPL, version 3 or later, with a wiki in English and German."),
     ("GoTUI ist öffentlich und freie Software", "Der Quellcode liegt auf GitHub unter der GPL, Version 3 oder später, mit einem Wiki auf Deutsch und Englisch.")),
    ("stats", "2026-12-28", "28 December 2026", "28. Dezember 2026",
     ("Candidates on the board, statistics and more", "Analysis candidates appear as letters on the graphic board, and <code>stats</code> shows your results with a suggested handicap and komi."),
     ("Kandidaten auf dem Brett, Statistik und mehr", "Die Kandidaten der Analyse stehen als Buchstaben auf dem grafischen Brett, und <code>stats</code> zeigt deine Ergebnisse mit einem Vorschlag für Vorgabe und Komi.")),
    ("board", "2026-12-28", "28 December 2026", "28. Dezember 2026",
     ("A graphic board", "<code>--board graphic</code> draws a wooden board with round stones. You can click to play."),
     ("Ein grafisches Brett", "<code>--board graphic</code> zeichnet ein Holzbrett mit runden Steinen. Ein Mausklick setzt den Zug.")),
]

T = {
    "en": dict(
        h1="Go in your terminal", install="Install", features="See the features",
        free="No account, no cloud, runs on your computer",
        shot="GoTUI with the graphic board against GNU Go", want="What do you want to do?",
        goals=[("Play", "Against the engine of your choice, on 9x9 up to 19x19 and beyond, with handicap, komi and time control.", "docs.html#start", "Start a game"),
               ("Understand", "Analysis, hints, territory estimate and a note when a move cost you a lot.", "features.html", "Analysis and learning"),
               ("Look back", "Save games as SGF, step through them and guess the moves.", "docs.html#sgf-export", "SGF and review")],
        term_h="The engine knows the rules", term_p="GoTUI starts the engine as a program of its own and talks to it in the Go Text Protocol. Captures, ko and scoring come from the engine.",
        term_link="Supported engines", gal="Two boards", gal_p="The engine’s text board, or a wooden board you can click.",
        cap1="Classic board, with a score estimate", cap2="Graphic board in review, with the game tree",
        why="Why GoTUI?",
        why_items=[("Any GTP engine", "Tested with Pachi, GNU Go, KataGo and Leela Zero."),
                   ("Just a terminal", "One file to download, or Python and one package, Textual."),
                   ("Stays responsive", "The engine runs in the background, so you can always quit."),
                   ("Your games stay with you", "SGF files and statistics are stored on your computer."),
                   ("Keyboard first", "Type a point or a command; most have a short form."),
                   ("Free", "GPL-3 or later, with open source code.")],
        all="All features", news="News", get="Get GoTUI", get_p="Download the finished program, no Python needed, or run it from the sources.",
        git="With Git", zip="As ZIP", mac="Download for macOS", linux="Download for Linux"),
    "de": dict(
        h1="Go im Terminal", install="Installieren", features="Zu den Funktionen",
        free="Kein Konto, keine Cloud, läuft auf deinem Rechner",
        shot="GoTUI mit grafischem Brett gegen GNU Go", want="Was möchtest du tun?",
        goals=[("Spielen", "Gegen die Engine deiner Wahl, von 9x9 bis 19x19 und darüber, mit Vorgabe, Komi und Zeitkontrolle.", "docs.html#start", "Eine Partie starten"),
               ("Verstehen", "Analyse, Zugvorschlag, Gebietsschätzung und ein Hinweis, wenn ein Zug viel gekostet hat.", "features.html", "Analyse und Lernen"),
               ("Zurückblicken", "Partien als SGF speichern, durchsehen und die Züge erraten.", "docs.html#sgf-export", "SGF und Durchsicht")],
        term_h="Die Regeln kennt die Engine", term_p="GoTUI startet die Engine als eigenes Programm und spricht mit ihr im Go Text Protocol. Schlagen, Ko und Zählen kommen von der Engine.",
        term_link="Unterstützte Engines", gal="Zwei Bretter", gal_p="Das Textbrett der Engine oder ein Holzbrett zum Anklicken.",
        cap1="Klassisches Brett, mit Punktschätzung", cap2="Grafisches Brett in der Durchsicht, mit Spielbaum",
        why="Warum GoTUI?",
        why_items=[("Jede GTP-Engine", "Getestet mit Pachi, GNU Go, KataGo und Leela Zero."),
                   ("Nur ein Terminal", "Eine Datei zum Herunterladen, oder Python und ein Paket, Textual."),
                   ("Bleibt bedienbar", "Die Engine läuft im Hintergrund, Beenden geht immer."),
                   ("Deine Partien bleiben bei dir", "SGF-Dateien und Statistik liegen auf deinem Rechner."),
                   ("Für die Tastatur", "Tippe einen Punkt oder Befehl; die meisten haben ein Kürzel."),
                   ("Frei", "GPL-3 oder später, mit offenem Quellcode.")],
        all="Alle Funktionen", news="Neuigkeiten", get="GoTUI holen", get_p="Das fertige Programm herunterladen, ohne Python, oder aus den Quellen starten.",
        git="Mit Git", zip="Als ZIP", mac="Für macOS laden", linux="Für Linux laden"),
}

FEATURES = {
    "en": [("Play", [("Two boards", "Classic text board or graphic wooden board with mouse input and move numbers."),
                     ("Time control", "Japanese and Canadian byoyomi, Fischer increment."),
                     ("Handicap and strength", "Handicap stones, komi, Japanese or Chinese rules and a playing level, as far as the engine supports them."),
                     ("Undo and resign", "Take back an exchange, pass or resign."),
                     ("Info box", "Players, captures, clocks, whose turn it is and the result."),
                     ("Browser and tablet", "Play in the browser, with touch controls on a tablet."),
                     ("Turn notification", "A bell or a system message when it is your turn."),
                     ("Profiles", "Save your settings and start with them again.")]),
           ("Analyse and learn", [("Analysis", "Candidate moves with winrate, also on the board (KataGo, Leela Zero, Pachi)."),
                     ("Winrate or score graph", "The course of the whole game under the board."),
                     ("Continuous analysis", "Runs along after every move, with the expected sequence and a heatmap (KataGo)."),
                     ("Territory", "Who is likely to own which point (KataGo)."),
                     ("Hints and score", "A good move without playing it, and an estimate of the score."),
                     ("Mistakes", "Costly moves are marked, and you can jump from one to the next."),
                     ("Guess the move", "Replay a saved game and guess each next move.")]),
           ("Games and engines", [("SGF", "Save and load games with variations and comments."),
                     ("Game tree", "All variations beside the log."),
                     ("Review", "Step back and forth without touching the live game, or play on from an earlier move."),
                     ("Batch review", "Write analysis into saved games without opening the app."),
                     ("Engine against engine", "Watch two engines, compare their analysis or run a tournament."),
                     ("Statistics", "Your results, with a suggested handicap and komi."),
                     ("Robust", "Restart a stuck engine without losing the game; autosave.")])],
    "de": [("Spielen", [("Zwei Bretter", "Klassisches Textbrett oder grafisches Holzbrett mit Mausklick und Zugnummern."),
                     ("Zeitkontrolle", "Japanisches und kanadisches Byoyomi, Fischer-Inkrement."),
                     ("Vorgabe und Stärke", "Vorgabesteine, Komi, japanische oder chinesische Regeln und Spielstärke, soweit die Engine das kann."),
                     ("Zurücknehmen und aufgeben", "Einen Zugwechsel zurücknehmen, passen oder aufgeben."),
                     ("Infokasten", "Spieler, Gefangene, Uhren, wer am Zug ist und das Ergebnis."),
                     ("Browser und Tablet", "Im Browser spielen, auf dem Tablet mit dem Finger."),
                     ("Zug-Benachrichtigung", "Ton oder Systemmeldung, wenn du dran bist."),
                     ("Profile", "Einstellungen speichern und wieder damit starten.")]),
           ("Analysieren und lernen", [("Analyse", "Kandidatenzüge mit Winrate, auch auf dem Brett (KataGo, Leela Zero, Pachi)."),
                     ("Winrate- oder Punktegraph", "Der Verlauf der ganzen Partie unter dem Brett."),
                     ("Laufende Analyse", "Läuft nach jedem Zug weiter, mit erwarteter Zugfolge und Heatmap (KataGo)."),
                     ("Gebiet", "Wem welcher Punkt wahrscheinlich gehört (KataGo)."),
                     ("Vorschlag und Punktestand", "Ein guter Zug, ohne ihn zu spielen, und eine Schätzung des Ergebnisses."),
                     ("Fehler", "Teure Züge werden markiert, und du springst von einem zum nächsten."),
                     ("Züge raten", "Eine gespeicherte Partie nachspielen und jeden Zug erraten.")]),
           ("Partien und Engines", [("SGF", "Partien mit Varianten und Kommentaren speichern und laden."),
                     ("Spielbaum", "Alle Varianten neben dem Log."),
                     ("Durchsicht", "Vor und zurück, ohne die laufende Partie zu ändern, oder ab einem früheren Zug weiterspielen."),
                     ("Stapelanalyse", "Analyse in gespeicherte Partien schreiben, ohne die App zu öffnen."),
                     ("Engine gegen Engine", "Zwei Engines zusehen, ihre Analyse vergleichen oder ein Turnier spielen."),
                     ("Statistik", "Deine Ergebnisse, mit Vorschlag für Vorgabe und Komi."),
                     ("Robust", "Eine hängende Engine neu starten, ohne die Partie zu verlieren; Autosave.")])],
}


def news_items(lang, full=False):
    de = lang == "de"
    res = []
    for key, iso, den, dde, en, dd in NEWS if full else NEWS[:3]:
        head, text = dd if de else en
        date = dde if de else den
        if full:
            res.append(f'<article id="{key}"><time datetime="{iso}">{date}</time><h2>{head}</h2><p>{text}</p></article>')
        else:
            res.append(f'<li><time datetime="{iso}">{date}</time><h3><a href="news.html#{key}">{head}</a></h3><p>{text}</p></li>')
    return "".join(res)


def pages(lang):
    de, t = lang == "de", T[lang]
    img = "../img/" if de else "img/"
    hero = (f'<div class="top"><div><h1>{t["h1"]}</h1><p class="plain">{TAGLINE[lang]}</p>'
            f'<a class="btn" href="install.html">{t["install"]}</a><a class="btn alt" href="features.html">{t["features"]}</a>'
            f'<p class="free">{t["free"]}</p></div><div><picture><source media="(max-width:600px)" srcset="{img}brett.png" width="665" height="640">'
            f'<img class="hero-shot" src="{img}graphic.png" width="2282" height="1529" alt="{t["shot"]}"></picture></div></div>')
    goals = "".join(f'<div><h3>{h}</h3><p>{p}</p><p><a href="{u}">{a}</a></p></div>' for h, p, u, a in t["goals"])
    body = f'''<section class="band goals-band"><h2>{t["want"]}</h2><div class="goals">{goals}</div></section>
<section class="band soft"><div class="two"><div><h2>{t["term_h"]}</h2><p class="lead">{t["term_p"]}</p><p style="margin-top:16px"><a href="install.html">{t["term_link"]}</a></p></div>
<pre class="term" tabindex="0">gotui --engine pachi

gotui --engine gnugo \\
    --engine-args "--mode gtp" --board graphic

gotui --engine katago \\
    --engine-args "gtp -model MODEL.bin.gz -config gtp.cfg"</pre></div></section>
<section class="band"><h2>{t["gal"]}</h2><p class="lead">{t["gal_p"]}</p><div class="pics">
<figure><img src="{img}classic.png" width="2282" height="1529" alt="{t["cap1"]}" loading="lazy"><figcaption>{t["cap1"]}</figcaption></figure>
<figure><img src="{img}tree.png" width="2330" height="1562" alt="{t["cap2"]}" loading="lazy"><figcaption>{t["cap2"]}</figcaption></figure></div></section>
<section class="band dark"><h2>{t["why"]}</h2><div class="cards">{marked(t["why_items"])}</div><p style="margin-top:36px"><a href="features.html">{t["all"]}</a></p></section>
<section class="band"><h2>{t["news"]}</h2><ul class="news">{news_items(lang)}</ul></section>
<section class="band get-band"><h2>{t["get"]}</h2><p class="lead">{t["get_p"]}</p><div style="margin-top:22px"><a class="btn" href="{MAC}">{t["mac"]}</a><a class="btn alt" href="{LINUX}">{t["linux"]}</a><a class="btn alt" href="install.html#get">{t["git"]}</a><a class="btn alt" href="{GH}/archive/refs/heads/main.zip">{t["zip"]}</a></div></section>'''
    shell(lang, "index", "GoTUI", hero, body, hero=True)

    name = "Neuigkeiten" if de else "News"
    more = (f'Alle Änderungen stehen im <a href="{GH}/blob/main/docs/CHANGELOG.md">Changelog</a>.' if de
            else f'Every change is listed in the <a href="{GH}/blob/main/docs/CHANGELOG.md">changelog</a>.')
    shell(lang, "news", name, f"<h1>{name}</h1>",
          f'<section class="band"><div class="prose">{news_items(lang, True)}<p style="margin-top:44px">{more}</p></div></section>')

    name = "Funktionen" if de else "Features"
    lead = f"Was GoTUI {VERSION} kann. Die Oberfläche der App ist Englisch." if de else f"What GoTUI {VERSION} can do."
    body = "".join(f'<section class="band{" soft" if i == 1 else ""}"><h2>{h}</h2><div class="rest">{cards(c)}</div></section>'
                   for i, (h, c) in enumerate(FEATURES[lang]))
    shell(lang, "features", name, f'<h1>{name}</h1><p class="lead">{lead}</p>', body)

    name = "Mitmachen" if de else "Contribute"
    if de:
        items = [("Fehler melden", f'Etwas geht schief oder sieht falsch aus? Ein kurzer Bericht reicht.</p><p><a href="{GH}/issues/new">Fehler melden</a>'),
                 ("Idee vorschlagen", f'Fehlt ein Befehl oder eine Ansicht? Beschreibe, wofür du sie brauchst.</p><p><a href="{GH}/issues/new?labels=enhancement">Idee vorschlagen</a>'),
                 ("Ausprobieren", 'Spiel mit deiner Engine und sag, wo es hakt.</p><p><a href="install.html">Zur Installation</a>'),
                 ("Doku verbessern", f'Unklare Stellen auf Deutsch oder Englisch? Auch kleine Hinweise helfen.</p><p><a href="{GH}/wiki/Startseite">Zum Wiki</a>'),
                 ("Code ansehen", f'Der Quellcode ist offen. Vorschläge zum Code bitte als Issue.</p><p><a href="{GH}">Zum Quellcode</a>'),
                 ("Weitersagen", f'Du kennst jemanden, der Go spielt? Erzähl von GoTUI.</p><p><a href="{GH}">Zum GitHub-Projekt</a>')]
        h, rep, checks = "So kannst du helfen", "Ein guter Fehlerbericht", ["Betriebssystem, beim Start aus den Quellen auch die Python-Version", "Engine und Aufruf von GoTUI", "Die Ausgabe aus dem Log, möglichst vollständig", "Was du erwartet hast"]
    else:
        items = [("Report a bug", f'Something fails or looks wrong? A short report is enough.</p><p><a href="{GH}/issues/new">Report a bug</a>'),
                 ("Suggest an idea", f'Missing a command or a view? Describe what you need it for.</p><p><a href="{GH}/issues/new?labels=enhancement">Suggest an idea</a>'),
                 ("Try it out", 'Play with your engine and say where it gets stuck.</p><p><a href="install.html">Go to installation</a>'),
                 ("Improve the docs", f'Unclear passages in English or German? Small hints help too.</p><p><a href="{GH}/wiki">Go to the wiki</a>'),
                 ("Read the code", f'The source is open. Please send suggestions about the code as an issue.</p><p><a href="{GH}">Go to the source</a>'),
                 ("Spread the word", f'Know someone who plays Go? Tell them about GoTUI.</p><p><a href="{GH}">Go to the GitHub project</a>')]
        h, rep, checks = "How you can help", "A good bug report", ["Operating system, and the Python version if run from the sources", "Engine and the command you ran", "The output from the log, as complete as possible", "What you expected"]
    shell(lang, "contribute", name, f"<h1>{name}</h1>",
          f'<section class="band"><h2>{h}</h2><div class="rest">{cards(items)}</div></section>'
          f'<section class="band soft"><h2>{rep}</h2><ul class="check">{"".join(f"<li>{c}</li>" for c in checks)}</ul></section>')

    name = "Über GoTUI" if de else "About GoTUI"
    if de:
        lead = "Eine schlanke Terminal-Oberfläche, um Go gegen eine Engine zu spielen, so wie man es von UCI-TUIs im Schach kennt."
        yes = ["Jede Engine, die GTP spricht", "Bedienung im Terminal mit Tastatur und Maus", "Partien und Statistik als Dateien auf deinem Rechner"]
        no = ["Keine eigene Engine", "Keine eigenen Go-Regeln", "Kein Konto und kein Online-Spiel"]
        h1, hy, hn, hb = "So ist es gebaut", "Das ist GoTUI", "Das ist GoTUI nicht", "Aufgebaut auf"
        on = [("Textual", "https://github.com/Textualize/textual", "Zeichnet die Oberfläche im Terminal."),
              ("Go Text Protocol", "https://www.lysator.liu.se/~gunnar/gtp/", "Die Sprache zwischen GoTUI und der Engine.")]
        lic = "GoTUI ist frei unter der GPL-3 oder später: Du darfst es nutzen, weitergeben und verändern. Wer es weitergibt, gibt den Quellcode mit."
    else:
        lead = "A lightweight terminal UI for playing Go against an engine, much like the UCI TUIs known from chess."
        yes = ["Any engine that speaks GTP", "Used in the terminal with keyboard and mouse", "Games and statistics are files on your computer"]
        no = ["No engine of its own", "No Go rules of its own", "No account and no online play"]
        h1, hy, hn, hb = "How it is built", "What GoTUI is", "What GoTUI is not", "Built on"
        on = [("Textual", "https://github.com/Textualize/textual", "Draws the interface in the terminal."),
              ("Go Text Protocol", "https://www.lysator.liu.se/~gunnar/gtp/", "The language between GoTUI and the engine.")]
        lic = "GoTUI is free under GPL-3 or later: you may use, share and change it. Anyone who passes it on includes the source code."
    li = lambda xs: "".join(f"<li>{x}</li>" for x in xs)
    shell(lang, "about", name, f'<h1>{name}</h1><p class="lead">{lead}</p>',
          f'<section class="band dark"><h2>{h1}</h2><div class="yn"><div class="yes"><h3>{hy}</h3><ul>{li(yes)}</ul></div>'
          f'<div class="not"><h3>{hn}</h3><ul>{li(no)}</ul></div></div></section>'
          f'<section class="band"><h2>{hb}</h2><div class="on">{"".join(f"<div><h3><a href={chr(34)}{u}{chr(34)}>{n}</a></h3><p>{p}</p></div>" for n, u, p in on)}</div>'
          f'<p class="licence">{lic}</p></section>')
    readme_pages(lang)


out.mkdir(parents=True, exist_ok=True)
for lang in ("en", "de"):
    pages(lang)
(out / "img").mkdir(exist_ok=True)
for name in ("graphic.png", "classic.png", "tree.png", "brett.png", "tatami.jpg", "wood.jpg"):
    shutil.copyfile(assets / name, out / "img" / name)
shutil.copyfile(Path(__file__).with_name("style.css"), out / "style.css")
(out / "favicon.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">{LOGO}</svg>\n')
(out / ".nojekyll").write_text("")
print("built", VERSION)
