#!/usr/bin/env python3
"""
Write the home page's side column and the collection pages.

Usage:  python build/build-home.py [repo_root]

Run it after adding an article to the list in index.html, after changing COLLECTIONS or
MOST_READ below, and after a change to the home page's styles, header, menu or footer
(the collection pages copy them). Safe to run again.

It owns the marked blocks in index.html (do not edit those by hand), everything in
collections/, and the collection entries in sitemap.xml. A collection's address is
permanent once published.
"""
import html
import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True  # loading the side column script must not leave a __pycache__
spec = importlib.util.spec_from_file_location("side", HERE / "add-side-column.py")
side = importlib.util.module_from_spec(spec)
spec.loader.exec_module(side)

SITE = "https://peabodytrust.co.uk"

# address, name, one line of introduction, articles. Listed in the order the home page has them.
COLLECTIONS = [
    ("service-charges", "Service charges",
     "Bills, the right to see what is behind them, and what happens when a landlord does not show you.",
     ["peabody-convicted", "does-it-cost-4000-to-ask-peabody", "what-does-peabody-have-to-hide",
      "service-charge-maze", "service-charge-abuse", "mission-almost-impossible", "three-closed-doors"]),
    ("complaints-and-performance", "Complaints and performance",
     "How landlords handle repairs and complaints, and how well the figures stand up.",
     ["ombudsman-repeat-landlords", "ombudsman-waiting-times", "g15-three-years-of-promises",
      "tenant-satisfaction-surveys", "worst-housing-association", "mould-maggots-and-mismanagement",
      "peabody-lift-leverage"]),
    ("leasehold-and-shared-ownership", "Leasehold and shared ownership",
     "What it costs to own part or all of a flat, and what reform would change.",
     ["designed-to-cost", "shared-ownership-incentives", "staircase-goes-nowhere",
      "commonhold-who-pays-for-the-past", "leasehold-bill-second-reading", "leasehold-market-risk"]),
    ("parliament-and-reform", "Parliament and reform",
     "Evidence sent to MPs, letters, and the laws being debated.",
     ["social-housing-bill-evidence", "hclg-written-evidence", "who-signed-the-letter",
      "leasehold-bill-second-reading", "open-letter-honours"]),
]
UNSORTED = {"most-read-2026"}  # a list of articles itself, so in no collection

# Five articles, refreshed about once a month: python build/most-read.py <GoatCounter export.zip>
MOST_READ_PERIOD = "December"
MOST_READ = ["what-does-peabody-have-to-hide", "peabody-convicted", "g15-three-years-of-promises",
             "tenant-satisfaction-surveys", "ombudsman-waiting-times"]

AFTER = 5  # on phones the column's blocks appear after this many articles

CSS = """    /* home:css */
    .search-wrap { margin: 18px 0 16px; }
    .quick { display: flex; flex-wrap: wrap; gap: 8px; margin: 18px 0; }
    .quick a { font: 600 14px/1.3 system-ui, -apple-system, Arial, sans-serif; text-decoration: none; color: var(--accent);
      border: 1px solid var(--accent); border-radius: 18px; padding: 7px 14px; }
    .home-cols { position: relative; }
    .home-side { font: 14px/1.4 system-ui, -apple-system, Arial, sans-serif; margin: 30px 0; }
    .home-side .side-block { border-top: 2px solid var(--accent); padding-top: 10px; margin-bottom: 16px; scroll-margin-top: 16px; }
    .home-side h2 { font: 700 15px/1.4 system-ui, -apple-system, Arial, sans-serif; letter-spacing: 0.1em;
      text-transform: uppercase; color: var(--accent); margin: 0 0 8px; border: 0; padding: 0; }
    .home-side ul, .home-side ol { list-style: none; margin: 0; padding: 0; }
    .home-side li { margin: 0; padding: 4px 0; }
    .home-side .colls li { display: flex; justify-content: space-between; gap: 8px; font-size: 15px; }
    .home-side .colls span { color: var(--muted); }
    .home-side a { text-decoration: none; }
    .home-side a:hover { text-decoration: underline; }
    .home-side a::after { content: none; }
    .home-side .most li { padding: 10px 0; }
    .home-side .most a { display: flex; gap: 9px; align-items: flex-start; line-height: 1.35; }
    .home-side .most img { flex: none; width: 64px; height: 36px; margin-top: 2px; border-radius: 3px; }
    .home-side form { display: flex; gap: 6px; }
    .home-side input { box-sizing: border-box; flex: 1; min-width: 0; padding: 7px 9px; border: 1px solid #b9b9b9;
      border-radius: 4px; font: 14px/1.4 system-ui, -apple-system, Arial, sans-serif; }
    .home-side button { padding: 7px 10px; border: 0; border-radius: 4px; cursor: pointer; background: var(--accent);
      color: #fff; font: 600 14px/1.4 system-ui, -apple-system, Arial, sans-serif; }
    .home-side .small { font-size: 13px; line-height: 1.45; color: var(--muted); margin: 8px 0 0; }
    p.sitename { margin: 0; font: 600 17px/1.3 system-ui, -apple-system, Arial, sans-serif; letter-spacing: 0.04em;
      text-transform: uppercase; }
    p.sitename a { color: var(--muted); text-decoration: none; }
    h1.coll { font-size: 28px; margin: 24px 0 6px; }
    ul.coll { list-style: none; padding: 0; margin: 20px 0; }
    ul.coll li { display: flex; flex-direction: column; gap: 10px; border-top: 1px solid var(--rule); padding: 18px 0; margin: 0; }
    ul.coll h2 { font-size: 20px; line-height: 1.3; margin: 0 0 4px; }
    ul.coll p { margin: 0 0 6px; }
    ul.coll img { width: 100%; height: auto; border-radius: 5px; }
    @media (min-width: 600px) {
      ul.coll li { flex-direction: row; align-items: flex-start; }
      ul.coll img { width: 200px; flex: none; }
    }
    @media (min-width: 1240px) {
      .quick { display: none; }
      .home-cols > .intro { margin-top: 18px; }
      .home-side { position: absolute; top: 0; bottom: 0; left: calc(100% + 40px); width: 250px; margin: 18px 0 0; }
      .home-side-inner { position: sticky; top: 24px; max-height: calc(100vh - 48px); overflow-y: auto; }
    }
    @media (min-width: 1240px) and (max-height: 800px) {
      .home-side .most li { padding: 7px 0; }
      .home-side .colls li { padding: 2px 0; }
      .home-side .side-block { margin-bottom: 12px; }
      .home-side h2 { margin-bottom: 6px; }
    }
    @media print { .quick, .home-side { display: none !important; } }
    /* home:css-end */
"""

