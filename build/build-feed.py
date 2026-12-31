#!/usr/bin/env python3
"""
Generate feed.xml (Atom 1.0) for the Peabody Complaints Archive.

Usage:  python3 build-feed.py [repo_root]

Reads each article in <repo_root>/posts/ and each Housing news roundup issue in
<repo_root>/roundup/ (dated by its file name), takes its title, description and
publication date, and writes <repo_root>/feed.xml sorted newest first.

It also rewrites the article links on 404.html (between the 404-links markers):
the most read articles, listed in POPULAR, then the newest ones.

Note on dates: Atom requires a full timestamp, so articles whose byline
gives only a month are dated the 1st of that month in the feed. The article
page itself still shows only the month, so nothing more precise is claimed
to readers.
"""
import html
import re
import sys
from pathlib import Path

SITE = "https://peabodytrust.co.uk"
SITE_NAME = "Peabody Complaints Archive"
SUBTITLE = "Service charges, disclosure and accountability in social housing."
AUTHOR = "David Wood"

# ISO date per article; YYYY-MM means month-precision on the page itself.
POST_DATES = {
    "ombudsman-repeat-landlords.html": "2027-01-01",
    "ombudsman-waiting-times.html": "2026-12-30",
    "most-read-2026.html": "2026-12-27",
    "leasehold-bill-second-reading.html": "2026-12-16",
    "g15-three-years-of-promises.html": "2026-12-15",
    "tenant-satisfaction-surveys.html": "2026-12-06",
    "peabody-lift-leverage.html": "2026-12-01",
    "designed-to-cost.html": "2026-11-28",
    "commonhold-who-pays-for-the-past.html": "2026-11-23",
    "service-charge-abuse.html": "2026-11-20",
    "mission-almost-impossible.html": "2026-11-19",
    "social-housing-bill-evidence.html": "2026-11-15",
    "does-it-cost-4000-to-ask-peabody.html": "2026-10-08",
    "mould-maggots-and-mismanagement.html": "2026-09-18",
    "what-does-peabody-have-to-hide.html": "2026-09-05",
    "worst-housing-association.html": "2026-09-04",
    "shared-ownership-incentives.html": "2026-08-25",
    "who-signed-the-letter.html": "2026-08-20",
    "staircase-goes-nowhere.html": "2026-08-20",
    "peabody-convicted.html": "2026-08-16",
    "leasehold-market-risk.html": "2026-08",
    "open-letter-honours.html": "2026-06-15",
    "hclg-written-evidence.html": "2026-04",
    "service-charge-maze.html": "2026-04-02",
    "three-closed-doors.html": "2026-06",
}


# Articles substantively updated since publication. The feed's <updated> uses
# this so readers' feed software sees the revision; <published> keeps the
# original date.
POST_UPDATED = {
    "ombudsman-waiting-times.html": "2027-01-01",
    "peabody-convicted.html": "2026-10-09",
    "three-closed-doors.html": "2026-09-01",
    "what-does-peabody-have-to-hide.html": "2026-10-09",
    "does-it-cost-4000-to-ask-peabody.html": "2026-10-16",
}


# Shown on the "Page not found" page. POPULAR is chosen by hand, from the
# visitor statistics; the newest articles are picked automatically.
POPULAR = [
    "peabody-convicted.html",
    "what-does-peabody-have-to-hide.html",
]
LATEST = 5


def full_ts(iso):
    return (iso if len(iso) == 10 else iso + "-01") + "T00:00:00Z"


def author_of(page_html):
    """The author named in the page's JSON-LD (a person, or the Archive itself)."""
    m = re.search(r'"author":\s*\{[^}]*?"name":\s*"([^"]+)"', page_html)
    return html.escape(html.unescape(m.group(1)), quote=False) if m else AUTHOR


