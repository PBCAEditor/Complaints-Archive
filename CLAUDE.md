# Peabody Complaints Archive: brief for Claude Code

Independent, resident-run site at https://peabodytrust.co.uk, hosted on GitHub Pages
from this repository (`main`, root). Hand-written static HTML with inline CSS. No
framework, no server, no database. The editor is not a coder but is very competent with
Windows and hardware, and wants things explained ("teach a man to fish"), in plain steps.

**The canonical manual is `build/README.md`. Read it before any site task.** This file is
a brief, not a second manual: do not copy its contents here, because duplicates drift.

## This repository is public

GitHub Pages serves every file in the repo, `build/` and this file included, and the git
history is public too. So never put any of the following in a file, a commit message, a
scratch note committed by accident, or an Office document's properties:

- the building's name, street address or postcode (write "a mixed-tenure development in
  Aldgate, east London"; the tribunal reference is censored as `LON/00BG/LSC/XXXX/XXXX`);
- the names of Peabody staff (use job titles, except senior figures acting publicly);
- the editor's private email address or personal details.

The watchlist lives in `build/check-rules.local.json`, which is git-ignored and must
never be committed. Do not print its contents into chat or into any file.

## Hard rules (build/README.md section 10)

1. The not-affiliated banner appears on every page.
2. No building name, address or postcode; censored tribunal reference.
3. Staff by job title.
4. No ads, nothing for sale.
5. Corrections and right of reply stays prominent: every page footer links to it, and it is linked
   from the About page (the editor moved it out of the menu, January 2027).
6. No cookies, localStorage or sessionStorage. GoatCounter is the only external request a
   page makes on its own. The "Email updates" links and the homepage sign-up form send
   nothing to Buttondown until used; never use its iframe or script embeds
   (build/README.md section 11).
7. Keep "no response received" lines accurate. Ask the editor to confirm them at publication.
8. Published URLs never change. A slug is permanent once published.

Never delete `CNAME`, `.nojekyll` or the `google*.html` verification file.

## Workflow for an article (full steps: build/README.md section 3)

1. Build from the editor's copy. **Keep every hyperlink** (Word conversions have lost them
   twice). Never invent a source or link: verify each URL, and say which ones are bot-blocked.
2. Run `python build/check-site.py --draft posts/<slug>.html` on the finished page. It
   checks the hard rules; it is not a fact-checker.
3. Register the article: `ORDER` in `build-search-index.py`; `POST_DATES` in
   `build-feed.py` and `add-site-features.py`; `POST_IMAGES` in `add-og-and-share.py` and
   `add-site-features.py` if it has its own header image (1200x675 JPEG, no EXIF);
   `POST_UPDATED` in `build-feed.py` for substantive updates; `sitemap.xml`; the
   article list in `index.html`; and at least one of `COLLECTIONS` in `build-home.py`.
4. Regenerate: `build-search-index.py .`, `build-feed.py .`, `add-contents-box.py .`, `build-home.py .`, then
   `add-side-column.py .` last (run from the repo root; give a new article its "Read next"
   list first). Re-running the scripts must leave the article unchanged.
5. Run `python build/check-site.py .` (expect 0 blocking; the `build/` items are CHECKs).
6. Preview locally with `python -m http.server 8765 --bind 127.0.0.1`, look at the page,
   then stop the server.
7. Show the editor the changes and any claims you could not verify. **Commit and push only
   after the editor says to.** Afterwards confirm the live page, image and feed.

Updates to an existing article are not corrections. Add the `<p class="updated">` line
under the byline, set `article:modified_time` and JSON-LD `dateModified`, add a
`POST_UPDATED` entry, bump the sitemap `lastmod`, and mark the homepage list entry
"Updated <date>". Corrections go in `pages/corrections-log.html`.

Byline: analysis is bylined to the Peabody Complaints Archive (PCA, expanded on first use),
opinion to the author by name (section 9). Copy an existing article of the same type.

## Housing news roundup (build/README.md section 12)

