# Peabody Complaints Archive — build and maintenance

*This is the canonical manual. Do not keep a second copy at the repository root;
they drift apart within days.*

Live site: **https://peabodytrust.co.uk**
Test address: https://pbcaeditor.github.io/Complaints-Archive/

This folder holds the scripts that generate parts of the site, plus this note
explaining how the whole thing fits together. These are tools that run on a
computer and produce files you then upload; the site itself is plain static HTML.

**Everything in this folder IS served to visitors.** GitHub Pages publishes every
file in the repository, so `peabodytrust.co.uk/build/check-site.py` resolves. The
repository is public as well, so anything committed here is public twice over and
stays in the commit history even after deletion.

Consequences, which matter:

- **Never commit `check-rules.local.json`.** It holds the building name and the
  staff-name watchlist, which are precisely what the anonymisation rules exist to
  keep off the web. It is in `.gitignore`; keep it local only.
- `robots.txt` carries `Disallow: /build/`. That stops indexing. It is not access
  control and does not make anything private.
- `check-site.py` now scans every served file, not just HTML, for the forbidden
  strings, and flags files in `/build/` as publicly served. That check exists
  because this exact mistake was made and shipped.

---

## 1. What the site is made of

Everything is hand-written static HTML with inline CSS. No framework, no build
step at serve time, no server, no database. That is deliberate: it keeps hosting
free and maintenance near zero.

```
/                              repo root
  index.html                   homepage: search, intro, article list, side column (section 19)
  404.html                     error page (root-absolute links, noindex)
  feed.xml                     Atom feed — generated
  sitemap.xml                  all page URLs
  robots.txt                   crawler rules, points at the feed and sitemap
  search-index.json            homepage search data — generated
  favicon.svg / favicon.ico / apple-touch-icon.png
  CNAME                        holds peabodytrust.co.uk — NEVER DELETE
  google*.html                 Search Console verification — NEVER DELETE
  .nojekyll                    stops GitHub processing files — NEVER DELETE
  README.md                    the only manual; there is no second copy at the
                               repository root

  /images/                     header artwork, share card, verification block
  /collections/                articles grouped by theme — generated (section 19)
  /pages/                      about, contact, corrections, corrections-log,
                               disclaimer, editorial-policy, privacy,
                               sending-evidence, terms
  /posts/                      the articles
  /roundup/                    Housing news roundup: index.html (generated) and
                               one YYYY-MM-DD.html per issue (section 12)
  /resources/                  the Support & resources section
      index.html               hub: all the guides, with the disclaimer — generated
      requesting/index.html    the AI-prompt page for the s21/22 guide — generated
      guide.html               full s21/22 guide — generated
      prosecution/             the section 25 guides and their .docx downloads
      style.css                stylesheet for this section only
      s21-guide.txt            plain-text full s21/22 guide — generated
  /build/                      these scripts (not part of the website)
```

The three files marked NEVER DELETE do not appear in older documentation and are
easy to tidy away by mistake. `CNAME` holds the custom domain, the `google*.html`
file holds Search Console verification, and `.nojekyll` stops GitHub converting
`.md` and other files instead of serving them.

---

## 2. Deployment

Through the GitHub web interface: **Add file → Upload files**, then commit.

Navigate into the destination folder *first*. Uploading into the wrong folder is
the most common mistake and it fails quietly. Uploading a file with an existing
name overwrites it with no prompt; that is how you update a page.

Wait a minute or two for the rebuild, then hard-refresh (Ctrl+F5 / Cmd+Shift+R).

To create a folder, type the path in the filename box when using **Create new
file** — typing `resources/index.html` makes the folder. There is no separate
"new folder" button, because Git only tracks files.

---

## 3. Adding an article

1. Write the article and run the draft check (§5).
2. Save it as `/posts/<slug>.html`, copying an existing article to keep the head,
   banner, nav, share row, print styles and structured data consistent.
3. **The slug is permanent once published.** Renaming it breaks every shared
   link, and static hosting has no redirects.
4. Register it in three scripts: `ORDER` in `build-search-index.py`, and
   `POST_DATES` in both `build-feed.py` and `add-site-features.py`. If it has its
   own header image, add it to `POST_IMAGES` in `add-og-and-share.py` and
   `add-site-features.py` too.
5. Add its `<loc>` to `sitemap.xml`.
6. Add an entry to the article list on `index.html`, and add the article to at least one of
   `COLLECTIONS` in `build-home.py`.
7. Regenerate: `python3 build-search-index.py .`, `python3 build-feed.py .`,
   `python3 add-contents-box.py .` and `python3 build-home.py .`. Then give the article its "Read next" list and run
   `add-side-column.py` (section 17).
8. Run the site check (§5).
9. Upload the article, plus `index.html`, `collections/`, `sitemap.xml`, `feed.xml` and
   `search-index.json`.
10. Once the article is live, send the email update (§11).

Steps 5 to 7 are the tax on every new article. Skip them and the page works while
search, the feed and the sitemap silently go stale.

---

## 4. The scripts

Run from the repository root, e.g. `python3 build/build-feed.py .`
They need Python 3 and the packages in `requirements.txt`:
`pip install -r build/requirements.txt`

