#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""편입한입(/transfer/) 허브 + 대학별 정적 SEO 페이지(/transfer/u/{uid}.html) + sitemap.xml 생성기.

사용(저장소 루트에서):
  python3 transfer/tools/build_pages.py

입력:  transfer/data/transfer.json  (meta + universities 29개 대학)
출력:  transfer/index.html           (검색·필터·비교표 허브 — 정적 행 + JS 필터)
       transfer/u/{uid}.html         (29장 — 요약·지원자격·전형요소·공인영어·일정·경쟁률·FAQ·공식자료)
       transfer/sitemap.xml          (허브 + /u/ 29장)
       루트 sitemap.xml              (tools/build_sitemap.py 자동 실행)

법적 원칙:
  - 요강 원문·PDF를 복제하지 않고 입학처 공식 링크만 연결한다.
  - 대학 로고 이미지를 쓰지 않는다(텍스트 대학명만).
  - 합격 예측·보장·대학 서열화 표현을 쓰지 않는다(항목별 비교표만).
  - 확인하지 못한 항목은 데이터 그대로 '확인 불가'/'원문 확인 필요'로 표시하고 경쟁률에는 기준 연도를 붙인다.
"""
import json
import os
import re
import subprocess
import sys
from datetime import date

SECTION_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(SECTION_DIR)
BASE = "https://ipsihanip.github.io/transfer"
GA = "G-MZ5B4J0HXY"
NAVY = "#0F766E"  # 섹션 시그니처 컬러(라이트) — theme-color·헤더 대표색
OG_IMAGE = "https://ipsihanip.github.io/transfer/og/og-transfer.png?v=20261231"
OG_IMAGE_ALT = "편입한입 — 2027 전기 편입모집요강 · 29개 대학"

DEFAULT_DISCLAIMER = ("본 데이터는 각 대학이 공개한 모집요강을 요약한 참고 자료이며 공식 모집요강 원문을 대체하지 않습니다. "
                      "지원 전 반드시 해당 대학 입학처의 최신 모집요강 원문을 확인하세요. 모집인원·일정·전형방법은 대학 사정에 따라 변경될 수 있습니다.")

# 공인영어 반영 구분 — 각 대학 english 원문 요약에서 판정(근거 문구는 상세 페이지에 그대로 표시)
ENG_CAT = {
    "snu": "반영", "yonsei": "확인 필요", "korea": "기준 없음", "skku": "기준 없음", "hanyang": "일부 모집단위",
    "sogang": "기준 없음", "cau": "일부 모집단위", "khu": "필수", "ewha": "일부 모집단위", "hufs": "기준 없음",
    "uos": "반영", "dongguk": "기준 없음", "konkuk": "기준 없음", "hongik": "일부 모집단위", "kookmin": "기준 없음",
    "sookmyung": "기준 없음", "sejong": "기준 없음", "ssu": "기준 없음", "kw": "기준 없음", "seoultech": "반영",
    "inha": "기준 없음", "ajou": "일부 모집단위", "pusan": "필수", "knu": "반영", "jnu": "반영", "cnu": "필수",
    "jbnu": "반영", "kangwon": "반영", "cbnu": "필수",
}
ENG_ORDER = ["필수", "반영", "일부 모집단위", "기준 없음", "확인 필요"]
ENG_NOTE = [
    ("필수", "공인영어 성적이 지원 자격이거나 미제출 시 전형 대상에서 제외"),
    ("반영", "공인영어 점수를 환산·배점에 반영(1단계 등)"),
    ("일부 모집단위", "일부 계열·학과만 공인영어가 필수이거나 반영"),
    ("기준 없음", "별도 공인영어 없이 자체 필기(영어 등)·서류로 선발"),
    ("확인 필요", "요강 원문에서 모집단위별 기준 확인 필요"),
]
REGION_ORDER = ["서울", "수도권", "지방"]
TRACK_LABEL = {"general": "일반편입", "bachelor": "학사편입", "other": "그 외 전형(정원 외·군위탁 등)"}
TRACK_FILTER = [("general", "일반편입"), ("bachelor", "학사편입"), ("other", "그 외 전형")]

SCHED_LABEL = [
    ("application", "원서접수"), ("documents", "서류제출"), ("exam", "필기·고사"),
    ("firstRound", "1단계 발표·서류"), ("interview", "면접·실기"), ("result", "합격 발표"),
    ("registration", "등록"), ("note", "비고"),
]


def esc(s):
    return (str("" if s is None else s)
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def rich(s):
    """데이터의 **강조** 표기만 <strong>으로 바꾼다(전부 이스케이프 후 변환)."""
    t = esc(s)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)


def plain(s):
    return str("" if s is None else s).replace("**", "")


DATE_TOKEN_RE = re.compile(r"(?:(\d{4})\.\s*)?(\d{1,2})\.\s*(\d{1,2})\.?")


def due_iso(text, default_year=2026):
    """원서접수·마감 문장에서 마감일(마지막 날짜)을 YYYY-MM-DD로 뽑는다. 날짜가 없으면 ''. """
    if not text:
        return ""
    # 괄호 안에 날짜가 들어간 부가 설명(예: ‘계약학과 12.10~12.16’, ‘사전원서 10.13~10.15’, ‘요강 2026.11.25 공개’)은
    # 마감일 계산에서 제외한다. (요일 표기 ‘(월)’은 숫자가 없어 그대로 남는다.)
    s = re.sub(r"\([^)]*\d[^)]*\)", "", str(text))
    toks = DATE_TOKEN_RE.findall(s)
    if not toks:
        return ""
    year = None
    prev_m = None
    cands = []
    for y, m, d in toks:
        mm, dd = int(m), int(d)
        if not (1 <= mm <= 12 and 1 <= dd <= 31):
            continue
        if y:
            year = int(y)
        elif year is None:
            year = default_year
        elif prev_m is not None and prev_m >= 11 and mm <= 2:
            year += 1   # 12월 → 1·2월로 넘어가는 해 넘김만 다음 해로 본다
        cands.append((year, mm, dd))
        prev_m = mm
    if not cands:
        return ""
    # 차수가 뒤섞여 적힌 문장(예: 2차 … / 1차 …)도 있으므로 가장 늦은 날짜를 마감일로 본다.
    last = max(cands)
    return "%04d-%02d-%02d" % last


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def val(v, dash="확인 불가"):
    if v is None:
        return dash
    t = str(v).strip()
    return t if t else dash


def comp_year(comp):
    try:
        return str(int(comp.get("year")))
    except Exception:
        return ""


def short_ratio(s):
    m = re.match(r"\s*(\d+(?:\.\d+)?\s*:\s*1)", str(s))
    if m:
        return m.group(1).replace(" ", "")
    return str(s)


def comp_summary(comp):
    """허브용: (연도, 핵심 문구, 보조 표기)."""
    comp = comp or {}
    year = comp_year(comp)
    parts = []
    if comp.get("total"):
        parts.append("전체 " + short_ratio(comp["total"]))
    if comp.get("general"):
        parts.append("일반 " + short_ratio(comp["general"]))
    if comp.get("bachelor"):
        parts.append("학사 " + short_ratio(comp["bachelor"]))
    note = str(comp.get("note") or "").strip()
    if parts:
        main = " · ".join(parts)
        if comp.get("source"):
            sub = comp["source"]
        elif "재확인" in note:
            sub = "재확인 필요"
        elif "공시" in note:
            sub = "공시·재인용"
        else:
            sub = ""
        return year, main, sub
    if not note or note == "확인 불가":
        return year, "확인 불가", ""
    ratios = re.findall(r"(\d+(?:\.\d+)?)\s*:\s*1", note)
    main = (ratios[-1] + ":1") if ratios else note
    if "재확인" in note or "2차" in note or "언론" in note:
        sub = "2차 자료·재확인 필요"
    elif "공시" in note:
        sub = "대학알리미 공시·재인용"
    else:
        sub = ""
    return year, main, sub


def exam_text(u):
    sc = u.get("schedule") or {}
    ex = sc.get("exam")
    if ex:
        return str(ex)
    we = (u.get("writtenExam") or {}).get("general") or ""
    bits = []
    if "자체 필기 없음" in we:
        bits.append("자체 필기 없음")
    itv = sc.get("interview")
    if itv and itv != "확인 불가":
        bits.append("면접 " + str(itv))
    return " · ".join(bits) if bits else "확인 불가"


def track_flags(u):
    q = u.get("quota") or {}
    out = []
    if q.get("general"):
        out.append("general")
    if q.get("bachelor"):
        out.append("bachelor")
    other = q.get("other")
    if other and str(other).strip() not in ("-", "", "None"):
        out.append("other")
    return out


def eval_summary(u):
    evs = u.get("evaluation") or []
    gen = [e for e in evs if e.get("track") == "general"]
    chosen = gen if gen else evs
    out = []
    for e in chosen:
        stage = str(e.get("stage") or "").strip()
        el = str(e.get("elements") or "").strip()
        if not el:
            continue
        out.append(("%s: %s" % (stage, el)) if stage else el)
    if not gen and evs:
        trk = evs[0].get("track") or ""
        prefix = TRACK_LABEL.get(trk, trk)
        return (prefix + " — " + " / ".join(out)) if out else "확인 불가"
    return " / ".join(out) if out else "확인 불가"


def quota_short(u):
    q = u.get("quota") or {}
    g, b = q.get("general"), q.get("bachelor")
    return "일반 %s · 학사 %s" % (g if g else "미시행", b if b else "미시행")


def haystack(u, meta):
    ev = u.get("evaluation") or []
    ev_txt = " ".join("%s %s %s %s" % (e.get("track", ""), e.get("stage", ""), e.get("elements", ""), e.get("score", "")) for e in ev)
    we = u.get("writtenExam") or {}
    q = u.get("quota") or {}
    el = u.get("eligibility") or {}
    sc = u.get("schedule") or {}
    tracks = " ".join(TRACK_LABEL.get(t, t) for t in track_flags(u))
    comp = u.get("competition") or {}
    parts = [
        u.get("name"), u.get("id"), u.get("campus"), u.get("region"),
        q.get("general"), q.get("bachelor"), q.get("other"), q.get("note"),
        el.get("general"), el.get("bachelor"), el.get("minCredits"),
        ev_txt, we.get("general"), we.get("bachelor"), we.get("time"),
        u.get("english"), ENG_CAT.get(u.get("id"), ""), tracks,
        sc.get("application"), sc.get("exam"), sc.get("result"),
        comp.get("note"), comp.get("general"), comp.get("bachelor"), comp.get("total"),
        u.get("notes"),
    ]
    return re.sub(r"\s+", " ", " ".join(plain(x) for x in parts if x is not None)).strip().lower()


# ───────────────────────────────────────────────
#  공통 head / header / footer
# ───────────────────────────────────────────────
HEAD_TAGS = (
    '<link rel="icon" href="/favicon.ico" sizes="any" />\n'
    '<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png" />\n'
    '<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png" />\n'
    '<link rel="manifest" href="/manifest.webmanifest" />\n'
    '<meta name="apple-mobile-web-app-title" content="입시한입" />'
)


def head_html(title, desc, url, jsonlds, og_type="website", site_name="입시한입"):
    ld = "\n".join('<script type="application/ld+json">%s</script>' % json.dumps(j, ensure_ascii=False)
                   for j in jsonlds if j)
    return f"""<!DOCTYPE html>
