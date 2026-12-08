#!/usr/bin/env python3
"""Rebuild the News timeline in news/index.html from news/news.yaml.

Usage (from the repo root):
    python3 tools/build_news.py            # rewrite news/index.html, home/index.html, sitemap.xml, web fonts
    python3 tools/build_news.py --check    # exit 1 if any of them is out of date

Only two regions of news/index.html are regenerated: the year-jump links
(<div class="yj">…</div>) and the timeline (<main …>…</main>). The <head>,
CSS, header card, filter chips and scripts are left exactly as they are.

home/index.html: the list inside both "最新消息" cards (desktop and phone) is
replaced with the newest HOME_N items (title without tags, "|" -> <wbr>).

Afterwards tools/build_fonts.py rebuilds the Chinese font subsets, so any new
character in the news is covered (see that file).

Data format (news/news.yaml): a list of items, newest first.

  - ym: 2026-11              # year-month the item is filed under
    to: 8                    # optional: end month for a range (e.g. Jul–Aug)
    cat: teach               # paper | talk | conf | teach | service | award | visit | project
    title: 水文地質學|課程|參訪 <span class="at">@ 雲林縣|口湖鄉</span>
    link: https://doi.org/…  # optional: adds the "Link ↗" pill after the title
    home: 水文地質學|課程|參訪：…  # optional: text for HOME's 最新消息 (default: the title,
                             #   plus "：<題目>" for talk/conf items)
    body:                    # optional lines under the title, in order
      - kv_t: [題目：, Paper title]     # key/value, title style
      - kv:   [期刊：, Journal name]
      - li:   numbered list line (numbers are automatic)
      - ln:   plain line
    photo_layout: lead       # optional: first photo shown whole and full width, the rest in a row below
    photos:                  # optional; files live in news/img/
      - s: 2026-11_hydrogeo_field_1.jpg   # full size (opened by the viewer); the page shows
                                          #   <name>_s.webp, a 900 px WebP made automatically
        w: 1130
        h: 929
        c: caption shown under the photo (may be empty)
        full: 2026-11_x_1_full.jpg        # optional: what the viewer opens (e.g. uncropped original)
        a: alt text (defaults to the caption, or the title without tags)

Text fields are inline HTML. A "|" marks a <wbr> (allowed line-break point)
between Chinese words, so titles wrap at word boundaries on narrow screens.
"""
import html
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "news" / "index.html"
DATA = ROOT / "news" / "news.yaml"
HOME = ROOT / "home" / "index.html"
HOME_N = 3  # how many of the newest items the home page shows
HOME_NEWS_URL = "https://sites.google.com/view/synatsu/news"

CATS = {
    "paper":   ("論文", "Publication", "#1F3A5F"),
    "talk":    ("演講", "Talk", "#8A5A2B"),
    "conf":    ("研討會", "Conference", "#2F6F6A"),
    "teach":   ("教學", "Teaching", "#5B4B8A"),
    "service": ("服務", "Service", "#4F6475"),
    "award":   ("獲獎", "Award", "#A3781A"),
    "visit":   ("交流", "Visit", "#3F74A3"),
    "project": ("計畫", "Project", "#7A4E5C"),
}
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
I_CAP = 8  # entrance-animation index is capped at 8
PH_MAX = 4  # photo tiles shown per item; the rest are reached in the viewer ("+N" on the last tile)

LINK_ICON = ('<svg class="lki" viewBox="0 0 16 16" aria-hidden="true"><path d="M7 3.5H4.25A1.25 1.25 0 0 0 3 4.75v7'
             'A1.25 1.25 0 0 0 4.25 13h7a1.25 1.25 0 0 0 1.25-1.25V9"/><path d="M9.5 2.75h3.75V6.5M13.25 2.75 7.75 8.25"/>'
             '</svg>')
CHEVRON ='<svg class="chv" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>'


def wbr(s):
    return str(s).replace("|", "<wbr>")


