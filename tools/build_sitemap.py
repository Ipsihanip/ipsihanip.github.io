#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""입시한입 통합 저장소 루트 sitemap.xml 생성기.

  python3 tools/build_sitemap.py

- 루트: `/`, `/transfer/`, `/graduate/`
- 섹션: `/jeongsi/sitemap.xml`, `/susi/sitemap.xml`, `/transfer/sitemap.xml`, `/graduate/sitemap.xml` 에 들어 있는 URL 전부(대학별 /u/ 페이지·허브 포함)
- `/stats/` 는 noindex·robots Disallow 대상이라 넣지 않는다.

정시·수시의 tools/build_u_pages.py 가 빌드 끝에 이 스크립트를 자동으로 부릅니다.
"""
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://ipsihanip.github.io"
TODAY = date.today().isoformat()

URL_BLOCK = re.compile(r"<url>\s*<loc>([^<]+)</loc>(?:\s*<lastmod>([^<]*)</lastmod>)?", re.S)


def read_section(name):
    path = os.path.join(ROOT, name, "sitemap.xml")
    if not os.path.exists(path):
        return []
    s = open(path, encoding="utf-8").read()
    out = []
    for loc, lastmod in URL_BLOCK.findall(s):
        out.append((loc.strip(), (lastmod or TODAY).strip()))
    return out


def main():
    urls = [
        (BASE + "/", TODAY, "1.0", "weekly"),
        (BASE + "/transfer/", TODAY, "0.6", "monthly"),
        (BASE + "/graduate/", TODAY, "0.6", "monthly"),
    ]
    seen = set(u[0] for u in urls)
    for sec in ("jeongsi", "susi", "transfer", "graduate"):
        for loc, lastmod in read_section(sec):
            if loc in seen:
                continue
            seen.add(loc)
            if loc.rstrip("/") == "%s/%s" % (BASE, sec) or loc.endswith("/%s/" % sec):
                pr, cf = "1.0", "daily"
            elif "/u/" in loc:
                pr, cf = "0.8", "weekly"
            elif ".pdf" in loc:
                continue
            else:
                pr, cf = "0.7", "weekly"
            urls.append((loc, lastmod, pr, cf))

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lastmod, pr, cf in urls:
        lines += ['  <url>',
                  '    <loc>%s</loc>' % loc,
                  '    <lastmod>%s</lastmod>' % lastmod,
                  '    <changefreq>%s</changefreq>' % cf,
                  '    <priority>%s</priority>' % pr,
                  '  </url>']
    lines.append('</urlset>')
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("[root sitemap.xml] urls: %d (jeongsi %d · susi %d · transfer %d · graduate %d · root/static %d)" % (
        len(urls), sum(1 for u in urls if "/jeongsi/" in u[0]), sum(1 for u in urls if "/susi/" in u[0]),
        sum(1 for u in urls if "/transfer/" in u[0]), sum(1 for u in urls if "/graduate/" in u[0]),
        sum(1 for u in urls if "/jeongsi/" not in u[0] and "/susi/" not in u[0] and "/transfer/" not in u[0] and "/graduate/" not in u[0])))


if __name__ == "__main__":
    main()
