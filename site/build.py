#!/usr/bin/env python3
"""Bouwt de statische site 'So long Covid' (map dist/) uit de teksten in content/."""
import html, re, shutil
from pathlib import Path

ROOT = Path(__file__).parent
CONTENT = ROOT.parent / "content"
DIST = ROOT / "dist"
SITE = "So long Covid"
AUTHOR = "Marianne van Leeuwen"

# bestand -> (groep, korte onderwerpnaam)
REIS = ["13-mijn-long-covid-verhaal", "12-marlen-reusser", "07-verloop-vierde-keer",
        "08-opnieuw-covid", "03-nederland"]
LEER = ["01-cfs-hilfe", "09-werken-aan-mijn-ademhaling", "02-buteyko",
        "11-so-long-covid-de-podcast", "10-dysautonomie", "05-mensen-met-long-covid"]
OVER = ["04-waarom-deze-site", "06-over-de-naam"]
GROUPS = {"reis": ("Mijn reis", REIS), "leer": ("Wat ik leer", LEER)}
QUOTE = "Je kan van long covid af komen."


def esc(s): return html.escape(s, quote=True)


def inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", s)
    s = re.sub(r"(https?://[^\s<]+)", r'<a href="\1" rel="noopener">\1</a>', s)
    return s


def slugify(t):
    t = t.lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t


def parse(path):
    lines = path.read_text(encoding="utf-8").split("\n")
    title = lines[0].lstrip("# ").strip()
    return title, lines[1:]


def render_list(items):
    """items: lijst van (indent, kind, tekst). Bouwt geneste ul/ol."""
    out = []
    stack = []  # (indent, kind)
    for indent, kind, text in items:
        while stack and indent < stack[-1][0]:
            out.append(f"</li></{stack.pop()[1]}>")
        if stack and indent == stack[-1][0]:
            out.append("</li>")
            if stack[-1][1] != kind:  # ander soort lijst op hetzelfde niveau
                out.append(f"</{stack.pop()[1]}>")
        if not stack or indent > stack[-1][0]:
            out.append(f"<{kind}>")
            stack.append((indent, kind))
        out.append(f"<li>{inline(text)}")
    while stack:
        out.append(f"</li></{stack.pop()[1]}>")
    return "".join(out)


def render_body(lines, h_offset=0):
    """Eenvoudige markdown: koppen, lijsten (genest), alinea's."""
    out, para, items = [], [], []

    def flush_para():
        nonlocal para
        if not para:
            return
        avg = sum(len(l) for l in para) / len(para)
        if len(para) == 1:
            out.append(f"<p>{inline(para[0])}</p>")
        elif avg < 90:  # notitiestijl: korte regels onder elkaar
            out.append('<p class="lines">' + "<br>".join(inline(l) for l in para) + "</p>")
        else:  # lange regels = losse alinea's
            out.extend(f"<p>{inline(l)}</p>" for l in para)
        para = []

    def flush_list():
        nonlocal items
        if items:
            out.append(render_list(items))
            items = []

    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            flush_para(); flush_list(); continue
        m = re.match(r"^(#{2,4}) (.*)$", line)
        if m:
            flush_para(); flush_list()
            lvl = min(len(m.group(1)) + h_offset, 4)
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>")
            continue
        m = re.match(r"^(\s*)(?:(-)|(\d+)\.) (.*)$", line)
        if m:
            flush_para()
            indent = len(m.group(1))
            kind = "ul" if m.group(2) else "ol"
            items.append((indent, kind, m.group(4)))
            continue
        flush_list()
        para.append(line.strip())
    flush_para(); flush_list()
    return "\n".join(out)


def plain(lines):
    t = " ".join(l for l in lines if l.strip() and not l.startswith("#"))
    return re.sub(r"\s+", " ", re.sub(r"[*]", "", t)).strip()


def lead_of(lines):
    first = next((l for l in lines if len(l.strip()) >= 40 and not l.startswith(("#", "-"))), "")
    first = re.sub(r"[*]", "", first).strip()
    m = re.match(r"(.{60,}?[.!?])(\s|$)", first)
    s = m.group(1) if m else first
    if len(s) > 190:
        s = s[:187].rsplit(" ", 1)[0] + "…"
    return s


# ---------- data ----------
stories = {}
for name in REIS + LEER + OVER:
    title, body = parse(CONTENT / f"{name}.md")
    words = len(plain(body).split())
    stories[name] = dict(name=name, title=title, body=body, slug=slugify(title),
                         lead=lead_of(body), mins=max(1, round(words / 200)))
for g, (label, names) in GROUPS.items():
    for n in names:
        stories[n]["group"] = label


# ---------- sjablonen ----------
def head(title, desc, path):
    full = SITE if path == "/" else f"{title} – {SITE}"
    return f"""<!doctype html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(full)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/css/style.css">
</head>
<body>
"""


def nav():
    return f"""<nav class="nav" aria-label="Hoofdmenu">
<a class="brand" href="/">{SITE}</a>
<div class="links"><a href="/mijn-reis/">Mijn reis</a><a href="/wat-ik-leer/">Wat ik leer</a><a href="/over/">Over de site</a></div>
</nav>"""