| Script | What it does | When to run |
|---|---|---|
| `build-search-index.py` | Rebuilds `search-index.json` from `/posts/` | Any article added or edited |
| `build-feed.py` | Rebuilds `feed.xml`, newest first, and the article links on `404.html` (the popular ones are `POPULAR` in the script) | Any article added, or a date changed |
| `build-guide-page.py` | Builds `/resources/requesting/index.html`, `guide.html` and `s21-guide.txt` from the guide sources | Guide text or version changed |
| `build-prosecution-pages.py` | Builds the four section 25 guide pages and the `/resources/` hub | Prosecution text, or the hub copy, changed |
| `build-awaabs-page.py` | Builds `/resources/awaabs-law/` from `awaabs-law.md` (§6) | Text changed, or the three-monthly check |
| `split-prosecution-docs.py` | Cuts the editor's Word masters into the `.docx` downloads (section 6) | A master Word file changed |
| `add-og-and-share.py` | Adds Open Graph, Twitter and canonical tags, and the share row, to pages that lack them | New page added |
| `add-site-features.py` | Adds favicon and feed links, print styles, skip link, `<time>` and JSON-LD | New page added |
| `add-contents-box.py` | Adds an "In this article" box to posts with 5+ sections, the sign-up box to the end of every post, the "Email updates", "RSS feed", "Facebook group" and "X" links to every footer (plain links, never embeds), and the "Roundup" link to every navigation bar | New article or page added |
| `build-home.py` | Writes the home page's side column and jump buttons, the `/collections/` pages and their sitemap entries (§19) | New article, or the home page's styles, menu or footer changed |
| `most-read.py` | Prints the most viewed articles in a month from a GoatCounter export (§19) | About monthly |
| `add-side-column.py` | Writes the side column, the "Read next" lists, side play buttons and the phone pause bar into articles (§17) | Last, after any of the article scripts |
| `new-roundup.py` | Starts a Housing news roundup issue from `roundup-template.html` (§12) | Each week's issue |
| `build-roundup-index.py` | Rebuilds `/roundup/` and the homepage "Latest roundup" pointer, and keeps the roundup entries in `sitemap.xml` (§12) | Each issue added |
| `check-site.py` | Pre-publication checks (§5), including the roundup rules (§12) | Before every upload |

`add-og-and-share.py` and `add-site-features.py` skip anything already done, so
re-running them touches only new pages. Run `add-og-and-share.py` first.

**Share labels.** `add-og-and-share.py` also labels the share buttons on every
article and roundup issue, so GoatCounter's Campaigns box shows who passed it on.
The campaign is the file name (`roundup-<date>` for an issue) and the source is
`reader-facebook`, `reader-whatsapp`, `reader-linkedin` or `reader-copy`. For links
you post yourself, add one of three fixed endings to any address:
`?utm_campaign=me&utm_source=facebook`, `?utm_campaign=me&utm_source=whatsapp` or
`?utm_campaign=me&utm_source=x`.

---

## 5. Checking before you publish

```
python3 build/check-site.py .                    # whole site
python3 build/check-site.py --draft article.md   # one draft
```

Draft mode checks the hard rules: the building name, postcodes, uncensored
tribunal references, flat numbers, street addresses, Peabody staff names,
monetisation language, browser storage, unexpanded placeholders. **It is not a
fact-checker.**

Site mode checks every page for a title, description, canonical, exactly one
`<h1>`, alt text on images, the disclaimer banner, the analytics snippet, no
browser storage, no third-party resources beyond analytics, valid JSON-LD, no
duplicate ids and no broken internal links. It also checks that every article
appears in the sitemap, feed and search index, that no generated data has been
uploaded into `/images/`, and that the guide's version and check code agree
across all three guide files.

**Office files and PDFs.** A `.docx`, `.xlsx` or `.pptx` is a zip archive, so a plain
text search cannot see inside it. Both modes unpack these files and apply the same
rules to the body text, headers, footnotes, comments, deleted text, alt text, cell
values and hyperlink targets (a hidden link can carry an email address that the
visible text does not). They also report document hygiene: author, last-modified-by
and company properties, tracked changes, comments, hidden text, hidden sheets or
slides, speaker notes, macros, embedded thumbnails, and links to local file paths.
Run it on a Word draft before you start converting it:

```
python3 build/check-site.py --draft "My article.docx"
```

Hygiene findings are CHECK for a draft but BLOCK in site mode, because a file in the
repository is public. PDFs get the same treatment if PyMuPDF is installed
(`pip install pymupdf`). A PDF with no text layer, and the old `.doc`/`.xls`/`.ppt`
formats, cannot be read: the checker says so and the file needs checking by eye or
saving in a newer format. To clear author properties in Word: File, Info, Check for
Issues, Inspect Document, then Remove All beside Document Properties.

**Orphaned files.** Site mode lists downloads and images that no page, feed or
stylesheet refers to. They are still served at their own URL, so an unlinked draft
or old document stays public with nobody watching it. Link it or delete it. Files
that are deliberately unlinked are listed in `ORPHAN_ALLOWED` in `check-site.py`,
with the reason.

It exits with status 1 if anything blocking is found.

---

## 6. The Support & resources guide

Three files hold the guide, and they must move together:

- `s21-guide.md` — the full guide. The source of `guide.html` and `s21-guide.txt`.
- `s21-guide-compact.md` — the short version, embedded in the AI-prompt page
  (`/resources/requesting/`) and copied by the button. It is not linked from anywhere, but GitHub Pages serves
  every file in the repository, so it IS reachable at its own URL. That is not a
  problem (the guide is meant to be public) but nothing should claim otherwise.
