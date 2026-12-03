#!/usr/bin/env python3
"""Build the static website in docs/ from the single-file sources in src/.

  src/book.html                  web edition of "The Vanishing Perimeter" (one long page)
  src/risk-map.html              Enterprise Cyber Risk Watch Map (interactive)
  src/maps/*.png                 map images used by chapter 10
  src/the-vanishing-perimeter.pdf

Run:  python3 build/build.py      (no dependencies beyond the Python standard library)
"""
import html, json, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "docs")
ASSETS = os.path.join(ROOT, "build", "assets")
PDF = "the-vanishing-perimeter.pdf"
BOOK = "The Vanishing Perimeter"
# printed length of the PDF, counted from its page objects (stdlib only)
PDF_PAGES = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", open(os.path.join(SRC, PDF), "rb").read()))

book = open(os.path.join(SRC, "book.html"), encoding="utf-8").read()
rmap = open(os.path.join(SRC, "risk-map.html"), encoding="utf-8").read()

# ---------------------------------------------------------------- pages
# (section ids that go on the page, file, rail label, short label, part)
PAGES = [
    (["title", "about", "data-note", "contents"], "index.html", "Start here", "Start", None),
    (["primer"], "primer.html", "Primer: security in fifteen minutes", "Primer", None),
    (["ch1"], "ch1.html", "1 · How security is organized", "Chapter 1", "Part I · Foundations"),
    (["ch2"], "ch2.html", "2 · The people: eleven roles", "Chapter 2", "Part I · Foundations"),
    (["ch3"], "ch3.html", "3 · The work by pillar", "Chapter 3", "Part I · Foundations"),
    (["ch4"], "ch4.html", "4 · The rulebook", "Chapter 4", "Part I · Foundations"),
    (["ch5"], "ch5.html", "5 · Financial crime: AML and sanctions", "Chapter 5", "Part I · Foundations"),
    (["ch6"], "ch6.html", "6 · How AI changes security", "Chapter 6", "Part II · Deep dives"),
    (["ch7"], "ch7.html", "7 · Credentials and secrets", "Chapter 7", "Part II · Deep dives"),
    (["ch8"], "ch8.html", "8 · Components inside apps", "Chapter 8", "Part II · Deep dives"),
    (["ch9"], "ch9.html", "9 · Visibility gaps", "Chapter 9", "Part II · Deep dives"),
    (["ch10"], "ch10.html", "10 · The cyber risk watch map", "Chapter 10", "Part III · Putting it together"),
    (["ch11"], "ch11.html", "11 · One app request, end to end", "Chapter 11", "Part III · Putting it together"),
    (["glossary"], "glossary.html", "Glossary", "Glossary", "Back matter"),
    (["acronyms"], "acronyms.html", "Acronyms", "Acronyms", "Back matter"),
    (["sources"], "sources.html", "Sources by chapter", "Sources", "Back matter"),
    (["next"], "next.html", "Where to go next", "Where to go next", "Back matter"),
    (["changelog"], "revisions.html", "Change log", "Change log", "Back matter"),
]

# ---------------------------------------------------------------- split the book
css = book[book.find("<style>") + 7: book.find("</style>")]
m = re.search(r"<svg width=\"0\" height=\"0\".*?</svg>", book, re.S)
svgdefs = m.group(0)
main = book[book.find("<main>") + 6: book.rfind("</main>")]
cover = main[: main.find('<section class="sheet titlepage"')]

sections = {}
for sm in re.finditer(r'<section class="sheet[^"]*" id="([^"]+)">', main):
    start = sm.start()
    sections[sm.group(1)] = start
order = sorted(sections.items(), key=lambda kv: kv[1])
bodies = {}
for i, (sid, start) in enumerate(order):
    end = order[i + 1][1] if i + 1 < len(order) else len(main)
    bodies[sid] = main[start:end]

# every id in the book -> page file
idpage = {}
for ids, fn, *_ in PAGES:
    for sid in ids:
        for x in re.findall(r'\bid="([^"]+)"', bodies[sid]):
            idpage.setdefault(x, fn)
for ids, fn, *_ in PAGES:
    idpage[ids[0]] = fn