<html lang="ko" data-theme="light">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}" />
<meta name="theme-color" content="{NAVY}" id="meta-theme" />
<link rel="canonical" href="{esc(url)}" />
<meta name="robots" content="index,follow,max-image-preview:large" />
<meta property="og:type" content="{og_type}" />
<meta property="og:title" content="{esc(title)}" />
<meta property="og:description" content="{esc(desc)}" />
<meta property="og:url" content="{esc(url)}" />
<meta property="og:site_name" content="{esc(site_name)}" />
<meta property="og:locale" content="ko_KR" />
<meta property="og:image" content="{OG_IMAGE}" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta property="og:image:alt" content="{OG_IMAGE_ALT}" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="{esc(title)}" />
<meta name="twitter:description" content="{esc(desc)}" />
<meta name="twitter:image" content="{OG_IMAGE}" />
{HEAD_TAGS}
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin />
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" />
<link rel="stylesheet" href="/landing.css" />
<!-- Google tag (gtag.js) — 통합 사이트는 정시한입 GA4 속성(G-MZ5B4J0HXY)으로 집계 -->
<script async src="https://www.googletagmanager.com/gtag/js?id={GA}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{GA}');
</script>
{ld}
</head>"""


BRAND_NAME = "편입한입"
BRAND_SUB = "대학별 2027 편입모집요강"
YT_URL = "https://www.youtube.com/@jeongsihanip"
YT_LABEL = "정시한입 유튜브 채널"
SITE_ITEMS = [
    ("jeongsi", "/jeongsi/", "정시", "정시한입(정시모집) 사이트로 이동"),
    ("susi", "/susi/", "수시", "수시한입(수시모집) 사이트로 이동"),
    ("transfer", "/transfer/", "편입", "편입한입(2027 편입 모집요강 비교)으로 이동"),
    ("graduate", "/graduate/", "대학원", "대학원한입(대학원 제도·2027 전기 모집요강 비교)으로 이동"),
]


def header_html(active):
    """정시·수시(07 다이내믹 코발트)와 동일한 헤더: 섹션 브랜드 + [정시|수시|편입|대학원] 전환 + [해|달] 세그먼트 + 유튜브 원형 버튼."""
    items = []
    for key, href, label, aria in SITE_ITEMS:
        if key == active:
            items.append('<span class="ss-item is-on" aria-current="page">%s</span>' % label)
        else:
            items.append('<a class="ss-item" href="%s" aria-label="%s">%s</a>' % (href, aria, label))
    site_switch = "\n      ".join(items)
    return f"""<header class="top">
  <div class="wrap top-in">
    <a class="brand" href="/" aria-label="입시한입 홈으로 이동">
      <img class="brand-ic" src="/icons/icon-192.png" alt="" aria-hidden="true" width="28" height="28" />
      <span><b>{BRAND_NAME}</b><small>{BRAND_SUB}</small></span>
    </a>
    <nav class="site-switch" aria-label="입시 시기 전환">
      {site_switch}
    </nav>
    <div class="theme-switch" role="group" aria-label="화면 테마 선택">
      <button type="button" data-theme-set="light" aria-pressed="true" title="화이트 모드">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M18.7 5.3l-1.6 1.6M6.9 17.1l-1.6 1.6"/></svg>
        <span>라이트</span>
      </button>
      <button type="button" data-theme-set="dark" id="theme-btn" aria-pressed="false" title="다크 모드">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M20.5 14.6A8.5 8.5 0 1 1 9.4 3.5a6.9 6.9 0 0 0 11.1 11.1Z"/></svg>
        <span>다크</span>
      </button>
    </div>
    <a class="ch-link" href="{YT_URL}" target="_blank" rel="noopener" aria-label="{YT_LABEL}">
      <svg viewBox="0 0 24 24" fill="currentColor"><path d="M21.6 7.2a2.5 2.5 0 0 0-1.8-1.8C18.1 5 12 5 12 5s-6.1 0-7.8.4A2.5 2.5 0 0 0 2.4 7.2C2 8.9 2 12 2 12s0 3.1.4 4.8a2.5 2.5 0 0 0 1.8 1.8C5.9 19 12 19 12 19s6.1 0 7.8-.4a2.5 2.5 0 0 0 1.8-1.8C22 15.1 22 12 22 12s0-3.1-.4-4.8ZM10 15.2V8.8L15.5 12 10 15.2Z"/></svg>
      <span>유튜브</span>
    </a>
  </div>