def plain(s):
    return re.sub(r"<[^>]+>", "", str(s)).replace("|", "")


def render_photos(photos, title, lead=False):
    ps = []
    for p in photos:
        c = str(p.get("c", "") or "")
        a = p.get("a") or plain(c) or plain(title).strip()
        ps.append({"s": "img/" + p["s"], "c": plain(c), "a": a, "w": int(p["w"]), "h": int(p["h"]),
                   "_c": c, "v": "img/" + large(p.get("full") or p["s"])})
    key = Path(photos[0]["s"]).stem.replace("-", "")
    pid = "ph" + key
    # more than PH_MAX photos: show the first PH_MAX tiles (one large + a row below), the last with "+N";
    # the viewer (data-set) still pages through all of them
    vis = ps[:PH_MAX]
    extra = len(ps) - len(vis)
    sar = sum(p["w"] / p["h"] for p in vis)
    # the viewer opens "full" when given (e.g. the uncropped photo behind a cropped thumbnail)
    data = json.dumps([{"s": p["v"], **{k: p[k] for k in ("c", "a", "w", "h")}} for p in ps], ensure_ascii=False)
    # the folded toggle shows a tiny square preview of the first photo (<name>_t.webp, ~2 KB) and the count
    tn = Path(photos[0]["s"]).stem + "_t.webp"
    out = [f'<div class="phw"><button class="pht" type="button" aria-expanded="false" '
           f'aria-controls="{pid}" aria-label="照片（{len(ps)} 張）">'
           f'<img class="ptn" src="img/{tn}" width="22" height="22" alt="" loading="lazy" decoding="async">'
           f'<span>照片</span><span class="pn num">{len(ps)}</span>{CHEVRON}</button>'
           f'<div class="phc" id="{pid}"><div class="phi">'
           f'<figure class="ph n{len(vis)}{" lead" if lead else ""}" data-set="{html.escape(data, quote=True)}">'
           f'<div class="pg" style="--sar:{sar:.4f};--n:{len(vis)}">']
    for i, p in enumerate(vis):
        ar = p["w"] / p["h"]
        stem, ext = p["s"].rsplit(".", 1)
        small = f"{stem}_s.webp"  # WebP thumbnail made by ensure_webp(); the full-size WebP is for 2x screens
        label = "檢視照片" + (f"：{p['c']}" if p["c"] else "")
        # photos are folded by default, so they are only fetched when the "照片" toggle opens them:
        # the page script copies data-srcset/data-src into srcset/src (and does all of them before printing)
        if p["w"] > 900:
            img = (f'<img data-src="{small}" data-srcset="{small} 900w, {large(p["s"])} {p["w"]}w" '
                   f'sizes="(max-width:640px) 92vw, 600px" ')
        else:
            img = f'<img data-src="{small}" '
        img += (f'width="{p["w"]}" height="{p["h"]}" loading="lazy" decoding="async" '
                f'alt="{html.escape(p["a"], quote=True)}">')
        more = ""
        if extra and i == len(vis) - 1:
            more = f'<span class="more" aria-hidden="true">+{extra}</span>'
            label += f"（共 {len(ps)} 張）"
        # --arc: aspect for the large lead tile in 4-up items; wide panoramas (up to 2.4:1) show whole
        arc = f";--arc:{min(max(ar, 16 / 9), 2.4):.4f}" if i == 0 else ""
        out.append(f'<button class="pt" type="button" data-i="{i}" style="--ar:{ar:.4f}{arc}" '
                   f'aria-label="{html.escape(label, quote=True)}">{img}{more}</button>')
    out.append("</div>")
    caps = [p["_c"] for p in vis if p["_c"]]
    if caps:
        cap = " / ".join(caps) + (f"　共 {len(ps)} 張" if extra else "")
        out.append(f"<figcaption>{wbr(cap)}</figcaption>")
    out.append("</figure></div></div></div>")
    return "".join(out)