# ---------------------------------------------------------------- map data
DOC_CH = {"org": 1, "per": 2, "chal": 3, "reg": 4, "book": 5, "ai": 6, "sec": 7, "emb": 8, "vis": 9}
areas = []
for x in re.finditer(r'\{id:"(\w+)",name:"([^"]+)",p:"(\w+)".*?\n d:\[([^\]]*)\]\}', rmap, re.S):
    areas.append((x.group(1), html.unescape(x.group(2)), x.group(3), re.findall(r'"(\w+)"', x.group(4))))
assert len(areas) == 17, len(areas)
ch_areas = {}
for n, (aid, name, p, d) in enumerate(areas, 1):
    for k in d:
        ch_areas.setdefault(DOC_CH[k], []).append((n, aid, name))


FIRST = {p[1]: p[0][0] for p in PAGES}


def fix_links(s, fn):
    def rep(mm):
        target = mm.group(1)
        page = idpage.get(target)
        if page is None:
            return mm.group(0)
        if page == fn:
            return f'href="#{target}"'
        if target == "title" or (target == FIRST[page] and page != "index.html"):
            return f'href="{page}"'
        return f'href="{page}#{target}"'
    s = re.sub(r'href="#([^"]+)"', rep, s)
    # external links open in a new tab, so the embedded book stays where it is
    s = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', s)
    return s


def map_xref(ch):
    items = ch_areas.get(ch)
    if not items:
        return ""
    links = " · ".join(f'<a href="map.html#c-{aid}">{n:02d} {html.escape(name)}</a>' for n, aid, name in items)
    return (f'<div class="xref vp-mapref"><span>On the risk map</span><div>Risk areas this chapter '
            f'explains, in the interactive <a href="map.html">risk watch map</a>: {links}</div></div>')


def rail(cur_fn, cur_body):
    out = [f'<b><a class="vp-home" href="index.html">{BOOK}</a></b>']
    part = None
    for ids, fn, label, short, pt in PAGES:
        if pt != part and pt:
            out.append(f'<div class="pt">{pt}</div>')
            part = pt
        cls = ' class="cur" aria-current="page"' if fn == cur_fn else ""
        out.append(f'<a href="{fn}"{cls}>{label}</a>')
        if fn == cur_fn and fn != "index.html":
            for hid, txt in re.findall(r'<h2 id="(s[\d-]+|p-\d+)">(.*?)</h2>', cur_body):
                out.append(f'<a class="sub" href="#{hid}">{txt}</a>')
        if fn == "ch11.html":
            mc = ' class="cur" aria-current="page"' if cur_fn == "map.html" else ""
            out.append(f'<a href="map.html"{mc}>Interactive risk watch map</a>')
    out.append('<div class="pt">Download</div>')
    out.append(f'<a href="{PDF}" target="_blank" rel="noopener">The book as a PDF ({PDF_PAGES} pages)</a>')
    return '<nav class="rail" id="vp-rail" aria-label="Contents">' + "".join(out) + "</nav>"


def topbar(crumbs):
    c = ' <span aria-hidden="true">›</span> '.join(crumbs)
    return f'''<header class="vp-top" role="banner">
<button class="vp-menu" type="button" aria-controls="vp-rail" aria-expanded="false" title="Contents">☰<span> Contents</span></button>
<nav class="vp-crumbs" aria-label="Breadcrumb">{c}</nav>
<div class="vp-search" role="search"><input type="search" id="vp-q" placeholder="Search the book" aria-label="Search the book and map" autocomplete="off"><div class="vp-results" id="vp-results" role="listbox" hidden></div></div>
<a class="vp-btn" href="map.html" title="Interactive risk watch map">Risk map</a>
<a class="vp-btn" href="{PDF}" target="_blank" rel="noopener" title="Download the PDF">PDF</a>
<a class="vp-btn vp-full" href="#" target="_blank" rel="noopener" title="Open in a full browser window">⤢</a>
</header>'''


