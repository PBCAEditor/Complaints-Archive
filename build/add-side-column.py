#!/usr/bin/env python3
"""
Give every article a side column on wide screens, "Read next" links with pictures
(part-way through long articles, and before the sources), and on narrated articles
side play buttons and a pause bar on phones.

Usage:  python build/add-side-column.py [repo_root]

Run it last, after build/make-audio.py, add-contents-box.py and build-glossary.py,
because it reads what they wrote. It replaces its own blocks each time, so it is
safe to run again. The column sits beside the article, not inside it. The links
inside the article are <nav> blocks, which search, narration and the glossary skip.
Each linked article's header image is copied small into images/thumbs/.

A new article needs an entry in READ_NEXT, and usually a place in older lists.
"""
import io
import re
import sys
from pathlib import Path

from PIL import Image, ImageOps

# Written documents (evidence to Parliament and the open letter) stay plain.
PLAIN = {"hclg-written-evidence", "social-housing-bill-evidence", "open-letter-honours"}

# Three links per article, chosen by the editor. An empty list means no "Read next".
READ_NEXT = {
    # complaints and performance
    "ombudsman-repeat-landlords": ["ombudsman-waiting-times", "g15-three-years-of-promises", "tenant-satisfaction-surveys"],
    "ombudsman-waiting-times": ["ombudsman-repeat-landlords", "mould-maggots-and-mismanagement", "worst-housing-association"],
    "g15-three-years-of-promises": ["tenant-satisfaction-surveys", "ombudsman-repeat-landlords", "who-signed-the-letter"],
    "tenant-satisfaction-surveys": ["g15-three-years-of-promises", "ombudsman-waiting-times", "worst-housing-association"],
    "worst-housing-association": ["mould-maggots-and-mismanagement", "g15-three-years-of-promises", "ombudsman-repeat-landlords"],
    "mould-maggots-and-mismanagement": ["ombudsman-waiting-times", "worst-housing-association", "peabody-lift-leverage"],
    "peabody-lift-leverage": ["mould-maggots-and-mismanagement", "peabody-convicted", "what-does-peabody-have-to-hide"],
    "who-signed-the-letter": ["g15-three-years-of-promises", "worst-housing-association", "tenant-satisfaction-surveys"],
    # service charges
    "does-it-cost-4000-to-ask-peabody": ["peabody-convicted", "what-does-peabody-have-to-hide", "service-charge-abuse"],
    "what-does-peabody-have-to-hide": ["peabody-convicted", "does-it-cost-4000-to-ask-peabody", "service-charge-maze"],
    "peabody-convicted": ["mission-almost-impossible", "service-charge-abuse", "does-it-cost-4000-to-ask-peabody"],
    "service-charge-maze": ["what-does-peabody-have-to-hide", "peabody-convicted", "service-charge-abuse"],
    "service-charge-abuse": ["does-it-cost-4000-to-ask-peabody", "peabody-convicted", "mission-almost-impossible"],
    "mission-almost-impossible": ["peabody-convicted", "service-charge-abuse", "three-closed-doors"],
    # leasehold and shared ownership
    "designed-to-cost": ["staircase-goes-nowhere", "shared-ownership-incentives", "commonhold-who-pays-for-the-past"],
    "shared-ownership-incentives": ["staircase-goes-nowhere", "designed-to-cost", "leasehold-market-risk"],
    "staircase-goes-nowhere": ["shared-ownership-incentives", "designed-to-cost", "commonhold-who-pays-for-the-past"],
    "commonhold-who-pays-for-the-past": ["leasehold-bill-second-reading", "staircase-goes-nowhere", "three-closed-doors"],
    "leasehold-bill-second-reading": ["commonhold-who-pays-for-the-past", "three-closed-doors", "leasehold-market-risk"],
    "leasehold-market-risk": ["shared-ownership-incentives", "commonhold-who-pays-for-the-past", "leasehold-bill-second-reading"],
    "three-closed-doors": ["peabody-convicted", "leasehold-bill-second-reading", "service-charge-maze"],
    # already a list of links
    "most-read-2026": [],
}

