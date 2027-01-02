#!/usr/bin/env python3
"""
List the most viewed articles in a month, from a GoatCounter export.

Usage:  python build/most-read.py <export.zip> [YYYY-MM]

Without a month it takes the last complete one in the export. It only prints: copy the
top five into MOST_READ in build/build-home.py, set MOST_READ_PERIOD, and run that
script. The export holds visitor statistics, so keep it out of the repository.
"""
import collections
import io
import json
import re
import sys
import zipfile
from datetime import date


def main(path, month=None):
    with zipfile.ZipFile(path) as z:
        def rows(name):
            member = next(i for i in z.namelist() if i.endswith(name))
            with z.open(member) as fh:
                return [json.loads(line) for line in io.TextIOWrapper(fh, "utf-8") if line.strip()]

        paths = {p["id"]: p["path"] for p in rows("paths.jsonl")}
        hits = rows("hit_stats.jsonl")
    if not month:
        latest = max(h["hour"] for h in hits)[:7]
        done = sorted({h["hour"][:7] for h in hits if h["hour"][:7] < latest})
        month = done[-1] if done else latest
    views = collections.Counter()
    for h in hits:
        found = re.fullmatch(r"/posts/([a-z0-9-]+)(?:\.html)?", paths.get(h["path_id"], ""))
        if found and h["hour"].startswith(month):
            views[found.group(1)] += h["count"]
    year, number = map(int, month.split("-"))
    print(f"Most viewed articles, {date(year, number, 1):%B %Y}:")
    for slug, count in views.most_common(8):
        print(f"  {count:6d}  {slug}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(*sys.argv[1:3])
