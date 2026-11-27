#!/usr/bin/env python3
"""Checks the built site: every page in sitemap.xml loads, every relative
link/image resolves, and each page has the verification tag, a description,
a canonical link, a full hreflang set and the footer links.

Usage: tools/check_site.py [base_url]   (default http://127.0.0.1:8765/)
Start a server first: python3 -m http.server 8765 -d site --bind 127.0.0.1
"""
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765/"
LIVE = "https://development-lauti.github.io/lauti/"


def get(url):
    try:
        with urllib.request.urlopen(url) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""


def main():
    status, sm = get(BASE + "sitemap.xml")
    assert status == 200, "sitemap.xml missing"
    pages = [u.replace(LIVE, BASE) for u in re.findall(r"<loc>(.*?)</loc>", sm.decode())]
    problems, checked = [], set()
    for page in pages:
        status, body = get(page)
        if status != 200:
            problems.append(f"{page}: HTTP {status}")
            continue
        html = body.decode()
        for needle, what in [('name="google-site-verification"', "verification tag"),
                             ('name="description"', "description"), ('rel="canonical"', "canonical"),
                             ('hreflang="x-default"', "x-default"), ("ko-fi.com/development_lauti", "Ko-fi link"),
                             ("mailto:development.lauti@gmail.com", "email")]:
            if needle not in html:
                problems.append(f"{page}: no {what}")
        if len(re.findall(r'<link rel="alternate" hreflang="(?!x-default)', html)) != 4:
            problems.append(f"{page}: hreflang set incomplete")
        for ref in re.findall(r'(?:href|src)="([^"]+)"', html):
            if ref.startswith(("http", "mailto:", "#")):
                continue
            target = urllib.parse.urljoin(page, ref.split("#")[0])
            if target in checked:
                continue
            checked.add(target)
            if get(target)[0] != 200:
                problems.append(f"{page}: broken {ref}")
        for img in re.findall(r"<img [^>]*>", html):
            if "alt=" not in img:
                problems.append(f"{page}: image without alt")
    print(f"{len(pages)} pages, {len(checked)} local links/assets checked")
    for p in problems:
        print("PROBLEM", p)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
