#!/usr/bin/env python3
"""
Rebuild the Housing news roundup index and the places that point at it.

Usage:  python build/build-roundup-index.py [repo_root]

Reads every issue in roundup/ (roundup/YYYY-MM-DD.html) and:

  1. writes roundup/index.html, listing issues newest first;
  2. puts a one-line "Latest roundup" pointer on the homepage (between the
     <!-- roundup:start --> and <!-- roundup:end --> markers, created after the
     "resources-pointer" line the first time). Only the latest issue is linked
     there, so the roundup never pushes the long-form articles down the list;
  3. makes sure sitemap.xml lists the index and every issue.

Idempotent: running it again changes nothing. With no issues it builds only the
index ("No issues have been published yet") and its sitemap entry, so the
"Roundup" link in the navigation does not lead to a missing page.
Files keep their own line endings.
"""
import datetime
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup

SITE = "https://peabodytrust.co.uk"
START, END = "<!-- roundup:start -->", "<!-- roundup:end -->"
DESC = ("A regular roundup of housing stories, each with a short comment from the resident's "
        "side and a link to the original source.")


def read(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def nl_of(s):
    return "\r\n" if "\r\n" in s else "\n"


def load_issues(root):
    issues = []
    for path in sorted((root / "roundup").glob("20*.html"), reverse=True):
        raw = read(path)
        if "[[" in raw:  # unfinished draft: not listed, linked or put in the sitemap
            print(f"  ! unfinished draft, left out: roundup/{path.name}")
            continue
        soup = BeautifulSoup(raw, "html.parser")
        art = soup.find("article", class_="post")
        h1 = art.find("h1").get_text(" ", strip=True)
        sf = art.find(class_="standfirst")
        issues.append({
            "iso": path.stem,
            "file": path.name,
            "title": h1,
            "standfirst": sf.get_text(" ", strip=True) if sf else "",
            "items": len(art.find_all("section", class_="item")),
        })
    return issues


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def build_index(root, issues):
    tpl = read(root / "build" / "roundup-template.html")
    style = re.search(r"<style>.*?</style>", tpl, re.S).group(0)
    extra = """
    ul.issues { list-style: none; margin: 0; padding: 0; }
    ul.issues li { border-top: 1px solid var(--rule); padding: 16px 0 6px; }
    ul.issues h2 { font-size: 21px; line-height: 1.3; margin: 0 0 2px; }
    ul.issues h2 a { color: var(--ink); text-decoration: none; }
    ul.issues h2 a:hover { color: var(--accent); text-decoration: underline; }
    ul.issues .meta { font: 14px/1.4 system-ui, -apple-system, Arial, sans-serif; color: var(--muted); margin: 0 0 8px; }
  """
    style = style.replace("</style>", extra + "</style>", 1)

    lis = []
    for i in issues:
        n = f"{i['items']} item" + ("" if i["items"] == 1 else "s")
        lis.append(
            f'        <li>\n'
            f'          <h2><a href="{i["file"]}">{esc(i["title"])}</a></h2>\n'
            f'          <p class="meta">{n}</p>\n'
            f'          <p>{esc(i["standfirst"])}</p>\n'
            f'        </li>')

    # head and page furniture are taken from the template so they never drift
    head = tpl[:tpl.index("<style>")]
    after_style = tpl[tpl.index("</style>") + len("</style>"):]
    body_top = after_style[:after_style.index('<article class="post roundup"')]
    body_top = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', "", body_top, flags=re.S)
    tail = after_style[after_style.index("</article>") + len("</article>"):]
    # the sign-up box and share row belong to issues; the index keeps the footer
    tail = tail[tail.index('<p class="backlink">'):]
    tail = tail.replace('<p class="backlink"><a href="./">&larr; All roundups</a> &middot; '
                        '<a href="../">Back to all articles</a></p>',
                        '<p class="backlink"><a href="../">&larr; Back to all articles</a></p>')

    head = re.sub(r"<title>.*?</title>",
                  "<title>Housing news roundup &middot; Peabody Complaints Archive</title>", head, flags=re.S)
    head = re.sub(r'(<meta name="description" content=")[^"]*(">)', r"\g<1>" + esc(DESC) + r"\g<2>", head)
    head = head.replace(f'{SITE}/roundup/[[DATE_ISO]].html', f"{SITE}/roundup/")
    head = head.replace('content="article"', 'content="website"')
    head = re.sub(r'\s*<meta property="article:[^>]*>', "", head)
    head = re.sub(r'(<meta property="og:title" content=")[^"]*(">)', r"\g<1>Housing news roundup\g<2>", head)
    head = re.sub(r'(<meta property="og:description" content=")[^"]*(">)', r"\g<1>" + esc(DESC) + r"\g<2>", head)
    head = re.sub(r'(<meta name="twitter:title" content=")[^"]*(">)', r"\g<1>Housing news roundup\g<2>", head)
    head = re.sub(r'(<meta name="twitter:description" content=")[^"]*(">)', r"\g<1>" + esc(DESC) + r"\g<2>", head)
    assert "[[" not in head, "template placeholder left in the index head"

    scripts = re.search(r'<script data-goatcounter.*?</script>(?:\s*<script src="/count-events\.js" defer></script>)?', after_style, re.S).group(0)
    body_start = body_top[body_top.index("</head>"):]
    page = (
        head + style + "\n  " + scripts + "\n" + body_start +
        '<article class="post" id="content">\n'
        '      <h1>Housing news roundup</h1>\n'
        '      <p class="standfirst">A regular roundup of housing stories, each with a short comment '
        'from the resident&rsquo;s side and a link to the original source.</p>\n'
        '      <p>The roundups are opinion, written by David Wood in the first person. Anything that '
        'needs original evidence or a new allegation goes into a full article instead.</p>\n'
        + ('      <ul class="issues">\n' + "\n".join(lis) + '\n      </ul>\n' if lis
           else '      <p>No issues have been published yet.</p>\n') +
        '    </article>\n\n    ' + tail.lstrip()
    )
    page = page.replace("\r\n", "\n")
    dest = root / "roundup" / "index.html"
    dest.parent.mkdir(exist_ok=True)
    old = read(dest) if dest.exists() else ""
    page = page.replace("\n", nl_of(old) if old else "\r\n")
    if page != old:
        write(dest, page)
        print("  wrote roundup/index.html")
    else:
        print("  roundup/index.html unchanged")


def update_homepage(root, latest):
    path = root / "index.html"
    s = read(path)
    nl = nl_of(s)
    block = (f'{START}{nl}'
             f'      <p class="meta" id="roundup-pointer" style="margin:0 0 26px"><strong>Latest '
             f'roundup:</strong> <a href="./roundup/{latest["file"]}">{esc(latest["title"])}</a>. '
             f'<a href="./roundup/">All roundups</a></p>{nl}'
             f'      {END}')
    if START in s:
        new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda m: block, s, count=1, flags=re.S)
    else:
        m = re.search(r'^[ \t]*<p class="meta" id="resources-pointer".*?</p>[ \t]*\r?\n', s, re.S | re.M)
        if not m:
            sys.exit("Could not find the resources-pointer line on the homepage to place the roundup pointer after.")
        new = s[:m.end()] + nl + "      " + block + nl + s[m.end():]
    if new != s:
        write(path, new)
        print("  updated the homepage pointer")
    else:
        print("  homepage pointer unchanged")


