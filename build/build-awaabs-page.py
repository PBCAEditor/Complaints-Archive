#!/usr/bin/env python3
"""
Build the Awaab's Law page at /resources/awaabs-law/ from build/awaabs-law.md.

Usage:  python build/build-awaabs-page.py [repo_root]
        then python build/add-contents-box.py . (footer and menu links)

Edit the markdown, never the generated page. Recheck the phone numbers and links
every three months, and when the third phase starts, then change the
"Last checked" line at the top of the markdown.
"""
import html
import importlib.util
import re
import sys
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("bgp", HERE / "build-guide-page.py")
bgp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bgp)

PATH = "/resources/awaabs-law/"
DESCRIPTION = ("The deadlines your council or housing association has to deal with damp, mould and other hazards, "
               "what to do if it misses them, how shared owners and leaseholders differ, and how to report to each "
               "G15 landlord.")

# Glossary underlines: a snippet of the page, with [square brackets] round the words to mark.
GLOSS = [
    ("[Awaab’s Law] sets deadlines", "awaabs-law"),
    ("council or [housing association] in England", "housing-association"),
    ("under a [tenancy agreement].", "renter"),
    ("It does not cover [shared owners]", "shared-ownership"),
    ("[leaseholders], private renters", "leaseholder"),
    ("[Working days] are Monday", "working-days"),
    ("Take it to the [Housing Ombudsman]", "housing-ombudsman"),
    ("through your [service charge]", "service-charge"),
    ("the [Pre-Action Protocol for Housing Conditions Claims]", "pre-action-protocol"),
]

STYLE = """<style>
.doc a.gloss{color:inherit;text-decoration-line:underline;text-decoration-style:dotted;text-decoration-color:#767676;text-decoration-thickness:2px;text-underline-offset:4px}
.doc a.gloss:hover{color:var(--seal);text-decoration-color:var(--seal)}
.doc .gloss-note{font:14px/1.5 var(--sans);color:var(--ink-faint)}
.doc .not-advice{margin-top:2rem;padding-top:1rem;border-top:1px solid var(--rule);font-size:.92rem;color:var(--ink-soft)}
.doc table.contacts td:nth-child(2){min-width:8.5rem}
@media(max-width:40rem){
  .doc table.contacts,.doc table.contacts tbody,.doc table.contacts tr,.doc table.contacts td{display:block;width:100%}
  .doc table.contacts thead{display:none}
  .doc table.contacts tr{border:1px solid var(--rule);margin:0 0 .8rem}
  .doc table.contacts td{border:0;padding:.25rem .7rem}
  .doc table.contacts td:first-child{font-weight:600;background:var(--raised);padding-top:.45rem}
}
@media print{.doc a.gloss{text-decoration:none}.doc .gloss-note{display:none}}
</style>
"""


def phone_links(table):
    """Numbers in the contacts table can be tapped to call."""
    return re.sub(r"\b0\d{2,3} \d{3,4} \d{3,4}\b",
                  lambda m: f'<a href="tel:+44{m[0].replace(" ", "")[1:]}">{m[0]}</a>', table)


def build(root: Path):
    text = (root / "build" / "awaabs-law.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    m = re.match(r"# (.+?)\n\n(.+?) · Last checked (.+?)\n\n(.*)", text, re.S)
    title, publisher, checked, body = m.groups()

    rendered = markdown.markdown(body, extensions=["tables", "sane_lists"])

    toc, seen = [], set()

    def add_id(h):
        plain = re.sub(r"<[^>]+>", "", h[1])
        sid = bgp.slug(plain, seen)
        toc.append((sid, plain))
        return f'<h2 id="{sid}">{h[1]}</h2>'

    rendered = re.sub(r"<h2>(.*?)</h2>", add_id, rendered)
    rendered = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener noreferrer"', rendered)
    rendered = re.sub(r"<table>\s*<thead>\s*<tr>\s*<th>Landlord</th>.*?</table>",
                      lambda t: phone_links(t[0].replace("<table>", '<table class="contacts">', 1)), rendered, flags=re.S)

    for snippet, anchor in GLOSS:
        before, rest = snippet.split("[")
        words, after = rest.split("]")
        found = before + words + after
        if rendered.count(found) != 1:
            raise SystemExit(f"Glossary snippet found {rendered.count(found)} times, expected once: {snippet}")
        link = f'<a class="gloss" href="/pages/glossary.html#{anchor}">{words}</a>'
        rendered = rendered.replace(found, before + link + after)

    head = bgp.HEAD.format(title=html.escape(title), desc=html.escape(DESCRIPTION, quote=True),
                           url=bgp.SITE + PATH, verified="", res_current=' aria-current="page"')
    month = checked.split(" ", 1)[1]
    head = head.replace('<span class="vchip">Beta &middot; verified </span>', f'<span class="vchip">Checked {month}</span>')
    head = head.replace("</head>", STYLE + "</head>")

    toc_html = "\n".join(f'          <li><a href="#{sid}">{html.escape(t)}</a></li>' for sid, t in toc)
    page = head + f'''
  <section class="hero">
    <div class="wrap">
      <p class="eyebrow"><a href="/resources/">Support &amp; resources</a> &middot; Repairs and hazards</p>
      <h1>{html.escape(title)}</h1>
      <p class="eyebrow" style="margin-top:.9rem">{html.escape(publisher)} (independent, resident-run) &middot; England &middot; last checked {checked}</p>
    </div>
  </section>

  <section class="guide-section">
    <div class="wrap guide-layout">
      <nav class="toc" aria-label="Contents">
        <h2 class="toc-title">Contents</h2>
        <ol>
{toc_html}
        </ol>
      </nav>

      <article class="doc">
<p class="gloss-note">Words with a dotted underline are explained in <a href="/pages/glossary.html">Say that again?</a></p>
{rendered}
<p class="not-advice">Written by residents, not lawyers. This is information, not legal advice. If you find an error, please tell us at <a href="mailto:PBCAEditor@gmail.com">PBCAEditor@gmail.com</a>.</p>
      </article>
    </div>
  </section>

{bgp.FOOT}
</body>
</html>
'''
    out = root / "resources" / "awaabs-law" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"  resources/awaabs-law/index.html  {len(page) / 1024:.1f} KB  {len(toc)} sections")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve())