# A link part-way through about every 1,000 words, always between two sections:
GAP = 900    # words since the start, or since the last such link
TAIL = 500   # and at least this far from the end box
# Where the editor has chosen the places instead (ids of the headings to put a link before).
PART_WAY = {
    "g15-three-years-of-promises": ["anti-social-behaviour-southern-housing", "what-does-on-time-mean",
                                    "shared-owners-a-30-point-gap"],
}
# The end box goes before the first of these, or at the end of an article with none.
END_MATTER = re.compile(r'^[ \t]*<(?:section|nav) class="(?:appendix|notes|further)\b', re.M)

SIGNUP_ACTION = "https://buttondown.com/api/emails/embed-subscribe/pbcaeditor"

CSS = """    /* rail:css */
    .with-rail { position: relative; }
    .rail { display: none; }
    .rail-head { font: 600 12px/1.4 system-ui, -apple-system, Arial, sans-serif;
      letter-spacing: 0.1em; text-transform: uppercase; color: var(--accent); margin: 0 0 8px; }
    .rail ul { list-style: none; margin: 0; padding: 0; }
    .rail li { margin: 0; }
    .rail a { text-decoration: none; }
    .rail a:hover, .rail a:focus-visible { text-decoration: underline; }
    .rail a::after { content: none; }
    .rail-block { border-top: 2px solid var(--rule); padding-top: 12px; margin-bottom: 22px; }
    .rail .toc li { display: flex; align-items: center; gap: 6px; }
    .rail .toc li a { flex: 1; display: block; padding: 4px 0 4px 10px; border-left: 3px solid transparent; color: var(--muted); }
    .rail .toc li a[aria-current="true"] { border-left-color: var(--accent); color: var(--accent); font-weight: 600; }
    .rail .toc button { flex: none; min-width: 58px; height: 24px; margin: 0; padding: 0 7px; border-radius: 12px;
      border: 1px solid var(--accent); background: transparent; color: var(--accent); cursor: pointer;
      font: 11px/1 system-ui, -apple-system, Arial, sans-serif; font-variant-numeric: tabular-nums; }
    .rail .toc button[aria-pressed="true"] { background: var(--accent); color: #fff; }
    .rail .playrow { display: flex; align-items: center; gap: 10px; margin: 0 0 8px; }
    .rail .toc .playrow button { min-width: 0; height: auto; border-radius: 4px; padding: 8px 14px;
      font: 600 13px/1.2 system-ui, -apple-system, Arial, sans-serif; background: var(--accent); color: #fff; }
    .rail .playrow span { font-size: 13px; color: var(--muted); }
    .rail audio { display: block; width: 100%; height: 36px; margin: 0 0 8px; }
    .rail audio[hidden] { display: none; }
    .rail .gloss-side { font-size: 13px; color: var(--muted); margin: 8px 0 0; }
    .rail .next li { padding: 5px 0; }
    .rail .next a { display: flex; gap: 9px; align-items: flex-start; line-height: 1.35; }
    .rail .next img { flex: none; width: 64px; height: 36px; margin-top: 2px; border-radius: 3px; }
    .rail form { display: flex; gap: 6px; }
    .rail input { box-sizing: border-box; flex: 1; min-width: 0; padding: 7px 9px; border: 1px solid #b9b9b9;
      border-radius: 4px; font: 14px/1.4 system-ui, -apple-system, Arial, sans-serif; }
    .rail form button { padding: 7px 10px; border: 0; border-radius: 4px; cursor: pointer; background: var(--accent);
      color: #fff; font: 600 14px/1.4 system-ui, -apple-system, Arial, sans-serif; }
    .rail .small { font-size: 13px; line-height: 1.45; color: var(--muted); margin: 8px 0 0; }
    article.post nav.read-next { font: 16px/1.4 system-ui, -apple-system, Arial, sans-serif; margin: 30px 0; }
    article.post nav.read-next .read-next-head { font: 600 12px/1.4 system-ui, -apple-system, Arial, sans-serif;
      letter-spacing: 0.1em; text-transform: uppercase; color: var(--accent); margin: 0 0 10px; }
    article.post nav.read-next ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 14px; }
    article.post nav.read-next li { margin: 0; }
    article.post nav.read-next a { display: flex; gap: 12px; align-items: center; text-decoration: none; font-weight: 600; }
    article.post nav.read-next a::after { content: none; }
    article.post nav.read-next a:hover span { text-decoration: underline; }
    article.post nav.read-next img { flex: none; width: 128px; height: auto; margin: 0; border-radius: 4px; }
    article.post nav.read-next.end { border-top: 2px solid var(--accent); padding-top: 14px; }
    article.post nav.read-next.part { border-top: 2px solid var(--rule); border-bottom: 2px solid var(--rule); padding: 14px 0; }
    @media (min-width: 600px) {
      article.post nav.read-next.end ul { grid-template-columns: repeat(3, 1fr); align-items: start; }
      article.post nav.read-next.end a { display: block; }
      article.post nav.read-next.end img { width: 100%; margin-bottom: 8px; }
    }
    nav.listen details.listen-sections { margin: 12px 0 0; }
    nav.listen details.listen-sections summary { cursor: pointer; color: var(--accent); padding: 4px 0; }
    .pause-bar { position: fixed; left: 0; right: 0; bottom: 0; z-index: 50; display: flex; align-items: center; gap: 12px;
      padding: 8px 12px calc(8px + env(safe-area-inset-bottom)); background: #fff; border-top: 2px solid var(--accent);
      font: 14px/1.35 system-ui, -apple-system, Arial, sans-serif; }
    .pause-bar[hidden] { display: none; }
    .pause-bar button { flex: none; width: 44px; height: 44px; border-radius: 50%; cursor: pointer; font-size: 15px;
      border: 0; background: var(--accent); color: #fff; }
    .pause-bar button.close { background: transparent; color: var(--muted); font-size: 22px; }
    .pause-bar .what { flex: 1; min-width: 0; }
    .pause-bar .what span { display: block; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .pause-bar .time { color: var(--muted); font-size: 12px; font-variant-numeric: tabular-nums; }
    body.has-pause-bar { padding-bottom: 68px; }
    @media (min-width: 1240px) {
      .rail { display: block; position: absolute; top: 34px; bottom: 0; left: calc(100% + 40px); width: 240px; }
      .rail-inner { position: sticky; top: 24px; max-height: calc(100vh - 48px); overflow-y: auto;
        font: 14px/1.4 system-ui, -apple-system, Arial, sans-serif; }
      .rail .toc ul { overflow-y: auto; }
      article.post nav.read-next.part { display: none; }
      nav.listen.in-rail .listen-head, nav.listen.in-rail .listen-about, nav.listen.in-rail .play-all,
      nav.listen.in-rail .now, nav.listen.in-rail details.listen-sections,
      nav.listen.in-rail.no-takeaways { display: none; }
      .pause-bar { display: none; }
      body.has-pause-bar { padding-bottom: 0; }
    }
    @media (min-width: 1320px) { .rail { width: 270px; } }
    @media (max-height: 760px) {
      .rail-block { padding-top: 8px; margin-bottom: 12px; }
      .rail .toc li a { padding-top: 2px; padding-bottom: 2px; }
      .rail .toc button { height: 22px; }
    }
    .rail .dropped { display: none; }
    @media print { .rail, .read-next, .pause-bar { display: none !important; } }
"""