def footer():
    return f"""<footer class="band black foot">
<p>Ik ben geen arts en zeker geen specialist, behalve dan een beetje ervaringsdeskundige. Ik deel alleen mijn eigen reis. Wil je er zelf mee aan de slag, bespreek het dan met medisch onderlegde mensen.</p>
<p>© 2026 {AUTHOR}</p>
</footer>
</body>
</html>
"""


def write(path, content):
    p = DIST / path.strip("/") / "index.html" if path != "/" else DIST / "index.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def row(s):
    return f"""<a class="row" href="/{s['slug']}/">
<h3 class="row-title">{esc(s['title'])}</h3>
<p class="row-lead">{esc(s['lead'])}</p>
<p class="meta">{esc(s['group'])} · {s['mins']} min</p>
</a>"""


def list_block(label, names, band="white", heading_id=""):
    rows = "\n".join(row(stories[n]) for n in names)
    return f"""<section class="band {band} list" id="{heading_id}">
<h2 class="label">{esc(label)}</h2>
{rows}
</section>"""


# ---------- opbouw ----------
if DIST.exists():
    shutil.rmtree(DIST)
DIST.mkdir()

# homepage
home_lead = "Deze site gaat over mijn reis om van Long Covid af te komen, een aandoening die mijn leven al jaren beheerst."
home = head(SITE, home_lead, "/") + f"""<header class="band black hero">
{nav()}
<div class="hero-in">
<h1 class="hero-title">{SITE}</h1>
<p class="hero-lead">{esc(home_lead)} Ik deel wat ik leer uit het Duitstalige gebied, en hoe het mij vergaat.</p>
<p class="more-wrap"><a class="more" href="/{stories['13-mijn-long-covid-verhaal']['slug']}/">Lees mijn Long Covid verhaal</a></p>
</div>
</header>
<main>
<section class="band soft has-quote">
<p class="label">Waar het om gaat</p>
<blockquote class="quote">{esc(QUOTE)}</blockquote>
<p class="more-wrap"><a class="more" href="/over/">Waarom ik deze site ben begonnen</a></p>
</section>
{list_block("Mijn reis", REIS, "white", "mijn-reis")}
{list_block("Wat ik leer", LEER, "white", "wat-ik-leer")}
</main>
""" + footer()
write("/", home)

# overzichtspagina's
for slug, (g, label_names) in {"mijn-reis": ("reis", None), "wat-ik-leer": ("leer", None)}.items():
    label, names = GROUPS[g]
    page = head(label, f"{label} – {SITE}", f"/{slug}/") + f"""<header class="band black page-head">
{nav()}<div class="page-head-in"><h1 class="hero-title">{esc(label)}</h1></div>
</header>
<main>
{list_block("Alle verhalen", names)}
</main>
""" + footer()
    write(f"/{slug}/", page)

# verhalen
for g, (label, names) in GROUPS.items():
    for i, n in enumerate(names):
        s = stories[n]
        nxt = stories[names[(i + 1) % len(names)]]
        body = render_body(s["body"])
        page = head(s["title"], s["lead"], f"/{s['slug']}/") + f"""<header class="band black page-head">
{nav()}<div class="page-head-in">
<h1 class="hero-title">{esc(s['title'])}</h1>
<p class="meta">{esc(label)} · {s['mins']} min lezen</p>
</div>
</header>
<main>
<article class="band white"><div class="prose">
{body}
</div></article>
<a class="band black next" href="/{nxt['slug']}/">
<p class="label">Volgend verhaal</p>
<p class="next-title">{esc(nxt['title'])}</p>
</a>
</main>
""" + footer()
        write(f"/{s['slug']}/", page)

# over de site
secs = []
for n in OVER:
    s = stories[n]
    h = s["title"]
    secs.append(f'<section class="prose-section"><h2>{esc(h)}</h2>\n{render_body(s["body"], 0)}</section>')
over = head("Over de site", "Waarom deze site, en waar de naam vandaan komt.", "/over/") + f"""<header class="band black page-head">
{nav()}<div class="page-head-in"><h1 class="hero-title">Over de site</h1></div>
</header>
<main>
<article class="band white"><div class="prose">
{chr(10).join(secs)}
</div></article>
<a class="band black next" href="/">
<p class="label">Terug naar</p>
<p class="next-title">{SITE}</p>
</a>
</main>
""" + footer()
write("/over/", over)

# 404
nf = head("Pagina niet gevonden", "Deze pagina bestaat niet.", "/404.html") + f"""<header class="band black page-head">
{nav()}<div class="page-head-in"><h1 class="hero-title">Die pagina bestaat niet</h1>
<p class="more-wrap"><a class="more" href="/">Terug naar het begin</a></p></div>
</header>
""" + footer()
(DIST / "404.html").write_text(nf, encoding="utf-8")

# bestanden
(DIST / "css").mkdir(exist_ok=True)
shutil.copy(ROOT / "style.css", DIST / "css" / "style.css")
(DIST / "favicon.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" fill="#0C0F14"/>'
    '<text x="32" y="45" font-family="Georgia,serif" font-size="38" text-anchor="middle" fill="#fff">S</text></svg>',
    encoding="utf-8")
pages = len(list(DIST.rglob("index.html"))) + 1
print("Klaar:", pages, "pagina's in", DIST)
for s in stories.values():
    print(f"  /{s['slug']}/  {s['mins']} min  — {s['title']}")
