#!/usr/bin/env python3
"""LIFE photo carousel (life/index.html), driven by life/photos.yaml.

Usage (from the repo root):
    python3 tools/build_life.py add <photo> --caption "Osaka Castle" [--first]
        # resize + strip EXIF/GPS, write life/img/NN.webp (long side 1600 px) and NN_t.webp
        # (160 px square thumbnail), add it to the end of photos.yaml (or the top with --first),
        # then rebuild the page
    python3 tools/build_life.py            # rebuild after editing photos.yaml (order, captions, removals)
    python3 tools/build_life.py --check    # exit 1 if the page or a thumbnail is out of date

photos.yaml is a list in playing order:
  - file: 01.webp
    caption: 'Stanford Doerr School of Sustainability'
    alt: '陳尚潁 Shang-Ying Chen …'   # optional: image alt text (default: the caption). Photos with an
                                      #   alt are also listed in sitemap.xml, so Google Images can find them

Only the <script id="photos" type="application/json"> block of life/index.html is
regenerated; the page's CSS and JS are written by hand in that file.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
LIFE = ROOT / "life"
IMG = LIFE / "img"
DATA = LIFE / "photos.yaml"
PAGE = LIFE / "index.html"
BIG, THUMB = 1600, 160


def load():
    return yaml.safe_load(DATA.read_text(encoding="utf-8-sig")) or []


def save(items):
    head = [l for l in DATA.read_text(encoding="utf-8-sig").splitlines() if l.startswith("#")]
    def q(v):
        return yaml.safe_dump(v, allow_unicode=True, width=1000).strip().removesuffix('...').strip()
    body = "".join(f"- file: {it['file']}\n  caption: {q(it.get('caption', ''))}\n"
                   + (f"  alt: {q(it['alt'])}\n" if it.get("alt") else "")
                   for it in items)
    DATA.write_text("\n".join(head) + "\n\n" + body, encoding="utf-8")


def thumb_of(f):
    return Path(f).stem + "_t.webp"


def make_thumb(src, out):
    from PIL import Image, ImageOps
    with Image.open(src) as im:
        ImageOps.fit(im.convert("RGB"), (THUMB, THUMB), Image.LANCZOS).save(out, "WEBP", quality=72, method=6)


def add(path, caption, first):
    from PIL import Image, ImageOps
    items = load()
    nums = [int(m.group(1)) for it in items if (m := re.match(r"(\d+)\.webp$", it["file"]))]
    name = f"{max(nums, default=0) + 1:02d}.webp"
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")  # applies camera rotation; saving drops EXIF/GPS
        im.thumbnail((BIG, BIG), Image.LANCZOS)
        im.save(IMG / name, "WEBP", quality=80, method=6)
    make_thumb(IMG / name, IMG / thumb_of(name))
    entry = {"file": name, "caption": caption}
    items.insert(0, entry) if first else items.append(entry)
    save(items)
    print(f"added life/img/{name} ({(IMG / name).stat().st_size // 1024} KB)")


def render(items):
    from PIL import Image
    data = []
    for it in items:
        with Image.open(IMG / it["file"]) as im:
            w, h = im.size
        data.append({"s": "img/" + it["file"], "t": "img/" + thumb_of(it["file"]), "w": w, "h": h,
                     "c": str(it.get("caption") or "")} | ({"a": str(it["alt"])} if it.get("alt") else {}))
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script id="photos" type="application/json">{js}</script>'


def render_ld(items):
    """JSON-LD ImageObjects for the photos that have an alt (the named favourites), so the page itself
    describes them, whatever order the carousel plays in."""
    from PIL import Image
    graph = []
    for it in items:
        if not it.get("alt"):
            continue
        with Image.open(IMG / it["file"]) as im:
            w, h = im.size
        url = f"https://shang-ying.github.io/life/img/{it['file']}"
        graph.append({"@type": "ImageObject", "contentUrl": url, "url": url, "width": w, "height": h,
                      "name": str(it["alt"]), "description": str(it.get("caption") or ""),
                      "creator": {"@type": "Person", "name": "陳尚潁", "alternateName": "Shang-Ying Chen"}})
    ld = {"@context": "https://schema.org", "@graph": graph}
    js = json.dumps(ld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script id="photo-ld" type="application/ld+json">{js}</script>'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", choices=["add"])
    ap.add_argument("photo", nargs="?")
    ap.add_argument("--caption", default="")
    ap.add_argument("--first", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.cmd == "add":
        if not a.photo:
            ap.error("add needs a photo file")
        add(a.photo, a.caption, a.first)
    items = load()
    stale = []
    for it in items:
        src, t = IMG / it["file"], IMG / thumb_of(it["file"])
        if not src.exists():
            raise SystemExit(f"missing life/img/{it['file']} (listed in photos.yaml)")
        if not t.exists() or t.stat().st_mtime < src.stat().st_mtime:
            if a.check:
                stale.append(f"life/img/{t.name}")
            else:
                make_thumb(src, t)
                print(f"wrote life/img/{t.name}")
    page = PAGE.read_text(encoding="utf-8")
    new, n = re.subn(r'<script id="photos" type="application/json">.*?</script>', lambda _: render(items),
                     page, count=1, flags=re.S)
    new, n2 = re.subn(r'<script id="photo-ld" type="application/ld\+json">.*?</script>',
                      lambda _: render_ld(items), new, count=1, flags=re.S)
    if n != 1 or n2 != 1:
        raise SystemExit('could not find <script id="photos"> or <script id="photo-ld"> in life/index.html')
    if new == page:
        print("life/index.html: up to date" if a.check else "life/index.html: no change")
    elif a.check:
        stale.append("life/index.html")
    else:
        PAGE.write_text(new, encoding="utf-8")
        print(f"wrote life/index.html ({len(items)} photos)")
    if stale:
        print("out of date:", ", ".join(stale), "\nrun: python3 tools/build_life.py")
        sys.exit(1)


if __name__ == "__main__":
    main()
