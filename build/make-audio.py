#!/usr/bin/env python3
"""
Record an article as one MP3 per section, and put a "Listen" box in the page.

Usage (from the repo root; the voice software lives in ..\\pca-audio):

  ..\\pca-audio\\env\\Scripts\\python.exe build\\make-audio.py posts\\SLUG.html --voice bf_lily

  --text            print what will be read, and change nothing
  --sample          record only the opening, into ..\\pca-audio\\out, and change nothing
  --force           record every section again, even if its words have not changed
  --play-all-only   for short pieces: one recording and a "Play all" button, no section list.
                    Remembered for later runs; --sections goes back to the section list.

The voice is Kokoro, which runs on this PC: nothing is sent anywhere. Sections
are the article's h2 headings, plus an introduction (headline and standfirst).
Tables, charts, footnotes under tables, source lines (p.source, in roundup issues) and the methodology appendix are not read.
A table with class "read-aloud" (a list of dates, say) is the exception: each row is read as a sentence,
"first cell. second cell. Affects: third cell."
A <div class="takeaways"> anywhere in the article is moved into the box, under the sections.
Run this again after editing the article: only changed sections are recorded.
Fix a mispronounced word by adding it to SAY below.

The box replaces the "In this article" contents box. build/add-contents-box.py
leaves a page with this box alone.
"""
import argparse
import hashlib
import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIO_HOME = ROOT.parent / "pca-audio"      # voice model and Python environment

# Written form -> how to say it. Matched as whole words.
SAY = {
    "G15": "G fifteen",
    "L&Q": "L and Q",
    "MTVH": "M T V H",
    "NHG": "N H G",
    "PCA": "P C A",
    "TSMs": "T S Ms",
    "TSM": "T S M",
    "REIs": "R E Is",
    "REI": "R E I",
    "A2Dominion": "A two Dominion",
    "RSH": "R S H",
    "SMS": "S M S",
    "SNG": "S N G",
}

# Said before a paragraph that answers a question put to a landlord.
ANSWER_LEAD = "Notting Hill Genesis replied."
INTRO_NOTE = "This is a computer generated reading from the Peabody Complaints Archive."
WHOLE = "whole-article"      # file name of the single recording (--play-all-only)

SKIP_TAGS = {"table", "figure", "details", "nav", "script", "style", "svg"}
# "Key takeaways", written in the article and moved into the box. Not read aloud.
TAKEAWAYS = re.compile(r' *<div class="takeaways">.*?</div>\n', re.S)
READ_TAGS = {"h1", "h2", "h3", "h4", "p", "li"}