- generated: `guide.html`, `s21-guide.txt`, `resources/requesting/index.html`.

Each carries a version number at the top and a check code at the very end. The
codes differ so an assistant quoting them reveals which document it read:

| | Version | Check code |
|---|---|---|
| Full guide | `0.2.6.1.8.4L` | `L70918` |
| Short version | `0.2.6.1.8.4S` | `SWQHPN` |

The version proves the file was opened; the check code at the end proves it
arrived complete. Both are shown on the AI-prompt page **as an image**, so they
cannot be scraped from the page text by an assistant that never opened the file.

**When revising the guide:** edit both markdown files, bump both version numbers
and both check codes, regenerate the verification image
(`python build/make-verification-image.py .`, which reads the numbers from the two
markdown files), run `build-guide-page.py`, then upload `index.html`, `guide.html`, `s21-guide.txt`
and the new image. `check-site.py` will catch it if the generated files fall
behind, but nothing will catch `s21-guide-compact.md` drifting, because it has no
URL. Change the two markdown files in the same sitting.

### The hub, and where things live

`/resources/` is the hub of all the guides (copy in `HUB_GUIDES` and `build_hub()` in
`build-prosecution-pages.py`). The AI-prompt page that used to be `/resources/` is now
`/resources/requesting/`. `guide.html`, `s21-guide.txt` and `s21-guide.md` did not move,
because prompts in circulation point at them.

### The Awaab's Law page

`/resources/awaabs-law/` (December 2026, permanent URL). Page text is `build/awaabs-law.md`, built by
`python build/build-awaabs-page.py .` (needs `markdown`), then `add-contents-box.py`. Edit the markdown,
never the generated page. **Recheck the phone numbers and links every three months** (next due March
2027), and when the third phase of the law starts, then change the "Last checked" line. Glossary
underlines are the `GLOSS` list in the script, not `glossary.md`. A2Dominion and Peabody block
automated requests, so check those two in a browser.

### The section 25 prosecution guides

Four pages under `/resources/prosecution/`, plus Word downloads. The URLs are
permanent (rule 8): `index.html` (main guide), `if-they-plead-guilty.html`,
`if-they-plead-not-guilty.html`, `costs.html`, and `downloads/s25-*.docx`.

- **Page text:** `build/prosecution/{main,guilty,not-guilty,costs}.md`, built by
  `python build/build-prosecution-pages.py .` (needs `markdown`). Edit the markdown,
  never the generated HTML. A link to a `.docx` in the markdown gets a download
  attribute and the file size added automatically.
- **Downloads:** the editor keeps four master Word files (main guide with its
  appendices, costs, guilty plea, not-guilty booklet) outside the repo.
  `python build/split-prosecution-docs.py --main M.docx --costs C.docx --guilty G.docx
  --notguilty N.docx .` cuts them into nine files (checklists, six model documents,
  the proposed directions and the whole booklet), blanks the author properties, and
  swaps the masters' example address for an invented one with no postcode. It finds
  each piece by its text, so editing a master does not break it. Needs `python-docx`.
  Re-run it, then re-run the page builder, whenever a master changes.
- **Examples:** the model documents use an invented case (Jane Smith against Example
  Housing Association) and the invented address "Meadow Court, Mill Lane, Anytown
  [postcode]". `check-site.py` blocks anything shaped like a postcode or a numbered
  street address, so do not put a realistic one back.
- The court form SP001 is **not** reproduced. The download holds only the wording for
  its boxes, with a note to use the court's own form.
- Not versioned: unlike the s21 guide, these pages carry no version number or check
  code, only "last reviewed" (see `REVIEWED` in the page builder).

---

## 7. Backups and recovery

Green **Code** button → **Download ZIP** after any significant batch. The site
survives independently of the domain: if the domain were lost it stays live at
the github.io address and can be repointed using the DNS records below.

GoDaddy → Manage DNS. Four **A** records on `@`: `185.199.108.153`,
`185.199.109.153`, `185.199.110.153`, `185.199.111.153`. One **CNAME** on `www`
pointing at `pbcaeditor.github.io`. GitHub side: Settings → Pages, custom domain
`peabodytrust.co.uk`, source `main` / `(root)`, Enforce HTTPS on.

---

## 8. Corrections, updates and sources

A **correction** means something published was wrong. Log it on
`/pages/corrections-log.html`: article, date, what was wrong, what changed, and
whether the conclusion changed. Keep that page truthful even when empty; its
value is that it exists before there is anything in it.

An **update** means new information arrived and the article as published was not
wrong. Do not log it. Instead add one line under the byline:

```html
<p class="updated">Substantively updated <time datetime="2026-08-18">18 August 2026</time>:
short description of what changed.</p>
```

Only add it where there has genuinely been a substantive update. Do not add a
standing "status" line to every article: a currency claim you have not checked is
worse than no claim.

**Source labels.** Where an article identifies what a claim rests on, use these
four categories:

- **Open source** — published material anyone can check. Cite it so it survives
  link rot: publisher, title, publication date, and the date accessed. Use
  neutral citations for judgments.
- **Document held** — material held by the archive but not published. Name what
  it is and its date, not who supplied it.
- **First-hand account** — the editor's own, identified as such.
- **Resident account** — someone else's, anonymised, and weighted accordingly.

---

## 9. Byline and authorship convention

