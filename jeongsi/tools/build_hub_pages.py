#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""정시한입 정적 허브 페이지 생성기 (검색 노출용)

  python3 tools/build_hub_pages.py

생성 파일 (jeongsi/ 루트):
  - schedule.html      「2027 정시 원서접수 일정·마감 시간」 (universities.json → 정적 HTML)
  - score-{N}.html     「백분위 N으로 갈 수 있는 대학」 N=95,90,85,80,75,70 (cutoffs.json 70% 컷)
  - sitemap.xml        기존 u/ 페이지 목록은 tools/build_u_pages.py 가 관리하므로,
                       이 스크립트는 sitemap.xml 을 건드리지 않는다(루트 sitemap 은 tools/build_sitemap.py).

원칙:
  - 데이터(universities.json·cutoffs.json·depts.json)에 있는 사실만 쓴다. 지어내지 않는다.
  - 판정 로직·면책 문구는 사이트 index.html 의 bandOf/deptBand 와 같은 기준을 그대로 옮긴다.
  - 외형은 기존 사이트와 같은 톤(라이트 기본·다크 토글·18px 여백·미니멀 카드).
"""
import json
import os
import re
from datetime import date, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # .../jeongsi
BASE = "https://ipsihanip.github.io/jeongsi"
ORIGIN = "https://ipsihanip.github.io"
GA = "G-MZ5B4J0XHY"
SCORES = [95, 90, 85, 80, 75, 70]
TODAY = date.today().isoformat()
# 화면의 ‘자료 기준일’과 dateModified는 빌드한 날짜가 아니라 데이터 갱신일(universities.json의 updated)로 고정한다.
# 오늘 날짜(TODAY)는 D-day 계산에만 쓴다.
DATA_DATE = TODAY

DISCLAIMER = ("전년도 70% 컷(대입정보포털 ‘어디가’ 공시 · 최종등록자 기준)을 참고용으로 보여드립니다. "
              "학과·반영비율·변환표준점수·수능최저에 따라 결과가 달라지니, 최종 지원 전에는 반드시 "
              "대학 입학처 공식 모집요강을 확인하세요.")
DISCLAIMER_SHORT = "전년도 70% 컷(어디가 공시) 기준 참고용 · 최종 지원 전 대학 입학처 공식 모집요강을 확인하세요."

WD = ["월", "화", "수", "목", "금", "토", "일"]


def esc(s):
    return (str("" if s is None else s)
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def num(v):
    if v is None:
        return None
    if isinstance(v, str):
        return v
    if abs(v - round(v)) < 0.005:
        return str(int(round(v)))
    return ("%.2f" % v).rstrip("0").rstrip(".")


def load(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        return json.load(f)


def wd(m, d):
    return WD[date(2027, m, d).weekday()]


def ro(n):
    """'85로' / '90으로' — 숫자 읽기의 받침에 맞춘 조사 (0·1·3·6·7·8은 받침 있음)."""
    last = int(str(n)[-1])
    return "으로" if last in (0, 1, 3, 6, 7, 8) else "로"


# ───────────────────────────── 공통 셸(헤더·CSS) ─────────────────────────────
CSS = """
:root{
  --bg:#0B1226;--panel:#131C36;--panel2:#182444;--line:rgba(255,255,255,.08);--line2:rgba(255,255,255,.2);
  --text:#EEF3FF;--body:#C3D0E8;--muted:#94A5C4;--dim:#6C7EA0;
  --accent:#2B57E8;--gold:#FBBF24;--accent-soft:rgba(59,130,246,.16);--accent-line:rgba(126,166,255,.34);
  --btn-ink:#FFFFFF;--chip:rgba(255,255,255,.06);
  --cobalt:#1B45C0;--cobalt-deep:#12266B;--amber:#F59E0B;
  --ok:#4ade80;--ok-soft:rgba(74,222,128,.14);--ok-line:rgba(74,222,128,.42);
  --fit:#60A5FA;--fit-soft:rgba(96,165,250,.16);--fit-line:rgba(96,165,250,.46);
  --bold:#F59E0B;--bold-soft:rgba(245,158,11,.16);--bold-line:rgba(245,158,11,.46);
  --hard:#f87171;--hard-soft:rgba(248,113,113,.13);--hard-line:rgba(248,113,113,.4);
}
html[data-theme="light"]{
  --bg:#EFF6FF;--panel:#FFFFFF;--panel2:#FFFFFF;--line:rgba(15,23,42,.07);--line2:rgba(15,23,42,.16);
  --text:#0F172A;--body:#334155;--muted:#64748B;--dim:#94A3B8;--chip:rgba(15,23,42,.05);
  --accent:#1D4ED8;--gold:#B45309;--accent-soft:rgba(29,78,216,.08);--accent-line:rgba(29,78,216,.26);
  --btn-ink:#FFFFFF;
  --cobalt:#1D4ED8;--cobalt-deep:#1E40AF;--amber:#F59E0B;
  --ok:#15803D;--ok-soft:rgba(22,163,74,.10);--ok-line:rgba(22,163,74,.32);
  --fit:#1D4ED8;--fit-soft:rgba(29,78,216,.09);--fit-line:rgba(29,78,216,.30);
  --bold:#B45309;--bold-soft:rgba(245,158,11,.12);--bold-line:rgba(245,158,11,.36);
  --hard:#b91c1c;--hard-soft:rgba(220,38,38,.08);--hard-line:rgba(220,38,38,.30);
}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{
  background:var(--bg);
  color:var(--text);
  font-family:Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif;
  -webkit-font-smoothing:antialiased;line-height:1.64;word-break:keep-all;overflow-wrap:anywhere;
  padding-bottom:env(safe-area-inset-bottom, 0);
}
a{color:inherit}
.wrap{width:100%;max-width:960px;margin:0 auto;padding:0 18px}
header.top{position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--bg) 90%, transparent);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.top-in{display:flex;align-items:center;gap:8px;min-height:54px;padding-top:8px;padding-bottom:8px;flex-wrap:wrap}
.brand{display:inline-flex;align-items:center;gap:8px;text-decoration:none;font-weight:800;font-size:15px;letter-spacing:-.3px}
.brand svg{width:22px;height:22px;flex:0 0 auto}
.brand .brand-ic{width:28px;height:28px;flex:0 0 28px;border-radius:7px;display:block;object-fit:cover}
.brand small{display:block;font-size:10.5px;font-weight:600;color:var(--muted);letter-spacing:-.2px}
.nav{margin-left:auto;display:flex;align-items:center;gap:4px;flex-wrap:wrap}
.nav a{font-size:11.5px;font-weight:800;text-decoration:none;border:1px solid var(--line);border-radius:999px;padding:5px 9px;color:var(--muted);white-space:nowrap}
.nav a.on{color:var(--btn-ink);background:var(--accent);border-color:transparent}
.theme{background:none;border:1px solid var(--line);border-radius:999px;color:var(--muted);font:inherit;font-size:12px;font-weight:700;padding:5px 9px;cursor:pointer;line-height:1.4}
main{padding:18px 0 44px}
.crumb{font-size:11.5px;color:var(--dim);margin:2px 0 10px;display:flex;gap:6px;flex-wrap:wrap}
.crumb a{text-decoration:none;color:var(--muted)}
h1{font-size:24px;line-height:1.32;letter-spacing:-.8px;margin:0 0 8px;font-weight:800}
.sub{color:var(--muted);font-size:13px;margin:0 0 14px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:15px 15px;margin-bottom:12px}
.card h2{font-size:15.5px;margin:0 0 10px;letter-spacing:-.3px}
.card h3{font-size:13px;margin:14px 0 6px;letter-spacing:-.2px}
.note{font-size:11.5px;line-height:1.68;color:var(--dim);margin:9px 0 0}
.disc{border:1px dashed var(--line2);border-radius:12px;padding:11px 12px;font-size:11.5px;line-height:1.68;color:var(--muted);background:var(--chip);margin:0 0 12px}
.stat-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:0 0 12px}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:12px 13px;text-decoration:none;display:block}
.stat .k{display:block;font-size:11.5px;color:var(--muted);font-weight:700}
.stat .v{display:block;font-size:21px;font-weight:800;letter-spacing:-.5px;margin-top:2px;font-variant-numeric:tabular-nums}
.stat .v small{font-size:12px;font-weight:700;color:var(--muted);margin-left:2px}
.stat.warn{border-color:var(--hard-line);background:var(--hard-soft)}
.stat.warn .v{color:var(--hard)}
.badge{display:inline-flex;align-items:center;font-size:11px;font-weight:800;border-radius:999px;padding:3px 9px;border:1px solid var(--line2);color:var(--body);white-space:nowrap}
.badge.stable{color:var(--ok);border-color:var(--ok-line);background:var(--ok-soft)}
.badge.fit{color:var(--fit);border-color:var(--fit-line);background:var(--fit-soft)}
.badge.bold{color:var(--bold);border-color:var(--bold-line);background:var(--bold-soft)}
.badge.hard{color:var(--hard);border-color:var(--hard-line);background:var(--hard-soft)}
.badge.none{color:var(--muted);border-color:var(--line2);background:var(--chip)}
.hero-box{display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:var(--accent-soft);border:1px solid var(--accent-line);border-radius:14px;padding:12px 14px;margin:0 0 12px;font-size:13px;font-weight:700}
.hero-box b{font-size:17px;color:var(--accent)}
.tbl{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:0 -4px}
table{width:100%;border-collapse:collapse;font-size:12px;min-width:520px}
caption{caption-side:top;text-align:left;font-size:11px;color:var(--dim);padding:0 0 8px;line-height:1.55}
th,td{padding:8px 7px;border-bottom:1px solid var(--line);vertical-align:top;text-align:left}
th{font-size:11px;color:var(--dim);font-weight:700;background:var(--chip);white-space:nowrap}
td.n{font-variant-numeric:tabular-nums;white-space:nowrap}
td a{font-weight:800;text-decoration:none;color:var(--text)}
td a:hover{color:var(--accent)}
td.uni{white-space:nowrap}
td .sub2{display:block;font-size:10.5px;color:var(--dim);font-weight:600}
.rows{list-style:none;margin:0;padding:0;display:grid;gap:0}
.rows li{padding:9px 0;border-bottom:1px solid var(--line);font-size:12.5px}
.rows li:last-child{border-bottom:0}
.rows .name{font-weight:800}
.rows .meta{color:var(--muted);font-size:11.5px}
details.card summary{cursor:pointer;font-size:13.5px;font-weight:800;list-style:none;display:flex;align-items:center;gap:6px}
details.card summary::-webkit-details-marker{display:none}
details.card summary::before{content:"▸";font-size:11px;color:var(--accent);transition:transform .15s}
details.card[open] summary::before{transform:rotate(90deg)}
details.card[open] summary{margin-bottom:10px;padding-bottom:8px;border-bottom:1px dashed var(--line)}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 12px}
.chips a{text-decoration:none;font-size:12px;font-weight:800;border:1px solid var(--line);border-radius:999px;padding:7px 12px;color:var(--body);background:var(--panel)}
.chips a.on{color:var(--btn-ink);background:var(--accent);border-color:transparent}
.btn{display:inline-flex;align-items:center;gap:6px;text-decoration:none;font:inherit;font-size:13px;font-weight:800;border-radius:12px;padding:11px 15px;border:1px solid var(--line2);background:var(--panel2);color:var(--text)}
.btn.primary{background:var(--accent);border-color:transparent;color:var(--btn-ink)}
.btn.ghost{background:transparent}
.cta{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0 0}
.faq-item{padding:9px 0;border-top:1px dashed var(--line)}
.faq-item:first-of-type{border-top:0;padding-top:0}
.faq-q{font-size:13px;font-weight:800;margin:0 0 3px;letter-spacing:-.2px}
.faq-a{margin:0;font-size:12.5px;line-height:1.68;color:var(--body)}
.legend-row{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 8px}
.band-list{list-style:none;margin:0;padding:0;display:grid;gap:6px}
.band-list li{display:flex;gap:8px;align-items:flex-start;font-size:12px;color:var(--body)}
footer{border-top:1px solid var(--line);padding:16px 0 30px;font-size:11.5px;color:var(--dim);line-height:1.7}
footer a{color:var(--muted);text-decoration:none}
/* ── 모바일(좁은 화면): 단일 열 · 손가락 크기 터치 영역 ── */
@media (max-width: 700px){
  .wrap{padding:0 18px}
  .nav a{font-size:11px;padding:6px 8px}
  .stat .v{font-size:19px}
  td a{display:inline-block;padding:3px 0}
  .btn{font-size:12.5px;padding:10px 13px}
}
/* ── PC(넓은 화면): 여유 있는 여백 · 다단 요약 ── */
@media (min-width: 900px){
  .wrap{max-width:1040px;padding:0 28px}
  h1{font-size:32px}
  .sub{font-size:14px}
  .card{padding:20px 22px;margin-bottom:14px}
  .card h2{font-size:17px}
  .stat-grid{grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
  .stat .v{font-size:24px}
  table{font-size:12.5px;min-width:0}
  .two-col{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px;align-items:start}
  .two-col > .card{margin-bottom:0}
  .col-gap{margin-bottom:14px}
}
@media (prefers-reduced-motion: reduce){*{transition:none !important}}
/* 기능·접근성 보강(건너뛰기 · 포커스 · 구역 이동 · 맨 위로) */
.skip{position:absolute;left:-9999px;top:12px;z-index:60;background:var(--panel);border:1px solid var(--line2);padding:10px 14px;border-radius:12px;font-size:13px;font-weight:700;color:var(--text)}
.skip:focus{left:12px}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
main [id]{scroll-margin-top:66px}
.to-top{position:fixed;right:16px;bottom:18px;z-index:35;display:none;align-items:center;gap:4px;font:inherit;font-size:11.5px;font-weight:800;color:var(--text);background:var(--panel);border:1px solid var(--line2);border-radius:999px;padding:8px 12px;cursor:pointer;box-shadow:0 6px 18px rgba(0,0,0,.25)}
.to-top.show{display:inline-flex}

/* ═════════════════════════════════════════════
   07. 다이내믹 코발트 테마 레이어 (2026-12-29) — 생성 페이지 공용
   풀블리드 코발트 히어로 #1D4ED8 · 화이트 시트 · 컬러 소형 태그 · 앰버 포인트
   ═════════════════════════════════════════════ */
html{-webkit-text-size-adjust:100%}
body{background:var(--bg);background-image:none;background-attachment:scroll;color:var(--text)}
/* 헤더 — 코발트 바 (흰 링 학사모 아이콘) */
header.top{background:var(--cobalt-deep);backdrop-filter:none;-webkit-backdrop-filter:none;border-bottom:1px solid rgba(255,255,255,.10);color:#fff}
header.top .brand{color:#fff}
header.top .brand small{color:rgba(255,255,255,.78)}
header.top .brand .brand-ic{box-shadow:0 0 0 2px rgba(255,255,255,.92), 0 2px 8px rgba(6,18,60,.28)}
header.top .nav a{color:rgba(255,255,255,.9);border-color:rgba(255,255,255,.24);background:rgba(255,255,255,.10);font-weight:800}
header.top .nav a:hover{background:rgba(255,255,255,.2);color:#fff}
header.top .nav a.on{background:#fff;color:var(--cobalt);border-color:transparent}
header.top .theme{color:#fff;border-color:rgba(255,255,255,.28);background:rgba(255,255,255,.12)}
/* 풀블리드 코발트 히어로 (wrap 안에서도 화면 끝까지 번지도록) */
html,body{overflow-x:clip}
.hero-band{position:relative;z-index:0;color:#fff;padding:16px 0 30px;margin:0 0 18px}
.hero-band::before{content:"";position:absolute;z-index:-2;top:0;bottom:0;left:50%;width:100vw;transform:translateX(-50%);background:linear-gradient(180deg,var(--cobalt-deep) 0%,var(--cobalt) 100%)}
.hero-band::after{content:"";position:absolute;z-index:-1;bottom:-1px;left:50%;width:100vw;height:22px;transform:translateX(-50%);background:var(--bg);border-radius:22px 22px 0 0;pointer-events:none}
.hero-band .crumb{color:rgba(255,255,255,.78);margin-top:0}
.hero-band .crumb a{color:#fff}
.hero-band .crumb span{color:rgba(255,255,255,.82)}
.hero-band h1{color:#fff}
.hero-band .sub{color:rgba(255,255,255,.88)}
.hero-band .sub b{color:#fff}
.hero-band .note{color:rgba(255,255,255,.78)}
.hero-band .note b{color:#fff}
.hero-band .badge,html[data-theme="light"] .hero-band .badges .badge:not(.ga):not(.na):not(.da){background:rgba(255,255,255,.14);border-color:rgba(255,255,255,.26);color:#fff;border-radius:999px;font-weight:800}
.hero-band .badges .badge.ga,html[data-theme="light"] .hero-band .badges .badge.ga{background:#F59E0B;border-color:transparent;color:#fff}
.hero-band .badges .badge.na,html[data-theme="light"] .hero-band .badges .badge.na{background:#3B82F6;border-color:transparent;color:#fff}
.hero-band .badges .badge.da,html[data-theme="light"] .hero-band .badges .badge.da{background:#EC4899;border-color:transparent;color:#fff}
.hero-band .chips a{background:rgba(255,255,255,.14);border-color:rgba(255,255,255,.24);color:#fff}
.hero-band .chips a:hover{background:rgba(255,255,255,.26);border-color:rgba(255,255,255,.42);color:#fff}
.hero-band .hero-box{background:rgba(255,255,255,.14);border-color:rgba(255,255,255,.26);color:#fff}
.hero-band .hero-box b{color:#fff}
.hero-band .stat{background:rgba(255,255,255,.14);border-color:rgba(255,255,255,.24);color:rgba(255,255,255,.9)}
.hero-band .stat .k{color:rgba(255,255,255,.8)}
.hero-band .stat .v{color:#fff}
.hero-band .hero-box b{color:#FDE68A}
/* 시트 위 카드 · 배지 · 버튼 */
.card{background:var(--panel);border:1px solid var(--line);border-radius:18px;box-shadow:0 1px 2px rgba(15,23,42,.04), 0 8px 22px rgba(29,78,216,.05)}
.badge{border-radius:999px;font-weight:800}
.badge.ga{background:#F59E0B;border-color:transparent;color:#fff}
.badge.na{background:#3B82F6;border-color:transparent;color:#fff}
.badge.da{background:#EC4899;border-color:transparent;color:#fff}
.btn.primary{background:var(--cobalt);border-color:transparent;color:#fff;box-shadow:0 8px 18px rgba(29,78,216,.22)}
.btn.ghost{background:var(--panel);border-color:var(--line2);color:var(--text)}
.chips a{background:var(--panel);border-color:var(--line);color:var(--body)}
.chips a:hover{color:var(--cobalt);border-color:var(--accent-line)}
.chips a.on{color:#fff;background:var(--cobalt);border-color:transparent}
td a:hover{color:var(--cobalt)}
.stat .v{color:var(--text)}
.stat{background:var(--panel);border-color:var(--line);border-radius:16px;box-shadow:0 1px 2px rgba(15,23,42,.04), 0 8px 22px rgba(29,78,216,.05)}
.stat.warn{border-color:rgba(245,158,11,.38);background:rgba(245,158,11,.10)}
.stat.warn .v{color:#B45309}
html[data-theme="dark"] .stat.warn .v{color:#FBBF24}
.to-top{background:var(--panel);border-color:var(--line2);color:var(--cobalt);box-shadow:0 6px 18px rgba(29,78,216,.16)}
.disc,.empty{background:var(--panel);border-color:var(--line2)}
footer{border-top-color:var(--line)}
:focus-visible{outline-color:var(--cobalt)}
/* ═════════════════════════════════════════════
   모바일 하단 탭바 · 상단 섹션 전환 숨김 (2026-12-29)
   정시·수시 허브와 동일한 4칸 하단 탭바(정시 | 수시 | 편입 | 대학원) · 좌측 상단 로고는 홈(/)
   ═════════════════════════════════════════════ */
.m-nav{display:none}
@media (max-width:700px){
  header.top .nav{display:none}
  header.top .theme{margin-left:auto}
  .m-nav{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:40;background:rgba(255,255,255,.95);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-top:1px solid var(--line);box-shadow:0 -6px 20px rgba(15,23,42,.06);padding:6px 8px calc(6px + env(safe-area-inset-bottom, 0px));gap:4px}
  html[data-theme="dark"] .m-nav{background:rgba(15,23,42,.95);box-shadow:0 -6px 20px rgba(0,0,0,.35)}
  .m-nav a{flex:1 1 0;text-align:center;text-decoration:none;font-size:11px;font-weight:800;color:var(--muted);padding:8px 2px;border-radius:12px;line-height:1.2}
  .m-nav a.is-on{color:#fff;background:var(--cobalt)}
  html[data-theme="dark"] .m-nav a.is-on{background:#2B57E8}
  body{padding-bottom:calc(62px + env(safe-area-inset-bottom, 0px))}
  .to-top{bottom:calc(64px + env(safe-area-inset-bottom, 0px))}
  .toast{bottom:calc(74px + env(safe-area-inset-bottom, 0px))}
}

"""


def shell(title, desc, path, body, jsonlds, og_title=None, og_desc=None, counsel=False):
    url = "%s/%s" % (BASE, path)
    ogt = og_title or title.split(" | ")[0]
    ogd = og_desc or (desc[:110] + ("…" if len(desc) > 110 else ""))
    ogimg = BASE + "/og/og-jeongsi.png"
    ld = "".join('<script type="application/ld+json">%s</script>\n' % json.dumps(x, ensure_ascii=False)
                 for x in jsonlds if x)
    counsel_css = '\n<link rel="stylesheet" href="/ai-counsel.css" />' if counsel else ""
    counsel_js = '\n<script src="/search.js" defer></script>\n<script src="/ai-counsel.js" defer></script>' if counsel else ""
    return """<!DOCTYPE html>
<html lang="ko" data-theme="light">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<script src="/theme.js"></script>
<title>{title}</title>
<meta name="description" content="{desc}" />
<meta name="theme-color" content="#1D4ED8" id="meta-theme" data-theme-light="#1D4ED8" data-theme-dark="#12266B" />
<link rel="canonical" href="{url}" />
<meta name="robots" content="index,follow,max-image-preview:large" />
<meta property="og:type" content="article" />
<meta property="og:title" content="{ogt}" />
<meta property="og:description" content="{ogd}" />
<meta property="og:url" content="{url}" />
<meta property="og:site_name" content="정시한입" />
<meta property="og:locale" content="ko_KR" />
<meta property="og:image" content="{ogimg}" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="{ogt}" />
<meta name="twitter:description" content="{ogd}" />
<meta name="twitter:image" content="{ogimg}" />
<link rel="icon" href="/favicon.ico" sizes="any" />
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png" />
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png" />
<link rel="manifest" href="/manifest.webmanifest" />
<meta name="apple-mobile-web-app-title" content="입시한입" />
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin />
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" />{counsel_css}
<style>{css}</style>
{ld}<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{ga}');
</script>
</head>
<body>
<a class="skip" href="#main">본문 바로가기</a>
<header class="top">
  <div class="wrap top-in">
    <a class="brand" href="/" aria-label="입시한입 홈으로 이동">
      <img class="brand-ic" src="/icons/icon-192.png" alt="" aria-hidden="true" width="28" height="28" />
      <span>정시한입<small>대학별 2027 정시모집요강</small></span>
    </a>
    <nav class="nav" aria-label="입시 시기 전환">
      <a class="on" href="/jeongsi/">정시</a>
      <a href="/susi/">수시</a>
      <a href="/transfer/">편입</a>
      <a href="/graduate/">대학원</a>
    </nav>
    <button type="button" class="theme" id="theme-btn" aria-label="라이트/다크 테마 전환" title="라이트/다크 테마 전환">🌙</button>
  </div>
</header>
<main class="wrap" id="main">
{body}
</main>
<footer class="wrap">
  <p>정시한입(@jeongsihanip) · 2027 정시모집요강 정적 안내 페이지 · 기준일 {today}</p>
  <p>자료 출처: 대입정보포털 ‘어디가’(KCUE) 전년도 결과공개, 각 대학 입학처 2027 정시모집요강 공지. 본 사이트는 대학 공식 사이트가 아니며, 대학 로고·요강 PDF를 복제하지 않고 원문 링크로만 안내합니다.</p>
  <p><a href="/jeongsi/">정시한입 홈</a> · <a href="/jeongsi/schedule.html">원서접수 일정</a> · <a href="/jeongsi/score-85.html">백분위별 갈 수 있는 대학</a> · <a href="/">입시한입 홈</a> · <a href="https://www.youtube.com/@jeongsihanip">@jeongsihanip 유튜브</a></p>
</footer>
<div class="toast" id="toast" aria-live="polite"></div>
<script>
(function () {{
  // 테마는 공통 /theme.js(ipsihanip_theme)가 <head>에서 적용하고 #theme-btn.theme 클릭을 처리한다.
  var b = document.createElement("button");
  b.type = "button"; b.className = "to-top"; b.setAttribute("aria-label", "페이지 맨 위로"); b.textContent = "↑ 맨 위로";
  document.body.appendChild(b);
  b.addEventListener("click", function () {{ window.scrollTo({{ top: 0, behavior: "smooth" }}); }});
  window.addEventListener("scroll", function () {{ b.classList.toggle("show", (window.pageYOffset || 0) > 700); }}, {{ passive: true }});
}})();
</script>
<nav class="m-nav" aria-label="빠른 이동">
  <a class="is-on" href="/jeongsi/" aria-current="page">정시</a>
  <a href="/susi/">수시</a>
  <a href="/transfer/">편입</a>
  <a href="/graduate/">대학원</a>
</nav>{counsel_js}
</body>
</html>
""".format(title=esc(title), desc=esc(desc), url=url, ogt=esc(ogt), ogd=esc(ogd), ogimg=ogimg,
           css=CSS, ld=ld, ga=GA, body=body, today=DATA_DATE, counsel_css=counsel_css, counsel_js=counsel_js)


# ───────────────────────────── 원서접수 일정 파서 ─────────────────────────────
DATE_RE = re.compile(r"(\d{1,2})\.\s*(\d{1,2})\.\s*(?:\([^)]*\))?\s*(?:(\d{1,2}:\d{2}))?")


def parse_schedule(s):
    """'2027. 1. 4.(월) 10:00 ~ 1. 7.(목) 18:00 · ...' → ((m,d,time), (m,d,time)) 또는 None."""
    if not s:
        return None
    head = re.split(r"\s*·\s*", s)[0].replace("원서", "").strip()
    head = re.sub(r"^2027\.\s*", "", head)
    m = DATE_RE.findall(head)
    if len(m) < 2:
        return None
    st, en = m[0], m[1]
    return ((int(st[0]), int(st[1]), st[2] or None), (int(en[0]), int(en[1]), en[2] or None))


def short_range(s, e):
    """표(table)용 짧은 표기: '1.4(월) 10:00 ~ 1.7(목) 18:00'"""
    def one(d):
        return "1.%d(%s)%s" % (d[1], wd(1, d[1]), (" " + d[2]) if d[2] else "")
    return one(s) + " ~ " + one(e)


# ───────────────────────────── 1) 원서접수 일정 허브 ─────────────────────────────
def build_schedule(unis):
    rows = []
    for u in unis:
        ps = parse_schedule(u.get("schedule"))
        rows.append((u, ps))

    started = [(u, ps) for u, ps in rows if ps]
    missing = [u for u, ps in rows if not ps]
    start4 = [(u, ps) for u, ps in started if ps[0][:2] == (1, 4)]
    start5 = [(u, ps) for u, ps in started if ps[0][:2] == (1, 5)]
    end6 = [(u, ps) for u, ps in started if ps[1][:2] == (1, 6)]
    end7 = [(u, ps) for u, ps in started if ps[1][:2] == (1, 7)]
    no_time = [u for u, ps in started if not ps[1][2]]
    time_counts = {}
    for u, ps in started:
        t = ps[1][2]
        if t:
            time_counts[t] = time_counts.get(t, 0) + 1

    def sort_key(item):
        u, ps = item
        e = ps[1]
        return (e[0], e[1], e[2] or "99:99", u["name"])

    start4.sort(key=sort_key)
    start5.sort(key=sort_key)
    end6.sort(key=sort_key)
    end7.sort(key=sort_key)

    days_left = (date(2027, 1, 4) - date.today()).days
    dday = ("D-%d" % days_left) if days_left > 0 else ("D+%d" % (-days_left) if days_left < 0 else "D-DAY")
    # 1/4 시작 178곳 안에 1/6 마감 6곳이 포함되므로 제목과 실제 건수를 맞춘다.
    n_start4_end7 = sum(1 for u, ps in start4 if ps[1][:2] == (1, 7))
    n_start4_end6 = sum(1 for u, ps in start4 if ps[1][:2] == (1, 6))

    def uni_link(u):
        return '<a href="/jeongsi/u/%s.html">%s</a>' % (esc(u["id"]), esc(u["name"]))

    def sched_table(items, caption):
        trs = []
        for u, ps in items:
            end = ps[1]
            end_txt = ("1.%d(%s) %s" % (end[1], wd(1, end[1]), end[2])) if end[2] else ("1.%d(%s) 시각 미표기" % (end[1], wd(1, end[1])))
            grp = "·".join(u.get("group") or [])
            trs.append(
                '<tr><td class="uni">%s<span class="sub2">%s</span></td>'
                '<td class="n">%s</td>'
                '<td class="n">%s</td>'
                '<td class="n">%s</td>'
                '<td class="n"><a href="/jeongsi/u/%s.html" aria-label="%s 모집요강">모집요강</a></td></tr>'
                % (uni_link(u), esc(u.get("region") or ""),
                   esc(grp) if grp else "-",
                   esc(short_range(ps[0], ps[1])),
                   esc(end_txt),
                   esc(u["id"]), esc(u["name"]))
            )
        return ('<div class="tbl"><table><caption>%s</caption>'
                '<thead><tr><th>대학</th><th>모집군</th><th>원서접수 기간(시작 ~ 마감)</th><th>마감</th><th></th></tr></thead>'
                '<tbody>%s</tbody></table></div>') % (caption, "".join(trs))

    # 1/6 마감 6곳 강조 카드
    end6_items = []
    for u, ps in end6:
        end6_items.append(
            '<li><span class="name">%s</span> <span class="meta">· 1.%d(%s) %s 마감 · %s</span></li>'
            % (uni_link(u), ps[1][1], wd(1, ps[1][1]), esc(ps[1][2] or "시각 미표기"),
               esc("·".join(u.get("group") or []) or "-")))
    end6_html = '<ul class="rows">' + "".join(end6_items) + "</ul>"

    # 마감 시각별 통계 문장
    tc_bits = []
    for t, n in sorted(time_counts.items(), key=lambda kv: (-kv[1], kv[0])):
        tc_bits.append("%s %d곳" % (t, n))
    tc_text = ", ".join(tc_bits) if tc_bits else "0곳"

    not_run = [u for u in missing if "미실시" in (u.get("schedule") or "")]
    missing = [u for u in missing if u not in not_run]
    missing_html = '<ul class="rows">' + "".join(
        '<li>%s <span class="meta">· %s</span></li>' % (uni_link(u), esc(u.get("region") or "")) for u in missing
    ) + "</ul>"
    not_run_html = '<ul class="rows">' + "".join(
        '<li>%s <span class="meta">· %s</span></li>' % (uni_link(u), esc(u.get("schedule") or "")) for u in not_run
    ) + "</ul>"

    notime_html = '<ul class="rows">' + "".join(
        '<li>%s <span class="meta">· 원서접수 %s · 마감 시각은 대학 입학처 요강에서 확인</span></li>'
        % (uni_link(u), esc(short_range(ps[0], ps[1]))) for u, ps in started if not ps[1][2]
    ) + "</ul>"

    # FAQ (데이터에서 계산한 사실만)
    snu = next(((u, ps) for u, ps in started if u["id"] == "snu"), None)
    snu_txt = ""
    if snu:
        ps = snu[1]
        snu_txt = ("서울대학교 2027학년도 정시 원서접수는 2027년 1월 %d일(%s) %s부터 1월 %d일(%s) %s까지입니다. "
                   "(2027 정시모집요강 기준)" % (ps[0][1], wd(1, ps[0][1]), ps[0][2], ps[1][1], wd(1, ps[1][1]), ps[1][2]))
    end6_names = ", ".join("%s(%s)" % (u["name"], ps[1][2] or "시각 미표기") for u, ps in end6)
    faqs = [
        ("2027 정시 원서접수 기간은 언제인가요?",
         "2027학년도 정시모집 원서접수는 1월 4일(월)에 시작하는 대학이 %d곳(이 중 %d곳은 1월 6일(수) 먼저 마감, %d곳은 1월 7일(목) 마감)이고, 1월 5일(화)에 시작하는 대학이 %d곳입니다. "
         "전체 1월 7일(목) 마감은 %d곳입니다. 대학별 정확한 시작 시각과 마감 시각은 지원 대학 입학처 모집요강에서 확인하세요."
         % (len(start4), len(end6), n_start4_end7, len(start5), len(end7))),
        ("2027 정시 원서접수 마감일은 언제인가요?",
         "%d곳이 2027년 1월 7일(목)에 마감합니다. 1월 6일(수)에 먼저 마감하는 대학도 %d곳 있습니다 — %s."
         % (len(end7), len(end6), end6_names)),
        ("서울대 정시 원서접수 마감 시간은?",
         snu_txt or "데이터에 서울대 원서접수 일정이 없습니다. 서울대 입학처 모집요강을 확인하세요."),
        ("원서접수 마감 시각은 대학마다 다른가요?",
         "네. 마감 시각이 공개된 대학은 %s 등으로 다르며, %d곳은 마감 시각이 ‘대학별 상이’로만 표기되어 있습니다. "
         "마감은 반드시 지원 대학 입학처 2027 정시 모집요강의 시각을 확인하세요." % (tc_text, len(no_time))),
        ("원서접수 일정은 어디에서 확인할 수 있나요?",
         "이 페이지 표에서 각 대학 이름을 누르면 대학별 정시 모집요강 페이지로 이동해 원서접수 일정·모집인원·입학처 공지·모집요강 PDF 원문 링크를 "
         "확인할 수 있습니다. 최종 일정은 각 대학 입학처의 2027학년도 정시 모집요강이 기준입니다."),
    ]
    faq_html = "".join(
        '<div class="faq-item"><h3 class="faq-q">Q. %s</h3><p class="faq-a">%s</p></div>' % (esc(q), esc(a))
        for q, a in faqs)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                             for q, a in faqs]}

    item_list = {"@context": "https://schema.org", "@type": "ItemList",
                 "name": "2027학년도 정시 원서접수 일정 대학별 목록",
                 "numberOfItems": len(started),
                 "itemListElement": [
                     {"@type": "ListItem", "position": i + 1, "name": u["name"],
                      "url": "%s/u/%s.html" % (BASE, u["id"])}
                     for i, (u, ps) in enumerate(end7 + end6 + [x for x in started if x not in end7 and x not in end6])]}

    web_ld = {"@context": "https://schema.org", "@type": "WebPage",
              "name": "2027 정시 원서접수 일정·마감 시간", "url": BASE + "/schedule.html",
              "description": "2027학년도 정시모집 원서접수 시작일·마감일·마감 시각을 %d개 대학 기준으로 정리한 표." % len(unis),
              "inLanguage": "ko", "dateModified": DATA_DATE,
              "isPartOf": {"@type": "WebSite", "name": "정시한입", "url": BASE + "/"}}
    crumb_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "입시한입", "item": ORIGIN + "/"},
        {"@type": "ListItem", "position": 2, "name": "정시한입", "item": BASE + "/"},
        {"@type": "ListItem", "position": 3, "name": "2027 정시 원서접수 일정·마감 시간", "item": BASE + "/schedule.html"},
    ]}

    body = """
  <div class="hero-band">
  <p class="crumb"><a href="/">입시한입</a> <span>›</span> <a href="/jeongsi/">정시한입</a> <span>›</span> <span>2027 정시 원서접수 일정</span></p>
  <h1>2027 정시 원서접수 일정·마감 시간</h1>
  <p class="sub">{nuniv}개 대학 2027 정시모집요강 정리 기준 · 1월 4일(월) 시작 {n_start4}곳 중 {n_start4_end7}곳은 1월 7일(목), {n_start4_end6}곳은 1월 6일(수) 마감</p>

  <div class="hero-box" id="dday-box" data-start="2027-01-04T09:00:00+09:00" data-end="2027-01-07T23:59:00+09:00"><span id="dday-status">⏰ 2027 정시 원서접수</span> <b>2027.1.4(월) ~ 1.7(목)</b> · 자료 기준일 {today} · <span id="dday-text"><b>{dday}</b></span></div>
  <p class="note" style="margin:0 0 10px">자료 기준: 2027학년도 정시모집요강·각 대학 입학처 원서접수 공지(자료 기준일 {today}) · D-day는 지금 보고 있는 날짜(오늘)를 기준으로 자동 계산됩니다.</p>
  </div>

  <nav class="chips" aria-label="이 페이지 구역 바로가기">
    <a href="#end6">1.6(수) 마감 {n_end6}곳</a>
    <a href="#start4">1.4(월) 시작 {n_start4}곳</a>
    <a href="#start5">1.5(화) 시작 {n_start5}곳</a>
    <a href="#notime">마감 시각 상이 {n_notime}곳</a>
    <a href="#missing">일정 미표기 {n_missing}곳</a>
    <a href="#faq">FAQ</a>
  </nav>

  <div class="stat-grid">
    <div class="stat"><span class="k">1.4(월) 시작</span><span class="v">{n_start4}<small>곳</small></span></div>
    <div class="stat"><span class="k">1.5(화) 시작</span><span class="v">{n_start5}<small>곳</small></span></div>
    <div class="stat warn"><span class="k">⚠️ 1.6(수) 마감</span><span class="v">{n_end6}<small>곳</small></span></div>
    <div class="stat"><span class="k">1.7(목) 마감</span><span class="v">{n_end7}<small>곳</small></span></div>
  </div>

  <section class="card" id="end6">
    <h2>⚠️ 1월 6일(수)에 먼저 마감하는 {n_end6}곳</h2>
    {end6_html}
    <p class="note">이 {n_end6}곳은 다른 대학보다 하루 먼저 마감합니다. 마감 시각은 대학마다 다르니 꼭 확인하세요.</p>
  </section>

  <section class="card" id="start4">
    <h2>1월 4일(월) 시작 대학 {n_start4}곳</h2>
    <p class="note" style="margin:0 0 8px">이 중 <b>{n_start4_end7}곳</b>은 1월 7일(목) 마감, <b>{n_start4_end6}곳</b>은 1월 6일(수)에 먼저 마감합니다(표는 마감이 빠른 순).</p>
    {tbl_start4}
    <p class="note">마감 시각이 ‘시각 미표기’인 대학은 모집요강에 마감 시각이 ‘대학별 상이’로만 안내된 곳입니다. 입학처 요강에서 확인하세요.</p>
  </section>

  <section class="card" id="start5">
    <h2>1월 5일(화) 시작 대학 {n_start5}곳</h2>
    {tbl_start5}
  </section>

  <details class="card" id="notime">
    <summary>마감 시각이 대학별로 다른 곳 ({n_notime}곳) 보기</summary>
    {notime_html}
  </details>

  <details class="card" id="missing">
    <summary>원서접수 일정이 표기되지 않은 대학 ({n_missing}곳) 보기</summary>
    {missing_html}
    <p class="note">공개 데이터에 원서접수 일정이 표기되지 않은 대학입니다. 각 대학 입학처 모집요강에서 확인하세요.</p>
  </details>

  <details class="card" id="notrun">
    <summary>정시모집을 실시하지 않는 대학 ({n_notrun}곳) 보기</summary>
    {not_run_html}
    <p class="note">수시로만 선발하는 대학입니다. 수시 미충원 이월·추가모집 여부는 각 대학 입학처 공지를 확인하세요.</p>
  </details>

  <section class="card" id="faq">
    <h2>자주 묻는 질문 (FAQ)</h2>
    {faq_html}
  </section>

  <section class="card">
    <h2>함께 보면 좋은 페이지</h2>
    <div class="cta">
      <a class="btn primary" href="/jeongsi/score-85.html">🎯 백분위 85로 갈 수 있는 대학</a>
      <a class="btn ghost" href="/jeongsi/">전체 {nuniv}개 대학 정시모집요강</a>
      <a class="btn ghost" href="/susi/">수시한입 (2027 수시모집요강)</a>
    </div>
    <p class="note">내 백분위를 넣으면 대학별 안정·적정·소신을 바로 계산해 주는 계산기는 <a href="/jeongsi/">정시한입 메인</a>에 있습니다.</p>
  </section>

  <p class="disc">{disc}</p>
  <script>
  (function () {{
    var box = document.getElementById("dday-box");
    if (!box) return;
    var start = new Date(box.getAttribute("data-start"));
    var end = new Date(box.getAttribute("data-end"));
    var now = new Date(), DAY = 86400000;
    var st = document.getElementById("dday-status"), tx = document.getElementById("dday-text");
    function kst(d) {{ return new Intl.DateTimeFormat("ko-KR", {{ timeZone: "Asia/Seoul", month: "long", day: "numeric" }}).format(d); }}
    if (now < start) {{
      st.textContent = "⏰ 2027 정시 원서접수 · 접수 시작 전";
      tx.innerHTML = "오늘(" + kst(now) + ") 기준 · 접수 시작까지 <b>D-" + Math.ceil((start - now) / DAY) + "</b>";
    }} else if (now <= end) {{
      st.textContent = "⏰ 2027 정시 원서접수 · 접수 기간";
      tx.innerHTML = "오늘(" + kst(now) + ") 기준 · <b>1.7(목) 마감</b> (대학별 마감 시각은 아래 표 참조)";
    }} else {{
      st.textContent = "⏰ 2027 정시 원서접수 · 마감";
      tx.innerHTML = "오늘(" + kst(now) + ") 기준 · 2027 정시 원서접수가 마감되었습니다";
    }}
  }})();
  </script>
""".format(today=DATA_DATE, dday=dday, n_start4=len(start4), n_start5=len(start5), n_end6=len(end6), n_end7=len(end7),
           n_start4_end7=n_start4_end7, n_start4_end6=n_start4_end6, nuniv=len(unis),
           end6_html=end6_html, tbl_start4=sched_table(start4, "1월 4일(월) 시작 대학 %d곳 — 마감이 빠른 순 정렬 (1.6 마감 %d곳 · 1.7 마감 %d곳)" % (len(start4), n_start4_end6, n_start4_end7)),
           tbl_start5=sched_table(start5, "1월 5일(화) 시작 대학"),
           notime_html=notime_html, n_notime=len(no_time), missing_html=missing_html, n_missing=len(missing), not_run_html=not_run_html, n_notrun=len(not_run),
           faq_html=faq_html, disc=esc(DISCLAIMER))

    title = "2027 정시 원서접수 일정·마감 시간 총정리 (1월 4일~7일) | 정시한입"
    desc = ("2027학년도 정시모집 원서접수는 %d곳이 1월 4일(월)에 시작합니다 — 이 중 %d곳은 1월 7일(목), %d곳은 1월 6일(수) 마감합니다. "
            "1월 6일(수) 먼저 마감하는 %d곳과 대학별 마감 시각을 표로 정리했습니다."
            % (len(start4), n_start4_end7, n_start4_end6, len(end6)))
    html = shell(title, desc, "schedule.html", body, [web_ld, crumb_ld, faq_ld, item_list], counsel=True)
    with open(os.path.join(ROOT, "schedule.html"), "w", encoding="utf-8") as f:
        f.write(html)
    return len(started), len(missing)


# ───────────────────────────── 2) 백분위 N 페이지 ─────────────────────────────
def dept_rep_cut(rows_j):
    """index.html deptRep 와 같은 기준: 일반전형 중 가장 높은 컷, 없으면 특별전형 컷."""
    best = None
    anyv = None
    for r in rows_j or []:
        for t in (r[2] or []):
            if len(t) < 4 or t[3] is None:
                continue
            if len(t) > 1 and t[1]:
                if anyv is None or t[3] > anyv:
                    anyv = t[3]
            else:
                if best is None or t[3] > best:
                    best = t[3]
    return best if best is not None else anyv


def band_of(p, c):
    if p >= c["p80"]:
        return "안정"
    if p >= c["median"]:
        return "적정"
    if p >= c["min"]:
        return "소신"
    return "어려움"


BAND_CLASS = {"안정": "stable", "적정": "fit", "소신": "bold", "어려움": "hard"}


def build_score(N, unis, cuts, depts):
    by_id = {u["id"]: u for u in unis}
    bands = {"안정": [], "적정": [], "소신": [], "어려움": [], "미공개": []}
    dept_cache = {}
    for u in unis:
        c = (cuts.get(u["id"]) or {}).get("pct70")
        if not c or c.get("median") is None:
            bands["미공개"].append(u)
            continue
        b = band_of(N, c)
        rows_j = ((depts.get(u["id"]) or {}).get("j")) or []
        tot = 0
        ok = 0
        for r in rows_j:
            rep = dept_rep_cut([r])
            if rep is None:
                continue
            tot += 1
            if rep <= N:
                ok += 1
        dept_cache[u["id"]] = (ok, tot, len(rows_j))
        bands[b].append((u, c))

    for k in ("안정", "적정", "소신", "어려움"):
        bands[k].sort(key=lambda it: (-(it[1].get("median") or 0), it[0]["name"]))

    def nv(v):
        return num(v) if v is not None else "-"

    def band_table(items, band):
        if not items:
            return '<p class="note">이 구간에 해당하는 대학이 없습니다.</p>'
        trs = []
        for u, c in items:
            ok, tot, dn = dept_cache.get(u["id"], (0, 0, 0))
            grp = "·".join(u.get("group") or []) or "-"
            rng = ("%s~%s" % (nv(c.get("min")), nv(c.get("max")))) if c.get("min") is not None else "-"
            trs.append(
                '<tr><td class="uni"><a href="/jeongsi/u/%s.html">%s</a><span class="sub2">%s</span></td>'
                '<td class="n">%s</td><td class="n">%s</td><td class="n">%s</td><td class="n">%s</td><td class="n">%s</td>'
                '<td class="n">%s</td></tr>'
                % (esc(u["id"]), esc(u["name"]), esc(u.get("region") or ""),
                   esc(grp), nv(c.get("median")), nv(c.get("p80")),
                   rng, str(dn),
                   ("%d/%d" % (ok, tot)) if tot else "-"))
        return ('<div class="tbl"><table><caption>%s — %d곳 · 2026학년도 정시 70%% 컷(대학 단위) 기준</caption>'
                '<thead><tr><th>대학</th><th>지역</th><th>70%% 컷 중위</th><th>상위 20%% 컷</th><th>공개 범위</th>'
                '<th>모집군</th><th>학과 수</th><th>70%% 컷 ≤ %d 학과</th></tr></thead><tbody>%s</tbody></table></div>'
                % (esc(band), len(items), N, "".join(trs)))

    total_n = sum(len(bands[k]) for k in ("안정", "적정", "소신", "어려움"))

    chips = "".join(
        '<a class="%s" href="/jeongsi/score-%d.html">백분위 %d</a>' % ("on" if n == N else "", n, n)
        for n in SCORES)

    # 다른 백분위로 이동 시 이 페이지와 가장 가까운 점수 안내
    faqs = [
        ("백분위 %d%s 갈 수 있는 대학은 어디인가요?" % (N, ro(N)),
         "2026학년도 정시 70%% 컷(대입정보포털 어디가 공시, 대학 단위)으로 비교하면 백분위 %d는 안정 %d곳, 적정 %d곳, 소신 %d곳, 어려움 %d곳으로 나뉩니다. "
         "이 구분은 전년도 70%% 컷 기준 참고용이며 합격을 보장하지 않습니다. 대학별 반영비율·변환표준점수·영어 가감점에 따라 결과가 달라집니다."
         % (N, len(bands["안정"]), len(bands["적정"]), len(bands["소신"]), len(bands["어려움"]))),
        ("안정·적정·소신·어려움은 어떤 기준인가요?",
         "정시한입 사이트의 대학 판정과 같은 기준입니다. 내 백분위가 대학의 상위 20% 컷(p80) 이상이면 안정, 중위 컷 이상이면 적정, 최저 컷 이상이면 소신, 최저 컷 미만이면 어려움입니다. "
         "여기서 컷은 대학 전체 공개 모집단위 70% 컷의 최저·최고·중위·상위 20% 값입니다."),
        ("대학 단위 판정과 학과별 컷은 어떻게 다른가요?",
         "표의 ‘70%% 컷 ≤ %d 학과’는 그 대학 공개 학과(모집단위) 중 대표 70%% 컷이 백분위 %d 이하인 학과 수입니다. "
         "같은 대학도 학과별로 컷 차이가 크므로, 자세한 학과별 컷은 대학 이름을 눌러 모집요강 페이지에서 확인하세요." % (N, N)),
        ("이 결과로 지원을 결정해도 되나요?",
         "아니요. 전년도(2026학년도) 70% 컷 기준 참고용 자료이며 합격을 보장하지 않습니다. 최종 지원 전에는 반드시 각 대학 입학처의 2027학년도 모집요강 원문에서 모집인원·전형방법·수능최저를 확인하세요."),
    ]
    faq_html = "".join(
        '<div class="faq-item"><h3 class="faq-q">Q. %s</h3><p class="faq-a">%s</p></div>' % (esc(q), esc(a))
        for q, a in faqs)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                             for q, a in faqs]}

    listed = bands["안정"] + bands["적정"] + bands["소신"] + bands["어려움"]
    item_list = {"@context": "https://schema.org", "@type": "ItemList",
                 "name": "백분위 %d%s 갈 수 있는 대학 (2026 정시 70%% 컷 기준)" % (N, ro(N)),
                 "numberOfItems": len(listed),
                 "itemListElement": [
                     {"@type": "ListItem", "position": i + 1, "name": "%s (%s)" % (u["name"], band),
                      "url": "%s/u/%s.html" % (BASE, u["id"])}
                     for i, (u, c, band) in enumerate(
                         [(u, c, "안정") for u, c in bands["안정"]] + [(u, c, "적정") for u, c in bands["적정"]] +
                         [(u, c, "소신") for u, c in bands["소신"]] + [(u, c, "어려움") for u, c in bands["어려움"]])]}

    web_ld = {"@context": "https://schema.org", "@type": "WebPage",
              "name": "백분위 %d%s 갈 수 있는 대학" % (N, ro(N)), "url": "%s/score-%d.html" % (BASE, N),
              "description": "2026학년도 정시 70%% 컷 기준으로 평균 백분위 %d의 대학별 안정·적정·소신·어려움 구간을 정리한 참고용 페이지." % N,
              "inLanguage": "ko", "dateModified": DATA_DATE,
              "isPartOf": {"@type": "WebSite", "name": "정시한입", "url": BASE + "/"}}
    crumb_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "입시한입", "item": ORIGIN + "/"},
        {"@type": "ListItem", "position": 2, "name": "정시한입", "item": BASE + "/"},
        {"@type": "ListItem", "position": 3, "name": "백분위 %d%s 갈 수 있는 대학" % (N, ro(N)),
         "item": "%s/score-%d.html" % (BASE, N)},
    ]}

    band_cards = ""
    for k in ("안정", "적정", "소신"):
        band_cards += ('<section class="card" id="band-%s"><h2><span class="badge %s">%s</span> %s — %d곳</h2>%s</section>'
                       % ({"안정": "stable", "적정": "fit", "소신": "bold"}[k], BAND_CLASS[k], k, k, len(bands[k]),
                          band_table(bands[k], k)))
    hard_card = ('<details class="card" id="band-hard"><summary><span class="badge hard">어려움</span> 어려움 — %d곳 보기</summary>%s</details>'
                 % (len(bands["어려움"]), band_table(bands["어려움"], "어려움")))
    none_card = ('<details class="card"><summary>입결(70%% 컷) 미공개 대학 — %d곳 보기</summary><p class="note">2026학년도 정시 70%% 컷이 공개되지 않아 자동 비교가 되지 않는 대학입니다. 각 대학 입학처 입시결과를 확인하세요.</p>%s</details>'
                 % (len(bands["미공개"]), band_table([(u, {"median": None, "p80": None, "min": None, "max": None}) for u in bands["미공개"]], "미공개")))

    body = """
  <div class="hero-band">
  <p class="crumb"><a href="/">입시한입</a> <span>›</span> <a href="/jeongsi/">정시한입</a> <span>›</span> <span>백분위 {N}{ro} 갈 수 있는 대학</span></p>
  <h1>백분위 {N}{ro} 갈 수 있는 대학</h1>
  <p class="sub">2026학년도 정시 70% 컷(대입정보포털 ‘어디가’ 공시 · 최종등록자 기준) · 대학 단위 판정 · <b>전년도 70% 컷 기준 참고용</b></p>
  </div>

  <div class="chips" aria-label="다른 백분위 보기">{chips}</div>

  <div class="stat-grid">
    <div class="stat"><span class="k">안정</span><span class="v">{n_stable}<small>곳</small></span></div>
    <div class="stat"><span class="k">적정</span><span class="v">{n_fit}<small>곳</small></span></div>
    <div class="stat"><span class="k">소신</span><span class="v">{n_bold}<small>곳</small></span></div>
    <div class="stat"><span class="k">어려움</span><span class="v">{n_hard}<small>곳</small></span></div>
  </div>

  <section class="card">
    <h2>이 페이지의 판정 기준</h2>
    <ul class="band-list">
      <li><span class="badge stable">안정</span> 내 백분위 {N} ≥ 대학 상위 20% 컷(p80)</li>
      <li><span class="badge fit">적정</span> 대학 중위 컷 ≤ 내 백분위 {N} &lt; 상위 20% 컷</li>
      <li><span class="badge bold">소신</span> 대학 최저 컷 ≤ 내 백분위 {N} &lt; 중위 컷</li>
      <li><span class="badge hard">어려움</span> 내 백분위 {N} &lt; 대학 최저 컷</li>
    </ul>
    <p class="note">정시한입 사이트의 대학 판정과 같은 기준이며, 대학 전체 공개 모집단위 70% 컷의 최저·최고·중위·상위 20% 값으로 계산합니다. 학과·반영비율·변환표준점수·영어 가감점에 따라 결과가 달라지므로 참고용으로만 보세요. 입결이 공개되지 않은 대학 {n_none}곳은 표 끝에 따로 모았습니다.</p>
    <div class="cta">
      <a class="btn primary" href="/jeongsi/?score={N}">내 백분위 {N}{ro} 정시한입에서 계산하기 →</a>
      <a class="btn ghost" href="/jeongsi/schedule.html">📅 2027 정시 원서접수 일정·마감 시간</a>
    </div>
  </section>

  {band_cards}
  {hard_card}
  {none_card}

  <section class="card">
    <h2>자주 묻는 질문 (FAQ)</h2>
    {faq_html}
  </section>

  <section class="card">
    <h2>다른 백분위로 보기</h2>
    <div class="chips">{chips2}</div>
    <p class="note"><a href="/jeongsi/">전체 {nuniv}개 대학 2027 정시모집요강 보기</a> · <a href="/jeongsi/schedule.html">2027 정시 원서접수 일정·마감 시간</a> · <a href="/susi/">수시한입</a></p>
  </section>

  <p class="disc">{disc}</p>
""".format(N=N, ro=ro(N), chips=chips, chips2=chips, n_stable=len(bands["안정"]), n_fit=len(bands["적정"]),
           n_bold=len(bands["소신"]), n_hard=len(bands["어려움"]), n_none=len(bands["미공개"]),
           band_cards=band_cards, hard_card=hard_card, none_card=none_card, faq_html=faq_html,
           nuniv=len(unis), disc=esc(DISCLAIMER))

    title = "백분위 %d%s 갈 수 있는 대학 (2026 정시 70%% 컷 기준) | 정시한입" % (N, ro(N))
    desc = ("2026학년도 정시 70%% 컷 기준으로 평균 백분위 %d는 안정 %d곳·적정 %d곳·소신 %d곳·어려움 %d곳으로 나뉩니다. "
            "대학별 컷과 학과별 70%% 컷을 정리한 참고용 페이지입니다." % (
                N, len(bands["안정"]), len(bands["적정"]), len(bands["소신"]), len(bands["어려움"])))
    html = shell(title, desc, "score-%d.html" % N, body, [web_ld, crumb_ld, faq_ld, item_list])
    with open(os.path.join(ROOT, "score-%d.html" % N), "w", encoding="utf-8") as f:
        f.write(html)
    return {k: len(v) for k, v in bands.items()}


def main():
    global DATA_DATE
    udoc = load("universities.json")
    unis = udoc["universities"]
    DATA_DATE = udoc.get("updated") or TODAY
    cuts = load("cutoffs.json")["universities"]
    depts = load("depts.json")["universities"]
    n_started, n_missing = build_schedule(unis)
    print("[schedule.html] scheduled unis %d · missing %d" % (n_started, n_missing))
    for N in SCORES:
        r = build_score(N, unis, cuts, depts)
        print("[score-%d.html] 안정 %d · 적정 %d · 소신 %d · 어려움 %d · 미공개 %d" % (
            N, r["안정"], r["적정"], r["소신"], r["어려움"], r["미공개"]))


if __name__ == "__main__":
    main()