class Article(HTMLParser):
    """Collect the article's sections as [{id, title, blocks: [(kind, text)]}]."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sections = [{"id": "introduction", "title": "Introduction", "blocks": []}]
        self.inside = False
        self.done = False
        self.skip = 0
        self.current = None       # [kind, parts, id]
        self.section_id = None    # id of the enclosing <section>, for headings without one (roundup issues)
        self.jump_at = None       # where an in-page link starts, if it opens a paragraph
        self.jump_text = None
        self.rows = None          # cells of the current row, inside a read-aloud table

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get("class") or "").split()
        if tag == "article":
            self.inside = True
            return
        if not self.inside or self.done:
            return
        if tag == "section" and {"appendix", "notes", "further"} & set(cls):
            self.done = True
            return
        if tag == "section" and a.get("id"):
            self.section_id = a["id"]
        if tag == "table" and "read-aloud" in cls and not self.skip:
            self.rows = []
            return
        if self.rows is not None:
            if tag == "tr":
                self.rows = []
            elif tag == "td":
                self.rows.append("")
            return
        if tag in SKIP_TAGS:
            blocks = self.sections[-1]["blocks"]
            if tag == "table" and not self.skip and blocks and blocks[-1][1].endswith(":"):
                blocks[-1] = (blocks[-1][0], blocks[-1][1] + " The table is on the page.")
            self.skip += 1
            return
        if tag == "a" and self.current and (a.get("href") or "").startswith("#"):
            if not "".join(self.current[1]).strip():
                self.jump_at = len(self.current[1])
            return
        if self.skip or tag not in READ_TAGS:
            return
        if {"table-note", "byline", "updated", "gloss-note", "source"} & set(cls):
            return
        kind = next((c for c in ("q", "note", "pca-note") if c in cls), tag)
        self.current = [kind, [], a.get("id")]

    def handle_endtag(self, tag):
        if self.rows is not None:
            if tag == "tr" and self.rows:
                cells = [" ".join(c.split()).rstrip(".") for c in self.rows]
                cells[-1] = f"Affects: {cells[-1]}"
                self.sections[-1]["blocks"].append(("p", ". ".join(cells) + "."))
                self.rows = []
            if tag == "table":
                self.rows = None
            return
        if tag == "a" and self.current and self.jump_at is not None:
            self.jump_text = "".join(self.current[1][self.jump_at:]).strip()
            self.jump_at = None
        if tag == "article":
            self.done = True
        if tag in SKIP_TAGS and self.skip:
            self.skip -= 1
            return
        if not (self.current and tag in READ_TAGS):
            return
        kind, parts, ident = self.current
        self.current = None
        text = " ".join("".join(parts).split())
        jump, self.jump_text = self.jump_text, None
        if not text or text == jump:      # empty, or only a "jump to" link
            return
        if kind == "h2":
            ident = ident or self.section_id
            if not ident:
                sys.exit(f"Heading has no id (run add-contents-box.py first): {text}")
            self.sections.append({"id": ident, "title": text, "blocks": []})
        self.sections[-1]["blocks"].append((kind, text))

    def handle_data(self, data):
        if self.rows:
            self.rows[-1] += data
        if self.current and not self.skip and not self.done:
            self.current[1].append(data)


def speakable(text):
    # the amount must not swallow a comma that follows it, and £1 is "1 pound"
    text = re.sub(r"£\s?(\d+(?:,\d{3})*(?:\.\d+)?)(\s?(?:million|billion))?",
                  lambda m: f"{m[1]}{m[2] or ''} {'pound' if m[1] == '1' and not m[2] else 'pounds'}", text)
    # financial years: "2023/24" is said "2023 24", and the short "2024/5" as "2024 25"
    text = re.sub(r"\b(20\d\d)/(\d\d?)\b",
                  lambda m: f"{m[1]} {m[2] if len(m[2]) == 2 else m[1][2] + m[2]}", text)
    text = re.sub(r"\+(?=\d)", "plus ", text).replace(" = ", " equals ")
    for written, said in SAY.items():
        text = re.sub(rf"(?<![\w&]){re.escape(written)}(?![\w&])", said, text)
    text = text.replace("−", "minus ").replace("–", " to ").replace("*", "")
    return text.replace(" & ", " and ")


def narration(sections):
    """Turn each section's blocks into the words actually spoken."""
    for n, section in enumerate(sections):
        spoken = [("p", INTRO_NOTE)] if n == 0 else []
        asked = False
        for kind, text in section["blocks"]:
            if kind == "q":
                text = "Question. " + text
                asked = True
            elif asked and kind == "p":
                text = f"{ANSWER_LEAD} {text}"
                asked = False
            if kind in ("h1", "h2", "h3", "h4") and text[-1] not in ".?!":
                text += "."
            spoken.append((kind, speakable(text)))
        section["spoken"] = spoken


class Recorder:
    def __init__(self, voice, speed):
        import numpy as np
        from kokoro_onnx import Kokoro
        self.np = np
        self.voice, self.speed = voice, speed
        self.model = Kokoro(str(AUDIO_HOME / "model" / "kokoro-v1.0.onnx"),
                            str(AUDIO_HOME / "model" / "voices-v1.0.bin"))

    def record(self, blocks, path):
        import lameenc
        np = self.np
        rate, pieces = 24000, []
        silence = lambda seconds: np.zeros(int(rate * seconds), dtype=np.float32)
        for kind, text in blocks:
            samples, rate = self.model.create(text, voice=self.voice, speed=self.speed, lang="en-gb")
            pieces += [samples, silence(0.8 if kind.startswith("h") else 0.45)]
        audio = np.concatenate(pieces)
        pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
        enc = lameenc.Encoder()
        enc.set_bit_rate(48)
        enc.set_in_sample_rate(rate)
        enc.set_channels(1)
        enc.set_quality(2)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(bytes(enc.encode(pcm.tobytes()) + enc.flush()))
        return len(audio) / rate


# ---------------------------------------------------------------- the page ----