Adopted September 2026, applied as articles are revised rather than retrospectively.
Older articles keep their existing byline until a correction or change is warranted.

**Analysis.** Bylined to the Peabody Complaints Archive, not to an individual. The
initialism **PCA** may be used. Structured, evidence-led pieces resting on documents
and data.

**Opinion.** Bylined to the author by name, written in the first person.

**Guest authors.** Always named, whichever category the piece falls into.

**Header images.** (December 2026.) A piece bylined to the Peabody
Complaints Archive carries an illustration **without** Lee Solder. A piece bylined to David
Wood features him. Mr Solder is a personification of the average leaseholder, **not** the
editor: never describe or caption him as David Wood. Header images are 1200x675 JPEG with
no EXIF.

**Disclosures.** The editor's standing interests are declared once, at
`/pages/about.html#interests` (December 2026). Do not repeat them under articles. An
article carries a `p.disclosure` only for an interest particular to its subject. When a
standing interest changes, update the About page.

The initialism is defined once, in the introduction on the homepage:
"The Peabody Complaints Archive (PCA) documents complaints...". `check-site.py` flags any page other than the homepage that uses PCA
without expanding it on first use. That is a CHECK rather than a BLOCK, because on
an analysis piece the byline itself carries the full name.

**Presentation.** Analysis pieces carry no pull quotes: the type is plain and the tables
and methodology do the work. A drop cap is permitted on the standfirst where it reads
well, but not on the opening body paragraph, which on a data-led piece often begins with
a figure or an initialism and looks awkward. Opinion pieces may use both drop caps and
pull quotes. The two
reproduced-document pages (the honours letter and the HCLG evidence) carry no drop cap,
pull quotes or header image, because they read as documents rather than articles.

**Methodology and sources.** Where an analysis piece rests on a dataset, the methodology,
limitations, sensitivity checks, any downloadable data and the source list go in a
visually separate appendix at the foot of the article (`<section class="appendix">`),
introduced by an "End of article" rule. Reference material should be reachable but
clearly not part of the argument.

**Headlines and framing.** Provocative framing is a legitimate technique but a
conditional one. Use it only where all three of these hold:

- The piece rests on original data or documents nobody else has published.
- The headline asks a question the article actually answers, rather than deferring or
  dodging it.
- The methodology, limitations and, where possible, the underlying data are published
  alongside.

Where the payoff is proportionate to the promise, the framing is earned. Where it is not,
it costs the credibility that the About, corrections and editorial policy pages exist to
establish, and that is much harder to rebuild than traffic is to gain.

**Keep it rare.** One provocative headline on a site of sober analysis reads as a
deliberate choice. Several in succession reads as the site's register, and the sobriety
elsewhere stops being believed. The default remains plain, descriptive headlines:
reporting, opinion and document-led analysis carry their own weight and do not need a
hook.

**Reach is not the only measure.** The article that travels furthest in resident groups
and the article that changes something are often not the same piece. Written evidence to
a select committee, an open letter, or a piece read by an APPG secretariat may draw a
fraction of the traffic and do considerably more. Judge pieces against what they were for.

In the page markup, an institutional byline also changes the JSON-LD `author` field
from `Person` to `Organization`. Copy an existing article of the same category rather
than editing this by hand.

A note on the edge case: a piece can be structurally analysis and still turn to the
first person where the argument needs it. That tension is an editorial choice for the
editor, not a rule to be resolved here.

---

## 10. Rules that must not be broken

1. The not-affiliated banner appears on **every** page.
2. No building name, street address or postcode anywhere. The convention is
   "a mixed-tenure development in Aldgate, east London". The tribunal reference is
   censored as `LON/00BG/LSC/XXXX/XXXX`.
3. Staff referred to by job title, not name, except senior figures acting
   publicly.
4. No ads, nothing for sale, domain not for sale.
5. Corrections and right of reply stays prominent: every page footer links to it,
   and it is linked from the About page. It is not in the menu (the editor's
   decision, 2 January 2027). `check-site.py` checks the footer.
6. No cookies, localStorage or sessionStorage. GoatCounter is the only external
   request any page makes on its own. The "Email updates" links and the homepage
   sign-up form send nothing to Buttondown until a reader clicks or presses
   Subscribe. Never use Buttondown's iframe or script embeds, or load any image
   from them (§11).
7. Keep the "no response received" lines accurate as things change.
8. Published URLs never change.

---

## 11. Email updates (Buttondown)

Readers who do not use RSS can get an email when an article is published. The
list is held by Buttondown, and the sign-up page is
`https://buttondown.com/pbcaeditor`. The account belongs to the editor; Claude
cannot log in to it and never has the subscriber list.

**How it reaches the site.** The same sign-up box ends every article, between the
article and the share buttons; `add-contents-box.py` adds it to new articles (its
`SIGNUP_BOX` and `SIGNUP_CSS`). The homepage box has Buttondown's plain `<form>` embed
(the "form" option on Buttondown's Settings → Embedding page), restyled to match
the site, with their "Powered by Buttondown" referral link removed (rule 4). Never
use their `<iframe>` option: it contacts Buttondown on every page load. "Email
updates" is a plain link in every footer (added
by `add-contents-box.py`, so new pages get it automatically) and in the box on the
homepage (in the side column, written by `build-home.py`). Neither makes any request to
Buttondown until a reader uses it. Keep it that way (rule 6). The
homepage form is the last block of the side column (the editor's decision,
2 January 2027; section 19).

