#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""수시한입 — 수능최저학력기준 정적 페이지 생성기

  python3 tools/build_suneung_pages.py

생성 파일 (susi/):
  - suneung.html            「2027 수시 수능최저학력기준 대학별 정리」 + 수능최저 조합 계산기(JS)
  - suneung/{uid}.html      대학별 수능최저학력기준 정리 + 그 대학 전용 조합 계산기

데이터: data/suneung.json (대입정보포털 ‘어디가’ 2027학년도 전형별 주요사항 + 수시한입 요강 요약)
원칙: suneung.json 에 있는 사실만 쓴다. 지어내지 않는다. 기준 해석은 기존 수시한입 app.js 와 같다.
"""
import json
import os
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # .../susi
BASE = "https://ipsihanip.github.io/susi"
ORIGIN = "https://ipsihanip.github.io"
GA = "G-S9MYLSQM1V"
TODAY = date.today().isoformat()
# 화면에 표시하는 ‘기준일’은 빌드한 날짜가 아니라 데이터가 수집·갱신된 날짜(_meta.collected_at)로 고정한다.
DATA_DATE = TODAY
KINDS = ["교과", "종합", "논술", "실기"]
KIND_FULL = {"교과": "학생부교과", "종합": "학생부종합", "논술": "논술", "실기": "실기"}


def esc(s):
    return (str("" if s is None else s)
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def load(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        return json.load(f)


def short_label(l, n=22):
    if not l:
        return ""
    l = " ".join(str(l).split())
    return l if len(l) <= n else l[:n - 1] + "…"


def crit_text(c):
    lab = "(" + short_label(c.get("label")) + ")" if c.get("label") else ""
    if c.get("kind") == "sum":
        if c.get("count") == 1:
            return "1개 영역 %s등급 이내%s" % (c.get("limit"), lab)
        return "%d개 영역 합 %s%s" % (c.get("count") or 0, c.get("limit"), lab)
    # topN = 영역 ‘각각’ limit등급 이내 (예: 3개 영역 각 1등급 이내)
    if c.get("count") == 1:
        return "1개 영역 %s등급 이내%s" % (c.get("limit"), lab)
    return "%d개 영역 각 %s등급 이내%s" % (c.get("count") or 0, c.get("limit"), lab)


def crit_extra(c):
    f = c.get("flags") or {}
    out = []
    if f.get("math") == "require":
        out.append("수학 필수")
    if f.get("math") == "korormath":
        out.append("국·수 중 1개 포함")
    if f.get("hanguksa"):
        out.append("한국사 %s등급" % f["hanguksa"])
    return (" · " + " · ".join(out)) if out else ""


def kind_summary(d):
    """허브 표 한 칸용 짧은 요약."""
    if not d:
        return "-"
    crit = d.get("criteria") or []
    bits = [crit_text(c) for c in crit[:3]]
    if len(crit) > 3:
        bits.append("외 %d" % (len(crit) - 3))
    if crit:
        return " / ".join(bits)
    if d.get("none"):
        return "미적용 전형 있음"
    if d.get("applied"):
        return "요강 확인"
    return "-"


CSS = """
:root{
  --bg:#0B1226;--panel:#131C36;--panel2:#182444;--line:rgba(255,255,255,.08);--line2:rgba(255,255,255,.2);
  --text:#EEF3FF;--body:#C3D0E8;--muted:#94A5C4;--dim:#6C7EA0;
  --accent:#B45309;--gold:#FBBF24;--accent-soft:rgba(251,191,36,.14);--accent-line:rgba(251,191,36,.34);
  --btn-ink:#FFFFFF;--chip:rgba(255,255,255,.06);
  --cobalt:#B45309;--cobalt-deep:#78350F;--amber:#F59E0B;
  --ok:#4ade80;--ok-soft:rgba(74,222,128,.14);--ok-line:rgba(74,222,128,.42);
  --fit:#60A5FA;--fit-soft:rgba(96,165,250,.16);--fit-line:rgba(96,165,250,.46);
  --bold:#F59E0B;--bold-soft:rgba(245,158,11,.16);--bold-line:rgba(245,158,11,.46);
  --hard:#f87171;--hard-soft:rgba(248,113,113,.13);--hard-line:rgba(248,113,113,.4);
}
html[data-theme="light"]{
  --bg:#FFFBEB;--panel:#FFFFFF;--panel2:#FFFFFF;--line:rgba(15,23,42,.07);--line2:rgba(15,23,42,.16);
  --text:#0F172A;--body:#334155;--muted:#64748B;--dim:#94A3B8;--chip:rgba(15,23,42,.05);
  --accent:#B45309;--gold:#B45309;--accent-soft:rgba(180,83,9,.08);--accent-line:rgba(180,83,9,.28);
  --btn-ink:#FFFFFF;
  --cobalt:#B45309;--cobalt-deep:#92400E;--amber:#F59E0B;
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
.card h3{font-size:13.5px;margin:16px 0 6px}
.note{font-size:11.5px;line-height:1.68;color:var(--dim);margin:9px 0 0}
.disc{border:1px dashed var(--line2);border-radius:12px;padding:11px 12px;font-size:11.5px;line-height:1.68;color:var(--muted);background:var(--chip);margin:0 0 12px}
.tbl{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:0 -4px}
table{width:100%;border-collapse:collapse;font-size:12px;min-width:560px}
caption{caption-side:top;text-align:left;font-size:11px;color:var(--dim);padding:0 0 8px;line-height:1.55}
th,td{padding:8px 7px;border-bottom:1px solid var(--line);vertical-align:top;text-align:left}
th{font-size:11px;color:var(--dim);font-weight:700;background:var(--chip);white-space:nowrap}
td a{font-weight:800;text-decoration:none;color:var(--text)}
td a:hover{color:var(--accent)}
td.uni{white-space:nowrap}
.chip{display:inline-flex;align-items:center;font-size:11px;font-weight:800;border:1px solid var(--line);border-radius:999px;padding:3px 9px;margin:0 4px 4px 0;color:var(--body);background:var(--chip)}
.chip.k{color:var(--btn-ink);background:var(--accent);border-color:transparent}
.chip.none{color:var(--muted)}
.rows{list-style:none;margin:0;padding:0}
.rows li{padding:8px 0;border-bottom:1px solid var(--line);font-size:12.5px}
.rows li:last-child{border-bottom:0}
.calc-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px;margin:10px 0}
.calc-grid label{display:flex;flex-direction:column;gap:4px;font-size:11.5px;font-weight:800;color:var(--muted)}
.calc-grid input{width:100%;font:inherit;font-size:15px;font-weight:700;padding:10px 8px;border-radius:10px;border:1px solid var(--line2);background:var(--panel2);color:var(--text);text-align:center}
.btn{display:inline-flex;align-items:center;gap:6px;text-decoration:none;font:inherit;font-size:13px;font-weight:800;border-radius:12px;padding:11px 15px;border:1px solid var(--line2);background:var(--panel2);color:var(--text);cursor:pointer}
.btn.primary{background:var(--accent);border-color:transparent;color:var(--btn-ink)}
.cta{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0 0}
.res-sum{display:flex;gap:6px;flex-wrap:wrap;margin:12px 0 6px}
.res-item{border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin:8px 0;background:var(--panel2)}
.res-item .rh{display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:13px;font-weight:800}
.res-item .rh a{text-decoration:none}
.res-item .rd{font-size:12px;color:var(--body);margin:4px 0 0;line-height:1.62}
.tag{display:inline-flex;font-size:10.5px;font-weight:800;border-radius:999px;padding:2px 8px;border:1px solid var(--line2)}
.tag.met{color:var(--ok);border-color:var(--ok-line);background:var(--ok-soft)}
.tag.miss{color:var(--bad);border-color:var(--bad-line);background:var(--bad-soft)}
.tag.none,.tag.unknown,.tag.nodata{color:var(--muted)}
.faq-item{padding:9px 0;border-top:1px dashed var(--line)}
.faq-item:first-of-type{border-top:0;padding-top:0}
.faq-q{font-size:13px;font-weight:800;margin:0 0 3px;letter-spacing:-.2px}
.faq-a{margin:0;font-size:12.5px;line-height:1.68;color:var(--body)}
details.card summary{cursor:pointer;font-size:13.5px;font-weight:800;list-style:none;display:flex;align-items:center;gap:6px}
details.card summary::-webkit-details-marker{display:none}
details.card summary::before{content:"▸";font-size:11px;color:var(--accent);transition:transform .15s}
details.card[open] summary::before{transform:rotate(90deg)}
details.card[open] summary{margin-bottom:10px;padding-bottom:8px;border-bottom:1px dashed var(--line)}
footer{border-top:1px solid var(--line);padding:16px 0 30px;font-size:11.5px;color:var(--dim);line-height:1.7}
footer a{color:var(--muted);text-decoration:none}
@media (max-width:700px){
  .wrap{padding:0 18px}
  .nav a{font-size:11px;padding:6px 8px}
  .calc-grid{grid-template-columns:repeat(5,minmax(0,1fr));gap:5px}
  .calc-grid input{padding:10px 2px;font-size:14px}
  input, select, textarea{ font-size: 16px !important; }
  td a{display:inline-block;padding:3px 0}
}
@media (min-width:900px){
  .wrap{max-width:1040px;padding:0 28px}
  h1{font-size:32px}
  .card{padding:20px 22px;margin-bottom:14px}
  .card h2{font-size:17px}
  table{font-size:12.5px;min-width:0}
  .calc-grid{grid-template-columns:repeat(5,minmax(0,150px));gap:10px}
  .two-col{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px;align-items:start}
}
@media (prefers-reduced-motion: reduce){*{transition:none !important}}
/* 기능·접근성 보강(건너뛰기 · 포커스 · 구역 이동 · 맨 위로) */
.skip{position:absolute;left:-9999px;top:12px;z-index:60;background:var(--panel);border:1px solid var(--line2);padding:10px 14px;border-radius:12px;font-size:13px;font-weight:700;color:var(--text)}
.skip:focus{left:12px}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
main [id]{scroll-margin-top:66px}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 12px}
.chips a{text-decoration:none;font-size:12px;font-weight:800;border:1px solid var(--line);border-radius:999px;padding:7px 12px;color:var(--body);background:var(--panel)}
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
.card{background:var(--panel);border:1px solid var(--line);border-radius:18px;box-shadow:0 1px 2px rgba(15,23,42,.04), 0 8px 22px rgba(180,83,9,.05)}
.badge{border-radius:999px;font-weight:800}
.badge.ga{background:#F59E0B;border-color:transparent;color:#fff}
.badge.na{background:#3B82F6;border-color:transparent;color:#fff}
.badge.da{background:#EC4899;border-color:transparent;color:#fff}
.btn.primary{background:var(--cobalt);border-color:transparent;color:#fff;box-shadow:0 8px 18px rgba(180,83,9,.22)}
.btn.ghost{background:var(--panel);border-color:var(--line2);color:var(--text)}
.chips a{background:var(--panel);border-color:var(--line);color:var(--body)}
.chips a:hover{color:var(--cobalt);border-color:var(--accent-line)}
.chips a.on{color:#fff;background:var(--cobalt);border-color:transparent}
td a:hover{color:var(--cobalt)}
.stat .v{color:var(--text)}
.stat{background:var(--panel);border-color:var(--line);border-radius:16px;box-shadow:0 1px 2px rgba(15,23,42,.04), 0 8px 22px rgba(180,83,9,.05)}
.stat.warn{border-color:rgba(245,158,11,.38);background:rgba(245,158,11,.10)}
.stat.warn .v{color:#B45309}
html[data-theme="dark"] .stat.warn .v{color:#FBBF24}
.to-top{background:var(--panel);border-color:var(--line2);color:var(--cobalt);box-shadow:0 6px 18px rgba(180,83,9,.16)}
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
  html[data-theme="dark"] .m-nav a.is-on{background:var(--cobalt)}
  body{padding-bottom:calc(62px + env(safe-area-inset-bottom, 0px))}
  .to-top{bottom:calc(64px + env(safe-area-inset-bottom, 0px))}
  .toast{bottom:calc(74px + env(safe-area-inset-bottom, 0px))}
}
/* ── 종료 전형 상태 배너 · 개인정보 안내 (2026-12-29) ── */
.status-banner{max-width:960px;margin:0 auto 6px;padding:11px 16px;border-radius:14px;border:1px solid rgba(245,158,11,.45);background:rgba(245,158,11,.12);color:var(--text);font-size:12.5px;line-height:1.6;text-align:center}
.status-banner b{color:#B45309}
html[data-theme="dark"] .status-banner b{color:#FBBF24}
@media (min-width:900px){.status-banner{max-width:984px}}
.privacy-line{margin:6px 0 0;color:var(--body);font-weight:700}
.score-err{margin:8px 0 0;font-size:12px;font-weight:700;line-height:1.6;color:#fecaca;background:rgba(248,113,113,.14);border:1px solid rgba(248,113,113,.45);border-radius:9px;padding:8px 10px}
html[data-theme="light"] .score-err{color:#991b1b;background:rgba(220,38,38,.07);border-color:rgba(220,38,38,.35)}
input.invalid{border-color:#dc2626 !important;box-shadow:0 0 0 2px rgba(220,38,38,.22) !important;background:rgba(220,38,38,.06) !important}

"""


def shell(title, desc, path, body, jsonlds, extra_js=""):
    url = "%s/%s" % (BASE, path)
    ogt = title.split(" | ")[0]
    ogd = desc[:110] + ("…" if len(desc) > 110 else "")
    ogimg = BASE + "/og/og-susi.png"
    ld = "".join('<script type="application/ld+json">%s</script>\n' % json.dumps(x, ensure_ascii=False)
                 for x in jsonlds if x)
    return """<!DOCTYPE html>
<html lang="ko" data-theme="light">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<title>{title}</title>
<meta name="description" content="{desc}" />
<meta name="theme-color" content="#B45309" id="meta-theme" />
<link rel="canonical" href="{url}" />
<meta name="robots" content="index,follow,max-image-preview:large" />
<meta property="og:type" content="article" />
<meta property="og:title" content="{ogt}" />
<meta property="og:description" content="{ogd}" />
<meta property="og:url" content="{url}" />
<meta property="og:site_name" content="수시한입" />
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
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" />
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
<body data-root="../">
<a class="skip" href="#main">본문 바로가기</a>
<header class="top">
  <div class="wrap top-in">
    <a class="brand" href="/" aria-label="입시한입 홈으로 이동">
      <img class="brand-ic" src="/icons/icon-192.png" alt="" aria-hidden="true" width="28" height="28" />
      <span>수시한입<small>대학별 2027 수시모집요강</small></span>
    </a>
    <nav class="nav" aria-label="입시 시기 전환">
      <a href="/jeongsi/">정시</a>
      <a class="on" href="/susi/">수시</a>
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
  <p>수시한입(@susihanip) · 2027 수시 수능최저학력기준 정적 정리 페이지 · 자료 기준일 {today}</p>
  <p class="privacy-line">🔒 입력한 성적은 서버로 전송되지 않고 기기 브라우저에서만 계산됩니다.</p>
  <p>자료 출처: 대입정보포털 ‘어디가’(KCUE) 2027학년도 대학별 전형평가기준 「전형별 주요사항」, 각 대학 입학처 2027 수시모집요강 공지. 전형·모집단위·계열별로 기준이 달라요. 탐구 반영 과목 수와 영어·한국사 조건은 각 대학 요강 원문에서 확인하세요.</p>
  <p><a href="/susi/">수시한입 홈</a> · <a href="/susi/suneung.html">수능최저 대학별 정리</a> · <a href="/jeongsi/">정시한입</a> · <a href="/">입시한입 홈</a> · <a href="https://www.youtube.com/@susihanip">@susihanip 유튜브</a></p>
</footer>
<script>
(function () {{
  var KEY = "hanip-theme";
  var root = document.documentElement;
  var btn = document.getElementById("theme-btn");
  function apply(t) {{
    root.setAttribute("data-theme", t);
    btn.textContent = t === "light" ? "🌙" : "☀";
    var m = document.getElementById("meta-theme");
    if (m) m.setAttribute("content", t === "dark" ? "#78350F" : "#B45309");
  }}
  var saved = null;
  try {{ saved = localStorage.getItem(KEY); }} catch (e) {{}}
  apply(saved === "dark" ? "dark" : "light");
  btn.addEventListener("click", function () {{
    var next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
    apply(next);
    try {{ localStorage.setItem(KEY, next); }} catch (e) {{}}
  }});
}})();
</script>
<script>
(function () {{
  var b = document.createElement("button");
  b.type = "button"; b.className = "to-top"; b.setAttribute("aria-label", "페이지 맨 위로"); b.textContent = "↑ 맨 위로";
  document.body.appendChild(b);
  b.addEventListener("click", function () {{ window.scrollTo({{ top: 0, behavior: "smooth" }}); }});
  window.addEventListener("scroll", function () {{ b.classList.toggle("show", (window.pageYOffset || 0) > 700); }}, {{ passive: true }});
}})();
</script>
<script src="/susi/suneung-calc.js"></script>
{extra_js}
<nav class="m-nav" aria-label="빠른 이동">
  <a href="/jeongsi/">정시</a>
  <a class="is-on" href="/susi/" aria-current="page">수시</a>
  <a href="/transfer/">편입</a>
  <a href="/graduate/">대학원</a>
</nav>
</body>
</html>
""".format(title=esc(title), desc=esc(desc), url=url, ogt=esc(ogt), ogd=esc(ogd), ogimg=ogimg,
           css=CSS, ld=ld, ga=GA, body=body, today=DATA_DATE, extra_js=extra_js)


CALC_HTML = """
<section class="card" id="calc">
  <h2>🧮 수능최저 조합 계산기</h2>
  <p class="note">국어·수학·영어·탐구 등급(1~9등급, 낮을수록 좋음)을 넣고 <b>계산하기</b>를 누르면, 대학별 최저 기준을 두고 <b>어떤 과목 조합으로 충족되는지</b>, 안 되면 <b>어느 과목을 몇 등급 올려야 충족되는지</b> 보여줍니다. 탐구는 탐구1·탐구2 중 좋은 등급 하나를 사용합니다(기존 수시한입과 같은 방식). 입력값은 브라우저 안에서만 계산되고 서버로 보내지 않습니다.</p>
  <div class="calc-grid">
    <label>국어<input id="se-kor" type="number" inputmode="numeric" min="1" max="9" step="1" placeholder="-" /></label>
    <label>수학<input id="se-mat" type="number" inputmode="numeric" min="1" max="9" step="1" placeholder="-" /></label>
    <label>영어<input id="se-eng" type="number" inputmode="numeric" min="1" max="9" step="1" placeholder="-" /></label>
    <label>탐구1<input id="se-t1" type="number" inputmode="numeric" min="1" max="9" step="1" placeholder="-" /></label>
    <label>탐구2<input id="se-t2" type="number" inputmode="numeric" min="1" max="9" step="1" placeholder="-" /></label>
  </div>
  <button type="button" class="btn primary" id="se-run">계산하기</button>
  <p class="score-err" id="se-err" role="alert" hidden></p>
  <div id="se-out" aria-live="polite"></div>
  <p class="note">수학 필수 여부·탐구 반영 과목 수·영어/한국사 조건은 대학마다 다릅니다. 계산 결과는 공개된 대표 기준(어디가 전형별 주요사항) 기준 <b>참고용</b>이며, 최종 확인은 각 대학 입학처 요강 원문에서 하세요.</p>
</section>
"""


HUB_JS_TMPL = """
<script>window.HANIP_NAMES = __NAMES__;</script>
<script>
(function(){
  var H = window.HanipSuneung;
  var out = document.getElementById("se-out"), btn = document.getElementById("se-run");
  [].forEach.call(document.querySelectorAll(".calc-grid input"), function(inp){ inp.addEventListener("input", function(){ H.readInputs(document); }); });
  var NAMES = window.HANIP_NAMES || {}, data = null;
  function load(){
    if (data) return Promise.resolve(data);
    return fetch("/susi/data/suneung.json", { cache: "no-cache" }).then(function(r){ return r.ok ? r.json() : null; })
      .then(function(d){ data = d; return d; }).catch(function(){ return null; });
  }
  function render(){
    var areas = H.readInputs(document);
    if (!areas.length) { var eb = document.getElementById("se-err"); out.innerHTML = (eb && !eb.hidden) ? '<p class="note">1~9등급 범위를 벗어난 입력은 계산에서 제외했습니다. 빨간 테두리 칸의 값을 다시 확인해 주세요.</p>' : '<p class="note">국어·수학·영어·탐구 중 하나 이상 등급을 입력해 주세요 (1~9등급).</p>'; return; }
    out.innerHTML = '<p class="note">계산하는 중…</p>';
    load().then(function(d){
      if (!d) { out.innerHTML = '<p class="note">수능최저 데이터를 불러오지 못했어요. 잠시 후 다시 시도해 주세요.</p>'; return; }
      var unis = [];
      Object.keys(d).forEach(function(uid){
        if (uid === "_meta") return;
        var u = d[uid], met = null, miss = null;
        H.KINDS.forEach(function(kind){
          var kd = u[kind]; if (!kd) return;
          var j = H.judgeKind(kd, areas); if (!j) return;
          if (j.s === "met") { if (!met || j.best.gap < met.j.best.gap) met = { kind: kind, j: j }; }
          else if (j.s === "miss") { if (!miss || j.closest.gap < miss.j.closest.gap) miss = { kind: kind, j: j }; }
        });
        unis.push({ uid: uid, name: NAMES[uid] || uid, met: met, miss: miss });
      });
      var metU = unis.filter(function(x){ return x.met; }).sort(function(a,b){ return a.name.localeCompare(b.name, "ko"); });
      var missU = unis.filter(function(x){ return !x.met && x.miss; }).sort(function(a,b){ return a.miss.j.closest.gap - b.miss.j.closest.gap; });
      var noneU = unis.filter(function(x){ return !x.met && !x.miss; });
      var h = '<div class="res-sum"><span class="tag met">충족 가능 대학 ' + metU.length + '곳</span>' +
        '<span class="tag miss">미충족 대학 ' + missU.length + '곳</span>' +
        '<span class="tag none">비교 기준 없음·미적용 ' + noneU.length + '곳</span></div>' +
        '<p class="note">전형 유형 중 하나라도 기준을 충족하면 ‘충족’, 아니면 가장 가까운 기준과의 차이를 보여줍니다. 내신·서류 등 다른 전형요소는 반영하지 않았습니다.</p>';
      h += '<h3>충족 가능 대학 (' + metU.length + '곳)</h3>';
      if (!metU.length) h += '<p class="note">입력한 등급으로 충족되는 대학 기준이 없습니다. 아래 미충족 목록에서 가장 가까운 대학을 확인하세요.</p>';
      h += metU.map(function(x){
        return '<div class="res-item"><div class="rh"><span class="tag met">충족</span><a href="/susi/suneung/' + x.uid + '.html">' + H.esc(x.name) + '</a><span class="chip">' + H.esc(x.met.kind) + '</span></div>' +
          '<p class="rd">' + H.esc(H.metText(x.met.j.best)) + '</p></div>';
      }).join('');
      h += '<h3>미충족 대학 (' + missU.length + '곳) — 가장 가까운 기준 순</h3>';
      h += missU.slice(0, 60).map(function(x){
        return '<div class="res-item"><div class="rh"><span class="tag miss">미충족</span><a href="/susi/suneung/' + x.uid + '.html">' + H.esc(x.name) + '</a><span class="chip">' + H.esc(x.miss.kind) + '</span></div>' +
          '<p class="rd">' + H.esc(H.missText(x.miss.j.closest)) + '</p></div>';
      }).join('') + (missU.length > 60 ? '<p class="note">가까운 60곳만 표시했습니다.</p>' : '');
      out.innerHTML = h;
    });
  }
  btn.addEventListener("click", render);
  Array.prototype.forEach.call(document.querySelectorAll(".calc-grid input"), function(i){
    i.addEventListener("keydown", function(e){ if (e.key === "Enter") render(); });
  });
})();
</script>
"""

UNI_JS = """
<script>
(function(){
  var H = window.HanipSuneung;
  var out = document.getElementById("se-out"), btn = document.getElementById("se-run");
  [].forEach.call(document.querySelectorAll(".calc-grid input"), function(inp){ inp.addEventListener("input", function(){ H.readInputs(document); }); });
  var raw = document.getElementById("suneung-data");
  if (!H || !out || !raw) return;
  var d = null;
  try { d = JSON.parse(raw.textContent); } catch (e) { return; }
  function render(){
    var areas = H.readInputs(document);
    if (!areas.length) { var eb = document.getElementById("se-err"); out.innerHTML = (eb && !eb.hidden) ? '<p class="note">1~9등급 범위를 벗어난 입력은 계산에서 제외했습니다. 빨간 테두리 칸의 값을 다시 확인해 주세요.</p>' : '<p class="note">국어·수학·영어·탐구 중 하나 이상 등급을 입력해 주세요 (1~9등급).</p>'; return; }
    var h = "";
    H.KINDS.forEach(function(kind){
      var kd = d[kind]; if (!kd) return;
      var j = H.judgeKind(kd, areas); if (!j) return;
      var cls = "none", txt = "참고", body = "";
      if (j.s === "met") {
        cls = "met"; txt = "충족"; body = H.metText(j.best) + (j.narrowOnly ? " (일부 모집단위 기준)" : "");
      } else if (j.s === "miss") {
        cls = "miss"; txt = "미충족"; body = H.missText(j.closest);
        if (j.d && j.d.none && j.d.none.length) body += " · 수능최저 미적용 전형 있음";
      } else if (j.s === "none") {
        txt = "미적용 전형 있음"; body = "수능최저를 적용하지 않는 전형이 있습니다: " + (kd.none || []).slice(0, 6).join(" · ") + ((kd.none || []).length > 6 ? " 외" : "");
        if (j.narrowMet || j.narrowMiss) body += " · 일부 모집단위는 " + H.critText((j.narrowMet || j.narrowMiss).c) + H.critExtra((j.narrowMet || j.narrowMiss).c);
      } else if (j.s === "unknown") {
        cls = "unknown"; txt = "요강 확인";
        if (kd.criteria && kd.criteria.length) body = "입력한 영역 수로는 비교할 수 없는 기준이 있습니다. 기준: " + kd.criteria.map(function(c){ return H.critText(c) + H.critExtra(c); }).join(" / ");
        else body = "전형별 세부 기준은 요강에서 확인하세요." + ((kd.applied || []).length ? " (" + kd.applied.slice(0, 5).join(" · ") + ")" : "");
      } else {
        cls = "nodata"; txt = "정보 없음"; body = "공시된 수능최저 정보가 없습니다. 요강에서 확인하세요.";
      }
      h += '<div class="res-item"><div class="rh"><span class="tag ' + cls + '">' + txt + '</span><span class="chip k">' + H.esc(kind) + '</span></div><p class="rd">' + H.esc(body) + '</p></div>';
    });
    out.innerHTML = h || '<p class="note">이 대학에는 공시된 수능최저 정보가 없습니다.</p>';
  }
  btn.addEventListener("click", render);
  Array.prototype.forEach.call(document.querySelectorAll(".calc-grid input"), function(i){
    i.addEventListener("keydown", function(e){ if (e.key === "Enter") render(); });
  });
})();
</script>
"""


# ───────────────────────────── 허브 페이지 ─────────────────────────────
def build_hub(suneung, unis):
    by_id = {u["id"]: u for u in unis}
    uids = [k for k in suneung.keys() if k != "_meta" and k in by_id]
    areas = sum(1 for k in uids if any((suneung[k].get(kind) or {}) for kind in KINDS))
    trs = []
    for uid in uids:
        u = by_id[uid]
        d = suneung[uid]
        cells = "".join("<td>%s</td>" % esc(kind_summary(d.get(kind))) for kind in KINDS)
        trs.append('<tr><td class="uni"><a href="/susi/suneung/%s.html">%s</a></td>%s<td><a href="/susi/suneung/%s.html">계산기</a></td></tr>'
                   % (esc(uid), esc(u["name"]), cells, esc(uid)))

    table = ('<div class="tbl"><table><caption>2027학년도 수시 수능최저학력기준 — 대학별 전형 유형 요약 (대입정보포털 ‘어디가’ 전형별 주요사항 + 수시한입 요강 요약)</caption>'
             '<thead><tr><th>대학</th><th>학생부교과</th><th>학생부종합</th><th>논술</th><th>실기</th><th></th></tr></thead>'
             '<tbody>%s</tbody></table></div>') % "".join(trs)

    faqs = [
        ("2027 수시 수능최저학력기준은 대학마다 다른가요?",
         "네. 같은 대학 안에서도 전형(학생부교과·학생부종합·논술·실기)과 계열·모집단위별로 기준이 다르고, ‘2개 영역 합 5’, ‘3개 영역 합 6’, ‘3개 영역 각 1등급 이내’처럼 표현 방식도 다릅니다. "
         "이 페이지는 대입정보포털 ‘어디가’ 2027학년도 전형별 주요사항과 수시한입 요강 요약을 기준으로 대표 기준을 정리했습니다."),
        ("수능최저학력기준 ‘2합 5’·‘3합 6’은 무슨 뜻인가요?",
         "‘2합 5’는 국어·수학·영어·탐구(한국사 제외) 중 2개 영역 등급 합이 5등급 이내여야 한다는 뜻입니다. ‘3합 6’은 3개 영역 등급 합 6등급 이내입니다. "
         "‘3개 영역 각 1등급 이내’처럼 고른 영역마다 등급을 요구하는 기준도 있습니다. 수학 필수, 국·수 중 1개 포함, 한국사 등급 조건이 붙는 대학도 있습니다."),
        ("내 등급으로 어떤 과목 조합이 충족되나요?",
         "위 계산기에 국어·수학·영어·탐구1·탐구2 등급을 넣으면 대학별 기준과 비교해 충족 여부와 사용된 과목 조합을 보여줍니다. "
         "미충족이면 가장 가까운 조합에서 몇 등급 부족한지, 어느 과목을 몇 등급 올려야 하는지도 함께 안내합니다. 탐구는 탐구1·탐구2 중 좋은 등급 하나를 씁니다."),
        ("수능최저를 적용하지 않는 전형도 있나요?",
         "있습니다. 어디가 공시 기준으로 수능최저 미적용 전형이 있는 대학은 대학별 페이지에 ‘미적용 전형’을 함께 표시했습니다. "
         "다만 공시 자료에는 전형·모집단위별 세부 기준이 일부만 담겨 있을 수 있으니, 최종 확인은 각 대학 입학처 2027 수시 모집요강 원문에서 하세요."),
    ]
    faq_html = "".join('<div class="faq-item"><h3 class="faq-q">Q. %s</h3><p class="faq-a">%s</p></div>' % (esc(q), esc(a)) for q, a in faqs)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}
    item_list = {"@context": "https://schema.org", "@type": "ItemList",
                 "name": "2027학년도 수시 수능최저학력기준 대학 목록", "numberOfItems": len(uids),
                 "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": by_id[uid]["name"],
                                      "url": "%s/suneung/%s.html" % (BASE, uid)} for i, uid in enumerate(uids)]}
    web_ld = {"@context": "https://schema.org", "@type": "WebPage", "name": "2027 수시 수능최저학력기준 대학별 정리",
              "url": BASE + "/suneung.html", "inLanguage": "ko", "dateModified": DATA_DATE,
              "description": "2027학년도 수시모집 대학별 수능최저학력기준(학생부교과·학생부종합·논술·실기)과 수능최저 조합 계산기.",
              "isPartOf": {"@type": "WebSite", "name": "수시한입", "url": BASE + "/"}}
    crumb_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "입시한입", "item": ORIGIN + "/"},
        {"@type": "ListItem", "position": 2, "name": "수시한입", "item": BASE + "/"},
        {"@type": "ListItem", "position": 3, "name": "2027 수시 수능최저학력기준", "item": BASE + "/suneung.html"},
    ]}

    body = """
  <div class="status-banner" role="note"><b>2027학년도 수시 원서접수 종료</b> · 2026년 9월 7일~11일에 마감되었습니다. 이 페이지는 <b>다음 학년도(2028) 준비용 참고 자료</b>입니다.</div>
  <div class="hero-band">
  <p class="crumb"><a href="/">입시한입</a> <span>›</span> <a href="/susi/">수시한입</a> <span>›</span> <span>2027 수시 수능최저학력기준</span></p>
  <h1>2027 수시 수능최저학력기준 대학별 정리</h1>
  <p class="sub">{n_uni}개 대학 · 대입정보포털 ‘어디가’ 2027학년도 전형별 주요사항 · 수시한입 요강 요약 기준 · 정적 정리 페이지</p>
  <p class="note" style="margin:0 0 10px">자료 기준: 대입정보포털 ‘어디가’ 2027학년도 전형평가기준 「전형별 주요사항」·각 대학 2027 수시모집요강 공지(기준일 {today}) · 참고용, 최종 확인은 입학처 요강</p>
  </div>

  <nav class="chips" aria-label="이 페이지 구역 바로가기">
    <a href="#calc">🧮 수능최저 조합 계산기</a>
    <a href="#uni-list">대학별 기준 {n_uni}개 대학</a>
    <a href="#faq">FAQ</a>
    <a href="#more">함께 보면 좋은 페이지</a>
  </nav>

  [CALC]

  <section class="card" id="uni-list">
    <h2>대학별 수능최저학력기준 ({n_uni}개 대학)</h2>
    <p class="note">표의 칸은 전형 유형별 <b>대표 기준</b>입니다. 같은 대학·전형도 계열·모집단위별로 기준이 다를 수 있고, ‘미적용 전형 있음’은 일부 전형에 수능최저가 없다는 뜻입니다. 대학 이름을 누르면 전체 기준과 그 대학 전용 계산기로 이동합니다.</p>
    {table}
  </section>

  <section class="card" id="faq">
    <h2>자주 묻는 질문 (FAQ)</h2>
    {faq_html}
  </section>

  <section class="card" id="more">
    <h2>함께 보면 좋은 페이지</h2>
    <div class="cta">
      <a class="btn primary" href="/susi/">전체 {n_all}개 대학 수시모집요강 보기</a>
      <a class="btn" href="/susi/?track=gyogwa">수시한입에서 내신으로 대학 추리기</a>
      <a class="btn" href="/jeongsi/schedule.html">2027 정시 원서접수 일정</a>
    </div>
  </section>

  <p class="disc">{disc}</p>
""".format(n_uni=len(uids), n_all=len(unis), table=table, faq_html=faq_html, today=DATA_DATE,
           disc=esc("이 페이지는 대입정보포털 ‘어디가’ 2027학년도 전형평가기준 「전형별 주요사항」과 각 대학 2027 수시모집요강 공지를 정리한 참고용 자료입니다. 전형·모집단위·계열별로 기준이 다르며, 탐구 반영 과목 수·영어 감점·한국사 조건은 표시하지 못했으니 최종 확인은 해당 대학 입학처 모집요강 원문에서 하세요. 합격을 보장하지 않습니다."))
    body = body.replace("[CALC]", CALC_HTML)

    title = "2027 수시 수능최저학력기준 대학별 정리 (계산기 포함) | 수시한입"
    desc = ("2027학년도 수시모집 %d개 대학의 수능최저학력기준을 학생부교과·학생부종합·논술·실기별로 정리했습니다. "
            "국·수·영·탐 등급을 넣으면 어떤 과목 조합으로 충족되는지 계산해 주는 수능최저 조합 계산기도 함께 있습니다." % len(uids))
    names_js = json.dumps({uid: by_id[uid]["name"] for uid in uids}, ensure_ascii=False).replace("</", "<\\/")
    extra_js = HUB_JS_TMPL.replace("__NAMES__", names_js)
    html = shell(title, desc, "suneung.html", body, [web_ld, crumb_ld, faq_ld, item_list], extra_js=extra_js)
    # 허브는 susi/ 루트에 있으므로 data-relative 경로가 기본('')이 되도록 조정
    html = html.replace('<body data-root="../">', '<body data-root="">')
    with open(os.path.join(ROOT, "suneung.html"), "w", encoding="utf-8") as f:
        f.write(html)
    return len(uids)


# ───────────────────────────── 대학별 페이지 ─────────────────────────────
def kind_block_html(kind, d):
    if not d:
        return ""
    crit = d.get("criteria") or []
    none = d.get("none") or []
    applied = d.get("applied") or []
    bits = ['<h3>%s</h3>' % KIND_FULL[kind]]
    if crit:
        rows = "".join(
            "<tr><td>%s</td><td>%s%s</td></tr>" % (
                esc(short_label(c.get("label"), 30) or "공통"),
                esc(crit_text(c)), esc(crit_extra(c)))
            for c in crit)
        bits.append('<div class="tbl"><table><thead><tr><th>전형·구분</th><th>수능최저학력기준</th></tr></thead><tbody>%s</tbody></table></div>' % rows)
    if none:
        bits.append('<p class="note" style="margin-top:8px"><b>수능최저 미적용 전형</b> — ' +
                    "".join('<span class="chip none">%s</span>' % esc(n) for n in none) + "</p>")
    if applied and not crit:
        bits.append('<p class="note" style="margin-top:8px">수능최저 적용 전형: ' +
                    "".join('<span class="chip">%s</span>' % esc(a) for a in applied[:12]) +
                    (" 외" if len(applied) > 12 else "") + " — 세부 기준은 요강 확인</p>")
    if not crit and not none and not applied:
        bits.append('<p class="note">공시된 수능최저 정보가 없습니다. 요강 원문에서 확인하세요.</p>')
    return "".join(bits)


def summary_sentence(name, d):
    parts = []
    for kind in KINDS:
        x = d.get(kind)
        if not x:
            continue
        crit = x.get("criteria") or []
        if crit:
            parts.append("%s: %s" % (KIND_FULL[kind], " / ".join(crit_text(c) + crit_extra(c) for c in crit)))
        elif x.get("none"):
            parts.append("%s: 수능최저 미적용 전형 있음" % KIND_FULL[kind])
        elif x.get("applied"):
            parts.append("%s: 요강 확인 필요" % KIND_FULL[kind])
    return "; ".join(parts) if parts else "공시된 수능최저 정보가 없습니다"


def build_uni(uid, name, d, unis_count=None):
    blocks = "".join(kind_block_html(kind, d.get(kind)) for kind in KINDS)
    # JSON-LD FAQ (facts only)
    faqs = []
    crit_kinds = [k for k in KINDS if (d.get(k) or {}).get("criteria")]
    none_kinds = [k for k in KINDS if (d.get(k) or {}).get("none")]
    flag_bits = []
    for k in KINDS:
        x = d.get(k) or {}
        for c in (x.get("criteria") or []):
            ex = crit_extra(c).lstrip(" ·")
            if ex:
                flag_bits.append("%s %s — %s" % (KIND_FULL[k], crit_text(c), ex))
    if crit_kinds:
        faqs.append(("%s 2027 수시 수능최저학력기준은?" % name,
                     "%s 2027학년도 수시 수능최저학력기준은 전형 유형별로 다음과 같습니다. %s. 전형·모집단위별로 기준이 다를 수 있으니 입학처 모집요강 원문에서 확인하세요." % (name, summary_sentence(name, d))))
    if none_kinds:
        none_names = []
        for k in none_kinds:
            none_names += (d.get(k) or {}).get("none") or []
        faqs.append(("%s 수시 중 수능최저를 적용하지 않는 전형이 있나요?" % name,
                     "네. 대입정보포털 어디가 공시 기준으로 %s." % ", ".join(none_names[:8]) + (" 외 %d개" % (len(none_names) - 8) if len(none_names) > 8 else "") + " 전형은 수능최저학력기준을 적용하지 않습니다."))
    elif crit_kinds:
        faqs.append(("%s 수시에서 수능최저를 적용하지 않는 전형이 있나요?" % name,
                     "공시된 전형별 주요사항 기준으로 %s에는 수능최저 미적용으로 표시된 전형이 없습니다. 다만 공시에는 일부만 담길 수 있으니 입학처 모집요강 원문에서 확인하세요." % name))
    if flag_bits:
        faqs.append(("%s 수시 수능최저에 수학 필수·한국사 같은 추가 조건이 있나요?" % name,
                     "네. 공시 기준으로 %s 같은 조건이 붙은 기준이 있습니다. 조건은 전형·모집단위별로 다르니 요강 원문에서 확인하세요." % "; ".join(flag_bits[:5]) + (" 외" if len(flag_bits) > 5 else "")))
    else:
        faqs.append(("%s 수시 수능최저에 수학 필수·한국사 같은 추가 조건이 있나요?" % name,
                     "공시된 기준에는 수학 필수·국·수 중 1개 포함·한국사 등급 조건이 표시되어 있지 않습니다. 다만 탐구 반영 과목 수와 영어·한국사 조건은 요강 원문에서 꼭 확인하세요."))
    faqs = faqs[:3]
    faq_html = "".join('<div class="faq-item"><h3 class="faq-q">Q. %s</h3><p class="faq-a">%s</p></div>' % (esc(q), esc(a)) for q, a in faqs)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}
    web_ld = {"@context": "https://schema.org", "@type": "WebPage",
              "name": "%s 2027 수시 수능최저학력기준" % name, "url": "%s/suneung/%s.html" % (BASE, uid),
              "inLanguage": "ko", "dateModified": DATA_DATE,
              "about": {"@type": "CollegeOrUniversity", "name": name},
              "description": "%s 2027학년도 수시모집 전형 유형별 수능최저학력기준 정리와 조합 계산기." % name,
              "isPartOf": {"@type": "WebSite", "name": "수시한입", "url": BASE + "/"}}
    crumb_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "입시한입", "item": ORIGIN + "/"},
        {"@type": "ListItem", "position": 2, "name": "수시한입", "item": BASE + "/"},
        {"@type": "ListItem", "position": 3, "name": "2027 수시 수능최저학력기준", "item": BASE + "/suneung.html"},
        {"@type": "ListItem", "position": 4, "name": name, "item": "%s/suneung/%s.html" % (BASE, uid)},
    ]}

    data_ld = '<script id="suneung-data" type="application/json">%s</script>' % json.dumps(d, ensure_ascii=False).replace("</", "<\\/")

    body = """
  <div class="status-banner" role="note"><b>2027학년도 수시 원서접수 종료</b> · 이 페이지는 다음 학년도(2028) 준비용 참고 자료입니다.</div>
  <div class="hero-band">
  <p class="crumb"><a href="/">입시한입</a> <span>›</span> <a href="/susi/">수시한입</a> <span>›</span> <a href="/susi/suneung.html">수능최저학력기준</a> <span>›</span> <span>{name}</span></p>
  <h1>{name} 2027 수시 수능최저학력기준</h1>
  <p class="sub">{name} · 전형 유형별(학생부교과·학생부종합·논술·실기) 수능최저학력기준 · 대입정보포털 ‘어디가’ 전형별 주요사항 기준</p>
  </div>

  <nav class="chips" aria-label="이 페이지 구역 바로가기">
    <a href="#crit-list">수능최저학력기준 전체 보기</a>
    <a href="#calc">🧮 {name} 수능최저 조합 계산기</a>
    <a href="#faq">FAQ</a>
  </nav>

  <section class="card" id="crit-list">
    <h2>{name} 수능최저학력기준 전체 보기</h2>
    {blocks}
    <p class="note">공시 자료에는 전형·계열별 대표 기준만 담겨 있습니다. 모집단위별 세부 기준·탐구 반영 과목 수·영어/한국사 조건은 <a href="/susi/u/{uid}.html">{name} 수시 모집요강</a> 또는 입학처 요강 원문에서 확인하세요.</p>
  </section>

  {calc}

  <section class="card" id="faq">
    <h2>자주 묻는 질문 (FAQ)</h2>
    {faq_html}
  </section>

  <section class="card">
    <h2>함께 보기</h2>
    <div class="cta">
      <a class="btn" href="/susi/suneung.html">전체 대학 수능최저 정리·계산기</a>
      <a class="btn" href="/susi/u/{uid}.html">{name} 수시 모집요강</a>
      <a class="btn" href="/susi/">수시한입 홈</a>
    </div>
  </section>

  <p class="disc">{disc}</p>
""".format(name=esc(name), blocks=blocks, calc=CALC_HTML, faq_html=faq_html, uid=esc(uid),
           disc=esc("이 페이지는 대입정보포털 ‘어디가’ 2027학년도 전형평가기준 「전형별 주요사항」과 수시한입 요강 요약을 정리한 참고용 자료입니다. 전형·모집단위·계열별로 기준이 다르며, 탐구 반영 과목 수·영어 감점·한국사 조건은 표시하지 못했으니 최종 확인은 해당 대학 입학처 모집요강 원문에서 하세요. 합격을 보장하지 않습니다."))

    title = "%s 2027 수시 수능최저학력기준 정리 (조합 계산기) | 수시한입" % name
    desc = "%s 2027학년도 수시모집 수능최저학력기준을 전형 유형별로 정리했습니다. %s." % (name, summary_sentence(name, d)[:110])
    html = shell(title, desc, "suneung/%s.html" % uid, body + data_ld, [web_ld, crumb_ld, faq_ld], extra_js=UNI_JS)
    return html


def main():
    global DATA_DATE
    suneung = load("suneung.json")
    DATA_DATE = (suneung.get("_meta") or {}).get("collected_at") or TODAY
    unis = load("universities.json")["universities"]
    by_id = {u["id"]: u for u in unis}
    n_hub = build_hub(suneung, unis)
    outdir = os.path.join(ROOT, "suneung")
    os.makedirs(outdir, exist_ok=True)
    uids = [k for k in suneung.keys() if k != "_meta" and k in by_id]
    for uid in uids:
        html = build_uni(uid, by_id[uid]["name"], suneung[uid])
        with open(os.path.join(outdir, uid + ".html"), "w", encoding="utf-8") as f:
            f.write(html)
    # 대학 목록에서 빠진 파일 정리
    keep = set(u + ".html" for u in uids)
    for fn in os.listdir(outdir):
        if fn.endswith(".html") and fn not in keep:
            os.remove(os.path.join(outdir, fn))
    print("[suneung] hub universities %d · /suneung/{uid}.html %d" % (n_hub, len(uids)))


if __name__ == "__main__":
    main()