CSS = """    /* listen:css */
    article.post nav.listen {
      margin: 26px 0 30px; padding: 14px 0 12px;
      border-top: 2px solid var(--accent); border-bottom: 1px solid var(--rule);
      font: 16px/1.5 system-ui, -apple-system, Arial, sans-serif;
    }
    nav.listen .listen-head {
      font: 600 13px/1.3 system-ui, -apple-system, Arial, sans-serif; margin: 0 0 10px;
      letter-spacing: 0.08em; text-transform: uppercase; color: var(--accent);
    }
    nav.listen .listen-about { margin: 0 0 10px; font-size: 14px; color: var(--muted); }
    nav.listen .play-all {
      font: 600 16px/1.3 system-ui, -apple-system, Arial, sans-serif; cursor: pointer;
      padding: 8px 18px; border: 0; border-radius: 5px; background: var(--accent); color: #fff;
    }
    nav.listen .play-all[hidden], nav.listen audio[hidden] { display: none; }
    nav.listen audio { display: block; width: 100%; margin: 10px 0 0; }
    nav.listen .now { margin: 6px 0 0; font-size: 14px; color: var(--muted); min-height: 1.4em; }
    nav.listen ol { margin: 4px 0 0; padding-left: 26px; }
    nav.listen .takeaways { margin: 14px 0 0; padding: 12px 0 0; border-top: 1px solid var(--rule); }
    nav.listen .takeaways-head { margin: 0 0 6px; font-weight: 700; }
    nav.listen .takeaways ul { margin: 0; padding-left: 20px; }
    article.post nav.listen li { margin: 0 0 6px; }
    nav.listen li a.sec { text-decoration: none; margin-right: 8px; }
    nav.listen li a.sec:hover { text-decoration: underline; }
    nav.listen li.current a.sec { font-weight: 700; }
    nav.listen a.play {
      display: inline-block; white-space: nowrap; text-decoration: none;
      font-size: 13px; line-height: 1.4; padding: 2px 10px;
      border: 1px solid var(--accent); border-radius: 999px; color: var(--accent);
    }
    nav.listen a.play:hover, nav.listen li.current a.play { background: var(--accent); color: #fff; }
    nav.listen a.play::after { content: none; }
    @media print { article.post nav.listen { display: none; } }
    /* listen:css-end */
"""

SCRIPT = """  <script id="listen-script">
    /* Section player. Our own code: no cookies, no storage, nothing sent before a press of play. */
    (function () {
      var box = document.querySelector('nav.listen');
      if (!box) return;
      var audio = box.querySelector('audio');
      var all = box.querySelector('.play-all');
      var now = box.querySelector('.now');
      var plays = [].slice.call(box.querySelectorAll('a.play'));
      var current = -1;
      var runAll = false;
      var slug = location.pathname.split('/').pop().replace('.html', '');
      var begun = false;

      /* GoatCounter, the site's cookie-free statistics, counts a press of play.
         Nothing is sent before then, and nothing that identifies anyone. */
      function count(path, title) {
        try {
          if (window.goatcounter && window.goatcounter.count) {
            window.goatcounter.count({ path: path + '/' + slug, title: title, event: true });
          }
        } catch (e) {}
      }

      function title(i) { return plays[i].parentNode.querySelector('.sec').textContent; }

      function paint() {
        var playing = !audio.paused && !audio.ended;
        plays.forEach(function (a, i) {
          var on = i === current && playing;
          a.querySelector('.icon').textContent = on ? '\\u275A\\u275A' : '\\u25B6\\uFE0E';
          a.querySelector('.word').textContent = on ? 'Pause' : 'Play';
          a.setAttribute('aria-label', (on ? 'Pause' : 'Play') + ' section ' + (i + 1) + ': ' + title(i));
          a.parentNode.classList.toggle('current', i === current);
        });
        all.textContent = runAll && playing ? '\\u275A\\u275A Pause' : '\\u25B6\\uFE0E Play all';
      }

      function start(i) {
        current = i;
        audio.src = plays[i].getAttribute('href');
        audio.hidden = false;
        now.textContent = 'Section ' + (i + 1) + ' of ' + plays.length + ': ' + title(i);
        var p = audio.play();
        if (p) p.catch(function () { paint(); });
        paint();
      }

      function toggle() { if (audio.paused) audio.play(); else audio.pause(); }

      plays.forEach(function (a, i) {
        a.addEventListener('click', function (e) {
          e.preventDefault();
          if (i === current && !audio.ended) { toggle(); return; }
          runAll = false;
          count('listen-section/' + (i + 1), 'Listen: section');
          start(i);
        });
      });

      all.addEventListener('click', function () {
        var finished = audio.ended && current === plays.length - 1;
        if (runAll && current >= 0 && !finished) { toggle(); return; }
        runAll = true;
        start(0);
      });

      audio.addEventListener('play', function () {
        if (!begun) { begun = true; count('listen-start', 'Listen: started'); }
        paint();
      });
      audio.addEventListener('pause', paint);
      audio.addEventListener('ended', function () {
        if (runAll && current + 1 < plays.length) { start(current + 1); return; }
        if (runAll) count('listen-end', 'Listen: played to the end');
        runAll = false;
        paint();
      });

      all.hidden = false;
      paint();
    })();
  </script>
"""