**Settings that must stay as they are.** The privacy notice (`pages/privacy.html`,
"Email updates") describes these, so if one changes, change the notice first.

- Double opt-in on: a reader is subscribed only after clicking the confirmation email.
- Open and click tracking off.
- Sender name "Peabody Complaints Archive"; a public sender address, never the
  editor's private one.
- No promotion in the emails (rule 4).
- The free plan covers the first 100 subscribers. Check Buttondown's pricing page
  for what happens beyond that. RSS-to-email is a paid add-on, which is why each
  email is written by hand.

**Sending an update for a new article** (about five minutes), after the page is
live and checked:

1. In Buttondown choose New email. Subject: the article's title.
2. Body: two or three sentences taken from the article's own standfirst or feed
   summary, then the article's full `https://peabodytrust.co.uk/posts/<slug>.html`
   link. Do not paste the article in. Do not state anything the article does not.
3. Send a test to the editor's own address and read it on a phone.
4. Send. The editor has templates set up in Buttondown and does all of this; Claude does not
   offer or write email text.

**Requests from subscribers.** Unsubscribing is the link in every email. To delete
an address entirely, remove the subscriber in Buttondown's dashboard. Any other
request goes through the privacy notice's normal route.

**If the provider changes,** update `EMAIL_URL` in `add-contents-box.py`, the
homepage box, the privacy notice, and this section.

---

## 12. Housing news roundup

A regular feature: three to ten housing stories, each with short commentary read
from the resident's side. It gives readers a reason to return between long-form
pieces and gives email subscribers a regular issue. It is a byproduct of the news
monitoring behind the Facebook posts. The roundup as a whole is not shared on
Facebook; individual items may be linked from posts. It does not replace articles:
anything needing original evidence, a new allegation or the author's own case goes
into an article, where Peabody is offered a chance to respond before publication.

### Name, cadence and files

- Series name: **Housing news roundup**. Issue title: "Housing news roundup, 29
  November 2026", dated by publication day. The name promises no frequency.
- Aim for weekly, published on a Sunday. The coverage window is Monday to Sunday of
  the week of publication; an item belongs to the week its **source** was
  published (or the week a change it reports takes effect), not the week it was found. A skipped week is not announced or
  apologised for. The next issue covers its own week and may carry one or two items
  from the gap if they are still current.
- Issues are `roundup/YYYY-MM-DD.html`. **The date is the slug and is permanent
  once published (rule 8).** `roundup/index.html` lists them newest first and is
  generated. The homepage links only the latest issue.
- **Link previews** (Facebook, X, WhatsApp): every issue and `roundup/index.html` use the
  header image below for `og:image` and `twitter:image`, so a shared link shows the
  illustration. The template sets this. The old plain text card,
  `images/roundup-card.jpg`, is no longer used; it is kept so that previews saved by
  social sites still load, and `check-site.py` lists it as orphaned.
- **Header image:** every issue carries the same standard illustration,
  `images/roundup-header.jpg` (1200x675 JPEG, no EXIF), between the byline and the
  standfirst; its alt text and styles are in `build/roundup-template.html`. The editor
  chose it on 20 December 2026 and it was added to every earlier issue at once; do not
  swap it per issue. No drop caps or pull quotes; the repeated item structure is the
  design. No outlet photographs.
- **Listening and glossary:** each issue gets one "Play all" recording (issues are short, so
  no section list; source lines are not read) and dotted glossary underlines (sections 13
  and 14). There is no key takeaways box, which the editor has not asked for on issues.
- Each issue is added to `feed.xml` and the search index, like an article.
- "Roundup" is in the top navigation on every page (added by `add-contents-box.py`). With no issues yet, `build-roundup-index.py` builds an empty index ("No issues have been published yet") so that link never points at a missing page.

### Structure of an issue

1. Title and date. 2. Byline: **By David Wood**, opinion, first person (section 9;
JSON-LD author is a Person). 3. Standfirst: one or two sentences naming the lead
story and any theme. 4. Lead item, three or four paragraphs. 5. Further items, one
paragraph each, ordered by importance not date. There is no Sources section: each
item's source line is its citation, and there is no standing disclosure (the editor's
decision, 26 November 2026). Where an item bears on the author's own situation, the
commentary says so at that item. At least three items (the lead plus two), typically five to eight, never more than
ten. Fewer strong items beat a padded issue.

Each item is a `<section class="item" id="short-slug">` (the lead is `item lead`):

- **Heading** (`h2`) in PCA's own words, never the outlet's headline (headlines can
  be copyright works). Plain and descriptive; roles, not names.
- **Source line** (`p.source`): outlet, publication date and link, for example
  "Inside Housing, 24 November 2026" (the link may carry the document's title, followed by
  the outlet and date), then "(paywalled)" where the source is paywalled, then an
  "archived copy" link to its Wayback Machine snapshot. A link to one of this site's own
  pages needs no archived copy.
- **Commentary**: first person, from the resident's side. Where there is a genuine
  practical angle (a right to use, an escalation route, a PCA guide), say so and
  link it; do not force one.
- **Anchor**: the section `id`, so a Facebook post can link straight to it. Link
  previews still show the issue's card.

### Choosing items