</header>"""


def mnav_html(active):
    """모바일(≤700px) 하단 고정 탭바 — 정시·수시 허브와 동일한 4칸(대문 없음)."""
    def item(href, key, label):
        if key == active:
            return f'<a class="is-on" href="{href}" aria-current="page">{label}</a>'
        return f'<a href="{href}">{label}</a>'
    return ('<nav class="m-nav" aria-label="빠른 이동">'
            + item('/jeongsi/', 'jeongsi', '정시')
            + item('/susi/', 'susi', '수시')
            + item('/transfer/', 'transfer', '편입')
            + item('/graduate/', 'graduate', '대학원')
            + '</nav>')


THEME_SCRIPT = """<script>
(function(){
  var KEY='ipsihanip-theme', root=document.documentElement;
  var btns=[].slice.call(document.querySelectorAll('[data-theme-set]'));
  var META_LIGHT='#0F766E', META_DARK='#115E59';
  function apply(t){
    root.setAttribute('data-theme',t);
    btns.forEach(function(b){ b.setAttribute('aria-pressed', String(b.getAttribute('data-theme-set')===t)); });
    var m=document.getElementById('meta-theme'); if(m) m.setAttribute('content', t==='dark'?META_DARK:META_LIGHT);
  }
  var saved=null; try{ saved=localStorage.getItem(KEY); }catch(e){}
  apply(saved==='dark'?'dark':'light');
  btns.forEach(function(b){ b.addEventListener('click',function(){ var n=b.getAttribute('data-theme-set'); apply(n); try{ localStorage.setItem(KEY,n); }catch(e){} }); });
})();
(function(){
  var b=document.createElement('button'); b.type='button'; b.className='to-top';
  b.setAttribute('aria-label','페이지 맨 위로'); b.textContent='↑ 맨 위로';
  document.body.appendChild(b);
  b.addEventListener('click',function(){ window.scrollTo({top:0,behavior:'smooth'}); });
  window.addEventListener('scroll',function(){ b.classList.toggle('show',(window.pageYOffset||0)>700); },{passive:true});
})();
/* 2026-12-29: 원서접수 마감일 기준으로 ‘마감 / D-n’ 배지 — 오늘 날짜(Asia/Seoul)로 클라이언트에서 계산 */
(function(){
  function todayISO(){
    try{ return new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date()); }
    catch(e){ var d=new Date(); return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2); }
  }
  var today = todayISO();
  function days(a,b){ return Math.round((Date.parse(b+'T00:00:00Z')-Date.parse(a+'T00:00:00Z'))/86400000); }
  function badge(due){
    var d = days(today, due);
    if (d < 0) return '<span class="due-badge closed" title="원서 마감일 '+due+' (지난 일정 · 여러 차수면 마지막 차수 기준)">마감</span>';
    if (d === 0) return '<span class="due-badge open today" title="원서 마감일 '+due+' (여러 차수면 마지막 차수 기준)">오늘 마감</span>';
    return '<span class="due-badge open" title="원서 마감일 '+due+' (여러 차수면 마지막 차수 기준)">D-'+d+'</span>';
  }
  [].forEach.call(document.querySelectorAll('tr[data-due]'), function(tr){
    var due = tr.getAttribute('data-due'); if(!due) return;
    var td = tr.querySelector('td[data-label="원서 마감"], td[data-label="원서 접수"]'); if(!td) return;
    var host = td.querySelector('.clamp') || td;
    host.insertAdjacentHTML('afterend', ' ' + badge(due));
  });
  [].forEach.call(document.querySelectorAll('.fact[data-due]'), function(f){
    var due = f.getAttribute('data-due'); if(!due) return;
    var dd = f.querySelector('dd'); if(!dd) return;
    dd.insertAdjacentHTML('beforeend', ' ' + badge(due));
  });
})();
</script>"""


# ───────────────────────────────────────────────
#  허브 페이지
# ───────────────────────────────────────────────
HUB_FILTER_JS = r"""<script>
(function(){
  var qEl=document.getElementById('q');
  var clearBtn=document.getElementById('clear');
  var countEl=document.getElementById('count');
  var resetBtn=document.getElementById('filter-reset');
  var resetRow=resetBtn?resetBtn.closest('.filter-reset-row'):null;
  var emptyEl=document.getElementById('empty');
  var suggestEl=document.getElementById('suggest');
  var tableEl=document.getElementById('compare-table');
  var tbodyEl=tableEl?tableEl.querySelector('tbody'):null;
  var rows=[].slice.call(document.querySelectorAll('#compare-table tbody tr'));
  var chips=[].slice.call(document.querySelectorAll('.chip[data-filter]'));
  var total=rows.length;
  var KEYS=__KEYS__;
  var state={q:''};
  KEYS.forEach(function(k){ state[k]='전체'; });
  function esc(s){ return String(s==null?'':s).replace(/[&<>"']/g,function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
  function norm(s){ return String(s||'').toLowerCase().replace(/\s+/g,' ').trim(); }
  /* 약칭 검색(search.js): 대학명 별칭(건대·연대·SNU…) + 행의 data-text(전형·일정·영어 등 키워드) */
  var items=rows.map(function(tr){
    var a=tr.querySelector('.u-link');
    return { id:tr.getAttribute('data-id')||'', row:tr, name:a?a.textContent.trim():'', departments:[tr.getAttribute('data-text')||''] };
  });
  var searchCache={q:null,res:null};
  function searchMap(q){
    var key=String(q||'').trim().toLowerCase();
    if(searchCache.q===key && searchCache.res) return searchCache.res;
    var map={};
    if(key && window.IpsihanipSearch){
      IpsihanipSearch.searchUniversities(items,key).forEach(function(r){ map[r.item.id]=r; });
    }
    searchCache={q:key,res:map};
    return map;
  }
  function suggestFor(q){
    if(!window.IpsihanipSearch) return null;
    return IpsihanipSearch.suggestQuery(items,q);
  }
  function reorder(list){
    if(!tbodyEl) return;
    var rest=rows.filter(function(tr){ return list.indexOf(tr)<0; });
    list.concat(rest).forEach(function(tr){ tbodyEl.appendChild(tr); });
  }
  function applyUrl(){
    try{
      var p=new URLSearchParams();
      if(state.q) p.set('q',state.q);
      KEYS.forEach(function(k){ if(state[k]!=='전체') p.set(k,state[k]); });
      var qs=p.toString();
      history.replaceState(null,'',location.pathname+(qs?'?'+qs:'')+location.hash);
    }catch(e){}
  }
  function render(){
    var q=state.q.trim();
    var smap=q?searchMap(q):null;
    var shown=0, matched=[];
    rows.forEach(function(tr){
      var ok=true;
      for(var i=0;i<KEYS.length && ok;i++){
        var k=KEYS[i], v=state[k];
        if(v==='전체') continue;
        if(k==='track'){ if((tr.getAttribute('data-track')||'').split(' ').indexOf(v)<0) ok=false; }
        else if(tr.getAttribute('data-'+k)!==v) ok=false;
      }
      if(ok && q && !smap[tr.getAttribute('data-id')||'']) ok=false;
      tr.hidden=!ok;
      if(ok){ shown++; matched.push(tr); }
    });
    /* 검색어가 있으면 추천순 = search.js 점수 순(동점은 원래 표 순서), 없으면 원래 표 순서로 되돌림 */
    if(q && matched.length>1){
      matched=matched.slice().sort(function(a,b){
        var sa=smap[a.getAttribute('data-id')||''].score, sb=smap[b.getAttribute('data-id')||''].score;
        return sb-sa;
      });
      reorder(matched);
    } else if(!q){
      reorder(rows);
    }
    var hasCond=!!q;
    KEYS.forEach(function(k){ if(state[k]!=='전체') hasCond=true; });
    countEl.innerHTML = shown===total
      ? '<b>'+total+'</b>개 대학'
      : '<b>'+shown+'</b> / '+total+'개 대학 <span class="muted">(조건에 맞는 대학)</span>';
    if(emptyEl) emptyEl.hidden = shown>0;
    if(suggestEl){
      var hasAny = q ? Object.keys(smap).length>0 : false;
      var sug = (shown===0 && q && !hasAny) ? suggestFor(q) : null;
      if(sug){
        suggestEl.innerHTML='<button type="button" class="chip suggest" data-suggest="'+esc(sug)+'">‘'+esc(sug)+'’를 찾으셨나요?</button>';
        suggestEl.hidden=false;
      } else { suggestEl.hidden=true; suggestEl.innerHTML=''; }
    }
    if(tableEl) tableEl.style.display = shown>0 ? '' : 'none';
    if(resetBtn) resetBtn.hidden = !hasCond;
    if(resetRow) resetRow.hidden = !hasCond;
    chips.forEach(function(c){
      var f=c.getAttribute('data-filter');
      c.setAttribute('aria-pressed', String(state[f]===c.getAttribute('data-value')));
    });
    if(clearBtn) clearBtn.hidden = !state.q;
  }
  chips.forEach(function(c){
    c.addEventListener('click',function(){
      var f=c.getAttribute('data-filter'); state[f]=c.getAttribute('data-value'); applyUrl(); render();
    });
  });
  qEl.addEventListener('input',function(){ state.q=qEl.value.trim(); applyUrl(); render(); });
  if(clearBtn) clearBtn.addEventListener('click',function(){ qEl.value=''; state.q=''; applyUrl(); render(); qEl.focus(); });
  [].forEach.call(document.querySelectorAll('[data-kw]'),function(b){
    b.addEventListener('click',function(){ qEl.value=b.getAttribute('data-kw'); state.q=qEl.value; applyUrl(); render(); });
  });
  document.addEventListener('click',function(e){
    var s=e.target.closest?e.target.closest('[data-suggest]'):null;
    if(!s) return;
    qEl.value=s.getAttribute('data-suggest'); state.q=qEl.value; applyUrl(); render();
  });
  function resetAll(){
    qEl.value=''; state.q='';
    KEYS.forEach(function(k){ state[k]='전체'; });
    applyUrl(); render();
  }
  if(resetBtn) resetBtn.addEventListener('click',resetAll);
  [].forEach.call(document.querySelectorAll('[data-reset-filters]'),function(b){ b.addEventListener('click',resetAll); });
  document.addEventListener('keydown',function(e){
    var tag=(document.activeElement&&document.activeElement.tagName)||'';
    if(e.key==='/' && tag!=='INPUT' && tag!=='TEXTAREA' && tag!=='SELECT'){ e.preventDefault(); qEl.focus(); }
    if(e.key==='Escape' && document.activeElement===qEl){ qEl.value=''; state.q=''; applyUrl(); render(); }
  });
  try{
    var p=new URLSearchParams(location.search);
    if(p.get('q')){ state.q=p.get('q'); qEl.value=state.q; }
    KEYS.forEach(function(k){
      var v=p.get(k); if(!v) return;
      var ok=false;
      chips.forEach(function(c){ if(c.getAttribute('data-filter')===k && c.getAttribute('data-value')===v) ok=true; });
      if(ok) state[k]=v;
    });
  }catch(e){}
  render();
})();
</script>"""


def build_hub(data):
    meta = data["meta"]
    unis = data["universities"]
    updated = meta.get("updated") or date.today().isoformat()
    n = len(unis)

    rows_html = []
    for u in unis:
        q = u.get("quota") or {}
        eng = ENG_CAT.get(u["id"], "확인 필요")
        tracks = track_flags(u)
        year, cmain, csub = comp_summary(u.get("competition"))
        ev = eval_summary(u)
        badge_cls = "strong" if eng in ("필수", "반영") else ("warn" if eng == "확인 필요" else "")
        g = q.get("general")
        b = q.get("bachelor")
        other = q.get("other")
        quota_cell = ('<span class="num"><span class="lab">일반</span>%s</span><br>'
                      '<span class="num"><span class="lab">학사</span>%s</span>') % (
            (str(g) + "명") if g else "미시행", (str(b) + "명") if b else "미시행")
        if other and str(other).strip() not in ("-", ""):
            quota_cell += '<span class="cell-sub">그 외: %s</span>' % esc(other)
        eng_cell = '<div class="badge-row"><span class="badge %s">%s</span></div><div class="clamp">%s</div>' % (
            badge_cls, esc(eng), esc(val(u.get("english"))))
        comp_cell = '<span class="comp-year">%s</span>%s' % (esc(year), esc(cmain))
        if csub:
            comp_cell += '<span class="cell-sub">%s</span>' % esc(csub)
        rows_html.append(
            '<tr data-id="{id}" data-region="{region}" data-track="{tracks}" data-eng="{eng}" data-text="{text}" data-due="{due}">'
            '<td class="col-name" data-label="대학">'
            '<a class="u-link" href="u/{id}.html">{name}</a>'
            '<span class="cell-sub">{campus} · {region}</span>'
            '<span class="cell-links"><a href="/jeongsi/u/{id}.html" aria-label="{name} 정시한입 모집요강">정시</a><a href="/susi/u/{id}.html" aria-label="{name} 수시한입 모집요강">수시</a></span>'
            '</td>'
            '<td data-label="일반/학사 인원">{quota}</td>'
            '<td data-label="선수학점"><div class="clamp">{mincredits}</div></td>'
            '<td data-label="전형 핵심"><div class="clamp">{ev}</div></td>'
            '<td data-label="공인영어">{engcell}</td>'
            '<td data-label="원서 마감"><div class="clamp">{app}</div></td>'
            '<td data-label="고사일"><div class="clamp">{exam}</div></td>'
            '<td data-label="합격 발표"><div class="clamp">{result}</div></td>'
            '<td data-label="경쟁률">{comp}</td>'
            '</tr>'.format(
                id=esc(u["id"]), region=esc(u.get("region", "")), tracks=esc(" ".join(tracks)), eng=esc(eng),
                text=esc(haystack(u, meta)), name=esc(u["name"]),
                due=esc(due_iso((u.get("schedule") or {}).get("application"))),
                campus=esc(u.get("campus") or ""), quota=quota_cell,
                mincredits=esc(val((u.get("eligibility") or {}).get("minCredits"), "원문 확인 필요")),
                ev=rich(ev), engcell=eng_cell,
                app=esc(val((u.get("schedule") or {}).get("application"))),
                exam=esc(exam_text(u)),
                result=esc(val((u.get("schedule") or {}).get("result"))),
                comp=comp_cell))

    region_counts = {}
    for u in unis:
        region_counts[u.get("region", "")] = region_counts.get(u.get("region", ""), 0) + 1

    def region_chips():
        out = ['<button class="chip" type="button" data-filter="region" data-value="전체" aria-pressed="true">전체</button>']
        for r in REGION_ORDER:
            if region_counts.get(r):
                out.append('<button class="chip" type="button" data-filter="region" data-value="%s" aria-pressed="false">%s</button>'
                           % (esc(r), esc(r)))
        return "".join(out)

    def track_chips():
        out = ['<button class="chip" type="button" data-filter="track" data-value="전체" aria-pressed="true">전체</button>']
        for key, label in TRACK_FILTER:
            out.append('<button class="chip" type="button" data-filter="track" data-value="%s" aria-pressed="false">%s</button>'
                       % (key, esc(label)))
        return "".join(out)

    def eng_chips():
        out = ['<button class="chip" type="button" data-filter="eng" data-value="전체" aria-pressed="true">전체</button>']
        for cat in ENG_ORDER:
            out.append('<button class="chip" type="button" data-filter="eng" data-value="%s" aria-pressed="false">%s</button>'
                       % (esc(cat), esc(cat)))
        return "".join(out)

    u_links = "".join('<li><a href="u/%s.html">%s</a></li>' % (esc(u["id"]), esc(u["name"])) for u in unis)
    eng_legend = "".join('<li><b>%s</b> — %s</li>' % (esc(k), esc(v)) for k, v in ENG_NOTE)

    title = "편입한입 — 2027 편입 모집요강 비교 (%d개 대학) | 입시한입" % n
    desc = ("2027학년도 전기 편입학 모집요강을 %d개 대학 기준으로 비교합니다. 일반·학사편입 모집인원, 선수학점, "
            "전형 요소, 공인영어 요건, 원서 마감·고사·합격 발표 일정, 경쟁률(기준 연도 표기)을 한 표에서 확인하고 "
            "대학별 상세 페이지와 공식 모집요강 원문으로 이어집니다. 공개 자료 참고용이며 합격을 보장하지 않습니다.") % n
    url = BASE + "/"
    jsonlds = [
        {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": url,
         "description": desc, "inLanguage": "ko", "dateModified": updated,
         "isPartOf": {"@type": "WebSite", "name": "입시한입", "url": "https://ipsihanip.github.io/"}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "입시한입", "item": "https://ipsihanip.github.io/"},
            {"@type": "ListItem", "position": 2, "name": "편입한입", "item": url}]},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": "편입한입은 어떤 정보를 보여주나요?",
             "acceptedAnswer": {"@type": "Answer", "text": "2027학년도 전기 편입학 모집요강을 공개한 %d개 대학의 모집인원·선수학점·전형 요소·공인영어 요건·일정·경쟁률(기준 연도 표기)을 항목별 비교표로 정리해 보여줍니다. 대학을 하나의 점수로 합산·서열화하지 않습니다." % n}},
            {"@type": "Question", "name": "경쟁률은 어느 학년도 기준인가요?",
             "acceptedAnswer": {"@type": "Answer", "text": "2027학년도 실제 접수 결과가 확인된 대학은 2027학년도로, 나머지는 2026학년도 대학알리미 공시·보도 재인용으로 연도를 표기했습니다. 원문 재확인이 필요한 값이 있으므로 대학알리미 원표·입학처 공지에서 확인하세요."}},
            {"@type": "Question", "name": "편입한입의 정보는 합격을 보장하나요?",
             "acceptedAnswer": {"@type": "Answer", "text": "아니요. 각 대학 입학처 모집요강을 요약한 참고용 자료이며 공식 모집요강 원문을 대체하지 않습니다. 지원 전 반드시 해당 대학 입학처의 최신 모집요강 원문을 확인하세요."}}]},
    ]

    html = "\n".join([
        head_html(title, desc, url, jsonlds),
        '<body class="transfer hub">',
        '<a class="skip" href="#list">대학 비교표로 바로가기</a>',
        header_html("transfer"),
        '<div class="hero-band">',
        '  <div class="wrap hero">',
        '    <h1>2027학년도<br><em>대학별 편입모집요강</em> 한 곳에</h1>',
        '    <p class="hero-sub">%d개 대학 편입 전형·공인영어·인원 한눈에</p>' % n,
        '    <div class="stats"><span class="stat"><b>%d</b>개 대학</span><span class="stat">기준일 <b>%s</b></span></div>' % (n, esc(str(updated).replace("-", "."))),
        '  </div>',
        '</div>',
        '<section class="wrap hub-sheet" id="search-top" aria-label="대학 검색·필터">',
        '  <div class="search">',
        '    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
        '    <input id="q" type="search" inputmode="search" autocomplete="off" enterkeyhint="search" aria-keyshortcuts="/" title="‘/’ 키로 검색창에 바로 입력" placeholder="대학명·지역·전형 검색 (예: 건국대, 공인영어, 학사편입)" aria-label="대학명 또는 전형 검색" aria-controls="compare-table" />',
        '    <button class="clear" id="clear" type="button" aria-label="검색어 지우기" hidden>✕</button>',
        '  </div>',
        '  <div class="fgroup kw" role="group" aria-label="인기 검색어">',
        '    <span class="fg-label">인기 검색</span>',
        '    <div class="fg-chips">',
        '      <button class="chip" type="button" data-kw="건국대">건국대</button>',
        '      <button class="chip" type="button" data-kw="서울대">서울대</button>',
        '      <button class="chip" type="button" data-kw="부산대">부산대</button>',
        '      <button class="chip" type="button" data-kw="학사편입">학사편입</button>',
        '      <button class="chip" type="button" data-kw="공인영어">공인영어</button>',
        '      <button class="chip" type="button" data-kw="군위탁">군위탁</button>',
        '    </div>',
        '  </div>',
        '  <div class="fgrid">',
        '    <div class="fgroup" role="group" aria-label="지역 필터">',
        '      <span class="fg-label">지역</span>',
        '      <div class="fg-chips">%s</div>' % region_chips(),
        '    </div>',
        '    <div class="fgroup" role="group" aria-label="전형 유형 필터">',
        '      <span class="fg-label">전형 유형</span>',
        '      <div class="fg-chips">%s</div>' % track_chips(),
        '    </div>',
        '    <div class="fgroup" role="group" aria-label="공인영어 반영 여부 필터">',
        '      <span class="fg-label">공인영어</span>',
        '      <div class="fg-chips">%s</div>' % eng_chips(),
        '    </div>',
        '  </div>',
        '  <div class="fgroup filter-reset-row"><button class="chip filter-reset" type="button" id="filter-reset" hidden>검색·필터 초기화</button></div>',
        '</section>',
        '<main class="wrap" id="main">',
        '  <section id="list" aria-label="대학 비교표">',
        '  <p class="result-note">대학 표시 순서는 권역·자료 정리 순서이며 대학 서열이 아닙니다. 모집요강 원문을 요약한 참고용 정보이므로 지원 전 각 대학 입학처 원문을 확인하세요.</p>',
        '  <div class="count-row"><div class="count" id="count" role="status" aria-live="polite"><b>%d</b>개 대학</div></div>' % n,
        '  <div class="table-wrap">',
        '  <table class="compare" id="compare-table">',
        '    <caption>2027학년도 전기 편입학 모집요강 비교표 · 기준일 %s · 경쟁률은 연도 표기(2027 실제 접수 / 2026 공시·재인용) · ‘확인 불가’는 공개 자료에서 확인하지 못한 항목입니다.</caption>' % esc(updated),
        '    <colgroup><col style="width:12%"><col style="width:9%"><col style="width:10%"><col style="width:19%"><col style="width:13%"><col style="width:12%"><col style="width:9%"><col style="width:8%"><col style="width:8%"></colgroup>',
        '    <thead><tr><th>대학</th><th>일반/학사 인원</th><th>선수학점</th><th>전형 핵심</th><th>공인영어</th><th>원서 마감</th><th>고사일</th><th>합격 발표</th><th>경쟁률</th></tr></thead>',
        '    <tbody>',
        "\n".join(rows_html),
        '    </tbody>',
        '  </table>',
        '  </div>',
        '  <div class="empty" id="empty" hidden>조건에 맞는 대학이 없습니다. 검색어나 필터를 바꾸거나 초기화해 보세요.<div id="suggest" class="suggest-row" hidden></div><br><button class="btn" type="button" data-reset-filters>검색·필터 초기화</button></div>',
        '  </section>',
        '  <details class="u-links"><summary>대학별 편입 모집요강 바로가기 · <b>%d개 대학</b></summary><ul>%s</ul></details>' % (n, u_links),
        '  <section class="card" id="guide">',
        '    <h2>자료 기준 · 출처 · 참고용 안내</h2>',
        '    <p class="page-desc">2027학년도 전기(1학기) 편입학 모집요강을 공개한 %d개 대학을 한 표에서 비교합니다. 대학마다 전형 방식·필기 과목·공인영어 요건이 달라 하나의 점수로 줄 세우지 않고, 모집인원·선수학점·전형 요소·공인영어·일정·경쟁률을 항목별로 나란히 정리했습니다.</p>' % n,
        '    <p class="src-line">자료 기준 — <b>2027학년도 전기 편입학 모집요강</b>(2026년 12월 공개분) · 경쟁률은 <b>2027학년도 실제 접수</b> 확인분과 <b>2026학년도 대학알리미 공시·재인용</b>(연도 표기) · 확인하지 못한 항목은 ‘확인 불가’ · <b>참고용</b>, 최종 확인은 각 대학 입학처 모집요강 원문</p>',
        '    <ul class="notice-list">',
        '      <li><b>1차 출처</b> — 각 대학 입학처가 공개한 2027학년도 전기 편입학 모집요강·공지, 대학알리미(대학정보공시) 편입학 선발 결과. 대학별 상세 페이지의 ‘공식 자료’에 원문 링크를 모두 걸어 두었습니다.</li>',
        '      <li><b>2차 참고</b> — 민간 편입정보 사이트는 모집요강 원문과 대조한 경우에만 보조 출처로 사용했고, 출처 목록에 ‘2차’로 표시했습니다. 원문 재확인이 필요한 값은 ‘확인 필요’로 표기했습니다.</li>',
        '      <li><b>공인영어 구분</b> — 필수·반영·일부 모집단위·기준 없음·확인 필요로 나눈 것은 각 대학 공개 요강의 <b>공인영어 요건 요약</b>을 기준으로 정리한 것입니다.</li>',
        '      <li><b>경쟁률</b> — 2027학년도는 실제 접수 결과가 확인된 대학(건국대·동국대 등)만, 나머지는 2026학년도 대학알리미 공시·보도 재인용이며 연도를 함께 표기했습니다. 원문 재확인을 권장합니다.</li>',
        '      <li><b>면책</b> — %s</li>' % esc(meta.get("disclaimer") or DEFAULT_DISCLAIMER),
        '    </ul>',
        '    <div class="cta" style="margin-top:12px">',
        '      <a class="btn primary" href="/jeongsi/">정시한입 보기</a>',
        '      <a class="btn" href="/susi/">수시한입 보기</a>',
        '      <a class="btn" href="/graduate/">대학원한입 보기</a>',
        '    </div>',
        '  </section>',
        '  <p class="disc">%s</p>' % esc(meta.get("disclaimer") or DEFAULT_DISCLAIMER),
        '</main>',
        '<footer>',
        '  <div class="wrap">',
        '    <p>입시한입 · 편입한입 · <a href="/jeongsi/">정시한입</a> · <a href="/susi/">수시한입</a> · <a href="/graduate/">대학원한입</a> · <a href="/">입시한입 홈</a></p>',
        '    <p>자료 출처: 각 대학 입학처 2027학년도 전기 편입학 모집요강·공지, 대학알리미 공시. 본 사이트는 대학 공식 사이트가 아니며 대학 로고·모집요강 원문을 복제하지 않습니다. · 기준일 %s</p>' % esc(updated),
        '  </div>',
        '</footer>',
        '<script src="/search.js"></script>',
        HUB_FILTER_JS.replace("__KEYS__", '["region","track","eng"]'),
        THEME_SCRIPT,
        mnav_html("transfer"),
        '</body>',
        '</html>',
        '',
    ])
    path = os.path.join(SECTION_DIR, "index.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return len(html.encode("utf-8"))


# ───────────────────────────────────────────────
#  대학별 페이지
# ───────────────────────────────────────────────
def faq_for(u, meta):
    name = u["name"]
    q = u.get("quota") or {}
    el = u.get("eligibility") or {}
    sc = u.get("schedule") or {}
    en = plain(val(u.get("english")))
    items = []
    app = sc.get("application") or "확인 불가"
    items.append(("%s 2027학년도 편입 원서접수 기간은?" % name,
                  "2027학년도 전기 %s 편입학 원서접수 일정은 ‘%s’입니다. 마감 시각과 변경 여부는 대학 입학처 모집요강 원문에서 확인하세요." % (name, app)))
    g, b = q.get("general"), q.get("bachelor")
    other = q.get("other")
    other_txt = ""
    if other and str(other).strip() not in ("-", ""):
        other_txt = " 그 외 전형은 ‘%s’입니다." % other
    items.append(("%s 2027 편입 모집인원은?" % name,
                  "공개된 요강 기준 일반편입 %s, 학사편입 %s입니다.%s 세부 모집단위 인원은 입학처 모집요강에서 확인하세요." % (
                      ("%s명" % g) if g else "미시행", ("%s명" % b) if b else "미시행", other_txt)))
    mc = plain(val(el.get("minCredits"), "원문 확인 필요"))
    items.append(("%s 편입 선수학점 기준은?" % name,
                  "요약 기준 ‘%s’입니다. 단과대·모집단위별로 기준이 다를 수 있으니 지원 전 모집요강 원문에서 확인하세요." % mc))
    items.append(("%s 편입 공인영어 요건은?" % name,
                  "%s 공개 자료 기준 ‘%s’입니다(구분: %s). 인정 시험·최저점·유효기간은 입학처 모집요강 원문을 확인하세요." % (
                      name, en[:220], ENG_CAT.get(u["id"], "확인 필요"))))
    return items[:4]


def build_u(u, data, all_unis, grad_ids, jeongsi_ids, susi_ids, today):
    meta = data["meta"]
    uid = u["id"]
    name = u["name"]
    url = "%s/u/%s.html" % (BASE, uid)
    q = u.get("quota") or {}
    el = u.get("eligibility") or {}
    evs = u.get("evaluation") or []
    we = u.get("writtenExam") or {}
    sc = u.get("schedule") or {}
    comp = u.get("competition") or {}
    sources = u.get("sources") or []
    eng = ENG_CAT.get(uid, "확인 필요")
    eng_cls = "strong" if eng in ("필수", "반영") else ("warn" if eng == "확인 필요" else "")
    tracks = track_flags(u)
    updated = meta.get("updated") or today
    disclaimer = meta.get("disclaimer") or DEFAULT_DISCLAIMER

    # 요약 수치
    g, b = q.get("general"), q.get("bachelor")
    other = q.get("other")
    quota_badges = []
    for t in tracks:
        quota_badges.append('<span class="badge">%s</span>' % esc(TRACK_LABEL.get(t, t)))

    title = "%s 2027학년도 편입학 모집요강 요약 | 편입한입" % name
    desc = ("%s 2027학년도 전기 편입학 모집요강 요약 — 일반·학사편입 모집인원, 선수학점, 전형 요소·필기고사, 공인영어 요건, "
            "원서접수·고사·합격 발표 일정, 경쟁률(기준 연도 표기). 각 대학 입학처 공개 자료를 요약한 참고용이며 공식 모집요강 원문을 대체하지 않습니다.") % name
    faqs = faq_for(u, meta)
    jsonlds = [
        {"@context": "https://schema.org", "@type": "WebPage",
         "name": "%s 2027학년도 편입학 모집요강 요약" % name, "url": url, "description": desc,
         "inLanguage": "ko", "dateModified": updated,
         "isPartOf": {"@type": "WebSite", "name": "입시한입", "url": "https://ipsihanip.github.io/"},
         "about": {"@type": "CollegeOrUniversity", "name": name}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "입시한입", "item": "https://ipsihanip.github.io/"},
            {"@type": "ListItem", "position": 2, "name": "편입한입", "item": BASE + "/"},
            {"@type": "ListItem", "position": 3, "name": name, "item": url}]},
        {"@context": "https://schema.org", "@type": "FAQPage",
         "mainEntity": [{"@type": "Question", "name": qq,
                         "acceptedAnswer": {"@type": "Answer", "text": aa}} for qq, aa in faqs]},
    ]

    # ── 핵심 요약 facts ──
    facts = [
        ("캠퍼스·지역", " · ".join([x for x in [u.get("campus"), u.get("region")] if x]) or "확인 불가"),
        ("일반편입", ("%s명" % g) if g else "미시행"),
        ("학사편입", ("%s명" % b) if b else "미시행"),
    ]
    if other and str(other).strip() not in ("-", ""):
        facts.append(("그 외 전형", str(other)))
    facts += [
        ("선수학점", val(el.get("minCredits"), "원문 확인 필요")),
        ("공인영어", "%s — %s" % (eng, val(u.get("english")))),
        ("원서 마감", val(sc.get("application"))),
        ("합격 발표", val(sc.get("result"))),
    ]
    due = due_iso(sc.get("application"))
    facts_html = "".join('<div class="fact"%s><dt>%s</dt><dd>%s</dd></div>' % (
        (' data-due="%s"' % esc(due)) if (k == "원서 마감" and due) else '', esc(k), rich(v)) for k, v in facts)
    quota_note = q.get("note")
    quota_note_html = ('<p class="note-block">※ 모집인원 상세: %s</p>' % rich(quota_note)) if quota_note else ""
    notes = u.get("notes")
    notes_html = ('<h3>전형료 · 기타</h3><p class="note-block" style="font-size:12px;color:var(--body)">%s</p>' % rich(notes)) if notes else ""

    # ── 지원자격 ──
    el_rows = []
    for k, lab in [("general", "일반편입"), ("bachelor", "학사편입")]:
        if el.get(k) is not None:
            el_rows.append('<div class="fact"><dt>%s</dt><dd>%s</dd></div>' % (lab, rich(el.get(k))))
    el_rows.append('<div class="fact"><dt>선수학점</dt><dd>%s</dd></div>' % rich(val(el.get("minCredits"), "원문 확인 필요")))
    el_html = "".join(el_rows)

    # ── 전형 요소 표 ──
    trs = []
    for e in evs:
        trk = TRACK_LABEL.get(e.get("track"), e.get("track") or "")
        trs.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            esc(trk), rich(val(e.get("stage"), "-")), rich(val(e.get("elements"), "-")), rich(val(e.get("score"), "-"))))
    ev_table = ('<div class="tbl-scroll"><table class="data">'
                '<caption>전형 단계별 요소·배점은 하나의 점수로 합산하지 않고 데이터 그대로 정리했습니다. 대학·모집단위별 세부 배점은 입학처 모집요강 원문을 확인하세요.</caption>'
                '<thead><tr><th style="width:16%%">전형</th><th style="width:18%%">단계·구분</th><th style="width:40%%">전형 요소</th><th style="width:26%%">배점·비고</th></tr></thead>'
                '<tbody>%s</tbody></table></div>' % "".join(trs)) if trs else '<p class="empty">전형 요소 데이터가 등록되지 않았습니다. 입학처 모집요강을 확인하세요.</p>'

    we_facts = [
        ("일반편입 필기", val(we.get("general"), "해당 없음")),
        ("학사편입 필기", val(we.get("bachelor"), "해당 없음")),
        ("고사 일시", val(we.get("time"), "-")),
    ]
    we_html = "".join('<div class="fact"><dt>%s</dt><dd>%s</dd></div>' % (esc(k), rich(v)) for k, v in we_facts)

    # ── 일정 ──
    sch_rows = []
    for key, lab in SCHED_LABEL:
        if sc.get(key):
            att = ' data-due="%s"' % esc(due) if (key == "application" and due) else ''
            sch_rows.append('<div class="fact"%s><dt>%s</dt><dd>%s</dd></div>' % (att, esc(lab), rich(sc.get(key))))
    for key, vv in sc.items():
        if key not in dict(SCHED_LABEL) and vv:
            sch_rows.append('<div class="fact"><dt>%s</dt><dd>%s</dd></div>' % (esc(key), rich(vv)))
    sch_html = "".join(sch_rows)
    if not any(sc.get(k) for k, _ in SCHED_LABEL):
        sch_html = '<p class="empty">공개 자료에서 일정을 확인하지 못했습니다 — 입학처 모집요강 원문 확인이 필요합니다.</p>'

    # ── 경쟁률 ──
    cyear = comp_year(comp)
    if cyear:
        comp_head = '<p><span class="comp-year">%s학년도 기준</span> %s</p>' % (
            esc(cyear),
            "2027학년도 실제 접수 결과(확인분)" if cyear == "2027" else "2026학년도 대학알리미 공시·보도 재인용 — 원문 재확인 권장")
    else:
        comp_head = '<p><span class="badge warn">연도 확인 불가</span></p>'
    comp_rows = []
    for k, lab in [("total", "전체"), ("general", "일반편입"), ("bachelor", "학사편입")]:
        if comp.get(k):
            comp_rows.append('<div class="fact"><dt>%s</dt><dd>%s</dd></div>' % (lab, esc(comp.get(k))))
    if comp.get("note"):
        comp_rows.append('<div class="fact"><dt>비고</dt><dd>%s</dd></div>' % esc(comp.get("note")))
    if comp.get("source"):
        comp_rows.append('<div class="fact"><dt>출처</dt><dd>%s</dd></div>' % esc(comp.get("source")))
    if not comp_rows:
        comp_rows.append('<div class="fact"><dt>경쟁률</dt><dd>확인 불가 — 공개 자료에서 확인하지 못했습니다.</dd></div>')
    comp_html = comp_head + "".join(comp_rows)

    # ── 공식 자료 ──
    links = []
    for s in sources:
        lab = s.get("label") or "공식 자료"
        is2 = "2차" in lab
        links.append('<a href="%s" target="_blank" rel="noopener nofollow"><span>%s %s</span><span class="k">%s</span></a>' % (
            esc(s.get("url", "")), "🔗", esc(lab), "2차 참고" if is2 else "공식 원문"))
    links_html = "".join(links) if links else '<p class="empty">공식 원문 링크가 아직 등록되지 않았습니다.</p>'

    # ── FAQ ──
    faq_html = ('<section class="card" id="faq"><h2>자주 묻는 질문 (FAQ)</h2>' +
                "".join('<div class="faq-item"><h3 class="faq-q">Q. %s</h3><p class="faq-a">%s</p></div>' % (esc(qq), esc(aa)) for qq, aa in faqs) +
                '<p class="note-block">위 답변은 이 페이지에 정리한 공개 자료 기준이며, 최종 확인은 대학 입학처 모집요강 원문에서 하세요.</p></section>')

    # ── 관련 링크 ──
    related = []
    if uid in jeongsi_ids:
        related.append('<a class="btn ghost" href="/jeongsi/u/%s.html">📘 정시한입 — %s 2027 정시 모집요강</a>' % (esc(uid), esc(name)))
    if uid in susi_ids:
        related.append('<a class="btn ghost" href="/susi/u/%s.html">📗 수시한입 — %s 2027 수시 모집요강</a>' % (esc(uid), esc(name)))
    if uid in grad_ids:
        related.append('<a class="btn ghost" href="/graduate/u/%s.html">🎓 대학원한입 — %s 2027 전기 대학원 모집요강</a>' % (esc(uid), esc(name)))
    related.append('<a class="btn ghost" href="/transfer/">← 편입한입 전체 비교표</a>')
    related_html = '<div class="cta">%s</div>' % "".join(related)

    same_region = [x for x in all_unis if x.get("region") == u.get("region") and x["id"] != uid]
    if len(same_region) < 6:
        for x in all_unis:
            if x["id"] != uid and x not in same_region:
                same_region.append(x)
            if len(same_region) >= 8:
                break
    others_html = "".join('<a href="./%s.html">%s</a>' % (esc(x["id"]), esc(x["name"])) for x in same_region[:12])

    html = "\n".join([
        head_html(title, desc, url, jsonlds, og_type="article"),
        '<body class="transfer">',
        '<a class="skip" href="#main">본문 바로가기</a>',
        header_html("transfer"),
        '<div class="hero-band">',
        '  <div class="wrap hero">',
        '    <p class="crumb"><a href="/">입시한입</a> <span>›</span> <a href="/transfer/">편입한입</a> <span>›</span> <span>%s</span></p>' % esc(name),
        '    <h1>%s 2027학년도 편입학 모집요강 요약</h1>' % esc(name),
        '    <p class="sub">%s · 기준 2027학년도 전기(2026년 12월 공개분) · 기준일 %s</p>' % (
            esc(" · ".join([x for x in [u.get("campus"), u.get("region")] if x])), esc(updated)),
        '    <div class="badges">%s<span class="badge %s">공인영어 %s</span></div>' % ("".join(quota_badges), eng_cls, esc(eng)),
        '    <nav class="chips" aria-label="이 페이지 구역 바로가기">',
        '      <a href="#summary">핵심 요약</a><a href="#eligibility">지원자격·선수학점</a><a href="#evaluation">전형 요소·필기</a>',
        '      <a href="#english">공인영어</a><a href="#schedule">일정</a><a href="#competition">경쟁률</a><a href="#faq">FAQ</a><a href="#official">공식 자료</a>',
        '    </nav>',
        '  </div>',
        '</div>',
        '<main class="wrap" id="main">',
        related_html,
        '  <section class="card" id="summary">',
        '    <h2>핵심 요약</h2>',
        '    <dl class="facts">%s</dl>' % facts_html,
        '    %s' % quota_note_html,
        '    %s' % notes_html,
        '  </section>',
        '  <section class="card" id="eligibility">',
        '    <h2>지원자격 · 선수학점</h2>',
        '    <dl class="facts">%s</dl>' % el_html,
        '    <p class="note-block">지원자격은 전적대 유형(4년제 수료·전문대 졸업·학점은행제·독학사 등)과 모집단위별 추가 기준에 따라 달라집니다. 지원 전 입학처 모집요강 원문을 확인하세요.</p>',
        '  </section>',
        '  <section class="card" id="evaluation">',
        '    <h2>전형 요소 · 필기고사</h2>',
        '    %s' % ev_table,
        '    <h3>필기고사</h3>',
        '    <dl class="facts">%s</dl>' % we_html,
        '  </section>',
        '  <section class="card" id="english">',
        '    <h2>공인영어 요건</h2>',
        '    <p><span class="badge %s">%s</span> %s</p>' % (eng_cls, esc(eng), rich(val(u.get("english")))),
        '    <p class="note-block">‘공인영어 구분’은 각 대학 공개 요강의 공인영어 요건을 필수·반영·일부 모집단위·기준 없음·확인 필요로 나눈 것입니다. 인정 시험·최저점·유효기간은 모집요강 원문을 확인하세요.</p>',
        '  </section>',
        '  <section class="card" id="schedule">',
        '    <h2>전형 일정</h2>',
        '    <dl class="facts">%s</dl>' % sch_html,
        '    <p class="note-block">일정은 2026~2027년 기준이며 대학 사정에 따라 변경될 수 있습니다. 마감 시각·변경 공지는 입학처 원문에서 확인하세요.</p>',
        '  </section>',
        '  <section class="card" id="competition">',
        '    <h2>경쟁률</h2>',
        '    %s' % comp_html,
        '    <p class="note-block">경쟁률은 기준 연도를 함께 표기했습니다. 2026학년도 수치는 대학알리미 공시·보도 재인용으로 원문 재확인이 필요할 수 있으며, 합격을 보장하거나 예측하지 않습니다.</p>',
        '  </section>',
        faq_html,
        '  <section class="card" id="official">',
        '    <h2>공식 자료 · 원문 확인</h2>',
        '    <div class="links">%s</div>' % links_html,
        '    <p class="note-block">모집요강 원문·PDF는 복제·재배포하지 않고 대학 입학처 원본 링크로만 연결합니다. ‘2차 참고’는 민간 편입정보 사이트를 원문 대조 후 보조 출처로 쓴 것입니다.</p>',
        '  </section>',
        '  <section class="card">',
        '    <h2>같은 권역 다른 대학 편입 모집요강</h2>',
        '    <div class="others">%s</div>' % others_html,
        '    <p class="note-block"><a class="more-link" href="/transfer/">전체 %d개 대학 편입 비교표 보기 →</a></p>' % len(all_unis),
        '  </section>',
        '  <p class="disc">%s</p>' % esc(disclaimer),
        '</main>',
        '<footer>',
        '  <div class="wrap">',
        '    <p>편입한입 · %s 2027학년도 편입학 모집요강 요약 · 기준일 %s</p>' % (esc(name), esc(updated)),
        '    <p>자료 출처: %s 입학처 2027학년도 전기 편입학 모집요강·공지, 대학알리미 공시. 본 사이트는 대학 공식 사이트가 아니며 대학 로고·모집요강 원문을 사용하지 않습니다.</p>' % esc(name),
        '    <p><a href="/transfer/">편입한입 홈</a> · <a href="/">입시한입 홈</a> · <a href="/jeongsi/">정시한입</a> · <a href="/susi/">수시한입</a> · <a href="/graduate/">대학원한입</a></p>',
        '  </div>',
        '</footer>',
        THEME_SCRIPT,
        mnav_html("transfer"),
        '</body>',
        '</html>',
        '',
    ])
    return html


def write_sitemap(unis, today):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
             '  <url>', '    <loc>%s/</loc>' % BASE, '    <lastmod>%s</lastmod>' % today,
             '    <changefreq>weekly</changefreq>', '    <priority>0.9</priority>', '  </url>']
    for u in unis:
        lines += ['  <url>', '    <loc>%s/u/%s.html</loc>' % (BASE, u["id"]),
                  '    <lastmod>%s</lastmod>' % today,
                  '    <changefreq>weekly</changefreq>', '    <priority>0.8</priority>', '  </url>']
    lines.append('</urlset>')
    with open(os.path.join(SECTION_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return len(unis) + 1


def main():
    data = load(os.path.join(SECTION_DIR, "data", "transfer.json"))
    unis = data["universities"]
    today = date.today().isoformat()
    updated = data["meta"].get("updated") or today

    outdir = os.path.join(SECTION_DIR, "u")
    os.makedirs(outdir, exist_ok=True)
    keep = set(u["id"] + ".html" for u in unis)
    removed = 0
    for fn in os.listdir(outdir):
        if fn.endswith(".html") and fn not in keep:
            os.remove(os.path.join(outdir, fn))
            removed += 1

    grad_path = os.path.join(REPO, "graduate", "data", "grad.json")
    grad_ids = set(x["id"] for x in load(grad_path)["universities"]) if os.path.exists(grad_path) else set()
    jeongsi_ids = set(fn[:-5] for fn in os.listdir(os.path.join(REPO, "jeongsi", "u")) if fn.endswith(".html"))
    susi_ids = set(fn[:-5] for fn in os.listdir(os.path.join(REPO, "susi", "u")) if fn.endswith(".html"))

    total = 0
    for u in unis:
        html = build_u(u, data, unis, grad_ids, jeongsi_ids, susi_ids, updated)
        with open(os.path.join(outdir, u["id"] + ".html"), "w", encoding="utf-8") as f:
            f.write(html)
        total += len(html.encode("utf-8"))
    hub_bytes = build_hub(data)
    n_sm = write_sitemap(unis, updated)
    print("[transfer] /u/ pages: %d (removed %d) · hub %.1f KB · u html %.1f KB · sitemap urls: %d" % (
        len(unis), removed, hub_bytes / 1024, total / 1024, n_sm))

    root_tool = os.path.join(REPO, "tools", "build_sitemap.py")
    if os.path.exists(root_tool):
        subprocess.run([sys.executable, root_tool], check=False)


if __name__ == "__main__":
    main()