FOOT = '<footer class="vp-foot"><i>The Vanishing Perimeter</i> by Ashish Kuthiala · Written with the assistance of AI</footer>'
HEAD = '''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="author" content="Ashish Kuthiala">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Libre+Caslon+Text:ital,wght@0,400;0,700;1,400&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/book.css"><link rel="stylesheet" href="assets/site.css">
<script src="assets/data.js" defer></script><script src="assets/site.js" defer></script>
</head>'''
DESC = "The Vanishing Perimeter. Inside Enterprise Security: How Enterprises Get Attacked, and How They Defend Themselves. A free field guide for newcomers."

os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
os.makedirs(os.path.join(OUT, "maps"), exist_ok=True)

START = f'''<section class="sheet vp-start" id="start"><h1>Read it your way</h1>
<p class="vp-byline">By Ashish Kuthiala · Written with the assistance of AI</p>
<p>A free field guide to how large enterprises get attacked and how they defend themselves, written for newcomers. Every chapter links to the glossary, to related chapters and to the interactive risk map. Use the <b>↩ Back</b> button that appears after you follow a link to return to where you were.</p>
<div class="vp-cards">
<a class="vp-card" href="primer.html"><b>Read the book</b><span>Start with the fifteen-minute primer, then eleven chapters in three parts.</span></a>
<a class="vp-card" href="map.html"><b>Explore the risk map</b><span>Seventeen risk areas in five layers: owners, worries, metrics and tools. Click any block.</span></a>
<a class="vp-card" href="glossary.html"><b>Look up a term</b><span>Plain-English definitions, each linked to the chapters where it matters.</span></a>
<a class="vp-card" href="{PDF}" target="_blank" rel="noopener"><b>Download the PDF</b><span>The whole book, {PDF_PAGES} pages with 52 figures, to read offline or print.</span></a>
</div></section>'''

pages_meta = []
for idx, (ids, fn, label, short, pt) in enumerate(PAGES):
    body = "".join(bodies[s] for s in ids)
    if fn == "index.html":
        body = cover + START + body
        body = body.replace('<section class="cover" aria-label="Cover">', '<section class="cover" aria-label="Cover" id="cover">', 1)
    if fn == "glossary.html":
        body = body.replace('<div class="letter">R</div><dl><dt id="g-fifty-rule">', '<div class="letter">#</div><dl><dt id="g-fifty-rule">', 1)
    chm = re.match(r"ch(\d+)\.html", fn)
    if chm:
        ch = int(chm.group(1))
        xr = map_xref(ch)
        if ch == 10:
            xr = ('<div class="vp-banner"><b>Explore the interactive version.</b> The <a href="map.html">risk watch map</a> '
                  'lets you click any block, filter by owner and follow links back into the book. It also adds a seventeenth '
                  'area, <a href="map.html#c-fincrime">financial crime and sanctions</a>, covered in <a href="#ch5">Chapter 5</a>.</div>')
            body = re.sub(r'(<img class="mapimg" src="maps/rw-[01]\.png"[^>]*/>)', r'<a href="map.html#map-h" title="Open the interactive map">\1</a>', body)
            def addlink(mm):
                aid = mm.group(1)
                seg = mm.group(0)
                return seg.replace("</article>", f'<div class="deeper vp-open"><a href="map.html#c-{aid}">Open this area in the interactive map →</a></div></article>', 1)
            body = re.sub(r'<article class="card[^"]*"[^>]*id="rw-c-(\w+)">.*?</article>', addlink, body, flags=re.S)
        if xr:
            # after the chapter's "See also" box, or after "In one minute" when there is none
            k = body.find('<div class="xref">')
            if k >= 0:
                k = body.find("</div></div>", k) + len("</div></div>")
            else:
                k = body.find('<div class="box minute">')
                k = body.find("</div>", k) + 6
            body = body[:k] + xr + body[k:]
    body = fix_links(body, fn)
    # previous / next
    pn = ['<nav class="vp-pn" aria-label="Previous and next">']
    if idx > 0:
        p = PAGES[idx - 1]
        pn.append(f'<a class="prev" href="{p[1]}"><small>← Previous</small>{p[2]}</a>')
    else:
        pn.append("<span></span>")
    if idx + 1 < len(PAGES):
        n = PAGES[idx + 1]
        pn.append(f'<a class="next" href="{n[1]}"><small>Next →</small>{n[2]}</a>')
    pn.append("</nav>")
    crumbs = [f'<a href="index.html">{BOOK}</a>']
    if pt:
        crumbs.append(f"<span>{pt.split(' · ')[0]}</span>")
    if fn != "index.html":
        crumbs.append(f'<span aria-current="page">{short}</span>')
    title = BOOK if fn == "index.html" else f"{label.split(' · ')[-1]} · {BOOK}"
    doc = (HEAD.format(title=html.escape(title), desc=DESC)
           + f'<body data-page="{fn}" data-short="{html.escape(short)}">' + svgdefs + topbar(crumbs)
           + '<div class="wrap">' + rail(fn, body) + "<main id=\"main\">" + body + "".join(pn) + FOOT + "</main></div>"
           + '<div class="vp-back" id="vp-back" hidden><button type="button"></button><button type="button" class="vp-x" aria-label="Dismiss">×</button></div>'
           + "</body></html>")
    open(os.path.join(OUT, fn), "w", encoding="utf-8").write(doc)
    pages_meta.append((fn, short, body))