# For a short piece: one recording, one button. The player is visible without scripts.
SCRIPT_WHOLE = """  <script id="listen-script">
    /* Play button. Our own code: no cookies, no storage, nothing sent before a press of play. */
    (function () {
      var box = document.querySelector('nav.listen');
      if (!box) return;
      var audio = box.querySelector('audio');
      var all = box.querySelector('.play-all');
      var slug = location.pathname.split('/').pop().replace('.html', '');
      var begun = false;

      /* GoatCounter, the site's cookie-free statistics, counts a press of play.
         Nothing is sent before then, and nothing that identifies anyone. */
      function count(path, title) {
        try {
          if (window.goatcounter && window.goatcounter.count) {
            window.goatcounter.count({ path: path + '/' + slug, title: title, event: true });
          }
        } catch (e) {}
      }

      function paint() {
        all.textContent = !audio.paused && !audio.ended ? '\\u275A\\u275A Pause' : '\\u25B6\\uFE0E Play all';
      }

      all.addEventListener('click', function () {
        audio.hidden = false;
        if (audio.paused) audio.play(); else audio.pause();
      });
      audio.addEventListener('play', function () {
        if (!begun) { begun = true; count('listen-start', 'Listen: started'); }
        paint();
      });
      audio.addEventListener('pause', paint);
      audio.addEventListener('ended', function () { count('listen-end', 'Listen: played to the end'); paint(); });

      audio.hidden = true;
      all.hidden = false;
      paint();
    })();
  </script>
"""


