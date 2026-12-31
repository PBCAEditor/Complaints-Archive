#!/usr/bin/env python3
"""
Build "Say that again?", the plain English glossary, and give defined terms in
articles a dotted underline that links to it.

Usage:  python build/build-glossary.py [repo_root]

Reads build/glossary.md (entries and link rules) and writes:
  - pages/glossary.html, using pages/about.html for the header, menu and footer;
  - a link on the first use of each listed phrase in each article, and one line above
    the text saying what the dotted underline means.

The standfirst never gets a mark: it kills the flow of the opening.

Idempotent: old marks are removed and put back from the current rules,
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

# A marked term, or (first run after the change) one of the old "?" links.
GLOSS = re.compile(r'<a class="gloss" href="[^"]*"[^>]*>(.*?)</a>', re.S)
NOTE = re.compile(r'\n+[ \t]*<p class="gloss-note">.*?</p>', re.S)
NOTE_HTML = ('<p class="gloss-note">Words with a dotted underline are explained in '
             '<a href="../pages/glossary.html">Say that again?</a></p>')
IN_ORDER_OF_PREFERENCE = (
    r'\n([ \t]*)<!-- listen:end -->',
    r'\n([ \t]*)<details class="contents">.*?</details>',
    r'\n([ \t]*)<(?:p|div) class="standfirst[^"]*">.*?</(?:p|div)>',
    r'\n([ \t]*)<(?:p|div) class="byline[^"]*">.*?</(?:p|div)>',
)

ARTICLE_CSS = """    /* gloss:css */
    article.post a.gloss {
      color: inherit; text-decoration-line: underline; text-decoration-style: dotted;
      text-decoration-color: #767676; text-decoration-thickness: 2px; text-underline-offset: 4px;
    }
    article.post a.gloss:hover { color: var(--accent); text-decoration-color: var(--accent); }
    article.post p.gloss-note {
      font: 14px/1.5 system-ui, -apple-system, Arial, sans-serif; color: var(--muted); margin: 0 0 22px;
    }
    @media print {
      article.post a.gloss { text-decoration: none; }
      article.post p.gloss-note { display: none; }
    }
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
    """Turn "see Commencement" and the like into links."""
    targets = {
        "see Commencement": "commencement",
        "see Section 20 consultation": "section-20",
        "See Sinking fund (reserve fund)": "sinking-fund",
        "See Collective enfranchisement": "collective-enfranchisement",
        "See Regulations": "regulations",
        "See Bill, Act and Royal Assent": "bill",
        "and Parliamentary committees and statements": "committees",
        "See Consumer standards": "consumer-standards",
        "and Regulator of Social Housing": "regulator",
        "See Housing association": "housing-association",
        "See Maladministration": "maladministration",
        "See Margin of error": "margin-of-error",
        "See First-tier Tribunal": "first-tier-tribunal",
        "See Registered provider": "registered-provider",
        "and Right to manage (RTM)": "right-to-manage",
        "See Emergency repair": "emergency-repair",
        "See Second reading": "second-reading",
        "and Amendment (to a Bill)": "amendment",
    }
    for words, target in targets.items():
        if target != anchor:
            lead, label = words.split(" ", 1)
            paragraph = paragraph.replace(words, f'{lead} <a href="#{target}">{label}</a>')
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
           '      <p>Words and abbreviations from our articles, explained in plain English. If an underlined word '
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


# ------------------------------------------------------------------ marks ----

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
                if tag in BLOCKS:
                    current = None
            continue
        if not inside or not token:
            continue
        tags = [t for t, _ in stack]
        classes = {c for _, cls in stack for c in cls}
        if NEVER & set(tags) or {"byline", "contents", "listen", "standfirst", "takeaways", "updated"} & classes:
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