Primary documents first: Housing Ombudsman decisions and special reports, Regulator
of Social Housing judgements and notices, First-tier Tribunal and Upper Tribunal
(Lands Chamber) decisions, Hansard, committee evidence and government publications.
Then news coverage, preferring open sources; use a paywalled one only when nothing
open covers the story, and mark it. Mix Peabody-specific stories, the wider sector,
leasehold and shared ownership, and policy and legislation.

Leave out: coverage that names the author's building (never linked), live
proceedings to which the author is a party, and stories where the commentary would
add nothing beyond the link.

### Naming people, anonymisation, copyright

- People are referred to **by role**. Peabody staff and other landlords', agents'
  and contractors' staff: job title only. Tenants, residents and other private
  individuals: never named ("a tenant in Hackney"). Journalists: the outlet is
  credited. MPs, peers, ministers and named office holders may be named, but only
  once on `build/roundup-lists/public-figures.txt`. Adding a name there is the
  conscious decision. The list starts empty.
- Rule 2 applies in full, including anchors and URLs. Commentary stays with the
  linked story and adds no new case-specific allegations from the author's own
  experience. No comment on live proceedings to which the author is a party.
- Quote sparingly: a phrase or a sentence, in quotation marks, attributed to the
  outlet; never paragraphs. Fair dealing for criticism and review (Copyright,
  Designs and Patents Act 1988, s.30) covers short quotation with acknowledgement,
  not photographs. Allegations are reported as allegations and attributed.
  Opinion stays visibly based on the linked facts (the honest opinion defence,
  Defamation Act 2013, s.3).

### Starting an issue

```
python build/new-roundup.py 2026-11-29
```

This copies `build/roundup-template.html` to `roundup/2026-11-29.html` with the date,
title, canonical URL and share links filled in. Fill every `[[...]]` (the
standfirst appears four times; the checker blocks publication while any remains).
While a `[[...]]` remains, the file is treated as an unfinished draft: the index,
feed, search index and sitemap generators leave it out, so an accidental commit does
not list it, but the page itself would still be reachable by its URL. Do not commit a
draft. To add an item, copy a `section.item` block. Then register it:

```
python build/build-search-index.py .
python build/build-feed.py .
python build/build-roundup-index.py .
python build/check-site.py .
```

`build-roundup-index.py` builds `roundup/index.html`, puts the one-line "Latest
roundup" pointer on the homepage (replacing the previous one) and keeps the
roundup entries in `sitemap.xml`. Running it again changes nothing. No scripts need
editing for a new issue: dates come from the file name.

### Checker rules (check-site.py, pages under /roundup/)

BLOCK stops publication; CHECK asks for a conscious decision.

| Rule | Level |
|---|---|
| Building name, address or postcode anywhere on the page, including anchors and URLs | BLOCK (watchlist scan plus the static address patterns) |
| A name on the private staff watchlist | BLOCK (`check-rules.local.json`, gitignored) |
| Unfilled `[[placeholder]]` | BLOCK |
| Issue missing from sitemap, feed or search index; no index page | BLOCK |
| A possible personal name not on the public-figures list | CHECK |
| Item without anchor id, or without a source line (outlet, date, link) | CHECK |
| Source link without an archived copy | CHECK |
| Link to a listed paywalled domain without "(paywalled)" | CHECK |
| Quoted passage over 25 words | CHECK |
| Fewer than three or more than ten items | CHECK |
| Heading not matching the file's date, byline not David Wood | CHECK |
| Homepage linking any issue other than the latest | CHECK |

The supporting lists are in `build/roundup-lists/`: `public-figures.txt`,
`name-ignore.txt` (organisations, bills, outlets and places that are not people),
`paywalled-domains.txt`. They hold nothing private and are committed. **The staff
watchlist is not a list file:** it stays in the existing gitignored
`check-rules.local.json`, because a public repo must not hold a file of staff names.
The name check is a heuristic (two or more capitalised words mid-sentence, or an
honorific such as Lord, Dame, Sir, Cllr followed by a name). It will be noisy for the
first few issues; add organisations and places to `name-ignore.txt`, never a person.

### Sources that cannot be archived

Some sites refuse the Wayback Machine's crawler (for example, the UK Parliament Bills
pages return a 403 error). The checker then raises a CHECK for the missing archived
copy. That is a decision, not a blocker: leave the source line without one, and mention
the live page's date in the source line.

### Weekly workflow

1. During the week, when posting a story to Facebook, add its link and your
   reaction to the running notes. The reaction is the first draft of the commentary.
2. Keep the feeds running: GOV.UK email alerts for the Regulator of Social Housing
   and the Housing Ombudsman, a Google Alert for Peabody, and a periodic look at new
   tribunal decisions.
3. On assembly day, pick the lead, cut to the strongest items, order by importance.
4. Write the headings in your own words, tidy the commentary, add practical links.
5. Save every source to the Wayback Machine (the editor does this; Claude can check
   the snapshots exist) and mark paywalls.
6. `new-roundup.py`, fill it, run the registration commands above and
   `check-site.py`; fix every BLOCK and decide each CHECK. Check each claim and quote
   against its source, not just that the link works: on 20 December 2026 the copy had a
   lift out "for three months" (Hansard: six) and "scuffles" that no source reported.
   Before the registration commands, add the issue's `### roundup-YYYY-MM-DD` block to
   `build/glossary.md`, run `build-glossary.py .`, then
   `make-audio.py roundup/YYYY-MM-DD.html --play-all-only` (sections 13 and 14).
