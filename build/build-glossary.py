#!/usr/bin/env python3
"""
Build "Say that again?", the plain English glossary, and put a question mark next
to defined terms in articles.

Usage:  python build/build-glossary.py [repo_root]

Reads build/glossary.md (entries and link rules) and writes:
  - pages/glossary.html, using pages/about.html for the header, menu and footer;
  - a small "?" link after the first use of each listed phrase in each article.

The standfirst never gets a mark: it kills the flow of the opening.

Idempotent: old question marks are removed and put back from the current rules,
so edit build/glossary.md and run it again. A rule that matches nothing is
reported, not guessed at.

The menu link is added by build/add-contents-box.py (run that first).
"""
import html
import re
import sys
from pathlib import Path

TITLE = "Say that again? Plain English guide to housing terms."
PAGE_TITLE = TITLE.rstrip(".")
DESCRIPTION = ("Housing words and abbreviations from our articles, explained in plain English: "
               "service charges, leasehold, complaints, shared ownership and more.")
URL = "https://peabodytrust.co.uk/pages/glossary.html"

GLOSS = re.compile(r'<a class="gloss" href="[^"]*"[^>]*>\?</a>')

ARTICLE_CSS = """    /* gloss:css */
    article.post a.gloss {
      position: relative; top: -0.45em; display: inline; margin-left: 2px;
      font: 700 11px/1 system-ui, -apple-system, Arial, sans-serif; font-style: normal;
      padding: 1px 4.5px 2px; border-radius: 999px; letter-spacing: 0;
      background: var(--accent); color: #fff; text-decoration: none; text-transform: none;
    }
    article.post a.gloss::before { content: ""; position: absolute; inset: -6px -4px; }
    article.post a.gloss:hover { background: var(--ink); }
    @media print { article.post a.gloss { display: none; } }
    /* gloss:css-end */
"""

PAGE_CSS = """    /* glossary:css */
    main .letters { margin: 0 0 26px; font: 600 16px/2 system-ui, -apple-system, Arial, sans-serif; }
    main .letters a { display: inline-block; min-width: 1.6em; text-align: center; text-decoration: none; }
    main .entry { padding: 2px 10px 1px; margin: 0 -10px 8px; border-left: 3px solid transparent; }
    main .entry:target { background: var(--banner-bg); border-left-color: var(--banner-rule); }
    main .entry h3 { font-size: 18px; margin: 14px 0 4px; }
    main .entry p { margin: 0 0 10px; }
    /* glossary:css-end */
"""


# ---------------------------------------------------------------- source ------