# Added only where the column really does carry the same thing.
HIDE_CONTENTS = "    @media (min-width: 1240px) { article.post details.contents { display: none; } }\n"
HIDE_GLOSS_NOTE = "    @media (min-width: 1240px) { article.post p.gloss-note { display: none; } }\n"
CSS_END = "    /* rail:css-end */\n"

SCRIPT = """  <script id="rail-script">
    /* Side column: no cookies, no storage, no requests of its own. */
    document.addEventListener('DOMContentLoaded', function () {
      var list = document.querySelector('.rail .toc ul');
      var links = list ? [].slice.call(list.querySelectorAll('a')) : [];
      var marked = null;
      function mark() {
        var current = null;
        links.forEach(function (a) {
          var h = document.getElementById(a.hash.slice(1));
          if (h && h.getBoundingClientRect().top < 140) current = a;
        });
        links.forEach(function (a) {
          if (a === current) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
        });
        /* keep the section being read in view when the contents list has to scroll */
        if (current === marked) return;
        marked = current;
        if (!current) { if (list) list.scrollTop = 0; return; }
        var frame = list.getBoundingClientRect(), at = current.getBoundingClientRect();
        if (at.top < frame.top || at.bottom > frame.bottom) list.scrollTop += at.top - frame.top - frame.height / 3;
      }
      addEventListener('scroll', mark, { passive: true });
      mark();

      /* If the column is taller than the window, the contents list scrolls, so "Read next"
         stays on screen. If there is still too little room, the sign-up box is left out:
         it is also at the foot of the article. */
      var inner = document.querySelector('.rail-inner');
      function fit() {
        var signup = inner.querySelector('.signup-block');
        signup.classList.remove('dropped');
        if (!list) {
          if (inner.scrollHeight > inner.clientHeight) signup.classList.add('dropped');
          return;
        }
        function share() {
          list.style.maxHeight = 'none';
          var left = inner.clientHeight - (inner.scrollHeight - list.offsetHeight);
          list.style.maxHeight = Math.max(left, 150) + 'px';
          return left >= Math.min(150, list.scrollHeight);
        }
        if (!share()) { signup.classList.add('dropped'); share(); }
      }
      addEventListener('resize', fit);
      fit();

      var box = document.querySelector('nav.listen');
      var ol = box && box.querySelector('ol');
      var toc = document.querySelector('.rail .toc');
      if (!box || !inner) return;
      var audio = box.querySelector('audio'), all = box.querySelector('.play-all'), now = box.querySelector('.now');

      /* The side buttons press the ones in the listening box, so there is one player
         and the listening counts stay as they were. */
      var pairs = [];
      function makeButton(source) {
        var b = document.createElement('button');
        b.type = 'button';
        b.addEventListener('click', function () { source.click(); });
        pairs.push([b, source]);
        return b;
      }
      [].slice.call(ol ? ol.querySelectorAll('li') : []).forEach(function (row) {
        var sec = row.querySelector('.sec'), play = row.querySelector('a.play');
        var link = links.filter(function (a) { return a.hash === sec.hash; })[0];
        if (!link) {
          var li = document.createElement('li');
          link = document.createElement('a');
          link.href = sec.getAttribute('href');
          link.textContent = sec.textContent;
          li.appendChild(link);
          list.insertBefore(li, list.firstChild);
          links.unshift(link);
        }
        if (play) link.parentNode.appendChild(makeButton(play));
      });

      var playRow = document.createElement('div');
      playRow.className = 'playrow';
      playRow.appendChild(makeButton(all));
      var length = document.createElement('span');
      length.textContent = box.querySelector('.listen-about').textContent.replace('Listen to it: about', 'About');
      playRow.appendChild(length);
      toc.insertBefore(playRow, list);

      function sync() {
        pairs.forEach(function (p) {
          var b = p[0], source = p[1], text, label, on;
          if (source === all) {
            text = source.textContent;
            on = text.indexOf('Pause') !== -1;
            label = on ? 'Pause' : 'Play all';
          } else {
            var time = (source.textContent.match(/\\d+:\\d\\d/) || [''])[0];
            text = source.querySelector('.icon').textContent + ' ' + time;
            label = source.getAttribute('aria-label') + ', ' + time;
            on = label.indexOf('Pause') === 0;
          }
          if (b.textContent !== text) b.textContent = text;
          b.setAttribute('aria-label', label);
          b.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
      }
      new MutationObserver(sync).observe(box, { subtree: true, childList: true, attributes: true, characterData: true });
      sync();

      /* Phones: the section list folds away, "Play all" stays in view. */
      if (ol) {
        var fold = document.createElement('details');
        fold.className = 'listen-sections';
        var summary = document.createElement('summary');
        summary.textContent = 'Choose a section';
        ol.parentNode.insertBefore(fold, ol);
        fold.appendChild(summary);
        fold.appendChild(ol);
      }

      /* One audio element: it moves into the side column when there is one. */
      box.classList.add('in-rail');
      if (!box.querySelector('.takeaways')) box.classList.add('no-takeaways');
      var wide = matchMedia('(min-width: 1240px)');
      var home = document.createComment('player');
      audio.parentNode.insertBefore(home, audio);
      function place() {
        if (wide.matches) toc.insertBefore(audio, list);
        else box.insertBefore(audio, home.nextSibling);
        fit();
      }
      wide.addEventListener('change', place);
      place();

      /* A pause bar at the foot of a narrow screen, only after a press of play
         and only while the main player is out of view. */
      var bar = document.createElement('div');
      bar.className = 'pause-bar';
      bar.hidden = true;
      bar.setAttribute('role', 'region');
      bar.setAttribute('aria-label', 'Audio player');
      bar.innerHTML = '<button type="button" class="toggle"></button><div class="what"><span class="name"></span>' +
        '<span class="time"></span></div><button type="button" class="close" aria-label="Stop and close">\\u00d7</button>';
      document.body.appendChild(bar);
      var toggle = bar.querySelector('.toggle'), started = false, inView = false;
      function clock(s) {
        if (!isFinite(s)) return '0:00';
        return Math.floor(s / 60) + ':' + ('0' + Math.floor(s % 60)).slice(-2);
      }
      function show() {
        var on = started && !inView;
        bar.hidden = !on;
        document.body.classList.toggle('has-pause-bar', on);
        toggle.textContent = audio.paused ? '\\u25B6\\uFE0E' : '\\u275A\\u275A';
        toggle.setAttribute('aria-label', audio.paused ? 'Play' : 'Pause');
        bar.querySelector('.name').textContent = now ? now.textContent : 'Listening to this article';
        bar.querySelector('.time').textContent = clock(audio.currentTime) + ' / ' + clock(audio.duration);
      }
      toggle.addEventListener('click', function () { if (audio.paused) audio.play(); else audio.pause(); });
      bar.querySelector('.close').addEventListener('click', function () { audio.pause(); started = false; show(); });
      audio.addEventListener('play', function () { started = true; show(); fit(); });
      ['pause', 'timeupdate', 'loadedmetadata'].forEach(function (n) { audio.addEventListener(n, show); });
      audio.addEventListener('ended', function () {
        setTimeout(function () { if (audio.paused) { started = false; show(); } }, 300);
      });
      new IntersectionObserver(function (entries) { inView = entries[0].isIntersecting; show(); }).observe(audio);
    });
  </script>
"""