A weekly feature at `/roundup/`: three to ten stories, each with first-person commentary
bylined to David Wood. Start an issue with `python build/new-roundup.py YYYY-MM-DD`; the file
name is the slug and is permanent. People are named by role only (no one on
`build/roundup-lists/public-figures.txt` unless the editor adds them), the building is never
named or linked, and quotes stay under 25 words. Every issue carries the standard header image
(`images/roundup-header.jpg`), a single "Play all" recording and glossary underlines (build/README.md
sections 12 to 14). Verify every source link, quote and figure yourself against its source (the
copy has had wrong figures); the editor saves the Wayback copies. Register with `build-search-index.py`, `build-feed.py`
and `build-roundup-index.py`, then `check-site.py`. Staff names stay in the gitignored
`check-rules.local.json`, never in a roundup list file.

## Home page, menu and collections (build/README.md section 19)

The menu is Home, Roundup, Support & resources, About, Evidence, Contact, and nothing else is added
without the editor asking. The home page's side column and `/collections/` are written by
`build-home.py`: never edit the marked blocks or those pages by hand. "Most read" is updated about
monthly from a GoatCounter export the editor downloads (`build/most-read.py`); the export stays out
of the repo. A collection's address is permanent once published.

## Evidence log and redaction

`evidence/index.html` holds redacted copies of documents. Original, unredacted files must
never be put in the repo or left in the repo folder. The method that has worked:

1. Find the text to redact with PyMuPDF coordinates and assert full coverage.
2. Draw boxes on a 200 dpi raster, then save as a 1200 px JPEG with no EXIF.
3. OCR the result (Windows.Media.Ocr) and run the draft check on the OCR text, handling
   image-only text such as signatures by eye.
4. Use the entry pattern: heading with id, `<p class="meta">`, intro, an `<h4>` per document,
   a `<figure class="doc">` with a long alt text, then "What it establishes." and
   "Redactions." paragraphs. State only what the redaction actually did; do not invent reasons.
5. So that links land on the right document: give each `<h4>` an id too, add a line to the
   "Documents on this page" list at the top, set `width` and `height` on every image, and in
   articles link to the entry's `#id`, never to the bare evidence page.

Any exception to the staff-name rule is the editor's explicit, per-document decision.

## Environment notes (Windows, PowerShell 5.1)

- `git` is often not on PATH. GitHub Desktop bundles one at
  `%LOCALAPPDATA%\GitHubDesktop\app-<version>\resources\app\git\cmd\git.exe`; add that
  folder to `$env:PATH` in each command, because environment changes do not persist between
  tool calls. The same applies to Python (`python` may resolve to a Microsoft Store stub).
- Write commit messages to a file and use `git commit -F <file>` (quoting breaks otherwise;
  `Set-Content -Encoding utf8` adds a BOM, so prefer `[IO.File]::WriteAllText` with
  `UTF8Encoding($false)`).
- `.gitattributes` fixes line endings. Do not rewrite whole files' line endings.
- Check `git fetch` and `git log` first. The site is also edited from other (web) chats, so
  the repo can move without this session knowing.
- Do not rewrite published history or force-push unless the editor asks. A history scrub
  with `git-filter-repo` was done once to remove staff names.
- Put temporary files in the session scratchpad, not in the repo.

## Open work (as of November 2026)

- Prosecution guides (section 25) at `/resources/prosecution/`: built 23 November 2026
  (build/README.md section 6). `/resources/` is now the hub of all the guides and the
  AI-prompt page is `/resources/requesting/`. `guide.html` and `s21-guide.txt` must keep
  their URLs because prompts in circulation point at them. "Preparing for Trial" stays
  marked "under construction" and the editor does not plan to write it (the law is changing;
  too much work for the reward): leave the marker, do not build it unasked. Settled by the editor: the
  £15 Memorandum of Conviction fee is correct (they were charged £15, although the sources
  I found say £60) and the Wales wording is not important. No changes needed.
- `check-site.py` now inspects Office files and PDFs and flags orphaned downloads and
  images (build/README.md section 5). Run `--draft` on any .docx the editor supplies before
  converting it. Possible follow-ups: image metadata (EXIF) checks, and a Word/PDF template
  for the downloads in the prosecution guide.
- Deferred: one source file for all article metadata, nav wrapping on desktop, image sizes,
  heading structure on information pages, topic labels.
- The deployment section of `build/README.md` still describes uploading through the GitHub
  website. Day-to-day work now uses git through GitHub Desktop.