OLD = (
    r" */\* home:css \*/.*?/\* home:css-end \*/\r?\n",
    r" *<!-- home-quick:start -->.*?<!-- home-quick:end -->\r?\n",
    r" *<!-- home-side:start -->.*?<!-- home-side:end -->\r?\n",
)

QUICK = """    <!-- home-quick:start -->
    <nav class="quick" aria-label="On this page">
      <a href="#collections">Collections</a>
      <a href="#most-read">Most read</a>
      <a href="#email-updates">Email updates</a>
    </nav>
    <!-- home-quick:end -->
"""


def read(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def write_if_changed(path, text):
    if path.exists() and read(path) == text:
        return False
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    return True


def listed(home):
    """The articles on the home page, in order: {slug: (date line, summary)}."""
    entries = {}
    for block in re.findall(r"<article>(.*?)</article>", home, re.S):
        slug = re.search(r'<h3><a href="\./posts/([a-z0-9-]+)\.html">', block)
        if not slug:
            continue
        date = re.search(r'<p class="meta">(.*?)</p>', block, re.S).group(1)
        paras = re.findall(r'<p(?! class="meta")[^>]*>(.*?)</p>', block, re.S)
        # drop the closing "Read the ..." link to the article itself: the title links there
        own = r'\s*<a href="\./posts/' + slug.group(1) + r'\.html">[^<]*</a>\s*$'
        summary = re.sub(own, "", paras[-1]).strip().replace('href="./', 'href="../') if paras else ""
        entries[slug.group(1)] = (date, summary)
    return entries


def picture(root, slug, prefix):
    return side.picture_of(root, slug).replace('src="../', f'src="{prefix}')


def column(root):
    names = "".join(f'<li><a href="./collections/{ident}.html">{name}</a> <span>{len(slugs)}</span></li>'
                    for ident, name, _, slugs in COLLECTIONS)
    most = "".join(f'<li><a href="./posts/{s}.html">{picture(root, s, "./")}<span>{side.title_of(root, s)}</span></a></li>'
                   for s in MOST_READ)
    return f"""      <!-- home-side:start -->
      <aside class="home-side" aria-label="Collections, most read and email updates">
        <div class="home-side-inner">
          <section class="side-block" id="collections">
            <h2>Collections</h2>
            <ul class="colls">{names}</ul>
          </section>
          <section class="side-block" id="most-read">
            <h2>Most read in {MOST_READ_PERIOD}</h2>
            <ol class="most">{most}</ol>
          </section>
          <section class="side-block" id="email-updates">
            <h2 id="email-updates-heading">New articles by email</h2>
            <form action="{side.SIGNUP_ACTION}" method="post" target="_blank">
              <input type="email" name="email" required autocomplete="email" placeholder="you@example.com" aria-label="Your email address">
              <button type="submit">Subscribe</button>
            </form>
            <p class="small">Sign-up is run by Buttondown. See the <a href="./pages/privacy.html#email-updates">privacy notice</a>. Or follow the <a href="./feed.xml">RSS feed</a>.</p>
          </section>
        </div>
      </aside>
      <!-- home-side:end -->
"""


def build_home(root):
    path = root / "index.html"
    old = read(path)
    nl = "\r\n" if "\r\n" in old else "\n"
    page = old.replace("\r\n", "\n")
    for pattern in OLD:
        page = re.sub(pattern.replace(r"\r?\n", r"\n"), "", page, flags=re.S)

    heading = '    <h2 class="section-heading">Articles</h2>\n'
    assert page.count(heading) == 1, "the Articles heading is missing from index.html"
    page = page.replace(heading, QUICK + heading)
    ends = [m.end() for m in re.finditer(r"^      </article>\n", page, re.M)]
    at = ends[min(AFTER, len(ends)) - 1]
    page = page[:at] + column(root) + page[at:]
    assert page.count("  </style>") == 1
    page = page.replace("  </style>", CSS + "  </style>")
    if write_if_changed(path, page.replace("\n", nl)):
        print("  index.html: side column written")
    return page


def collection_page(root, home, ident, name, intro, slugs, entries):
    url = f"{SITE}/collections/{ident}.html"
    part = lambda pattern: re.search(pattern, home, re.S).group(0)
    up = lambda block: block.replace('href="./', 'href="../')
    style = part(r"<style>.*?</style>")
    scripts = part(r'<script data-goatcounter.*?</script>(?:\s*<script src="/count-events\.js" defer></script>)?')
    header = part(r'<header class="site">.*?</header>').replace(
        "<h1>Peabody Complaints Archive</h1>", '<p class="sitename"><a href="../">Peabody Complaints Archive</a></p>')
    rows = []
    for slug, (date, summary) in entries.items():
        if slug in slugs:
            rows.append(f'        <li>{picture(root, slug, "../")}<div><h2><a href="../posts/{slug}.html">'
                        f'{side.title_of(root, slug)}</a></h2><p class="meta">{date}</p><p>{summary}</p></div></li>\n')
    desc = html.escape(intro, quote=True)
    links = "\n  ".join(re.findall(r'<link rel="(?:icon|apple-touch-icon|alternate)"[^>]*>', home))
    image = f"{SITE}/images/share-default.jpg"
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{name} &middot; Peabody Complaints Archive</title>
  <meta name="description" content="{desc}">
  {links}
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Peabody Complaints Archive">
  <meta property="og:locale" content="en_GB">
  <meta property="og:title" content="{name}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{image}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{name}">
  <meta name="twitter:description" content="{desc}">
  <meta name="twitter:image" content="{image}">
  {style}
  {scripts}
</head>
<body>
  <a class="skip-link" href="#content">Skip to content</a>
  {part(r'<div class="disclaimer">.*?</div>')}
  <div class="wrap">
    {header}
    {up(part(r'<nav class="site">.*?</nav>'))}
    <main id="content">
      <h1 class="coll">{name}</h1>
      <p>{intro}</p>
      <ul class="coll">
{"".join(rows)}      </ul>
    </main>
    {up(part(r'<footer class="site">.*?</footer>'))}
  </div>
</body>
</html>
"""


def update_sitemap(root):
    path = root / "sitemap.xml"
    s = read(path)
    nl = "\r\n" if "\r\n" in s else "\n"
    for ident, _, _, slugs in COLLECTIONS:
        dates = []
        for slug in slugs:
            m = re.search(r'<time datetime="([^"]+)"', read(root / "posts" / f"{slug}.html"))
            if m:
                dates.append(m.group(1))
        url = f"{SITE}/collections/{ident}.html"
        entry = f"  <url>{nl}    <loc>{url}</loc>{nl}    <lastmod>{max(dates)}</lastmod>{nl}  </url>{nl}"
        found = re.search(r"  <url>\s*<loc>" + re.escape(url) + r"</loc>.*?</url>\r?\n", s, re.S)
        s = s[:found.start()] + entry + s[found.end():] if found else s.replace("</urlset>", entry + "</urlset>")
    if write_if_changed(path, s):
        print("  sitemap.xml updated")


def build(root):
    home = build_home(root)
    entries = listed(home)
    sorted_ = set().union(*(slugs for *_, slugs in COLLECTIONS))
    for path in sorted((root / "posts").glob("*.html")):
        if path.stem not in entries:
            print(f"  WARNING {path.stem}: not in the article list on the home page")
        if path.stem not in sorted_ and path.stem not in UNSORTED:
            print(f"  WARNING {path.stem}: in no collection (add it to COLLECTIONS)")
    for ident, name, intro, slugs in COLLECTIONS:
        page = collection_page(root, home, ident, name, intro, slugs, entries)
        if write_if_changed(root / "collections" / f"{ident}.html", page):
            print(f"  collections/{ident}.html written")
    update_sitemap(root)


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve())
