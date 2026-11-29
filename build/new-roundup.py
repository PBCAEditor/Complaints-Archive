#!/usr/bin/env python3
"""
Start a new Housing news roundup issue from build/roundup-template.html.

Usage:  python build/new-roundup.py 2026-11-29 [repo_root]

Creates roundup/2026-11-29.html with the date, title, canonical URL and share
links filled in. Everything else is left as [[PLACEHOLDER]] text for the editor
to fill; check-site.py blocks publication while any [[ ]] remains.

The file name is the issue's publication date and, once published, is permanent
(build/README.md section 12). The script refuses to overwrite an existing issue.
"""
import datetime
import sys
from pathlib import Path
from urllib.parse import quote


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    try:
        day = datetime.date.fromisoformat(sys.argv[1])
    except ValueError:
        sys.exit("Give the publication date as YYYY-MM-DD, e.g. 2026-11-29")
    root = Path(sys.argv[2] if len(sys.argv) > 2 else ".")

    iso = day.isoformat()
    long_date = f"{day.day} {day.strftime('%B %Y')}"
    title = f"Housing news roundup, {long_date}"

    tpl = (root / "build" / "roundup-template.html").read_text(encoding="utf-8")
    out = (tpl.replace("[[DATE_ISO]]", iso)
              .replace("[[DATE_LONG]]", long_date)
              .replace("[[TITLE_ENC]]", quote(title, safe="")))

    dest = root / "roundup" / f"{iso}.html"
    if dest.exists():
        sys.exit(f"{dest} already exists; not overwriting it.")
    dest.parent.mkdir(exist_ok=True)
    with open(dest, "w", encoding="utf-8", newline="") as fh:
        fh.write(out.replace("\r\n", "\n").replace("\n", "\r\n"))
    print(f"created {dest}")
    print(f"  {title}")
    if day.weekday() != 6:
        print(f"  note: {iso} is a {day.strftime('%A')}; issues are normally published on a Sunday.")
    print("Next: fill every [[...]] (STANDFIRST appears four times), then follow build/README.md section 12.")


if __name__ == "__main__":
    main()