7. Commit and check the live page. The editor sends the Buttondown email (section 11).

### Open decisions (as of 26 November 2026)

- Minimum issue size: three (as drafted) or five. The checker's limit is a CHECK, so
  it only prompts.
- Publishing day: Sunday proposed.
- Whether the Peabody chief executive and board members go on the public-figures
  list. Default: no; refer to them by role.
- Coverage naming the building: never linked (default).

## 13. Listening to articles

An article can have a "Listen" box in place of "In this article": play buttons for each
section and "Play all". Besides new articles, the stories in the 2026 most-read piece have one
(December 2026). Other older articles do not.
Housing news roundup issues have the single-recording form (`--play-all-only`, below).

The recordings are made on the editor's PC by `build/make-audio.py`, using the free
Kokoro voice model (voice `bf_lily`). Nothing is sent to any outside service. The voice
software and model are not in the repository: they live beside it, in `../pca-audio`.

    ..\pca-audio\env\Scripts\python.exe build\make-audio.py posts\SLUG.html --voice bf_lily

- One MP3 per section, in `audio/SLUG/`, with `manifest.json` recording what was said.
- **Tables are not read**, except one with `class="read-aloud"` (the list of 2027 dates in
  the 27 December 2026 roundup): each row is read as a sentence, ending "Affects: ..." from the
  last column. Use it only for three-column tables of that shape.
- **Short pieces** (a few minutes): add `--play-all-only` for a single recording and just a
  "Play all" button, with no section list (the editor's choice for
  `leasehold-bill-second-reading`, about 4 minutes). Later runs keep that; `--sections`
  switches back.
- Run it again after any edit to the article. Only changed sections are recorded again.
- `--text` prints what will be read without recording. Check it first: tables, charts and
  the methodology appendix are skipped, and odd words can be fixed in `SAY` in the script.
- The script writes the box, its styles and its small player script into the page. The
  player uses no cookies or storage and makes no request until a reader presses play
  (section 10).
- **Counting.** Pressing play sends GoatCounter, the one analytics service the site
  uses, an event named for the article: `listen-start/SLUG` (once per visit),
  `listen-end/SLUG` (Play all, or the single recording, reached the end) and, for
  articles with sections, `listen-section/N/SLUG`. They appear in GoatCounter's
  dashboard in the list of pages, with event paths. Visits from the editor's own
  browser are not counted if GoatCounter's "ignore my own visits" is on. The privacy
  notice says so ("Website analytics"); keep the two in step.
- `add-contents-box.py` leaves a page with a listening box alone, so if a heading is added,
  removed or renamed, run `make-audio.py` again to update the box.
- To set up on a new PC: Python 3.13, `pip install kokoro-onnx lameenc` in a virtual
  environment at `../pca-audio/env`, and `kokoro-v1.0.onnx` and `voices-v1.0.bin` from
  the kokoro-onnx project's "model-files-v1.0" release in `../pca-audio/model`.

## 14. "Say that again?" (the glossary)

`pages/glossary.html` and the dotted underlines in articles are both generated from
`build/glossary.md`. Do not edit the page or the underlines by hand. (Until 16 December 2026 the
marks were small "?" links; the editor found them obtrusive.)

    python build/build-glossary.py .

- **To change a definition**, edit it under "Entries" and run the script.
- **To add one**, add `### Name`, then `` `#anchor` `` on the next line, then the text.
  An anchor is part of a published link: once live, do not change it.
- **To mark a phrase in an article**, add a line under "Links": `words > anchor`. The first
  use after the standfirst is underlined, once per entry in any paragraph. A use inside another link
  cannot be, so the next one is taken. The script reports anything it cannot find or place.
- **A new article** needs its own `### slug` block under "Links". A roundup issue's block is
  `### roundup-YYYY-MM-DD` (the file `roundup/YYYY-MM-DD.html`).
- The glossary is not in the menu; the Support & resources hub links to it, as do the
  articles that use it. The recordings (section 13) and the search index read the
  underlined words as normal text.
- Check facts before adding them, especially dates when a law takes effect.

## 15. Article format on trial (from December 2026)

The editor is trying out four rules, on **new articles only**. Do not apply them to older
articles while this is a trial, except audio where the editor asks for it. (The audio and marks
already on some of them stay.)

1. **Listening:** a computer-read version, section by section (section 13).
2. **Plain English:** dotted underlines linking to "Say that again?", none in the standfirst (section 14).
3. **Length:** consider splitting an article of more than 2,000 words into two or more, each
   ending with a "Continue reading" link to the next. Published URLs never change (section 10),
   and a criticised party's response must stay easy to reach from the part that criticises it.
4. **Key takeaways:** a very short list inside the "In this article" box, below the section
   headings and their play buttons (or below "Play all" on a short piece). Write it as `<div class="takeaways">` with a
   `<p class="takeaways-head">` and a `<ul>` after the standfirst; `make-audio.py` moves it
   into the box and does not read it aloud. No question marks.

## 16. Data downloads

- Data files live in `data/`. A package offered to readers gets its own page there, for
  example `data/hos-determinations-2021-2026.html`. **Both addresses are permanent once
  published** (rule 8), and people citing the data should be given the page, not the file.