open(os.path.join(OUT, "assets", "book.css"), "w", encoding="utf-8").write(css)

# ---------------------------------------------------------------- glossary + search data
gloss = {}
gb = bodies["glossary"]
for gid, term, dd in re.findall(r'<dt id="(g-[^"]+)">(.*?)</dt><dd>(.*?)</dd>', gb, re.S):
    text = re.sub(r"\s*(<a [^>]*>Ch\. \d+</a>,?\s*)+$", "", dd.strip())
    text = html.unescape(re.sub(r"<[^>]+>", "", text)).strip()
    gloss[gid] = [html.unescape(re.sub(r"<[^>]+>", "", term)), text]

index = []
for fn, short, body in pages_meta:
    for tag, hid, txt in re.findall(r'<(h1|h2|h3)[^>]*id="([^"]+)"[^>]*>(.*?)</\1>', body, re.S):
        t = html.unescape(re.sub(r"<[^>]+>", "", txt)).strip()
        index.append([t, f"{fn}#{hid}", short])
    m1 = re.search(r"<h1>(.*?)</h1>", body)
    if m1 and fn != "index.html":
        index.append([html.unescape(re.sub(r"<[^>]+>", "", m1.group(1))), fn, short])
for gid, (term, text) in gloss.items():
    index.append([term, f"glossary.html#{gid}", "Glossary"])
for n, (aid, name, p, d) in enumerate(areas, 1):
    index.append([f"{n:02d} {name}", f"map.html#c-{aid}", "Risk map"])
open(os.path.join(OUT, "assets", "data.js"), "w", encoding="utf-8").write(
    "window.VP_GLOSS=" + json.dumps(gloss, ensure_ascii=False) + ";\nwindow.VP_INDEX=" + json.dumps(index, ensure_ascii=False) + ";\n")

# ---------------------------------------------------------------- risk map page
m = rmap
docs_js = "const DOCS={\n" + ",\n".join(
    f'  {k}:["Chapter {c}","ch{c}.html"]' for k, c in DOC_CH.items()) + "\n};"
m = re.sub(r"const DOCS=\{.*?\n\};", docs_js, m, count=1, flags=re.S)
m = m.replace('<div class="deeper">Go deeper: ${a.d.map(k=>`<a href="${DOCS[k][1]}">${DOCS[k][0]}</a>`).join(" · ")}</div>',
              '<div class="deeper">In the book: ${a.d.map(k=>`<a href="${DOCS[k][1]}">${DOCS[k][0]}: ${CHT[DOCS[k][1]]}</a>`).join(" · ")}'
              '${a.id!=="fincrime"?` · <a href="ch10.html#rw-c-${a.id}">this area in Chapter 10</a>`:""}</div>')
