#!/usr/bin/env python3
"""
Put the event-counting script (count-events.js) on every page that has GoatCounter.

Usage:  python build/add-event-counts.py [repo_root]

Safe to run again: a page that already has it is left alone.
"""
import re
import sys
from pathlib import Path

TAG = '<script src="/count-events.js" defer></script>'
GOATCOUNTER = re.compile(r'([ \t]*)<script data-goatcounter=[^>]*>\s*</script>(\r?\n)')


def add(root):
    done = 0
    for path in sorted(root.rglob("*.html")):
        if {".git", "build"} & set(path.relative_to(root).parts):
            continue
        with open(path, encoding="utf-8", newline="") as fh:
            page = fh.read()
        if TAG in page or not GOATCOUNTER.search(page):
            continue
        page = GOATCOUNTER.sub(lambda m: m[0] + m[1] + TAG + m[2], page, count=1)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(page)
        done += 1
    print(f"event counting added to {done} pages")


if __name__ == "__main__":
    add(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve())
