#!/usr/bin/env python3
"""
Regenerate search-index.json for the Peabody Complaints Archive.

Usage:  python3 build-search-index.py [repo_root]

Reads every article in <repo_root>/posts/, extracts the text of the
<article class="post"> container, and writes <repo_root>/search-index.json
in the format the homepage search box expects:

    [{"url", "title", "date", "text" (lowercased), "excerpt"}, ...]

Article order matches the order listed in ORDER below, which is the order
the articles appear on the homepage. Add new articles there. Housing news
roundup issues (<repo_root>/roundup/YYYY-MM-DD.html) are added automatically
after the articles, newest first, so they need no entry here.
"""
import json
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup

ORDER = [
    "ombudsman-repeat-landlords.html",
    "ombudsman-waiting-times.html",
    "most-read-2026.html",
    "leasehold-bill-second-reading.html",
    "g15-three-years-of-promises.html",
    "tenant-satisfaction-surveys.html",
    "peabody-lift-leverage.html",
    "designed-to-cost.html",
    "commonhold-who-pays-for-the-past.html",
    "service-charge-abuse.html",
    "mission-almost-impossible.html",
    "social-housing-bill-evidence.html",
    "does-it-cost-4000-to-ask-peabody.html",
    "mould-maggots-and-mismanagement.html",
    "what-does-peabody-have-to-hide.html",
    "worst-housing-association.html",
    "shared-ownership-incentives.html",
    "who-signed-the-letter.html",
    "staircase-goes-nowhere.html",
    "peabody-convicted.html",
    "leasehold-market-risk.html",
    "open-letter-honours.html",
    "hclg-written-evidence.html",
    "service-charge-maze.html",
    "three-closed-doors.html",
]

EXCERPT_CHARS = 400


def text_of(node):
    """Collapse a node's visible text to single-spaced plain text."""
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)).strip()


def build(root: Path):
    posts_dir = root / "posts"
    names = ORDER + sorted(
        p.name for p in posts_dir.glob("*.html") if p.name not in ORDER
    )

    entries = []
    for name in names:
        path = posts_dir / name
        if not path.exists():
            print(f"  ! skipped (missing): {name}")
            continue

        soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
        article = soup.find("article", class_="post") or soup.find("article")
        if article is None:
            print(f"  ! skipped (no <article>): {name}")
            continue

        h1 = article.find("h1")
        title = text_of(h1) if h1 else path.stem

        byline_el = article.find(class_="byline")
        byline = text_of(byline_el) if byline_el else ""
        # "By David Wood - Published 16 August 2026" -> "Published 16 August 2026"
        date = byline.split("\u00b7", 1)[1].strip() if "\u00b7" in byline else byline

        # the listening box and the glossary note are not article text; marked terms are
        for box in article.select("nav.listen, nav.read-next, p.gloss-note"):
            box.decompose()
        for term in article.select("a.gloss"):
            term.unwrap()
        article.smooth()

        full = text_of(article)

        entries.append(
            {
                "url": f"posts/{name}",
                "title": title,
                "date": date,
                "text": full.lower(),
                "excerpt": full[:EXCERPT_CHARS],
            }
        )
        print(f"  indexed: {name} ({len(full)} chars)")

    # Housing news roundup issues (roundup/YYYY-MM-DD.html), newest first
    roundup_dir = root / "roundup"
    for path in sorted(roundup_dir.glob("20*.html"), reverse=True):
        raw = path.read_text(encoding="utf-8")
        if "[[" in raw:
            print(f"  ! unfinished draft, left out of the search index: roundup/{path.name}")
            continue
        soup = BeautifulSoup(raw, "html.parser")
        article = soup.find("article", class_="post") or soup.find("article")
        if article is None:
            print(f"  ! skipped (no <article>): roundup/{path.name}")
            continue
        h1 = article.find("h1")
        byline_el = article.find(class_="byline")
        byline = text_of(byline_el) if byline_el else ""
        date = byline.split("·", 1)[1].strip() if "·" in byline else byline
        full = text_of(article)
        entries.append(
            {
                "url": f"roundup/{path.name}",
                "title": text_of(h1) if h1 else path.stem,
                "date": date,
                "text": full.lower(),
                "excerpt": full[:EXCERPT_CHARS],
            }
        )
        print(f"  indexed: roundup/{path.name} ({len(full)} chars)")

    out = root / "search-index.json"
    out.write_text(
        json.dumps(entries, ensure_ascii=False, indent=None), encoding="utf-8"
    )
    print(f"\nwrote {out} - {len(entries)} articles, {out.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