def render_item(it, gi, first, last):
    cat = it["cat"]
    zh, en, col = CATS[cat]
    ym = str(it["ym"])
    y, m = ym.split("-")
    m = int(m)
    cls = ["it"]
    if gi == 0:
        cls.append("lead")
    if last:
        cls.append("lv")
    cls.append("hv")
    if first:
        cls.append("f1")
    to = it.get("to")
    if to:
        t = (f'<time class="dt" datetime="{ym}" title="{y} 年 {m}-{to} 月"><b class="num rg">{m}'
             f'<span class="dash">–</span>{to}</b><span class="mz">月</span>'
             f'<em>{MON[m-1]}–{MON[int(to)-1]}</em></time>')
    else:
        t = (f'<time class="dt" datetime="{ym}" title="{y} 年 {m} 月"><b class="num">{m}</b>'
             f'<span class="mz">月</span><em>{MON[m-1]}</em></time>')
    title = wbr(it["title"])
    if it.get("link"):
        title += (f'<a class="pill" href="{it["link"]}" target="_blank" rel="noopener" '
                  f'aria-label="開啟論文連結（新分頁）">{LINK_ICON}<span>Link</span></a>')
    body = [f'<p class="meta"><span class="tag" style="--c:{col}"><svg class="ci" aria-hidden="true" focusable="false">'
            f'<use href="#ci-{cat}"/></svg>{zh}<span class="te"> {en}'
            f'</span></span><span class="new" hidden>NEW</span></p><h3 class="tt">{title}</h3>']
    n = 0
    for line in it.get("body") or []:
        (k, v), = line.items()
        if k == "li":
            n += 1
            body.append(f'<p class="li"><span class="n num">{n}.</span><span>{wbr(v)}</span></p>')
        elif k == "ln":
            body.append(f'<p class="ln">{wbr(v)}</p>')
        elif k in ("kv", "kv_t"):
            c = "kv kv-t" if k == "kv_t" else "kv"
            body.append(f'<p class="{c}"><span class="k">{wbr(v[0])}</span>'
                        f'<span class="v">{wbr(v[1])}</span></p>')
        else:
            raise ValueError(f"unknown body line type {k!r} in {ym} {plain(it['title'])}")
    if it.get("photos"):
        body.append(render_photos(it["photos"], it["title"], it.get("photo_layout") == "lead"))
    return (f'<article class="{" ".join(cls)}" data-cat="{cat}" data-ym="{ym}" '
            f'style="--i:{min(gi, I_CAP)};--c:{col}">{t}<div class="bd">{"".join(body)}</div></article>')


def render(items):
    for it in items:
        it["ym"] = str(it["ym"])
        if it["cat"] not in CATS:
            raise ValueError(f"unknown cat {it['cat']!r}")
    years = []
    for it in items:
        y = it["ym"][:4]
        if not years or years[-1] != y:
            years.append(y)
    secs, gi = [], 0
    for y in years:
        ys = [it for it in items if it["ym"][:4] == y]
        arts = []
        for k, it in enumerate(ys):
            arts.append(render_item(it, gi, k == 0, k == len(ys) - 1))
            gi += 1
        secs.append(f'<section class="yr" id="y{y}" data-y="{y}" aria-labelledby="yh{y}">'
                    f'<h2 class="yh" id="yh{y}"><span class="num">{y}</span></h2>'
                    f'<div class="its">{"".join(arts)}</div></section>')
    main = '<main class="news sheet" id="main">' + "".join(secs) + "</main>"
    yj = ('<div class="yj" aria-label="年份">'
          + "".join(f'<a href="#y{y}" data-y="{y}" class="num">{y}</a>' for y in years) + "</div>")
    return main, yj


