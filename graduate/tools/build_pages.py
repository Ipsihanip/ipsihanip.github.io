#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""대학원한입(/graduate/) 허브 + 대학별 정적 SEO 페이지(/graduate/u/{uid}.html) + sitemap.xml 생성기.

사용(저장소 루트에서):
  python3 graduate/tools/build_pages.py

입력:  graduate/data/grad.json  (meta + system 제도 개요 + universities 22개 대학)
출력:  graduate/index.html       (제도 개요 + 검색·필터·비교표 허브)
       graduate/u/{uid}.html     (22장 — 요약·일정·자격·전형요소·영어·서류·등록금·졸업·FAQ·공식자료)
       graduate/sitemap.xml      (허브 + /u/ 22장)
       루트 sitemap.xml          (tools/build_sitemap.py 자동 실행)

법적 원칙:
  - 요강 원문·PDF를 복제하지 않고 입학처 공식 링크만 연결한다.
  - 대학 로고 이미지를 쓰지 않는다(텍스트 대학명만).
  - 합격 예측·보장·대학 서열화 표현을 쓰지 않는다(항목별 비교표만).
  - 확인하지 못한 항목은 데이터 그대로 '확인 불가'로 표시한다.
"""
import json
import os
import re
import subprocess
import sys
from datetime import date

SECTION_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(SECTION_DIR)
BASE = "https://ipsihanip.github.io/graduate"
GA = "G-MZ5B4J0HXY"
NAVY = "#5B21B6"  # 섹션 시그니처 컬러(라이트) — theme-color·헤더 대표색
OG_IMAGE = "https://ipsihanip.github.io/graduate/og/og-graduate.png?v=20261231"
OG_IMAGE_ALT = "대학원한입 — 2027 전기 대학원모집요강 · 22개 대학"

DEFAULT_DISCLAIMER = ("본 데이터는 각 대학이 공개한 모집요강과 법령·공공 통계를 요약한 참고 자료이며 공식 모집요강 원문을 대체하지 않습니다. "
                      "지원 전 반드시 각 대학 대학원 입학처의 최신 모집요강 원문을 확인하세요. '확인 불가'는 공개 자료에서 확인하지 못한 항목입니다.")

DIVISION_LABEL = {"general": "일반대학원", "professional": "전문대학원", "special": "특수대학원"}
GRAD_ENG = {"snu": "필수", "korea": "선택·가산", "khu": "선택·가산", "sogang": "선택·가산",
            "ewha": "일부 학과", "jnu": "일부 학과", "cau": "없음"}
GRAD_ENG_ORDER = ["필수", "선택·가산", "일부 학과", "없음", "확인 불가"]
GRAD_ENG_NOTE = [
    ("필수", "입학 지원 시 공인영어 성적 필수(모집단위별 최소점)"),
    ("선택·가산", "제출 선택 — 제출 시 평가·가산점 반영, 일부 학과 필수"),
    ("일부 학과", "지정된 일부 학과·박사 과정만 제출 필요"),
    ("없음", "별도 공인영어 입학 기준 없음"),
    ("확인 불가", "공개 자료에서 확인하지 못함 — 요강 원문 확인 필요"),
]

GSCHED = [
    ("application", "원서 접수"), ("documents", "서류 제출"), ("exam", "면접·고사"),
    ("firstRound", "1단계 발표"), ("exam2", "제2외국어 시험"), ("interview", "면접"),
    ("result", "합격 발표"), ("registration", "등록"), ("note", "비고"),
]

TKEY = {
    "humanities_social": "인문사회", "natural": "자연", "engineering": "공학", "science_pe": "이학·체육",
    "engineering_arts": "공학·예능", "medicine": "의학", "medicine_clinical": "의학(임상)", "pharmacy": "약학",
    "health": "보건", "other": "기타", "arts": "예술", "law_school": "로스쿨",
    "engineering_professional": "공학전문", "business_mba_per_semester": "경영MBA(학기)",
    "tuition": "등록금", "admission_fee": "입학금", "research_registration": "연구등록",
}
TKEY_ORDER = ["humanities_social", "natural", "engineering", "science_pe", "engineering_arts", "medicine",
              "medicine_clinical", "pharmacy", "health", "other", "arts", "law_school", "engineering_professional",
              "business_mba_per_semester", "tuition", "admission_fee", "research_registration"]
EX_ID = {"snu": "서울대학교", "korea": "고려대학교", "yonsei_gsi": "연세대학교 정보대학원(전문/특수 성격)"}


def esc(s):
    return (str("" if s is None else s)
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def rich(s):
    t = esc(s)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)


DATE_TOKEN_RE = re.compile(r"(?:(\d{4})\.\s*)?(\d{1,2})\.\s*(\d{1,2})\.?")


def due_iso(text, default_year=2026):
    """원서 접수·마감 문장에서 마감일(마지막 날짜)을 YYYY-MM-DD로 뽑는다. 날짜가 없으면 ''. """
    if not text:
        return ""
    # 괄호 안에 날짜가 들어간 부가 설명(예: ‘사전원서 10.13~10.15’, ‘20시 연장’)은 제외하고 마감일만 계산한다.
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


def plain(s):
    return str("" if s is None else s).replace("**", "")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def val(v, dash="확인 불가"):
    if v is None:
        return dash
    t = str(v).strip()
    return t if t else dash


def won(n):
    try:
        return "{:,}원".format(int(n))
    except Exception:
        return str(n)


def division_label(division):
    parts = [DIVISION_LABEL.get(p.strip(), p.strip()) for p in str(division or "").split("+") if p.strip()]
    if len(parts) > 1:
        return "·".join(p.replace("대학원", "") for p in parts) + "대학원"
    return parts[0] if parts else "확인 불가"


def division_key(division):
    return "general" if str(division or "").strip() == "general" else "multi"


def term_key(term):
    t = str(term or "")
    for kw in ("수시", "추가", "2차", "3차", "1차·2차", "일반전형·특별전형"):
        if kw in t:
            return "extra"
    return "basic"


def term_label(key):
    return "수시·추가·복수 차수" if key == "extra" else "전기 기본"


def geng(u):
    return GRAD_ENG.get(u.get("id"), "확인 불가")


def eval_summary(u):
    out = []
    for e in (u.get("evaluation") or []):
        scope = str(e.get("scope") or "").strip()
        detail = str(e.get("detail") or "").strip()
        if scope and scope not in ("확인 불가",):
            out.append("%s — %s" % (scope, detail) if detail else scope)
        elif detail:
            out.append(detail)
    return " / ".join(out) if out else "확인 불가"


def tuition_summary(t):
    if t is None:
        return "확인 불가"
    if isinstance(t, str):
        return t
    if not isinstance(t, dict):
        return str(t)
    main, extra = [], []
    for k in TKEY_ORDER:
        if k in t and isinstance(t.get(k), (int, float)):
            s = "%s %s" % (TKEY.get(k, k), won(t[k]))
            if k in ("admission_fee", "research_registration"):
                extra.append(s)
            else:
                main.append(s)
    for k, v in t.items():
        if k in TKEY_ORDER or k in ("unit", "source", "note") or not isinstance(v, (int, float)):
            continue
        main.append("%s %s" % (TKEY.get(k, k), won(v)))
    out = " · ".join(main)
    if extra:
        out += (" / " if out else "") + " · ".join(extra)
    if out and t.get("unit"):
        out += " (%s)" % t["unit"]
    if t.get("note"):
        out = (out + " — " if out else "") + str(t["note"])
    return out or "확인 불가"


def haystack(u, meta):
    el = u.get("eligibility") or {}
    sc = u.get("schedule") or {}
    parts = [
        u.get("name"), u.get("id"), u.get("gradSchool"), u.get("division"), division_label(u.get("division")),
        u.get("term"), term_label(term_key(u.get("term"))), u.get("english"), geng(u),
        sc.get("application"), sc.get("exam"), sc.get("result"),
        " ".join(plain(v) for v in el.values() if v),
        eval_summary(u), " ".join(plain(x) for x in (u.get("documents") or [])),
        tuition_summary(u.get("tuition")), u.get("scholarship"), u.get("graduation"), u.get("researchInfo"),
        u.get("notes"), " ".join((s.get("label") or "") for s in (u.get("sources") or [])),
    ]
    return re.sub(r"\s+", " ", " ".join(plain(x) for x in parts if x is not None)).strip().lower()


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


BRAND_NAME = "대학원한입"
BRAND_SUB = "대학원 제도 · 2027 전기 모집요강"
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
  var META_LIGHT='#5B21B6', META_DARK='#4C1D95';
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
/* 2026-12-29: 원서 접수 마감일 기준으로 ‘마감 / D-n’ 배지 — 오늘 날짜(Asia/Seoul)로 클라이언트에서 계산 */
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
  var KEYS=["division","term","eng"];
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


def src_link(url, label="출처"):
    u = str(url or "").strip()
    if not u:
        return ""
    first = u.split(" ; ")[0].split(" ")[0]
    if first.startswith("http"):
        return '<a href="%s" target="_blank" rel="noopener nofollow">%s</a>' % (esc(first), esc(label))
    return esc(u)


def system_html(system, updated):
    types = system.get("types") or []
    tcards = []
    for t in types:
        tcards.append(
            '<div class="type-card"><b class="tname">%s</b><p>%s</p><dl>'
            '<div><dt>학위과정</dt><dd>%s</dd></div>'
            '<div><dt>학위 종류</dt><dd>%s</dd></div>'
            '<div><dt>예시</dt><dd>%s</dd></div>'
            '</dl>%s</div>' % (
                esc(t.get("name")), esc(t.get("purpose")), esc(t.get("degrees")),
                esc(t.get("degreeType")), esc(t.get("examples")),
                ('<a href="%s" target="_blank" rel="noopener nofollow">법령·근거 원문 ↗</a>' % esc(t["source"])) if t.get("source") else ""))
    legal = []
    for lb in (system.get("legalBasis") or []):
        legal.append('<li><b>%s</b> — %s %s</li>' % (
            esc(lb.get("article")), esc(lb.get("summary")),
            ('<a class="more-link" href="%s" target="_blank" rel="noopener nofollow">원문</a>' % esc(lb["url"])) if lb.get("url") else ""))
    inds = []
    for ind in (system.get("standardIndicators") or []):
        inds.append('<div class="ind"><b>%s</b><span>%s</span></div>' % (esc(ind.get("label")), esc(ind.get("definition"))))

    to = system.get("tuitionOverview") or {}
    na = to.get("nationalAverage") or {}
    ls = to.get("lawSchool") or {}
    md = to.get("medianPerSemester2026_secondary") or {}
    exs = to.get("universityExamples") or []

    na_boxes = []
    if na:
        na_unit = str(na.get("unit") or "")
        if na_unit.startswith("원"):
            na_unit = na_unit[1:].lstrip()   # won()이 이미 ‘원’을 붙이므로 단위가 ‘원’으로 시작하면 중복 제거
        na_boxes.append('<div class="stat-grid">'
                        '<div class="stat-box"><b>전국 평균</b><span>%s</span><small>%s</small></div>'
                        '<div class="stat-box"><b>국·공립</b><span>%s</span></div>'
                        '<div class="stat-box"><b>사립</b><span>%s</span></div>'
                        '<div class="stat-box"><b>수도권</b><span>%s</span></div>'
                        '<div class="stat-box"><b>비수도권</b><span>%s</span></div>'
                        '</div>' % (
                            won(na.get("amount")), esc(na_unit), won(na.get("national_public")),
                            won(na.get("private")), won(na.get("capital_area")), won(na.get("non_capital"))))
    ls_boxes = ""
    if ls:
        ls_boxes = ('<div class="stat-grid"><div class="stat-box"><b>국·공립 (연간)</b><span>%s</span></div>'
                    '<div class="stat-box"><b>사립 (연간)</b><span>%s</span></div></div>') % (
            won(ls.get("national_public")), won(ls.get("private")))
    md_table = ""
    if md:
        md_table = ('<div class="tbl-scroll"><table class="data"><caption>2026년 학기당 등록금 중앙값(입학금 제외, 석·박사 구분 없음) — 2차 가공 통계(참고용, 공식 발표 아님)</caption>'
                    '<thead><tr><th>구분</th><th>국·공립</th><th>사립</th></tr></thead><tbody>'
                    '<tr><td>일반대학원</td><td>%s</td><td>%s</td></tr>'
                    '<tr><td>전문대학원</td><td>%s</td><td>%s</td></tr>'
                    '<tr><td>특수대학원</td><td>%s</td><td>%s</td></tr>'
                    '</tbody></table></div>') % (
            won(md.get("general_national")), won(md.get("general_private")),
            won(md.get("professional_national")), won(md.get("professional_private")),
            won(md.get("special_national")), won(md.get("special_private")))
    ex_html = []
    for ex in exs:
        rows = []
        for k in TKEY_ORDER:
            if k in ex and isinstance(ex.get(k), (int, float)):
                rows.append('<div><dt>%s</dt><dd>%s</dd></div>' % (TKEY.get(k, k), won(ex[k])))
        ex_html.append('<div class="type-card"><b class="tname">%s</b><span class="cell-sub">%s</span><dl>%s</dl>%s%s%s</div>' % (
            esc(EX_ID.get(ex.get("id"), ex.get("id"))),
            esc(val(ex.get("unit"), "")),
            "".join(rows),
            ('<p class="note-block">%s</p>' % esc(ex["note"])) if ex.get("note") else "",
            ('<p class="note-block">%s</p>' % esc(ex["source"])) if ex.get("source") else "",
            ""))

    sch = []
    for s in (system.get("scholarshipOverview") or []):
        sch.append('<li><b>%s</b> — %s<span class="src">출처: %s</span></li>' % (
            esc(s.get("type")), esc(s.get("example")), src_link(s.get("source"), "원문") or esc(s.get("source"))))

    caveats = "".join('<li>%s</li>' % esc(c) for c in (system.get("caveats") or []))

    return "\n".join([
        '<section class="card" id="system">',
        '  <h2>대학원 제도 개요</h2>',
        '  <p class="note-block">고등교육법 제29조의2·시행령 제22조와 국가학위정보센터(KARIC) 기준을 요약했습니다. (기준일 %s)</p>' % esc(updated),
        '  <div class="types">%s</div>' % "".join(tcards),
        '  <dl class="facts">',
        '    <div class="fact"><dt>수업연한</dt><dd>석사 2년 이상 · 박사 2년 이상 — 학칙으로 단축 가능(석사 1년 이내, 박사 6개월 이내). 석사 입학자격=학사학위, 박사 입학자격=석사학위 (KARIC 기준)</dd></div>',
        '    <div class="fact"><dt>모집 시기</dt><dd>%s</dd></div>' % rich(val(system.get("admissionCycle"))),
        '  </dl>',
        '  <details class="acc"><summary>표준 지표 12개</summary><div class="acc-body"><div class="ind-grid">%s</div></div></details>' % "".join(inds),
        '  <details class="acc"><summary>등록금 통계 · 대학별 일람표 (참고용)</summary><div class="acc-body">',
        '    <h3>전국 대학원 등록금 통계</h3>',
        '    %s' % ("".join(na_boxes) if na_boxes else ""),
        '    <p class="note-block">%s · %s</p>' % (esc(na.get("note", "")), src_link(na.get("source"), "출처 원문")),
        '    <h3>법학전문대학원(로스쿨) 등록금 — %s학년도</h3>' % esc(str(ls.get("year", ""))),
        '    %s' % ls_boxes,
        '    <p class="note-block">%s · %s</p>' % (esc(ls.get("note", "")), src_link(ls.get("source"), "출처(2차 인용)")),
        '    <h3>대학원 유형별 학기당 등록금 중앙값 (2026)</h3>',
        '    %s' % md_table,
        '    <p class="note-block">%s · %s</p>' % (esc(md.get("note", "")), src_link(md.get("source"), "출처(2차 집계)")),
        '    <h3>대학별 공식 일람표 확보분</h3>',
        '    <div class="types">%s</div>' % "".join(ex_html),
        '  </div></details>',
        '  <details class="acc"><summary>장학금 6유형</summary><div class="acc-body"><ol class="sch-list">%s</ol></div></details>' % "".join(sch),
        '  <details class="acc"><summary>법령 근거 · 유의 사항</summary><div class="acc-body"><ul class="notice-list">%s</ul><ul class="notice-list" style="margin-top:8px">%s</ul></div></details>' % ("".join(legal), caveats),
        '</section>',
    ])


def build_hub(data):
    meta = data["meta"]
    system = data.get("system") or {}
    unis = data["universities"]
    updated = meta.get("updated") or date.today().isoformat()
    n = len(unis)

    rows_html = []
    for u in unis:
        eng = geng(u)
        ecls = "strong" if eng in ("필수", "선택·가산") else ("warn" if eng == "확인 불가" else "")
        dlab = division_label(u.get("division"))
        dkey = division_key(u.get("division"))
        tkey = term_key(u.get("term"))
        tsum = tuition_summary(u.get("tuition"))
        links = []
        links.append('<a href="/transfer/u/%s.html" aria-label="%s 편입한입 모집요강">편입</a>' % (esc(u["id"]), esc(u["name"])))
        links.append('<a href="/jeongsi/u/%s.html" aria-label="%s 정시한입 모집요강">정시</a>' % (esc(u["id"]), esc(u["name"])))
        links.append('<a href="/susi/u/%s.html" aria-label="%s 수시한입 모집요강">수시</a>' % (esc(u["id"]), esc(u["name"])))
        rows_html.append(
            '<tr data-id="{id}" data-division="{dk}" data-term="{tk}" data-eng="{eng}" data-text="{text}" data-due="{due}">'
            '<td class="col-name" data-label="대학"><a class="u-link" href="u/{id}.html">{name}</a>'
            '<span class="cell-sub">{term}</span>'
            '<span class="cell-links">{links}</span></td>'
            '<td data-label="대학원"><b>{gs}</b><span class="cell-sub">{dl}</span></td>'
            '<td data-label="원서 접수"><div class="clamp">{app}</div></td>'
            '<td data-label="전형 요소"><div class="clamp">{ev}</div></td>'
            '<td data-label="영어 요건"><div class="badge-row"><span class="badge {ecls}">{eng}</span></div><div class="clamp">{en}</div></td>'
            '<td data-label="학비"><div class="clamp">{tu}</div></td>'
            '<td data-label="비고"><div class="clamp">{notes}</div></td>'
            '</tr>'.format(
                id=esc(u["id"]), dk=esc(dkey), tk=esc(tkey), eng=esc(eng), text=esc(haystack(u, meta)),
                name=esc(u["name"]), term=esc(val(u.get("term"))), links="".join(links),
                gs=esc(val(u.get("gradSchool"))), dl=esc(dlab),
                app=esc(val((u.get("schedule") or {}).get("application"))),
                due=esc(due_iso((u.get("schedule") or {}).get("application"))),
                ev=rich(eval_summary(u)), ecls=ecls, en=esc(val(u.get("english"))),
                tu=rich(tsum), notes=rich(val(u.get("notes")))))

    div_keys = set(division_key(u.get("division")) for u in unis)
    term_keys = set(term_key(u.get("term")) for u in unis)

    def div_chips():
        out = ['<button class="chip" type="button" data-filter="division" data-value="전체" aria-pressed="true">전체</button>']
        if "general" in div_keys:
            out.append('<button class="chip" type="button" data-filter="division" data-value="general" aria-pressed="false">일반대학원</button>')
        if "multi" in div_keys:
            out.append('<button class="chip" type="button" data-filter="division" data-value="multi" aria-pressed="false">일반+전문+특수</button>')
        return "".join(out)

    def term_chips():
        out = ['<button class="chip" type="button" data-filter="term" data-value="전체" aria-pressed="true">전체</button>']
        if "basic" in term_keys:
            out.append('<button class="chip" type="button" data-filter="term" data-value="basic" aria-pressed="false">전기 기본</button>')
        if "extra" in term_keys:
            out.append('<button class="chip" type="button" data-filter="term" data-value="extra" aria-pressed="false">수시·추가·복수 차수</button>')
        return "".join(out)

    def eng_chips():
        out = ['<button class="chip" type="button" data-filter="eng" data-value="전체" aria-pressed="true">전체</button>']
        for cat in GRAD_ENG_ORDER:
            out.append('<button class="chip" type="button" data-filter="eng" data-value="%s" aria-pressed="false">%s</button>' % (esc(cat), esc(cat)))
        return "".join(out)

    u_links = "".join('<li><a href="u/%s.html">%s</a></li>' % (esc(u["id"]), esc(u["name"])) for u in unis)
    eng_legend = "".join('<li><b>%s</b> — %s</li>' % (esc(k), esc(v)) for k, v in GRAD_ENG_NOTE)

    title = "대학원한입 — 대학원 제도와 2027 전기 모집요강 비교 (%d개 대학) | 입시한입" % n
    desc = ("대학원 제도 개요(일반·전문·특수대학원, 수업연한, 모집 시기, 표준 지표 12개, 등록금·장학 통계)와 "
            "2027학년도 전기 일반대학원 모집요강을 공개한 %d개 대학의 원서 접수 일정·전형 요소·영어 요건·학비·비고를 비교합니다. "
            "공개 자료 참고용이며 합격을 보장하지 않습니다.") % n
    url = BASE + "/"
    jsonlds = [
        {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": url, "description": desc,
         "inLanguage": "ko", "dateModified": updated,
         "isPartOf": {"@type": "WebSite", "name": "입시한입", "url": "https://ipsihanip.github.io/"}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "입시한입", "item": "https://ipsihanip.github.io/"},
            {"@type": "ListItem", "position": 2, "name": "대학원한입", "item": url}]},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": "일반대학원·전문대학원·특수대학원은 어떻게 다른가요?",
             "acceptedAnswer": {"@type": "Answer", "text": "일반대학원은 학문의 기초 이론과 고도의 학술연구(석사·박사, 학술학위), 전문대학원은 전문 직업 분야의 실천적 이론과 응용 연구(석사 중심, 전문학위), 특수대학원은 직업인·일반 성인의 계속교육(석사, 전문학위)을 위한 기관입니다(고등교육법 제29조의2)."}},
            {"@type": "Question", "name": "대학원 모집은 언제 하나요?",
             "acceptedAnswer": {"@type": "Answer", "text": "대부분 전기(3월 입학, 원서 9~12월)와 후기(9월 입학, 원서 4~6월)로 연 2회 모집하며, 일부 대학은 수시·추가모집을 별도로 운영합니다. 대학별 일정은 비교표와 대학별 페이지에서 확인하세요."}},
            {"@type": "Question", "name": "대학원한입의 정보는 합격을 보장하나요?",
             "acceptedAnswer": {"@type": "Answer", "text": "아니요. 각 대학이 공개한 모집요강과 법령·공공 통계를 요약한 참고용 자료이며 공식 모집요강 원문을 대체하지 않습니다. 지원 전 반드시 해당 대학 대학원 입학처의 최신 모집요강 원문을 확인하세요."}}]},
    ]

    notice_list = [
        '      <li><b>1차 출처</b> — 각 대학 대학원 입학처가 공개한 2027학년도 전기 모집요강·공지, 고등교육법·시행령(law.go.kr), 국가학위정보센터(KARIC). 대학별 상세 페이지의 ‘공식 자료’에 원문 링크를 걸어 두었습니다.</li>',
        '      <li><b>통계</b> — 등록금·장학 통계는 출처를 함께 표기했으며, 2차 가공·인용 값은 ‘참고용’으로 명시했습니다. 최종 확인은 모집요강 등록금·장학 안내 장과 대학알리미 공시에서 하세요.</li>',
        '      <li><b>면책</b> — %s</li>' % esc(meta.get("disclaimer") or DEFAULT_DISCLAIMER),
        '    </ul>',
    ]
    html = "\n".join([
        head_html(title, desc, url, jsonlds),
        '<body class="graduate hub">',
        '<a class="skip" href="#list">대학원 비교표로 바로가기</a>',
        header_html("graduate"),
        '<div class="hero-band">',
        '  <div class="wrap hero">',
        '    <h1>2027학년도<br><em>대학별 대학원 입학정보</em> 한 곳에</h1>',
        '    <p class="hero-sub">%d개 대학 일반·특수대학원 모집정보 한눈에</p>' % n,
        '    <div class="stats"><span class="stat"><b>%d</b>개 대학</span><span class="stat">기준일 <b>%s</b></span></div>' % (n, esc(str(updated).replace("-", "."))),
        '  </div>',
        '</div>',
        '<section class="wrap hub-sheet" id="search-top" aria-label="대학원 검색·필터">',
        '  <div class="search">',
        '    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
        '    <input id="q" type="search" inputmode="search" autocomplete="off" enterkeyhint="search" aria-keyshortcuts="/" title="‘/’ 키로 검색창에 바로 입력" placeholder="대학명·전형·영어·학비 검색 (예: 서울대, TEPS, 면접)" aria-label="대학명 또는 대학원 정보 검색" aria-controls="compare-table" />',
        '    <button class="clear" id="clear" type="button" aria-label="검색어 지우기" hidden>✕</button>',
        '  </div>',
        '  <div class="fgroup kw" role="group" aria-label="인기 검색어">',
        '    <span class="fg-label">인기 검색</span>',
        '    <div class="fg-chips">',
        '      <button class="chip" type="button" data-kw="서울대">서울대</button>',
        '      <button class="chip" type="button" data-kw="건국대">건국대</button>',
        '      <button class="chip" type="button" data-kw="수시">수시</button>',
        '      <button class="chip" type="button" data-kw="TEPS">TEPS</button>',
        '      <button class="chip" type="button" data-kw="면접">면접</button>',
        '    </div>',
        '  </div>',
        '  <div class="fgrid">',
        '    <div class="fgroup" role="group" aria-label="대학원 구분 필터">',
        '      <span class="fg-label">구분</span>',
        '      <div class="fg-chips">%s</div>' % div_chips(),
        '    </div>',
        '    <div class="fgroup" role="group" aria-label="모집 시기 필터">',
        '      <span class="fg-label">모집 시기</span>',
        '      <div class="fg-chips">%s</div>' % term_chips(),
        '    </div>',
        '    <div class="fgroup" role="group" aria-label="영어 요건 필터">',
        '      <span class="fg-label">영어 요건</span>',
        '      <div class="fg-chips">%s</div>' % eng_chips(),
        '    </div>',
        '  </div>',
        '  <div class="fgroup filter-reset-row"><button class="chip filter-reset" type="button" id="filter-reset" hidden>검색·필터 초기화</button></div>',
        '</section>',
        '<main class="wrap" id="main">',
        '<section id="list" aria-label="대학원 비교표">',
        '  <p class="result-note">대학 표시 순서는 자료 정리 순서이며 대학·대학원 서열이 아닙니다. 배점·평가는 대학원·학과별로 달라 대표값만으로 비교하지 말고 지원 학과 모집요강을 확인하세요.</p>',
        '  <div class="count-row"><div class="count" id="count" role="status" aria-live="polite"><b>%d</b>개 대학</div></div>' % n,
        '  <div class="table-wrap">',
        '  <table class="compare" id="compare-table">',
'        <caption>2027학년도 전기 일반대학원 모집요강 비교표 · 기준일 %s · 일정·전형·학비는 대학원·학과별로 다를 수 있어 ‘확인 불가’ 항목은 요강 원문 확인이 필요합니다.</caption>' % esc(updated),
'        <colgroup><col style="width:11%"><col style="width:12%"><col style="width:15%"><col style="width:22%"><col style="width:16%"><col style="width:14%"><col style="width:10%"></colgroup>',
'        <thead><tr><th>대학</th><th>대학원</th><th>원서 접수</th><th>전형 요소</th><th>영어 요건</th><th>학비</th><th>비고</th></tr></thead>',
        '    <tbody>',
"\n".join(rows_html),
        '    </tbody>',
        '  </table>',
        '  </div>',
        '  <div class="empty" id="empty" hidden>조건에 맞는 대학이 없습니다. 검색어나 필터를 바꾸거나 초기화해 보세요.<div id="suggest" class="suggest-row" hidden></div><br><button class="btn" type="button" data-reset-filters>검색·필터 초기화</button></div>',
        '  <details class="acc" style="margin-top:12px"><summary>공인영어 요건 구분 기준</summary><div class="acc-body"><ul class="notice-list">%s</ul></div></details>' % eng_legend,
        '</section>',
        '<details class="u-links"><summary>대학별 대학원 모집요강 바로가기 · <b>%d개 대학</b></summary><ul>%s</ul></details>' % (n, u_links),
        system_html(system, updated),
        '<section class="card" id="guide">',
        '  <h2>대학원 2027 전기 모집요강 비교 · 자료 안내</h2>',
        '  <p class="page-desc">대학원은 일반·전문·특수대학원마다 목적과 학위가 다르고, 모집 시기·전형 요소·영어 요건·학비도 대학원별로 다릅니다. 제도 개요를 먼저 정리하고, 2027학년도 전기 일반대학원 모집요강을 공개한 %d개 대학을 항목별 비교표로 나란히 보여드립니다.</p>' % n,
        '  <p class="src-line">자료 기준 — <b>2027학년도 전기(3월 입학) 일반대학원 모집요강</b>(2026년 9~12월 공개분) · 제도 개요는 고등교육법·시행령 및 <b>KARIC</b> 기준 · 등록금·장학 통계는 대학알리미·교육부 자료(2차 인용 포함, 산출 근거 표기) · 확인하지 못한 항목은 ‘확인 불가’ · <b>참고용</b></p>',
        '  <ul class="notice-list">',
        "\n".join(notice_list),
        '  <div class="cta" style="margin-top:12px">',
        '    <a class="btn primary" href="/jeongsi/">정시한입 보기</a>',
        '    <a class="btn" href="/susi/">수시한입 보기</a>',
        '    <a class="btn" href="/transfer/">편입한입 보기</a>',
        '  </div>',
        '</section>',
        '<p class="disc">%s</p>' % esc(meta.get("disclaimer") or DEFAULT_DISCLAIMER),
        '</main>',
        '<footer>',
        '  <div class="wrap">',
        '    <p>입시한입 · 대학원한입 · <a href="/jeongsi/">정시한입</a> · <a href="/susi/">수시한입</a> · <a href="/transfer/">편입한입</a> · <a href="/">입시한입 홈</a></p>',
        '    <p>자료 출처: 각 대학 대학원 입학처 2027학년도 전기 모집요강·공지, 고등교육법·시행령, KARIC, 대학알리미·교육부·한국장학재단 공공데이터(2차 인용 포함). 본 사이트는 대학 공식 사이트가 아니며 대학 로고·모집요강 원문을 복제하지 않습니다. · 기준일 %s</p>' % esc(updated),
        '  </div>',
        '</footer>',
        '<script src="/search.js"></script>',
        HUB_FILTER_JS,
        THEME_SCRIPT,
        mnav_html("graduate"),
        '</body>',
        '</html>',
        '',
    ])
    with open(os.path.join(SECTION_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    return len(html.encode("utf-8"))


def faq_for(u, meta):
    name = u["name"]
    sc = u.get("schedule") or {}
    el = u.get("eligibility") or {}
    items = []
    items.append(("%s 2027학년도 전기 대학원 원서 접수 기간은?" % name,
                  "2027학년도 전기 %s 대학원 원서 접수 일정은 ‘%s’입니다. 모집 시기·구분: %s. 모집요강 원문에서 마감 시각과 변경 여부를 확인하세요." % (
                      name, val(sc.get("application")), val(u.get("term")))))
    el_txt = "석사: %s / 박사: %s / 석박사통합: %s." % (val(el.get("master")), val(el.get("doctor")), val(el.get("integrated")))
    if el.get("notes"):
        el_txt += " 참고: %s" % plain(el.get("notes"))
    items.append(("%s 대학원 지원 자격은?" % name, el_txt))
    items.append(("%s 대학원 영어 요건은?" % name,
                  "%s 대학원 공개 자료 기준 ‘%s’입니다(구분: %s). 입학·졸업 시 요건이 다를 수 있으니 학과 모집요강 원문에서 확인하세요." % (
                      name, plain(val(u.get("english")))[:220], geng(u))))
    items.append(("%s 대학원 등록금은?" % name,
                  "공개된 자료 기준 ‘%s’입니다. 등록금·장학금은 학년도·계열별로 달라 모집요강 등록금 안내 장과 대학알리미 공시에서 확인하세요." % plain(tuition_summary(u.get("tuition")))[:220]))
    return items[:4]


def tuition_detail(t):
    if t is None:
        return '<p class="note-block">확인 불가 — 공개 자료에서 등록금을 확인하지 못했습니다. 모집요강의 등록금 안내 장·대학원 홈페이지를 확인하세요.</p>'
    if isinstance(t, str):
        return '<p>%s</p>' % rich(t)
    if not isinstance(t, dict):
        return '<p>%s</p>' % esc(str(t))
    rows = []
    for k in TKEY_ORDER:
        if k in t and isinstance(t.get(k), (int, float)):
            rows.append('<div class="fact"><dt>%s</dt><dd>%s</dd></div>' % (TKEY.get(k, k), won(t[k])))
    for k, v in t.items():
        if k in TKEY_ORDER or k in ("unit", "source", "note") or not isinstance(v, (int, float)):
            continue
        rows.append('<div class="fact"><dt>%s</dt><dd>%s</dd></div>' % (esc(TKEY.get(k, k)), won(v)))
    out = '<dl class="facts">%s</dl>' % "".join(rows) if rows else ""
    if t.get("unit"):
        out += '<p class="note-block">단위: %s</p>' % esc(t["unit"])
    if t.get("note"):
        out += '<p class="note-block">※ %s</p>' % rich(t["note"])
    if t.get("source"):
        out += '<p class="note-block">출처: %s</p>' % src_link(t["source"], "등록금 일람표 원문")
    return out or '<p class="note-block">확인 불가 — 모집요강 원문 확인이 필요합니다.</p>'


def build_u(u, data, all_unis, jeongsi_ids, susi_ids, transfer_ids, today):
    meta = data["meta"]
    uid = u["id"]
    name = u["name"]
    url = "%s/u/%s.html" % (BASE, uid)
    sc = u.get("schedule") or {}
    el = u.get("eligibility") or {}
    evs = u.get("evaluation") or []
    docs = u.get("documents") or []
    sources = u.get("sources") or []
    eng = geng(u)
    ecls = "strong" if eng in ("필수", "선택·가산") else ("warn" if eng == "확인 불가" else "")
    updated = meta.get("updated") or today
    disclaimer = meta.get("disclaimer") or DEFAULT_DISCLAIMER
    dlab = division_label(u.get("division"))

    title = "%s 2027학년도 전기 대학원 모집요강 요약 | 대학원한입" % name
    desc = ("%s 2027학년도 전기 대학원(모집 구분: %s) 모집요강 요약 — 모집 일정, 지원 자격, 전형 요소, 영어 요건, 제출 서류, "
            "등록금·장학, 졸업요건·연구실 안내. 각 대학 대학원 입학처 공개 자료를 요약한 참고용이며 공식 모집요강 원문을 대체하지 않습니다.") % (name, dlab)
    faqs = faq_for(u, meta)
    jsonlds = [
        {"@context": "https://schema.org", "@type": "WebPage",
         "name": "%s 2027학년도 전기 대학원 모집요강 요약" % name, "url": url, "description": desc,
         "inLanguage": "ko", "dateModified": updated,
         "isPartOf": {"@type": "WebSite", "name": "입시한입", "url": "https://ipsihanip.github.io/"},
         "about": {"@type": "CollegeOrUniversity", "name": name}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "입시한입", "item": "https://ipsihanip.github.io/"},
            {"@type": "ListItem", "position": 2, "name": "대학원한입", "item": BASE + "/"},
            {"@type": "ListItem", "position": 3, "name": name, "item": url}]},
        {"@context": "https://schema.org", "@type": "FAQPage",
         "mainEntity": [{"@type": "Question", "name": qq,
                         "acceptedAnswer": {"@type": "Answer", "text": aa}} for qq, aa in faqs]},
    ]

    # 핵심 요약
    facts = [
        ("대학원", val(u.get("gradSchool"))),
        ("구분", dlab),
        ("모집 시기", val(u.get("term"))),
        ("원서 접수", val(sc.get("application"))),
        ("합격 발표", val(sc.get("result"))),
        ("영어 요건", "%s — %s" % (eng, val(u.get("english")))),
    ]
    if u.get("notes"):
        facts.append(("전형료·기타", str(u.get("notes"))))
    due = due_iso(sc.get("application"))
    facts_html = "".join('<div class="fact"%s><dt>%s</dt><dd>%s</dd></div>' % (
        (' data-due="%s"' % esc(due)) if (k == "원서 접수" and due) else '', esc(k), rich(v)) for k, v in facts)

    # 일정
    sch_rows = []
    for key, lab in GSCHED:
        if sc.get(key):
            att = ' data-due="%s"' % esc(due) if (key == "application" and due) else ''
            sch_rows.append('<div class="fact"%s><dt>%s</dt><dd>%s</dd></div>' % (att, esc(lab), rich(sc.get(key))))
    for key, vv in sc.items():
        if key not in dict(GSCHED) and vv:
            sch_rows.append('<div class="fact"><dt>%s</dt><dd>%s</dd></div>' % (esc(key), rich(vv)))
    sch_html = "".join(sch_rows) or '<p class="empty">공개 자료에서 일정을 확인하지 못했습니다 — 입학처 모집요강 원문 확인이 필요합니다.</p>'

    # 지원자격
    el_rows = []
    for k, lab in [("master", "석사"), ("doctor", "박사"), ("integrated", "석박사통합"), ("notes", "참고")]:
        if el.get(k):
            el_rows.append('<div class="fact"><dt>%s</dt><dd>%s</dd></div>' % (lab, rich(el.get(k))))
    el_html = "".join(el_rows) or '<p class="empty">지원 자격 데이터가 등록되지 않았습니다. 입학처 모집요강을 확인하세요.</p>'

    # 전형 요소
    trs = []
    for e in evs:
        trs.append('<tr><td>%s</td><td>%s</td></tr>' % (rich(val(e.get("scope"), "-")), rich(val(e.get("detail"), "-"))))
    ev_table = ('<div class="tbl-scroll"><table class="data"><caption>배점·평가는 대학원·학과별로 달라 대표값만으로 비교하지 말고 지원 학과 모집요강을 확인하세요.</caption>'
                '<thead><tr><th style="width:28%%">구분</th><th>전형 요소·배점</th></tr></thead><tbody>%s</tbody></table></div>' % "".join(trs)) if trs else '<p class="empty">전형 요소 데이터가 등록되지 않았습니다. 입학처 모집요강을 확인하세요.</p>'

    # 제출 서류
    docs_html = ('<ul class="docs">%s</ul>' % "".join('<li>%s</li>' % rich(d) for d in docs)) if docs else '<p class="empty">제출 서류 데이터가 등록되지 않았습니다. 입학처 모집요강을 확인하세요.</p>'

    # 등록금·장학
    sch_text = u.get("scholarship")
    scholarship_html = rich(sch_text) if sch_text else "확인 불가"
    tuition_html = tuition_detail(u.get("tuition"))

    # 졸업·연구실
    grad_rows = [
        ("수업·졸업요건", val(u.get("graduation"))),
        ("연구실·지도교수", val(u.get("researchInfo"))),
    ]
    grad_html = "".join('<div class="fact"><dt>%s</dt><dd>%s</dd></div>' % (esc(k), rich(v)) for k, v in grad_rows)

    # 유형별 예시 (연세대 정보대학원 등)
    examples_html = ""
    examples = u.get("examples") or []
    if examples:
        blocks = []
        for ex in examples:
            rows = []
            for k, lab in [("gradSchool", "대학원"), ("term", "모집 시기")]:
                if ex.get(k):
                    rows.append('<div class="fact"><dt>%s</dt><dd>%s</dd></div>' % (lab, rich(ex[k])))
            for k, vv in (ex.get("schedule") or {}).items():
                rows.append('<div class="fact"><dt>%s</dt><dd>%s</dd></div>' % (esc(k), rich(vv)))
            for k, lab in [("evaluation", "전형 요소"), ("eligibility", "지원 자격"), ("fee", "전형료"), ("documents", "제출 서류")]:
                if ex.get(k):
                    rows.append('<div class="fact"><dt>%s</dt><dd>%s</dd></div>' % (lab, rich(ex[k])))
            src = ('<p class="note-block">출처: %s</p>' % src_link(ex.get("source"), "모집요강 원문")) if ex.get("source") else ""
            blocks.append('<div class="card" style="background:var(--panel2);margin:0 0 10px"><dl class="facts">%s</dl>%s</div>' % ("".join(rows), src))
        examples_html = ('<section class="card" id="examples"><h2>유형별 예시 — %s</h2>%s'
                         '<p class="note-block">전문·특수대학원은 일반대학원과 일정·전형·등록금이 달라 별도 자료로 정리한 예시입니다. 최종 확인은 해당 대학원 모집요강 원문에서 하세요.</p></section>') % (
            esc(dlab), "".join(blocks))

    # FAQ
    faq_html = ('<section class="card" id="faq"><h2>자주 묻는 질문 (FAQ)</h2>' +
                "".join('<div class="faq-item"><h3 class="faq-q">Q. %s</h3><p class="faq-a">%s</p></div>' % (esc(qq), esc(aa)) for qq, aa in faqs) +
                '<p class="note-block">위 답변은 이 페이지에 정리한 공개 자료 기준이며, 최종 확인은 대학 대학원 입학처 모집요강 원문에서 하세요.</p></section>')

    # 공식 자료
    links = []
    for s in sources:
        lab = s.get("label") or "공식 자료"
        is2 = "2차" in lab
        links.append('<a href="%s" target="_blank" rel="noopener nofollow"><span>🔗 %s</span><span class="k">%s</span></a>' % (
            esc(s.get("url", "")), esc(lab), "2차 참고" if is2 else "공식 원문"))
    links_html = "".join(links) or '<p class="empty">공식 원문 링크가 아직 등록되지 않았습니다.</p>'

    # 관련 링크
    related = []
    if uid in transfer_ids:
        related.append('<a class="btn ghost" href="/transfer/u/%s.html">🧭 편입한입 — %s 2027 편입 모집요강 요약</a>' % (esc(uid), esc(name)))
    if uid in jeongsi_ids:
        related.append('<a class="btn ghost" href="/jeongsi/u/%s.html">📘 정시한입 — %s 2027 정시 모집요강</a>' % (esc(uid), esc(name)))
    if uid in susi_ids:
        related.append('<a class="btn ghost" href="/susi/u/%s.html">📗 수시한입 — %s 2027 수시 모집요강</a>' % (esc(uid), esc(name)))
    related.append('<a class="btn ghost" href="/graduate/">← 대학원한입 전체 비교표</a>')
    related_html = '<div class="cta">%s</div>' % "".join(related)
    others = [x for x in all_unis if x["id"] != uid][:12]
    others_html = "".join('<a href="./%s.html">%s</a>' % (esc(x["id"]), esc(x["name"])) for x in others)

    html = "\n".join([
        head_html(title, desc, url, jsonlds, og_type="article"),
        '<body class="graduate">',
        '<a class="skip" href="#main">본문 바로가기</a>',
        header_html("graduate"),
        '<div class="hero-band">',
        '  <div class="wrap hero">',
        '    <p class="crumb"><a href="/">입시한입</a> <span>›</span> <a href="/graduate/">대학원한입</a> <span>›</span> <span>%s</span></p>' % esc(name),
        '    <h1>%s 2027학년도 전기 대학원 모집요강 요약</h1>' % esc(name),
        '    <p class="sub">%s · 기준 2027학년도 전기(2026년 9~12월 공개분) · 기준일 %s</p>' % (
            esc(" · ".join([x for x in [val(u.get("gradSchool")), (dlab if dlab != val(u.get("gradSchool")) else "")] if x])), esc(updated)),
        '    <div class="badges"><span class="badge">%s</span>%s<span class="badge">%s</span><span class="badge %s">영어 %s</span></div>' % (
            esc(dlab), ('<span class="badge">%s</span>' % esc(val(u.get("gradSchool")))) if val(u.get("gradSchool")) != dlab else "",
            esc(val(u.get("term"))), ecls, esc(eng)),
        '    <nav class="chips" aria-label="이 페이지 구역 바로가기">',
        '      <a href="#summary">핵심 요약</a><a href="#schedule">일정</a><a href="#eligibility">지원자격</a><a href="#evaluation">전형 요소</a>',
        '      <a href="#english">영어 요건</a><a href="#documents">제출 서류</a><a href="#tuition">등록금·장학</a><a href="#graduation">졸업·연구실</a><a href="#faq">FAQ</a><a href="#official">공식 자료</a>',
        '    </nav>',
        '  </div>',
        '</div>',
        '<main class="wrap" id="main">',
        related_html,
        '  <section class="card" id="summary">',
        '    <h2>핵심 요약</h2>',
        '    <dl class="facts">%s</dl>' % facts_html,
        '  </section>',
        '  <section class="card" id="schedule">',
        '    <h2>전형 일정</h2>',
        '    <dl class="facts">%s</dl>' % sch_html,
        '    <p class="note-block">일정은 2026~2027년 기준이며 대학원·학과별로 다를 수 있습니다. 변경 공지는 대학원 입학처 원문에서 확인하세요.</p>',
        '  </section>',
        '  <section class="card" id="eligibility">',
        '    <h2>지원 자격</h2>',
        '    <dl class="facts">%s</dl>' % el_html,
        '    <p class="note-block">석사는 학사학위(예정), 박사는 석사학위(예정), 석박사통합은 학사학위(예정)가 기본 자격이며, 학과별 추가 자격(전공·선수과목·면허·추천 등)은 모집요강 원문을 확인하세요.</p>',
        '  </section>',
        '  <section class="card" id="evaluation">',
        '    <h2>전형 요소 · 배점</h2>',
        '    %s' % ev_table,
        '  </section>',
        '  <section class="card" id="english">',
        '    <h2>영어 요건</h2>',
        '    <p><span class="badge %s">%s</span> %s</p>' % (ecls, esc(eng), rich(val(u.get("english")))),
        '    <p class="note-block">입학 시 공인영어 제출·반영 여부와 졸업 시 외국어시험 기준은 다릅니다. 학과별 요건은 모집요강 원문에서 확인하세요.</p>',
        '  </section>',
        '  <section class="card" id="documents">',
        '    <h2>제출 서류</h2>',
        '    %s' % docs_html,
        '    <p class="note-block">제출 서류·양식·원본 제출 여부는 대학원·학과별로 다를 수 있으니 모집요강 원문을 확인하세요.</p>',
        '  </section>',
        '  <section class="card" id="tuition">',
        '    <h2>등록금 · 장학금</h2>',
        '    <h3>등록금</h3>',
        '    %s' % tuition_html,
        '    <h3>장학금</h3>',
        '    <p>%s</p>' % scholarship_html,
        '    <p class="note-block">등록금·장학금은 학년도·입학연도·계열별로 달라 모집요강(보통 말미 ‘등록금 안내·장학 안내’ 장)이나 대학알리미 공시로 확인해야 합니다.</p>',
        '  </section>',
        '  <section class="card" id="graduation">',
        '    <h2>수업·졸업요건 · 연구실·지도교수</h2>',
        '    <dl class="facts">%s</dl>' % grad_html,
        '    <p class="note-block">졸업요건(이수학점·외국어시험·논문)은 대학원 학칙·학과 내규이므로 입학 뒤 소속 학과 교육과정편람을 확인하세요. 연구실·지도교수 정보는 각 학과 홈페이지·대학원 교수진 페이지에서 확인할 수 있습니다.</p>',
        '  </section>',
        examples_html,
        faq_html,
        '  <section class="card" id="official">',
        '    <h2>공식 자료 · 원문 확인</h2>',
        '    <div class="links">%s</div>' % links_html,
        '    <p class="note-block">모집요강 원문·PDF는 복제·재배포하지 않고 대학 대학원 입학처 원본 링크로만 연결합니다. ‘2차 참고’는 공개 자료를 원문 대조 후 보조 출처로 쓴 것입니다.</p>',
        '  </section>',
        '  <section class="card">',
        '    <h2>다른 대학 대학원 모집요강</h2>',
        '    <div class="others">%s</div>' % others_html,
        '    <p class="note-block"><a class="more-link" href="/graduate/">전체 %d개 대학 대학원 비교표 보기 →</a></p>' % len(all_unis),
        '  </section>',
        '  <p class="disc">%s</p>' % esc(disclaimer),
        '</main>',
        '<footer>',
        '  <div class="wrap">',
        '    <p>대학원한입 · %s 2027학년도 전기 대학원 모집요강 요약 · 기준일 %s</p>' % (esc(name), esc(updated)),
        '    <p>자료 출처: %s 대학원 입학처 2027학년도 전기 모집요강·공지, 고등교육법·시행령, KARIC. 본 사이트는 대학 공식 사이트가 아니며 대학 로고·모집요강 원문을 사용하지 않습니다.</p>' % esc(name),
        '    <p><a href="/graduate/">대학원한입 홈</a> · <a href="/">입시한입 홈</a> · <a href="/jeongsi/">정시한입</a> · <a href="/susi/">수시한입</a> · <a href="/transfer/">편입한입</a></p>',
        '  </div>',
        '</footer>',
        THEME_SCRIPT,
        mnav_html("graduate"),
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
    data = load(os.path.join(SECTION_DIR, "data", "grad.json"))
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

    jeongsi_ids = set(fn[:-5] for fn in os.listdir(os.path.join(REPO, "jeongsi", "u")) if fn.endswith(".html"))
    susi_ids = set(fn[:-5] for fn in os.listdir(os.path.join(REPO, "susi", "u")) if fn.endswith(".html"))
    tdir = os.path.join(REPO, "transfer", "u")
    transfer_ids = set(fn[:-5] for fn in os.listdir(tdir) if fn.endswith(".html")) if os.path.isdir(tdir) else set()

    total = 0
    for u in unis:
        html = build_u(u, data, unis, jeongsi_ids, susi_ids, transfer_ids, updated)
        with open(os.path.join(outdir, u["id"] + ".html"), "w", encoding="utf-8") as f:
            f.write(html)
        total += len(html.encode("utf-8"))
    hub_bytes = build_hub(data)
    n_sm = write_sitemap(unis, updated)
    print("[graduate] /u/ pages: %d (removed %d) · hub %.1f KB · u html %.1f KB · sitemap urls: %d" % (
        len(unis), removed, hub_bytes / 1024, total / 1024, n_sm))

    root_tool = os.path.join(REPO, "tools", "build_sitemap.py")
    if os.path.exists(root_tool):
        subprocess.run([sys.executable, root_tool], check=False)


if __name__ == "__main__":
    main()