assert "CHT[" in m
cht = {p[1]: p[2].split(" · ", 1)[1] for p in PAGES if p[1].startswith("ch")}
m = m.replace("const A=[", "const CHT=" + json.dumps(cht, ensure_ascii=False) + ";\nconst A=[", 1)
m = m.replace('`<a href="${v[1]}">${esc(v[0])}</a>`', '`<a href="${v[1]}" target="_blank" rel="noopener">${esc(v[0])}</a>`')
m = re.sub(r"<li>Project research this map builds on:.*?</li>",
           '<li>The book this map belongs to: <a href="index.html"><i>The Vanishing Perimeter</i></a>. Chapter 10 walks through the map; '
           'each card above links to the chapters that go deeper.</li>', m, flags=re.S)
assert "claude.ai" not in m
m = m.replace('const go=()=>{', 'const go=()=>{window.VP&&VP.mark();', 1)
m = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', m)
m = m.replace("<title>Enterprise Cyber Risk Watch Map</title>",
              f"<title>Enterprise Cyber Risk Watch Map · {BOOK}</title>\n<meta name=\"description\" content=\"{DESC}\">\n<meta name=\"author\" content=\"Ashish Kuthiala\">")
m = m.replace("</head>", '<link rel="stylesheet" href="assets/site.css">\n<script src="assets/data.js" defer></script><script src="assets/site.js" defer></script>\n</head>', 1)
mapcrumbs = [f'<a href="index.html">{BOOK}</a>', '<a href="ch10.html">Chapter 10</a>', '<span aria-current="page">Interactive risk map</span>']
m = m.replace("<body>", '<body data-page="map.html" data-short="Risk map" class="vp-mappage">' + topbar(mapcrumbs)
              + '<div class="wrap vp-mapwrap">' + rail("map.html", "") + '<div class="vp-mapmain">', 1)
m = m.replace('<div class="wrap">\n  <header>', '<div class="wrap vp-inner">\n  <header>', 1)
m = m.replace('\n<script>\nconst DOCS', '\n<nav class="vp-pn" aria-label="Previous and next"><a class="prev" href="ch10.html"><small>← In the book</small>Chapter 10 · The cyber risk watch map</a>'
              '<a class="next" href="ch11.html"><small>Next →</small>Chapter 11 · One app request, end to end</a></nav>' + FOOT +
              '</div></div><div class="vp-back" id="vp-back" hidden><button type="button"></button><button type="button" class="vp-x" aria-label="Dismiss">×</button></div>\n<script>\nconst DOCS', 1)
assert m.count("vp-mapmain") == 1 and m.count('id="vp-back"') == 1
open(os.path.join(OUT, "map.html"), "w", encoding="utf-8").write(m)

# ---------------------------------------------------------------- static files
for f in os.listdir(os.path.join(SRC, "maps")):
    shutil.copy(os.path.join(SRC, "maps", f), os.path.join(OUT, "maps", f))
shutil.copy(os.path.join(SRC, PDF), os.path.join(OUT, PDF))
for f in os.listdir(ASSETS):
    shutil.copy(os.path.join(ASSETS, f), os.path.join(OUT, "assets", f))
open(os.path.join(OUT, ".nojekyll"), "w").close()

# ---------------------------------------------------------------- check links
files = {p[1] for p in PAGES} | {"map.html", PDF}
bad = []
for fn in files - {PDF}:
    s = open(os.path.join(OUT, fn), encoding="utf-8").read()
    ids = set(re.findall(r'\bid="([^"]+)"', s))
    if fn == "map.html":
        ids |= {f"c-{a[0]}" for a in areas}
    for href in re.findall(r'href="([^"]+)"', s):
        if href.startswith(("http", "mailto:", "assets/")) or href == "#" or "${" in href:
            continue
        page, _, frag = href.partition("#")
        page = page or fn
        if page not in files:
            bad.append((fn, href)); continue
        if frag and page != PDF:
            t = open(os.path.join(OUT, page), encoding="utf-8").read()
            tids = set(re.findall(r'\bid="([^"]+)"', t)) | ({f"c-{a[0]}" for a in areas} if page == "map.html" else set())
            if frag not in tids:
                bad.append((fn, href))
print(f"built {len(files) - 1} pages, {len(gloss)} glossary terms, {len(index)} search entries")
if bad:
    print("BROKEN LINKS:", len(bad))
    for b in bad[:40]:
        print("  ", b)
