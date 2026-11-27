#!/usr/bin/env python3
"""Builds site/{lang}/*.html from content/{lang}/*.html.

Each content file starts with a front-matter comment:

    <!--
    title: Page title (without " – Lauti")
    description: One sentence for search results.
    guide: Short teaser   (only journey pages; makes it a "guide")
    order: 1              (guides: position in lists)
    -->
    ...body HTML (inside <main><div class="wrap">)...

The placeholder <!-- guides --> in a body is replaced by the tiles of all
guides of that language, <!-- other-guides --> by links to the other guides.
Also writes site/sitemap.xml (submit it in Search Console). Run from the repo root: tools/build_site.py
"""
import hashlib
import html
import re
from pathlib import Path

BASE = "https://development-lauti.github.io/lauti/"
LANGS = ["en", "de", "es", "fr"]
VERIFY = "Bdhj66cP785EplaKUHLdHpHV86NLX4GhhdYLxw7EWDc"
EMAIL = "development.lauti@gmail.com"
KOFI = "https://ko-fi.com/development_lauti"

UI = {
    "en": dict(nav="Main", lang="Language", install="Install", overview="Overview", privacy="Privacy", terms="Terms",
               kofi="Support Lauti on Ko-fi", guides="Guides", other="More guides",
               footer="Lauti is a labor of love, actively developed and improved. Feedback and suggestions are always welcome:"),
    "de": dict(nav="Hauptmenü", lang="Sprache", install="Installieren", overview="Übersicht", privacy="Datenschutz", terms="AGB",
               kofi="Lauti auf Ko-fi unterstützen", guides="Anleitungen", other="Weitere Anleitungen",
               footer="Lauti wird mit viel Liebe entwickelt und stetig verbessert. Feedback und Anregungen sind jederzeit willkommen:"),
    "es": dict(nav="Principal", lang="Idioma", install="Instalar", overview="Resumen", privacy="Privacidad", terms="Términos",
               kofi="Apoya a Lauti en Ko-fi", guides="Guías", other="Más guías",
               footer="Lauti está hecha con mucho cariño y se desarrolla y mejora continuamente. Tus comentarios y sugerencias son siempre bienvenidos:"),
    "fr": dict(nav="Principal", lang="Langue", install="Installer", overview="Aperçu", privacy="Confidentialité", terms="Conditions",
               kofi="Soutenir Lauti sur Ko-fi", guides="Guides", other="Autres guides",
               footer="Lauti est conçue avec beaucoup d'amour et s'améliore en continu. Vos retours et suggestions sont toujours les bienvenus :"),
}

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
SITE = ROOT / "site"
# Changes whenever style.css changes, so browsers never pair new HTML with a cached old stylesheet.
CSS_VERSION = hashlib.sha256((SITE / "style.css").read_bytes()).hexdigest()[:8]


def parse(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"\s*<!--(.*?)-->\s*", text, re.S)
    meta = {}
    if m:
        for line in m.group(1).strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        text = text[m.end():]
    return meta, text


def href(slug):
    return "./" if slug == "index" else f"{slug}.html"


def page_url(lang, slug):
    return f"{BASE}{lang}/" + ("" if slug == "index" else f"{slug}.html")


def render(lang, slug, meta, body, guides, slugs):
    u = UI[lang]
    if "<!-- guides -->" in body:
        tiles = "\n".join(
            f'    <li><a href="{g}.html"><img src="../assets/shots/{lang}/{g}.webp" alt="" width="1600" height="800" loading="lazy">'
            f'<div class="txt"><strong>{html.escape(m["title"])}</strong><span>{html.escape(m["guide"])}</span></div></a></li>'
            for g, m in guides)
        body = body.replace("<!-- guides -->", f'<ul class="journeys">\n{tiles}\n  </ul>')
    if "<!-- other-guides -->" in body:
        links = " · ".join(f'<a href="{g}.html">{html.escape(m["title"])}</a>' for g, m in guides if g != slug)
        body = body.replace("<!-- other-guides -->",
                            f'<nav class="more" aria-label="{u["other"]}"><h2>{u["other"]}</h2><p>{links} · <a href="./">{u["overview"]}</a></p></nav>')
    # Storyboards are small on phones: link each to its full-size image.
    body = re.sub(r'(<figure class="shots">\s*)(<img src="([^"]+)"[^>]*>)', r'\1<a href="\3">\2</a>', body)
    title = meta["title"] if slug == "index" and "Lauti" in meta["title"] else f'{meta["title"]} – Lauti'
    alt = "\n".join(f'<link rel="alternate" hreflang="{l}" href="{page_url(l, slug)}">' for l in LANGS if slug in slugs[l])
    alt += f'\n<link rel="alternate" hreflang="x-default" href="{page_url("en", slug)}">'

    def cur(s):
        return ' aria-current="page"' if s == slug else ""

    current = ' aria-current="true"'
    langs = "".join(
        f'<a href="../{l}/{"" if slug == "index" else slug + ".html"}"{current if l == lang else ""}>{l}</a>'
        for l in LANGS if slug in slugs[l])
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="google-site-verification" content="{VERIFY}" />
<meta name="description" content="{html.escape(meta["description"])}">
<link rel="canonical" href="{page_url(lang, slug)}">
<link rel="icon" href="../assets/favicon.png">
<link rel="stylesheet" href="../style.css?v={CSS_VERSION}">
{alt}
</head>
<body>
<header class="site"><div class="wrap">
  <a class="brand" href="./"><img src="../assets/icon-256.png" alt="">Lauti</a>
  <nav class="main" aria-label="{u["nav"]}">
    <a href="./"{cur("index")}>{u["overview"]}</a>
    <a href="install.html"{cur("install")}>{u["install"]}</a>
    <a href="privacy.html"{cur("privacy")}>{u["privacy"]}</a>
    <a href="terms.html"{cur("terms")}>{u["terms"]}</a>
  </nav>
  <nav class="lang" aria-label="{u["lang"]}">
    {langs}
  </nav>
</div></header>
<main><div class="wrap">
{body.rstrip()}
</div></main>
<footer class="site"><div class="wrap">
  {u["footer"]}
  <a href="mailto:{EMAIL}">{EMAIL}</a> · <a href="{KOFI}" rel="noopener">{u["kofi"]}</a>
</div></footer>
</body>
</html>
"""


def main():
    pages = {l: {p.stem: parse(p) for p in sorted((CONTENT / l).glob("*.html"))} for l in LANGS if (CONTENT / l).is_dir()}
    slugs = {l: set(pages.get(l, {})) for l in LANGS}
    urls = []
    for lang, ps in pages.items():
        guides = sorted(((s, m) for s, (m, _) in ps.items() if "guide" in m), key=lambda x: int(x[1].get("order", 99)))
        for slug, (meta, body) in ps.items():
            out = SITE / lang / f"{slug}.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(render(lang, slug, meta, body, guides, slugs), encoding="utf-8")
            urls.append((lang, slug))
            print(out.relative_to(ROOT))
    # sitemap with hreflang alternates
    entries = []
    for lang, slug in urls:
        alts = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{page_url(l, slug)}"/>' for l in LANGS if slug in slugs[l])
        entries.append(f"  <url>\n    <loc>{page_url(lang, slug)}</loc>{alts}\n  </url>")
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(entries) + "\n</urlset>\n", encoding="utf-8")
    # No robots.txt: crawlers only read it at the domain root, which isn't ours.
    # Submit the sitemap in Search Console instead.
    print("site/sitemap.xml")


if __name__ == "__main__":
    main()