def read_source(root):
    text = (root / "build" / "glossary.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    updated = re.search(r"^Updated: (.+)$", text, re.M)[1]
    body = text.split("\n## Entries\n")[1]
    entries_md, links_md = body.split("\n## Links\n")

    entries = []
    for chunk in re.split(r"^### ", entries_md, flags=re.M)[1:]:
        lines = chunk.strip().split("\n")
        anchor = re.fullmatch(r"`#([\w-]+)`", lines[1].strip())[1]
        paras = [p.strip() for p in " \n".join(lines[2:]).split(" \n \n") if p.strip()]
        entries.append((anchor, lines[0].strip(), paras))

    links = {}
    for slug, rows in re.findall(r"^### ([\w-]+)\n\n```\n(.*?)\n```", links_md, re.M | re.S):
        links[slug] = [[part.strip() for part in row.split(" > ")] for row in rows.split("\n") if row.strip()]

    anchors = [a for a, _, _ in entries]
    assert len(anchors) == len(set(anchors)), "two entries share an anchor"
    for slug, rules in links.items():
        for rule in rules:
            assert rule[1] in anchors, f"{slug}: no entry #{rule[1]}"
    return updated, entries, links


# ---------------------------------------------------------------- the page ----

def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", text)


def cross_references(paragraph, anchor):
    """Turn "(see Commencement)" into a link."""
    targets = {"see Commencement": "commencement", "see Section 20 consultation": "section-20"}
    for words, target in targets.items():
        if target != anchor:
            label = words[4:]
            paragraph = paragraph.replace(words, f'see <a href="#{target}">{label}</a>')
    return paragraph


def build_page(root, updated, entries):
    template = (root / "pages" / "about.html").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert 'glossary.html">Say that again?</a>' in template, "run build/add-contents-box.py first"

    first = {}
    for anchor, name, _ in entries:
        first.setdefault(name[0].upper(), anchor)
    letters = " ".join(f'<a href="#{a}">{letter}</a>' for letter, a in first.items())

    out = [f'    <main id="content">',
           f'      <h2>{html.escape(TITLE, quote=False)}</h2>',
           f'      <p class="meta">Last updated: {updated}</p>', '',
           '      <p>Words and abbreviations from our articles, explained in plain English. If a question mark '
           'in an article brought you here, use your browser&rsquo;s Back button to return to your place.</p>', '',
           f'      <p class="letters">{letters}</p>', '']
    for anchor, name, paras in entries:
        out.append(f'      <div class="entry" id="{anchor}">')
        out.append(f'        <h3>{inline(name)}</h3>')
        out += [f'        <p>{cross_references(inline(p), anchor)}</p>' for p in paras]
        out.append('      </div>')
    out += ['', '      <p>Is something here wrong, unclear or missing? <a href="./contact.html">Tell us</a>.</p>',
            '    </main>']

    page = re.sub(r'    <main id="content">.*?</main>', lambda m: "\n".join(out), template, count=1, flags=re.S)
    page = re.sub(r"<title>.*?</title>",
                  f"<title>{html.escape(PAGE_TITLE)} &middot; Peabody Complaints Archive</title>", page, count=1)
    for attr in ('name="description"', 'property="og:description"', 'name="twitter:description"'):
        page = re.sub(rf'<meta {attr} content="[^"]*">', f'<meta {attr} content="{DESCRIPTION}">', page)
    for attr in ('property="og:title"', 'name="twitter:title"'):
        page = re.sub(rf'<meta {attr} content="[^"]*">', f'<meta {attr} content="{PAGE_TITLE}">', page)
    page = page.replace("https://peabodytrust.co.uk/pages/about.html", URL)
    page = page.replace('glossary.html">Say that again?</a>', 'glossary.html" aria-current="page">Say that again?</a>')
    page = page.replace("  </style>", PAGE_CSS + "  </style>", 1)

    path = root / "pages" / "glossary.html"
    path.write_text(page, encoding="utf-8", newline="\n")


# ---------------------------------------------------------- question marks ----

TOKEN = re.compile(r"(<!--.*?-->|<[^>]*>)", re.S)
ENTITY = re.compile(r"&(#x?[0-9a-fA-F]+|\w+);|.", re.S)
BLOCKS = {"p", "li", "td", "th", "caption", "figcaption", "h2"}
VOID = {"br", "img", "input", "meta", "link", "hr", "source", "area", "col", "wbr"}
NEVER = {"nav", "script", "style", "h1", "h3", "summary", "svg", "button"}


def blocks_of(source):
    """The article's text, block by block, remembering where each character came from."""
    blocks, stack, current = [], [], None
    position, inside = 0, False
    for token in TOKEN.split(source):
        start, position = position, position + len(token)
        if token.startswith("<!--"):
            continue
        if token.startswith("<"):
            m = re.match(r"<\s*(/?)\s*([a-zA-Z0-9]+)", token)
            if not m:
                continue
            closing, tag = m[1], m[2].lower()
            if tag == "article":
                inside = not closing
                continue
            if not closing:
                if tag in VOID or token.endswith("/>"):
                    continue
                cls = re.search(r'class="([^"]*)"', token)
                stack.append((tag, cls[1].split() if cls else []))
                if tag in BLOCKS:
                    current = None
            else:
                for i in range(len(stack) - 1, -1, -1):
                    if stack[i][0] == tag:
                        del stack[i:]
                        break
                if tag == "a" and current:
                    for char in current["chars"]:
                        if char[2] == "open-link":
                            char[2] = position          # the mark goes after the link
                if tag in BLOCKS:
                    current = None
            continue
        if not inside or not token:
            continue
        tags = [t for t, _ in stack]
        classes = {c for _, cls in stack for c in cls}
        if NEVER & set(tags) or {"byline", "contents", "listen", "standfirst", "updated"} & classes:
            continue
        if not BLOCKS & set(tags):
            continue
        if current is None:
            kind = next(t for t in reversed(tags) if t in BLOCKS)
            rank = 3 if "chart-data" in classes else 1 if kind in ("td", "th", "caption", "figcaption") else 0
            current = {"kind": kind, "rank": rank, "text": "", "chars": [], "used": set()}
            blocks.append(current)
        link = "open-link" if "a" in tags else None
        for m in ENTITY.finditer(token):
            char = html.unescape(m[0])
            if char.isspace():
                char = " "
            if char == " " and current["text"].endswith(" "):
                continue
            current["text"] += char.replace("’", "'").replace(" ", " ")
            current["chars"].append([start + m.start(), start + m.end(), link])
    return blocks


def find(blocks, words, heading, taken=()):
    """(block, index of the last character) for the first use of the words.

    `taken` holds link positions that already have a mark: two marks after one
    link would read "??", so a later use of the words is taken instead."""
    target = re.search(r"\[(.+?)\]", words)
    before = words[:target.start()] if target else ""
    phrase = words.replace("[", "").replace("]", "")
    mark_end = len(before) + len(target[1]) if target else len(phrase)
    pattern = re.compile((r"(?<![\w])" if phrase[0].isalnum() else "") + re.escape(phrase)
                         + (r"(?=(?:s|'s)?(?![\w]))" if phrase[-1].isalnum() else ""))
    pool = [b for b in blocks if (b["kind"] == "h2") == heading]
    for b in sorted(pool, key=lambda b: b["rank"]):      # running text before tables and captions
        for m in pattern.finditer(b["text"]):
            end = m.start() + mark_end
            tail = re.match(r"(?:'s|s)(?![\w])", b["text"][end:])
            last = end + (tail.end() if tail else 0) - 1
            if b["chars"][last][2] not in taken:
                return b, last
    return None, None


def mark_article(path, rules, names):
    with open(path, encoding="utf-8", newline="") as fh:
        source = fh.read()
    nl = "\r\n" if "\r\n" in source else "\n"
    source = GLOSS.sub("", source.replace("\r\n", "\n"))
    source = re.sub(r" */\* gloss:css \*/.*?/\* gloss:css-end \*/\n", "", source, flags=re.S)

    blocks = blocks_of(source)
    inserts, missing, stacked, skipped = {}, [], [], 0
    for rule in rules:
        words, anchor = rule[0], rule[1]
        heading = len(rule) > 2 and rule[2] == "heading"
        block, last = find(blocks, words, heading, taken={w for w in inserts if isinstance(w, int)})
        if not block:
            (stacked if find(blocks, words, heading)[0] else missing).append(words)
            continue
        if anchor in block["used"]:          # one mark per entry per paragraph
            skipped += 1
            continue
        block["used"].add(anchor)
        _, end, link = block["chars"][last]
        where = link if isinstance(link, int) else end
        label = html.escape(f"What does this mean? {names[anchor]}")
        mark = f'<a class="gloss" href="../pages/glossary.html#{anchor}" title="{label}" aria-label="{label}">?</a>'
        if mark not in inserts.get(where, []):
            inserts.setdefault(where, []).append(mark)

    for where in sorted(inserts, reverse=True):
        source = source[:where] + "".join(inserts[where]) + source[where:]
    assert source.count("  </style>") == 1, path.name
    source = source.replace("  </style>", ARTICLE_CSS + "  </style>", 1)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(source.replace("\n", nl))
    return sum(len(v) for v in inserts.values()), skipped, missing, stacked


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    updated, entries, links = read_source(root)
    build_page(root, updated, entries)
    print(f"pages/glossary.html: {len(entries)} entries")
    names = {anchor: name.replace("**", "") for anchor, name, _ in entries}
    for slug, rules in links.items():
        marks, skipped, missing, stacked = mark_article(root / "posts" / f"{slug}.html", rules, names)
        note = f", {skipped} left out (same entry already marked in that paragraph)" if skipped else ""
        print(f"  {slug:36s} {marks:3d} question marks{note}")
        for words in missing:
            print(f"      NOT FOUND: {words}")
        for words in stacked:
            print(f"      left out, its only use is inside a link that already has a mark: {words}")


if __name__ == "__main__":
    main()