def render_ld(items):
    """JSON-LD ImageObjects for the photos that have an alt (the named ones), so the page describes them
    whatever the visible order; the same _l.webp files the image sitemap lists."""
    graph = []
    for it in items:
        for p in it.get("photos") or []:
            if not p.get("a"):
                continue
            src = "news/img/" + large(p.get("full") or p["s"])
            graph.append({"@type": "ImageObject", "contentUrl": f"{SITE}/{src}", "url": f"{SITE}/{src}",
                          "width": int(p["w"]), "height": int(p["h"]), "name": str(p["a"]),
                          "description": plain(p.get("c", "")),
                          "creator": {"@type": "Person", "name": "陳尚潁", "alternateName": "Shang-Ying Chen"}})
    ld = {"@context": "https://schema.org", "@graph": graph}
    js = json.dumps(ld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script id="photo-ld" type="application/ld+json">{js}</script>'


def build(page_html, items):
    main, yj = render(items)
    page_html, n1 = re.subn(r'<main class="news sheet" id="main">.*?</main>', lambda _: main,
                            page_html, count=1, flags=re.S)
    page_html, n2 = re.subn(r'<div class="yj" aria-label="年份">.*?</div>', lambda _: yj,
                            page_html, count=1, flags=re.S)
    page_html, n3 = re.subn(r'<script id="photo-ld" type="application/ld\+json">.*?</script>',
                            lambda _: render_ld(items), page_html, count=1, flags=re.S)
    if n1 != 1 or n2 != 1 or n3 != 1:
        raise SystemExit("could not find the <main>, year-jump or photo-ld block in news/index.html")
    return page_html


def render_home_item(it):
    ym = str(it["ym"])
    y, m = ym.split("-")
    label = f"{y}.{m}"
    if it.get("to"):
        label += f"–{int(it['to']):02d}"
    text = it.get("home")
    if not text:
        text = str(it["title"])
        # talks and conference papers have a short heading ("學術演講"); add the talk title after it
        topic = next((b["kv_t"][1] for b in it.get("body") or [] if "kv_t" in b), None)
        if it["cat"] in ("talk", "conf") and topic:
            text += "：" + str(topic)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", str(text))).strip()
    return (f'<li class="hv"><a href="{HOME_NEWS_URL}" target="_blank" rel="noopener" '
            f'title="最新消息頁（新分頁開啟）"><time datetime="{ym}">{label}</time>'
            f'<span>{wbr(text)}</span></a></li>')


def build_home(page_html, items):
    """Put the newest HOME_N items into both "最新消息" cards on the home page (desktop + phone)."""
    ul = "<ul>" + "".join(render_home_item(it) for it in items[:HOME_N]) + "</ul>"
    page_html, n = re.subn(r'(<section class="nw[^"]*" aria-label="最新消息">.*?</h3>)<ul>.*?</ul>',
                           lambda mo: mo.group(1) + ul, page_html, flags=re.S)
    if n != 2:
        raise SystemExit(f"expected 2 最新消息 cards in home/index.html, found {n}")
    return page_html


IMG = ROOT / "news" / "img"
WEBP_Q = 80


SITE = "https://shang-ying.github.io"
SITEMAP = ROOT / "sitemap.xml"
# research-intro is the course slides, served from its own repo (Shang-Ying/research-intro) on the same
# host, so this root sitemap may list it too
SITEMAP_PAGES = ["home", "news", "members", "cv", "life", "research-intro"]
HOME_PHOTO = "home/img/shang-ying-chen.webp"


def life_imgs():
    """LIFE photos that have an `alt` in life/photos.yaml (the ones meant to be found in Google Images)."""
    data = yaml.safe_load((ROOT / "life" / "photos.yaml").read_text(encoding="utf-8-sig")) or []
    return ["life/img/" + it["file"] for it in data if it.get("alt")]


def build_sitemap(items):
    """sitemap.xml with every page, plus an image sitemap for HOME's portrait, every NEWS photo and the
    LIFE photos that have an alt. NEWS photos are folded (fetched only when "照片" is opened) and LIFE
    loads its photos by script, so Google finds them through this list."""
    def img(path):
        return f"<image:image><image:loc>{html.escape(f'{SITE}/{path}')}</image:loc></image:image>"
    news_imgs = []
    for it in items:
        for p in it.get("photos") or []:
            path = "news/img/" + large(p.get("full") or p["s"])
            if path not in news_imgs:
                news_imgs.append(path)
    urls = []
    for page in SITEMAP_PAGES:
        imgs = {"home": [HOME_PHOTO], "news": news_imgs, "life": life_imgs()}.get(page, [])
        urls.append(f"<url><loc>{SITE}/{page}/</loc>" + "".join(img(i) for i in imgs) + "</url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
            + "\n".join(urls) + "\n</urlset>\n")


def large(name):
    """The full-size WebP served in place of the source JPEG/PNG (made by ensure_webp)."""
    return re.sub(r"\.\w+$", "_l.webp", name)


def ensure_webp(items, check):
    """Make, from the full-size JPEG of every photo: <name>_s.webp (thumbnail, <= 900 px wide) and
    <name>_l.webp (same size as the JPEG, for 2x screens and the viewer; the JPEG itself is never served).

    Returns the files that are missing or older than their source."""
    todo = []
    for it in items:
        for i, p in enumerate(it.get("photos") or []):
            src = IMG / p["s"]
            outs = [(IMG / f"{src.stem}_s.webp", "s"), (IMG / large(p["s"]), "l")]
            if i == 0:  # square preview on the folded "照片" toggle
                outs.append((IMG / f"{src.stem}_t.webp", "t"))
            for out, kind in outs:
                if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
                    todo.append((src, out, kind))
            if p.get("full"):  # the uncropped picture the viewer opens
                src = IMG / p["full"]
                out = IMG / large(p["full"])
                if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
                    todo.append((src, out, "l"))
    if check or not todo:
        return [o.relative_to(ROOT).as_posix() for _, o, _ in todo]
    from PIL import Image, ImageOps
    for src, out, kind in todo:
        with Image.open(src) as im:
            im = im.convert("RGB")
            if kind == "t":
                im = ImageOps.fit(im, (66, 66), Image.LANCZOS)  # 22 px at 3x
                im.save(out, "WEBP", quality=72, method=6)
            elif kind == "l":
                for q in (82, 74, 66):  # step down if the WebP would not be smaller than the source
                    im.save(out, "WEBP", quality=q, method=6)
                    if out.stat().st_size < src.stat().st_size * .9:
                        break
            else:
                if im.width > 900:
                    im = im.resize((900, round(im.height * 900 / im.width)), Image.LANCZOS)
                im.save(out, "WEBP", quality=WEBP_Q, method=6)
        print(f"wrote {out.relative_to(ROOT).as_posix()}")
    return []


def main():
    items = yaml.safe_load(DATA.read_text(encoding="utf-8"))
    check = "--check" in sys.argv
    missing = ensure_webp(items, check)
    for m in missing:
        print(f"{m}: missing")
    pages = [(PAGE, build(PAGE.read_text(encoding="utf-8"), items)),
             (HOME, build_home(HOME.read_text(encoding="utf-8"), items)),
             (SITEMAP, build_sitemap(items))]
    stale = list(missing)
    for path, new in pages:
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        rel = path.relative_to(ROOT).as_posix()
        if new == old:
            print(f"{rel}: up to date" if check else f"{rel}: no change")
        elif check:
            print(f"{rel}: out of date")
            stale.append(rel)
        else:
            path.write_text(new, encoding="utf-8")
            print(f"wrote {rel}")
    # the Chinese web-font subsets must cover every character on the pages
    import build_fonts
    if check:
        stale += build_fonts.check()
        if stale:
            print("run: python3 tools/build_news.py")
            sys.exit(1)
    else:
        build_fonts.build()


if __name__ == "__main__":
    main()