OLD = (
    r" *<!-- rail:open --><div class=\"with-rail\">\n",
    r" *<!-- rail:start -->.*?<!-- rail:end -->\n",
    r" *<!-- readnext:start -->.*?<!-- readnext:end -->\n",
    r" */\* rail:css \*/.*?/\* rail:css-end \*/\n",
    r" *<script id=\"rail-script\">.*?</script>\n",
)


def plain_text(fragment):
    return " ".join(re.sub(r"<[^>]+>", "", fragment).split())


def title_of(root, slug):
    text = (root / "posts" / f"{slug}.html").read_text(encoding="utf-8")
    return plain_text(re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S).group(1))


def picture_of(root, slug):
    """An <img> of the article's header, made small; nothing if it has no header."""
    text = (root / "posts" / f"{slug}.html").read_text(encoding="utf-8")
    tag = re.search(r'<img\b[^>]*class="post-header-image"[^>]*>', text)
    if not tag:
        return ""
    source = re.search(r'src="\.\./images/([^"?]+)', tag.group(0)).group(1)
    small = ImageOps.fit(Image.open(root / "images" / source).convert("RGB"), (480, 270), Image.LANCZOS)
    data = io.BytesIO()
    small.save(data, "JPEG", quality=72, optimize=True, progressive=True)
    thumb = root / "images" / "thumbs" / f"{slug}.jpg"
    thumb.parent.mkdir(exist_ok=True)
    if not thumb.exists() or thumb.read_bytes() != data.getvalue():
        thumb.write_bytes(data.getvalue())
    return f'<img src="../images/thumbs/{slug}.jpg" alt="" width="480" height="270" loading="lazy">'