def clock(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def build_box(sections, slug, whole=None):
    total = round((whole or sum(s["seconds"] for s in sections)) / 60)
    lines = ['      <!-- listen:start (written by build/make-audio.py) -->',
             '      <nav class="listen" aria-labelledby="listen-heading">',
             '        <p class="listen-head" id="listen-heading">In this article</p>',
             f'        <p class="listen-about">Listen to it: about {total} minutes, read by a computer-generated voice.</p>',
             '        <button type="button" class="play-all" hidden>&#9654;&#65038; Play all</button>']
    if whole:
        lines += [f'        <audio controls preload="none" src="../audio/{slug}/{WHOLE}.mp3"></audio>',
                  '      </nav>', '      <!-- listen:end -->']
        return "\n".join(lines) + "\n"
    lines += ['        <audio controls preload="none" hidden></audio>',
             '        <p class="now" aria-live="polite"></p>',
             '        <ol>']
    for n, s in enumerate(sections, 1):
        anchor = "content" if n == 1 else s["id"]
        title = html.escape(s["title"], quote=False)
        label = html.escape(f"Play section {n}: {s['title']}")
        lines.append(f'          <li><a class="sec" href="#{anchor}">{title}</a> '
                     f'<a class="play" href="../audio/{slug}/{s["id"]}.mp3" aria-label="{label}">'
                     f'<span class="icon" aria-hidden="true">&#9654;&#65038;</span> '
                     f'<span class="word">Play</span> {clock(s["seconds"])}</a></li>')
    lines += ['        </ol>', '      </nav>', '      <!-- listen:end -->']
    return "\n".join(lines) + "\n"


def write_page(path, box, player=SCRIPT):
    with open(path, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")

    found = TAKEAWAYS.search(s)
    if found:                     # keep them inside the box, below the sections
        s = TAKEAWAYS.sub("", s, count=1)
        box = box.replace("      </nav>\n", found[0] + "      </nav>\n")

    marked = re.compile(r" *<!-- listen:start.*?<!-- listen:end -->\n", re.S)
    contents = re.compile(r' *<details class="contents">.*?</details>\n', re.S)
    for pattern in (marked, contents):
        if pattern.search(s):
            s = pattern.sub(lambda m: box, s, count=1)
            break
    else:
        sf = re.search(r' *<p class="standfirst[^"]*">.*?</p>\n', s, re.S)
        sf = sf or re.search(r' *<p class="byline">.*?</p>\n', s, re.S)
        if not sf:
            sys.exit("Could not find where to put the box (no contents box, standfirst or byline).")
        s = s[:sf.end()] + box + s[sf.end():]

    css = re.compile(r" */\* listen:css \*/.*?/\* listen:css-end \*/\n", re.S)
    if css.search(s):
        s = css.sub(lambda m: CSS, s)
    else:
        s = s.replace("  </style>", CSS + "  </style>", 1)
    script = re.compile(r' *<script id="listen-script">.*?</script>\n', re.S)
    if script.search(s):
        s = script.sub(lambda m: player, s)
    else:
        s = s.replace("</body>", player + "</body>", 1)

    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(s.replace("\n", nl))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("article")
    ap.add_argument("--voice", default="bf_lily")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--text", action="store_true")
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--force", action="store_true")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--play-all-only", action="store_true")
    mode.add_argument("--sections", action="store_true")
    args = ap.parse_args()
    page = Path(args.article).resolve()
    slug = page.stem

    parser = Article()
    parser.feed(TAKEAWAYS.sub("", page.read_text(encoding="utf-8").replace("\r\n", "\n")))
    sections = parser.sections
    narration(sections)

    if args.text:
        sys.stdout.reconfigure(encoding="utf-8")
        for n, s in enumerate(sections, 1):
            print(f"\n===== {n}. {s['title']} =====")
            for kind, text in s["spoken"]:
                print(f"[{kind}] {text}")
        return

    if args.sample:
        out = AUDIO_HOME / "out" / f"{slug}-sample-{args.voice}.mp3"
        blocks = sections[0]["spoken"] + sections[1]["spoken"][:2]
        seconds = Recorder(args.voice, args.speed).record(blocks, out)
        print(f"{out}  {clock(seconds)}")
        return

    folder = ROOT / "audio" / slug
    manifest_path = folder / "manifest.json"
    old = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    recorder, manifest = None, {}
    whole = args.play_all_only or (WHOLE in old and not args.sections)
    if whole:                                   # everything in one recording
        parts = [{"id": WHOLE, "title": "Whole article",
                  "spoken": [block for s in sections for block in s["spoken"]]}]
    else:
        parts = sections
    for n, s in enumerate(parts, 1):
        key = json.dumps([args.voice, args.speed, s["spoken"]], ensure_ascii=False)
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        mp3 = folder / f"{s['id']}.mp3"
        was = old.get(s["id"], {})
        if not args.force and mp3.exists() and was.get("hash") == digest:
            s["seconds"] = was["seconds"]
            state = "unchanged"
        else:
            recorder = recorder or Recorder(args.voice, args.speed)
            s["seconds"] = round(recorder.record(s["spoken"], mp3), 1)
            state = "recorded"
        manifest[s["id"]] = {"hash": digest, "seconds": s["seconds"]}
        print(f"  {n:2d}. {s['title']:52s} {clock(s['seconds']):>6s}  {state}", flush=True)

    # recordings of sections that no longer exist
    for mp3 in folder.glob("*.mp3"):
        if mp3.stem not in manifest:
            mp3.unlink()
            print(f"  removed old recording {mp3.name}")

    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    write_page(page, build_box(sections, slug, parts[0]["seconds"] if whole else None),
               SCRIPT_WHOLE if whole else SCRIPT)
    size = sum(f.stat().st_size for f in folder.glob("*.mp3"))
    total = sum(s["seconds"] for s in parts)
    print(f"\n{len(parts)} recording(s), {clock(total)}, {size / 1e6:.1f} MB. Box written to {page.name}.")


if __name__ == "__main__":
    main()