def update_404(root: Path, entries):
    """Put links to the popular and newest articles on the "Page not found" page."""
    posts = {e["url"].rsplit("/", 1)[1]: e for e in entries if "/posts/" in e["url"]}

    def listed(heading, names):
        # addresses start with "/" because this page appears at any depth
        items = [f'        <li><a href="/posts/{n}">{posts[n]["title"]}</a></li>' for n in names]
        return [f"      <h3>{heading}</h3>", "      <ul>", *items, "      </ul>"]

    newest = [e["url"].rsplit("/", 1)[1] for e in entries if "/posts/" in e["url"]]
    lines = (listed("Most read", POPULAR)
             + listed("Latest articles", [n for n in newest if n not in POPULAR][:LATEST]))

    path = root / "404.html"
    with open(path, encoding="utf-8", newline="") as fh:
        page = fh.read()
    nl = "\r\n" if "\r\n" in page else "\n"
    block = nl.join(["<!-- 404-links:start (written by build/build-feed.py) -->", *lines,
                     "      <!-- 404-links:end -->"])
    page, n = re.subn(r"<!-- 404-links:start.*?<!-- 404-links:end -->", lambda m: block, page, flags=re.S)
    assert n == 1, "404.html has lost its 404-links markers"
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(page)
    print("updated the article links on 404.html")


def build(root: Path):
    entries = []
    for path in sorted((root / "posts").glob("*.html")):
        s = path.read_text(encoding="utf-8")
        iso = POST_DATES.get(path.name)
        if not iso:
            print(f"  ! no date recorded, skipped: {path.name}")
            continue

        title = re.search(r'<meta property="og:title" content="(.*?)">', s).group(1)
        desc = re.search(r'<meta property="og:description" content="(.*?)">', s).group(1)
        url = f"{SITE}/posts/{path.name}"

        entries.append(
            {
                "sort": full_ts(iso),
                "author": author_of(s),
                "title": html.escape(html.unescape(title), quote=False),
                "summary": html.escape(html.unescape(desc), quote=False),
                "url": url,
                "ts": full_ts(iso),
                "updated": full_ts(POST_UPDATED.get(path.name, iso)),
            }
        )

    # Housing news roundup issues: roundup/YYYY-MM-DD.html, dated by file name.
    for path in sorted((root / "roundup").glob("20*.html")):
        s = path.read_text(encoding="utf-8")
        if "[[" in s:
            print(f"  ! unfinished draft, left out of the feed: roundup/{path.name}")
            continue
        iso = path.stem
        title = re.search(r'<meta property="og:title" content="(.*?)">', s).group(1)
        desc = re.search(r'<meta property="og:description" content="(.*?)">', s).group(1)
        entries.append(
            {
                "sort": full_ts(iso),
                "author": author_of(s),
                "title": html.escape(html.unescape(title), quote=False),
                "summary": html.escape(html.unescape(desc), quote=False),
                "url": f"{SITE}/roundup/{path.name}",
                "ts": full_ts(iso),
                "updated": full_ts(iso),
            }
        )

    entries.sort(key=lambda e: e["sort"], reverse=True)
    update_404(root, entries)
    updated = max((e["updated"] for e in entries), default="1970-01-01T00:00:00Z")

    out = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="en-GB">',
        f"  <title>{SITE_NAME}</title>",
        f"  <subtitle>{SUBTITLE}</subtitle>",
        f'  <link href="{SITE}/feed.xml" rel="self" type="application/atom+xml"/>',
        f'  <link href="{SITE}/" rel="alternate" type="text/html"/>',
        f"  <id>{SITE}/</id>",
        f"  <updated>{updated}</updated>",
        f"  <author><name>{AUTHOR}</name></author>",
        "  <rights>This site is independent of Peabody Trust and is not "
        "affiliated with, endorsed by, or operated by Peabody Trust.</rights>",
    ]
    for e in entries:
        out += [
            "  <entry>",
            f'    <title>{e["title"]}</title>',
            f'    <link href="{e["url"]}" rel="alternate" type="text/html"/>',
            f'    <id>{e["url"]}</id>',
            f'    <author><name>{e["author"]}</name></author>',
            f'    <published>{e["ts"]}</published>',
            f'    <updated>{e["updated"]}</updated>',
            f'    <summary type="text">{e["summary"]}</summary>',
            "  </entry>",
        ]
    out.append("</feed>")

    dest = root / "feed.xml"
    dest.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"\nwrote {dest} - {len(entries)} entries, {dest.stat().st_size} bytes")
    for e in entries:
        print(f'  {e["ts"][:10]}  {e["title"][:60]}')


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