def update_sitemap(root, issues):
    path = root / "sitemap.xml"
    s = read(path)
    nl = nl_of(s)
    s2 = re.sub(r"[ \t]*<url>\s*<loc>" + re.escape(SITE) + r"/roundup/[^<]*</loc>.*?</url>\r?\n", "",
                s, flags=re.S)
    if issues:
        index_date = issues[0]["iso"]
    else:  # no issues yet: keep the date already recorded so re-running changes nothing
        old = re.search(re.escape(SITE) + r"/roundup/</loc>\s*<lastmod>([^<]*)</lastmod>", s)
        index_date = old.group(1) if old else datetime.date.today().isoformat()
    entries = [(f"{SITE}/roundup/", index_date)] + [
        (f"{SITE}/roundup/{i['file']}", i["iso"]) for i in issues]
    block = "".join(f"  <url>{nl}    <loc>{loc}</loc>{nl}    <lastmod>{lm}</lastmod>{nl}  </url>{nl}"
                    for loc, lm in entries)
    anchor = re.search(r"[ \t]*<url>\s*<loc>" + re.escape(SITE) + r"/posts/", s2)
    if not anchor:
        sys.exit("Could not find where to place the roundup entries in sitemap.xml.")
    new = s2[:anchor.start()] + block + s2[anchor.start():]
    if new != s:
        write(path, new)
        print("  updated sitemap.xml")
    else:
        print("  sitemap.xml unchanged")


def main(root: Path):
    issues = load_issues(root)
    if issues:
        print(f"{len(issues)} issue(s); latest {issues[0]['file']}")
    else:
        print("No roundup issues yet: building the empty index only (no homepage pointer).")
    build_index(root, issues)
    if issues:
        update_homepage(root, issues[0])
    update_sitemap(root, issues)


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