def find(source, blocks, words, heading, spans=()):
    """(block, start, end) in the source for the first use of the words that can be underlined.

    A use inside a link cannot (links do not nest), nor one broken up by other tags or
    overlapping a term already marked; the next use is taken instead."""
    target = re.search(r"\[(.+?)\]", words)
    before = words[:target.start()] if target else ""
    phrase = words.replace("[", "").replace("]", "")
    mark_start = len(before)
    mark_end = mark_start + len(target[1]) if target else len(phrase)
    pattern = re.compile((r"(?<![\w])" if phrase[0].isalnum() else "") + re.escape(phrase)
                         + (r"(?=(?:s|'s)?(?![\w]))" if phrase[-1].isalnum() else ""))
    pool = [b for b in blocks if (b["kind"] == "h2") == heading]
    for b in sorted(pool, key=lambda b: b["rank"]):      # running text before tables and captions
        for m in pattern.finditer(b["text"]):
            first, end = m.start() + mark_start, m.start() + mark_end
            tail = re.match(r"(?:'s|s)(?![\w])", b["text"][end:])
            last = end + (tail.end() if tail else 0) - 1
            start, stop = b["chars"][first][0], b["chars"][last][1]
            if any(c[2] is not None for c in b["chars"][first:last + 1]):
                continue
            if "<" in source[start:stop] or any(start < e and s < stop for s, e in spans):
                continue
            return b, start, stop
    return None, None, None


def present(blocks, words, heading):
    phrase = words.replace("[", "").replace("]", "")
    return any(phrase in b["text"] for b in blocks if (b["kind"] == "h2") == heading)


def mark_article(path, rules, names):
    with open(path, encoding="utf-8", newline="") as fh:
        source = fh.read()
    nl = "\r\n" if "\r\n" in source else "\n"
    source = GLOSS.sub(lambda m: "" if m[1] == "?" else m[1], source.replace("\r\n", "\n"))
    source = NOTE.sub("", source)
    source = re.sub(r" */\* gloss:css \*/.*?/\* gloss:css-end \*/\n", "", source, flags=re.S)

    blocks = blocks_of(source)
    marks, missing, unusable, skipped = [], [], [], 0
    for rule in rules:
        words, anchor = rule[0], rule[1]
        heading = len(rule) > 2 and rule[2] == "heading"
        block, start, stop = find(source, blocks, words, heading, [(s, e) for s, e, _ in marks])
        if not block:
            (unusable if present(blocks, words, heading) else missing).append(words)
            continue
        if anchor in block["used"]:          # one mark per entry per paragraph
            skipped += 1
            continue
        block["used"].add(anchor)
        marks.append((start, stop, anchor))

    for start, stop, anchor in sorted(marks, reverse=True):
        label = html.escape(f"What does this mean? {names[anchor]}")
        link = f'<a class="gloss" href="../pages/glossary.html#{anchor}" title="{label}">'
        source = source[:start] + link + source[start:stop] + "</a>" + source[stop:]

    if marks:                                # tell readers what the underline is for
        for pattern in IN_ORDER_OF_PREFERENCE:       # just above the text, below any "In this article" box
            after = re.search(pattern, source, re.S)
            if after:
                source = source[:after.end()] + "\n\n" + after[1] + NOTE_HTML + source[after.end():]
                break
        else:
            raise SystemExit(f"{path.name}: nowhere to put the note about underlines")

    assert source.count("  </style>") == 1, path.name
    source = source.replace("  </style>", ARTICLE_CSS + "  </style>", 1)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(source.replace("\n", nl))
    return len(marks), skipped, missing, unusable


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    updated, entries, links = read_source(root)
    build_page(root, updated, entries)
    print(f"pages/glossary.html: {len(entries)} entries")
    names = {anchor: name.replace("**", "") for anchor, name, _ in entries}
    for slug, rules in links.items():
        # "roundup-2026-12-20" in glossary.md means roundup/2026-12-20.html
        page = (root / "roundup" / f"{slug[len('roundup-'):]}.html" if slug.startswith("roundup-")
                else root / "posts" / f"{slug}.html")
        marks, skipped, missing, unusable = mark_article(page, rules, names)
        note = f", {skipped} left out (same entry already marked in that paragraph)" if skipped else ""
        print(f"  {slug:36s} {marks:3d} terms underlined{note}")
        for words in missing:
            print(f"      NOT FOUND: {words}")
        for words in unusable:
            print(f"      left out, only used inside a link or an already marked term: {words}")


if __name__ == "__main__":
    main()