def link_list(root, slugs):
    return "".join(f'<li><a href="{s}.html">{picture_of(root, s)}<span>{title_of(root, s)}</span></a></li>'
                   for s in slugs)


def words(fragment):
    """Words of running text: tables, charts and boxes are not counted."""
    prose = re.sub(r"<(nav|script|style|table|figure|details)\b.*?</\1>|<!--.*?-->", " ", fragment, flags=re.S)
    return len(re.sub(r"<[^>]+>", " ", prose).split())


def places(slug, body):
    """Where the links go: (positions part-way through, position of the end box)."""
    found = END_MATTER.search(body)
    end = found.start() if found else body.rindex("    </article>")
    heads = [(m.start(), m.group(1)) for m in re.finditer(r'^[ \t]*<h2[^>]*? id="([^"]+)"', body[:end], re.M)
             if m.group(1) != "listen-heading"]
    if slug in PART_WAY:
        at = dict((ident, pos) for pos, ident in heads)
        return [at[ident] for ident in PART_WAY[slug]], end
    start = body.index(">") + 1
    total, last, chosen = words(body[start:end]), 0, []
    for pos, ident in heads:
        here = words(body[start:pos])
        # never between the writing and a landlord's reply to it
        if here - last >= GAP and total - here >= TAIL and not re.search("response|reply", ident):
            chosen.append(pos)
            last = here
    return chosen, end