- **Counting downloads:** GoatCounter only counts from a web page. Put
  `data-goatcounter-click="download/<name>"` and a `data-goatcounter-title` on the download
  link; the count appears in GoatCounter as an event under that path. A link straight to the
  file is not counted, and nor is a visitor who blocks GoatCounter.
- **`check-site.py` does not look inside a `.zip`.** Before publishing or replacing one,
  unpack it somewhere outside the repository and check every file, spreadsheets included,
  for the building name, postcodes, staff names, email addresses and author properties.

## 17. The side column and "Read next" (December 2026, redesigned January 2027)

`python build/add-side-column.py .` writes these into every article except the two pieces of
written evidence and the open letter (`PLAIN` in the script):

- **Wide screens (1240px and up):** a column in the right margin with the section links, the
  player and play buttons on narrated articles, the dotted-underline note, "Read next" with
  small pictures, and a sign-up box. The "In this article" box under the standfirst is hidden
  there; key takeaways stay. A long contents list scrolls inside the column and follows the
  reader, so "Read next" stays on screen. On short windows the sign-up box drops out (it is
  still at the foot of the article).
- **Narrower screens:** no column. The listening box keeps "Play all", with the sections folded
  under "Choose a section", and a pause bar appears at the foot of the screen after a press of
  play.

**The rule for "Read next" (editor, 2 January 2027): a link about every 1,000 words.**

- **End box:** three links with pictures, after the writing (and any landlord's reply) and
  before the method, sources and further reading. On every screen.
- **Part-way links:** one pictured link between two sections, never inside a section, about
  every 1,000 words of running text (tables and charts not counted) and not within 500 words of
  the end box. They take the article's three links in turn. Hidden on wide screens, where the
  side column is in view. Short articles get none.
- The script picks the breaks (`GAP` and `TAIL`). Where its choice reads badly, for example by
  splitting a section from its comparison, list the headings in `PART_WAY`.
- **The list:** three links, chosen by the editor, in `READ_NEXT`. For a new article, propose
  its three and which older lists it should join, and let the editor decide. Every article
  should be recommended by at least one other. The most-read piece has no list.
- **Pictures** are small copies of each article's header image, which the script writes to
  `images/thumbs/`. An article without a header shows as a title only, so ask for a header for
  every new article. After changing a header image, run the script again.

Do not edit the marked blocks in a page by hand; change the script and run it again. It runs
last, because it reads the headings, listening box and glossary note the other scripts write.
The column sits beside the `<article>`. The links inside the article are `<nav>` blocks, which
narration and the glossary skip and the search index leaves out.

## 18. Event counts (January 2027)

`count-events.js` at the top of the site counts a few things through GoatCounter. Every page that
has the GoatCounter snippet loads it; after adding a page, run `python build/add-event-counts.py .`
(`check-site.py` flags a page without it). No cookies, no storage, nothing typed by the reader.

| Event name in GoatCounter | Counted when |
|---|---|
| `article-scroll-50/<article>` | A reader is halfway down an article |
| `article-scroll-90/<article>` | A reader is near the end. The method and sources are not counted as text |
| `related-article-click/<where>/<from>/<to>` | A "Read next" link is pressed. `<where>` is `middle-1`, `middle-2` and so on (part-way links, in order), `side` or `end` |
| `share-click/<route>/<article>` | A share button is pressed (facebook, whatsapp, linkedin or copy) |
| `download-research/...` | A file download, or a link through to the evidence page or a data page |
| `source-link-click/<page>/<website>` | A link to an outside source is pressed |

- `related-article-click/middle` in the filter box shows all the part-way presses together.
  Names recorded on 2 January 2027 before the redesign have no `<where>` part.
- Scroll events count only after the page has been on screen for 15 seconds, once per visit to
  the page. A share count means the button was pressed, not that anything was posted.
- In GoatCounter, type the start of a name (for example `share-click/`) into the filter box.
- The data download link keeps its own count (`download/...`, section 16).
- Contact and sign-up presses are deliberately not counted (editor's decision, 2 January 2027).
- The privacy notice describes all of this. Update it before counting anything new.

---

## 19. Home page, menu and collections (January 2027)

**Menu, on every page:** Home, Roundup, Support & resources, About, Evidence, Contact.
Editorial policy, corrections and the corrections log are linked at the top of the About
page; "Say that again?" is linked from the Support & resources hub. Copy an existing page
for a new one and the menu comes with it; `check-site.py` flags any other menu.

**Home page, top to bottom:** header, menu, search, a two-sentence introduction, the latest
roundup, then the articles, newest first. No article is pinned.

**Side column.** Collections, "Most read in ..." and the email sign-up. At 1240px and wider
it sits in the right margin and follows the reader. Narrower than that, three buttons above
the articles jump to the same three blocks, which appear after the fifth article.
`build-home.py` writes it, between `<!-- home-...:start -->` and `<!-- home-...:end -->`
marks and in a marked block of CSS. Change the script, not the marked parts.

**Collections.** The list is `COLLECTIONS` in `build-home.py`. Each collection page takes
its dates and summaries from the home page's article list and its header, menu and footer
from `index.html`, so change the home page and re-run the script. An article can be in two
collections; the script warns if one is in none. A collection's address is permanent.

**Most read.** About once a month, download the export from GoatCounter (Settings, Export)
and run `python build/most-read.py <the zip>`. Copy the top five into `MOST_READ`, set
`MOST_READ_PERIOD` to the month, and run `build-home.py`. Keep the export out of the
repository.