def read_next_block(kind, label, links):
    return (f'      <!-- readnext:start -->\n      <nav class="read-next {kind}" aria-label="{label}">\n'
            f'        <p class="read-next-head">{label}</p>\n        <ul>{links}</ul>\n'
            '      </nav>\n      <!-- readnext:end -->\n')


def add_links(root, slug, body, nexts):
    """Put the part-way links and the end box into the article."""
    part_way, end = places(slug, body)
    body = body[:end] + read_next_block("end", "Read next", link_list(root, nexts)) + body[end:]
    for n, pos in reversed(list(enumerate(part_way))):
        links = link_list(root, [nexts[n % len(nexts)]])
        body = body[:pos] + read_next_block("part", "Related article", links) + body[pos:]
    return body, len(part_way)


def build_page(root, slug, page):
    for pattern in OLD:
        page = re.sub(pattern, "", page, flags=re.S)

    article = re.search(r' *<article class="post"[^>]*>.*?</article>\n', page, re.S)
    body = article.group(0)
    heads = [(i, plain_text(t)) for i, t in re.findall(r'<h2[^>]*? id="([^"]+)"[^>]*>(.*?)</h2>', body, re.S)
             if i != "listen-heading"]
    note = re.search(r'<p class="gloss-note">(.*?)</p>', body, re.S)
    narrated = '<nav class="listen"' in body

    blocks = []
    if len(heads) >= 2 or narrated:
        items = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in heads)
        gloss = f'\n          <p class="gloss-side">{note.group(1)}</p>' if note else ""
        blocks.append(f'        <div class="rail-block toc">\n          <p class="rail-head">In this article</p>\n'
                      f'          <ul>{items}</ul>{gloss}\n        </div>\n')
    nexts = READ_NEXT.get(slug, [])
    if nexts:
        blocks.append(f'        <div class="rail-block next">\n          <p class="rail-head">Read next</p>\n'
                      f'          <ul>{link_list(root, nexts)}</ul>\n        </div>\n')
    blocks.append(
        '        <div class="rail-block signup-block">\n'
        '          <p class="rail-head">New articles by email</p>\n'
        f'          <form action="{SIGNUP_ACTION}" method="post" target="_blank">\n'
        '            <input type="email" name="email" required autocomplete="email" placeholder="you@example.com" aria-label="Your email address">\n'
        '            <button type="submit">Subscribe</button>\n'
        '          </form>\n'
        '          <p class="small">Sign-up is run by Buttondown. See the <a href="../pages/privacy.html#email-updates">privacy notice</a>.</p>\n'
        '        </div>\n')

    aside = ('    <!-- rail:start -->\n    <aside class="rail" aria-label="Article guide">\n      <div class="rail-inner">\n'
             + "".join(blocks)
             + '      </div>\n    </aside>\n    </div>\n    <!-- rail:end -->\n')
    if nexts:
        body, count = add_links(root, slug, body, nexts)
        print(f"  {slug}: {count} part-way link(s)")
    wrapped = '    <!-- rail:open --><div class="with-rail">\n' + body + aside
    page = page[:article.start()] + wrapped + page[article.end():]

    css = CSS
    if len(heads) >= 2 and 'class="contents"' in body:
        css += HIDE_CONTENTS
    if note and (len(heads) >= 2 or narrated):
        css += HIDE_GLOSS_NOTE
    css += CSS_END
    # ahead of the glossary styles, which build-glossary.py moves to the end each time it runs
    at = "    /* gloss:css */" if "    /* gloss:css */" in page else "  </style>"
    page = page.replace(at, css + at, 1)
    return page.replace("</body>", SCRIPT + "</body>", 1)


def build(root):
    done = 0
    for path in sorted((root / "posts").glob("*.html")):
        slug = path.stem
        if slug in PLAIN:
            continue
        with open(path, encoding="utf-8", newline="") as fh:
            old = fh.read()
        nl = "\r\n" if "\r\n" in old else "\n"
        page = old.replace("\r\n", "\n")
        if slug not in READ_NEXT:
            print(f"  WARNING {slug}: no Read next list (add one to READ_NEXT)")
        new = build_page(root, slug, page).replace("\n", nl)
        if new != old:
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(new)
            done += 1
    print(f"side column written to {done} articles")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve())
