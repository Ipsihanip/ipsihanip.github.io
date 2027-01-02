/*!
 * 입시한입 AI 입시 상담 위젯 — ai-counsel.js  (2026-12-31)
 * ─────────────────────────────────────────────────────────────
 * · AI_COUNSEL_ENDPOINT 가 빈 문자열이면 아무 것도 만들지 않는다(깨진 버튼 노출 방지).
 *   값은 Google Apps Script 웹 앱 /exec 주소. API 키는 Apps Script 스크립트 속성에만 있고
 *   이 파일·HTML·저장소에는 절대 들어가지 않는다.
 * · 질문 시점에 해당 섹션의 실제 JSON 데이터(대학·학과·70% 컷·일정·수능최저)를 1회 지연 로드·캐시하고,
 *   질문 문장에서 성적·지역·학과·대학을 추출해 실제 수치 근거를 context 에 자동 첨부한다(경량 RAG).
 * · 대화는 sessionStorage 에만 최근 20메시지 저장(같은 탭 새로고침 유지 · 탭 닫으면 삭제).
 *   서버·브라우저 영구 저장소에는 저장하지 않는다.
 * · 디자인: 미니멀 · 섹션 시그니처 컬러(정시 #1D4ED8 · 수시 #B45309 · 편입 #0F766E · 대학원 #5B21B6)
 *   · 라이트/다크 · 모바일 하단 시트(탭바 위) / PC 우하단 패널.
 * ─────────────────────────────────────────────────────────────
 */
(function () {
  'use strict';

  /* ▼▼ Apps Script 웹 앱 배포 후 /exec 주소. 빈 값이면 위젯 전체 비활성 ▼▼ */
  var AI_COUNSEL_ENDPOINT = 'https://script.google.com/macros/s/AKfycbxuTGWiJOt1WP2q2JySlQIgnFVUiHnDzQioM-trRgdv3vARMC1cqDmDj83-ZZm3gBD2/exec';
  /* ▲▲ */

  if (!AI_COUNSEL_ENDPOINT) return;              // 연결 전: 깨진 AI 버튼을 보여 주지 않는다
  if (window.__ipsihanipAiCounsel) return;      // 중복 삽입 방지
  window.__ipsihanipAiCounsel = true;

  var ENDPOINT = String(AI_COUNSEL_ENDPOINT).replace(/\s+/g, '');
  var root = document.documentElement;

  /* ── 섹션별 시그니처 컬러·문구 ─────────────────────────── */
  var SEC = {
    jeongsi:  { label: '정시',   color: '#1D4ED8', inkLight: '#1D4ED8', inkDark: '#60A5FA' },
    susi:     { label: '수시',   color: '#B45309', inkLight: '#B45309', inkDark: '#FBBF24' },
    transfer: { label: '편입',   color: '#0F766E', inkLight: '#0F766E', inkDark: '#2DD4BF' },
    graduate: { label: '대학원', color: '#5B21B6', inkLight: '#5B21B6', inkDark: '#A78BFA' },
    home:     { label: '대문',   color: '#1D4ED8', inkLight: '#1D4ED8', inkDark: '#60A5FA' }
  };

  var INTRO = {
    home: '안녕하세요! 입시한입 AI 입시 상담이에요. 정시·수시·편입·대학원에 대해 궁금한 점을 편하게 물어보세요.',
    jeongsi: '안녕하세요! 정시 AI 상담이에요. 성적을 입력해 두셨다면 그대로 참고해서 안정·적정·소신 판정이나 지원 전략을 같이 봐 드려요.',
    susi: '안녕하세요! 수시 AI 상담이에요. 입력해 둔 내신 등급이 있으면 함께 참고해서 수능최저·전형 전략을 같이 봐 드려요.',
    transfer: '안녕하세요! 편입 AI 상담이에요. 학점·공인영어·전형 준비에 대해 궁금한 점을 물어보세요.',
    graduate: '안녕하세요! 대학원 AI 상담이에요. 일반·전문·특수대학원 제도와 모집 시기, 지원 준비에 대해 물어보세요.'
  };

  var CHIPS = {
    home: [
      '정시와 수시 차이가 뭐야?',
      '수능최저학력기준이 뭐야?',
      '내 성적으로 갈 수 있는 대학 알려줘',
      '편입·대학원은 어떻게 준비해?'
    ],
    jeongsi: [
      '내 성적으로 안정·적정·소신 알려줘',
      '수능최저 반영하는 대학 있어?',
      '표준점수 넣으면 어떻게 돼?',
      '지원 전략 어떻게 짜?'
    ],
    susi: [
      '내 내신으로 갈 수 있는 대학 알려줘',
      '5등급제로 바꾸면 몇 등급 돼?',
      '수능최저 충족하는 대학 알려줘',
      '학생부 비교과는 어떻게 준비해?'
    ],
    transfer: [
      '편입 준비는 언제부터 시작해?',
      '공인영어 필요한 대학 알려줘',
      '학점은 보통 얼마나 필요한가요?',
      '편입 면접 어떻게 준비해?'
    ],
    graduate: [
      '일반·전문·특수대학원 차이가 뭐야?',
      '석사 지원 조건 알려줘',
      '연구계획서는 어떻게 써?',
      '지도교수 컨택은 언제 해?'
    ]
  };

  var PLACEHOLDER = '궁금한 걸 물어보세요 (최대 600자)';
  var MAX_CHARS = 600;
  var MAX_CONTEXT_CHARS = 3900;   // 서버 한도 4000자보다 여유 있게
  var SESSION_KEY = 'ipsihanip-aic-session-v1';   // sessionStorage 전용(탭 닫으면 삭제)

  function detectSection() {
    var seg = (location.pathname || '/').split('/')[1] || '';
    return SEC[seg] ? seg : 'home';
  }
  var SECTION = detectSection();

  function applyAccent() {
    var s = SEC[SECTION];
    root.style.setProperty('--aic', s.color);
    root.style.setProperty('--aic-ink-light', s.inkLight);
    root.style.setProperty('--aic-ink-dark', s.inkDark);
  }

  function clean(s) { return String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); }
  function valOf(id) { var el = document.getElementById(id); return el ? clean(el.value) : ''; }
  function blockText(id) {
    var el = document.getElementById(id);
    if (!el || el.hidden) return '';
    var t = (typeof el.innerText === 'string' ? el.innerText : el.textContent) || '';
    return clean(t);
  }
  function txtOf(sel) {
    var el = document.querySelector(sel);
    return el ? clean(el.textContent) : '';
  }
  /* 판정 요약(#score-sum): 안의 .pill 들은 화면에서 margin 으로만 띄어져 있어
     textContent 로는 '안정 12적정 15' 처럼 붙는다 → [안정 12] [적정 15] 로 분리 */
  function scoreSummaryText(id) {
    var el = document.getElementById(id);
    if (!el || el.hidden) return '';
    if (!el.querySelector('.pill')) return clean(el.textContent);
    var out = '';
    for (var i = 0; i < el.childNodes.length; i++) {
      var n = el.childNodes[i];
      if (n.nodeType === 1 && n.classList && n.classList.contains('pill')) {
        out += ' [' + clean(n.textContent) + '] ';
      } else if (n.nodeType === 1 && n.tagName === 'BR') {
        out += ' / ';
      } else {
        out += n.textContent || '';
      }
    }
    return clean(out).replace(/\[\s+/g, '[').replace(/\s+\]/g, ']');
  }

  /* ── 화면 정보 수집(읽기 전용) ─────────────────────────── */
  function buildContext() {
    var sec = SECTION;
    var parts = [];
    var bits = [];
    parts.push('페이지: ' + SEC[sec].label + ' (' + location.pathname + ')');

    var q = valOf('q');
    if (q) { parts.push('검색어: "' + q + '"'); bits.push('‘' + q + '’ 검색'); }

    if (sec === 'jeongsi') {
      var basis = blockText('score-basis').replace(/^현재 판정 기준\s*·?\s*/, '');
      var sum = scoreSummaryText('score-sum');
      var im = txtOf('[data-input-mode][aria-pressed="true"]');
      var hasScore = basis && basis.indexOf('아직') === -1;
      if (basis) parts.push('판정 기준: ' + basis);
      if (sum) parts.push('성적·판정 요약: ' + sum);
      if (im) parts.push('입력 방식: ' + im);
      var kv = [];
      [['korean-score', '국어 원점수'], ['math-score', '수학 원점수'], ['inq1-score', '탐구1 원점수'], ['inq2-score', '탐구2 원점수']].forEach(function (p) {
        var v = valOf(p[0]);
        if (v) kv.push(p[1] + ' ' + v);
      });
      if (kv.length) parts.push('입력한 원점수: ' + kv.join(', '));
      var eg = document.getElementById('english-grade');
      if (eg && eg.value) parts.push('영어 등급: ' + eg.value + '등급');
      var sv = valOf('score');
      if (sv) {
        var unit = txtOf('#score-unit');
        parts.push('간편 입력 값: ' + sv + (unit ? ' ' + unit : ''));
      }
      if (hasScore) {
        bits.push(basis.replace(/^간편 슬라이더 /, '평균 백분위 ').replace(/^과목 입력 종합 /, '과목 종합 백분위 '));
      } else if (sv) {
        bits.push((txtOf('#score-unit') === '등급' ? '평균 ' + sv + '등급' : '평균 백분위 ' + sv));
      }
    } else if (sec === 'susi') {
      var sg = valOf('score');
      var track = txtOf('[data-track][aria-pressed="true"]');
      var scale = txtOf('[data-grade-scale][aria-pressed="true"]');
      var sum2 = scoreSummaryText('score-sum');
      if (sg) parts.push('입력한 내신 등급: ' + sg + '등급' + (scale ? ' (' + scale + ' 기준)' : ''));
      if (track) parts.push('비교 전형: ' + track);
      if (scale) parts.push('등급제: ' + scale);
      if (sum2) parts.push('성적·판정 요약: ' + sum2);
      if (sg) bits.push((scale && scale.indexOf('5등급') === 0 ? '5등급제 내신 ' : '내신 ') + sg + '등급');
    } else if (sec === 'transfer' || sec === 'graduate') {
      var cnt = blockText('count');
      if (cnt) parts.push('검색 결과: ' + cnt);
    }

    // 활성 필터 칩(‘전체’ 제외)
    var chips = [];
    var chipEls = document.querySelectorAll('.chip[aria-pressed="true"]');
    for (var i = 0; i < chipEls.length; i++) {
      if (chipEls[i].hasAttribute('data-sort')) continue;   // 정렬 칩은 필터가 아니다
      var t = clean(chipEls[i].textContent);
      if (!t || /전체$/.test(t)) continue;
      if (chips.indexOf(t) === -1) chips.push(t);
    }
    if (chips.length) parts.push('선택한 필터: ' + chips.slice(0, 8).join(', '));

    return { text: parts.join(' | ').slice(0, 900), summary: bits.join(' · ') };
  }

  /* ══════════════════════════════════════════════════════════
     실데이터 그라운딩(경량 RAG)
     질문 → 성적·지역·학과·대학 추출 → 해당 섹션 JSON 에서
     실제 2026 70% 컷·모집단위·일정을 찾아 context 에 첨부
     ══════════════════════════════════════════════════════════ */
  var FACT_J = '확정 일정(정시): 2027학년도 정시 원서접수 2027-01-04(월) 시작(188개교) · 이 중 181개교 01-07(목) 마감, 7개교 01-06(수) 마감(연세대·이화여대·고려대·단국대·서울대·서울시립대·GIST) · 01-05(화) 시작 9개교 · 01-07(목) 마감 전체 190개교';
  var FACT_S = '확정 일정(수시): 2027학년도 수시 원서접수 종료(2026-09-07~09-11) — 현재 데이터는 2027 결과 참고 및 2028학년도 5등급제 대비용';
  var RULE_J = '정시 규칙: 정시모집(수능 위주)에는 수능최저학력기준이 없음(수능 반영비율·가산점·표준점수/백분위로 선발). 정시 질문에서 수능최저를 절대 언급하지 마라.';

  var DATA_URLS = {
    jeongsi: ['/jeongsi/data/universities.json', '/jeongsi/data/depts.json', '/jeongsi/data/cutoffs.json'],
    susi: ['/susi/data/universities.json', '/susi/data/depts.json', '/susi/data/cutoffs.json', '/susi/data/suneung.json'],
    transfer: ['/transfer/data/transfer.json'],
    graduate: ['/graduate/data/grad.json']
  };

  var DATA_CACHE = {};     // URL → Promise(JSON|null)
  var BUILT_CACHE = {};    // 섹션 → Promise(가공 데이터|null)

  // 대문(index.html)에는 search.js 가 없으므로 필요할 때 1회 지연 로드한다.
  var searchJsPromise = null;
  function ensureSearchJs() {
    if (window.IpsihanipSearch) return Promise.resolve(window.IpsihanipSearch);
    if (!searchJsPromise) {
      searchJsPromise = new Promise(function (resolve) {
        try {
          var s = document.createElement('script');
          s.src = '/search.js';
          s.async = true;
          var done = false;
          function fin() { if (done) return; done = true; resolve(window.IpsihanipSearch || null); }
          s.onload = fin;
          s.onerror = fin;
          document.head.appendChild(s);
          setTimeout(fin, 4000);
        } catch (e) { resolve(null); }
      });
    }
    return searchJsPromise;
  }

  function loadJsonOnce(url) {
    if (!DATA_CACHE[url]) {
      DATA_CACHE[url] = fetchJson(url, { method: 'GET', cache: 'force-cache' }, 15000).catch(function () {
        DATA_CACHE[url] = null;
        return null;
      });
    }
    return Promise.resolve(DATA_CACHE[url]).then(function (v) { return v; });
  }

  function norm(s) {
    return String(s == null ? '' : s).toLowerCase()
      .replace(/[\s\-_·.,()\[\]{}'"/\\・:;~!?%+]/g, '');
  }
  function round1(v) { return Math.round(v * 10) / 10; }
  function round2(v) { return Math.round(v * 100) / 100; }
  function pct1(v) { return (Math.round(v * 10) / 10).toFixed(1); }
  function sgn1(v) { var r = Math.round(v * 10) / 10; return (r >= 0 ? '+' : '-') + Math.abs(r).toFixed(1); }
  function g2(v) { return String(Math.round(v * 100) / 100); }
  function sgn2(v) { var r = Math.round(v * 100) / 100; return (r >= 0 ? '+' : '-') + Math.abs(r).toFixed(2); }
  function clip(s, n) { s = clean(s); return s.length > n ? s.slice(0, n) + '…' : s; }
  function numTxt(v) { return (Math.round(v * 10) / 10 === Math.round(v)) ? String(Math.round(v)) : String(Math.round(v * 10) / 10); }

  /* ── 대학 별칭 색인(search.js 별칭 활용) ─────────────── */
  function buildAliasIndex(unis) {
    var idx = [];
    var S = window.IpsihanipSearch;
    var table = (S && S.UNIVERSITY_ALIASES) || {};
    var tableKeys = Object.keys(table);
    (unis || []).forEach(function (u) {
      var n = norm(u.name);
      if (!n) return;
      var list = [n];
      if (/대학교$/.test(n)) list.push(n.slice(0, -3) + '대');
      if (/여자대학교$/.test(n)) list.push(n.slice(0, -5) + '여대');
      if (/교육대학교$/.test(n)) list.push(n.slice(0, -5) + '교대');
      if (/과학기술원$/.test(n)) list.push(n.slice(0, -5));
      var m = n.match(/^(.+?)대학교/);
      if (m && !/대학교$/.test(n)) list.push(m[1] + '대');
      for (var i = 0; i < tableKeys.length; i++) {
        var key = tableKeys[i];
        if (key === n || n.indexOf(key) === 0) {
          (table[key] || []).forEach(function (a) { list.push(norm(a)); });
        }
      }
      for (var j = 0; j < list.length; j++) {
        var a = list[j];
        if (a && a.length >= 2) idx.push({ uid: u.id, alias: a });
      }
    });
    idx.sort(function (a, b) { return b.alias.length - a.alias.length; });
    return idx;
  }

  function isBranchUni(u) {
    if (!u) return false;
    var s = String(u.name || '') + ' ' + String(u.campus || '');
    return /글로컬|미래캠퍼스|세종캠퍼스|ERICA|에리카|WISE|와이즈|천안|원주|분교/.test(s);
  }
  var CAMPUS_HINT_RE = /글로컬|미래|세종|erica|에리카|와이즈|wise|천안|원주|국제|분교|충주|안산/;

  // 질문에서 대학 매칭(가장 길게 걸린 별칭 우선). 반환 [{uid, score, alias}]
  function matchUniversities(msgNorm, aliasIdx, byId, msgRaw) {
    if (!msgNorm) return [];
    var hits = {};
    for (var i = 0; i < aliasIdx.length; i++) {
      var a = aliasIdx[i].alias;
      if (a.length > msgNorm.length) continue;
      if (msgNorm.indexOf(a) !== -1) {
        var uid = aliasIdx[i].uid;
        if (!hits[uid] || hits[uid].score < a.length) hits[uid] = { uid: uid, score: a.length, alias: a };
      }
    }
    var arr = Object.keys(hits).map(function (k) { return hits[k]; });
    if (!arr.length) return [];
    arr.sort(function (x, y) { return y.score - x.score; });
    var max = arr[0].score;
    var top = arr.filter(function (h) { return h.score >= max - 1; });
    if (top.length > 1) {
      var hint = CAMPUS_HINT_RE.test(String(msgRaw || '').toLowerCase());
      if (!hint) {
        var mains = top.filter(function (h) { return !isBranchUni(byId[h.uid]); });
        if (mains.length) top = mains;
      }
    }
    return top.slice(0, 2);
  }

  // DB 대학 별칭이 들어있는 토큰(예: '서울대', '부산대는')은 지역 판정에서 제외
  function maskUniTokens(text, aliasIdx) {
    var toks = String(text || '').split(/[\s,?!.()\[\]{}~·\/]+/);
    var keep = [];
    for (var i = 0; i < toks.length; i++) {
      var nt = norm(toks[i]);
      if (!nt) continue;
      var isUni = false;
      for (var j = 0; j < aliasIdx.length; j++) {
        var a = aliasIdx[j].alias;
        if (nt === a || (nt.length <= a.length + 2 && nt.indexOf(a) === 0)) { isUni = true; break; }
      }
      if (!isUni) keep.push(toks[i]);
    }
    return keep.join(' ');
  }

  var UNI_STOP = { '교대': 1, '대학': 1, '대학교': 1, '최대': 1, '군대': 1, '제대': 1, '학대': 1, '등대': 1, '거대': 1, '시대': 1, '세대': 1, '공대': 1, '사대': 1, '예대': 1, '체대': 1, '의대': 1, '약대': 1, '간호대': 1, '치대': 1, '한의대': 1, '수의대': 1, '교육대': 1, '유학': 1 };
  var UNI_BAD_PREFIX = /^(?:어느|무슨|어떤|모든|다른|좋은|유명|인서울|지방|국립|사립|공립|한국|우리|그|저|이|그런|이런|몇|각)/;

  function isKnownUniName(nc, aliasIdx) {
    for (var i = 0; i < aliasIdx.length; i++) {
      var a = aliasIdx[i].alias;
      if (a === nc || a.indexOf(nc) === 0 || nc.indexOf(a) === 0) return true;
    }
    return false;
  }

  // 질문에 DB 에 없는 대학명이 있으면 그 표기 반환 (예: '한입대학교')
  function findUnknownUniversity(msg, aliasIdx) {
    var found = [];
    var m;
    var re1 = /([가-힣A-Za-z][가-힣A-Za-z0-9]{1,11}?)(?:대학교|대학(?!원))/g;
    while ((m = re1.exec(msg))) found.push(m[0]);
    var rest = String(msg || '').replace(/[가-힣A-Za-z0-9]{1,12}대학교|[가-힣A-Za-z0-9]{1,12}대학/g, ' ');
    var re2 = /(?:^|[\s,?!.()\[\]{}~·\/])([가-힣]{2,4})대(?=$|[\s,?!.()\[\]{}~·\/])/g;
    while ((m = re2.exec(rest))) found.push(m[1] + '대');
    for (var i = 0; i < found.length; i++) {
      var raw = found[i], nc = norm(raw);
      if (!nc || UNI_STOP[nc]) continue;
      if (UNI_BAD_PREFIX.test(nc)) continue;
      if (isKnownUniName(nc, aliasIdx)) continue;
      return raw;
    }
    return null;
  }

  /* ── 성적 추출 ─────────────────────────────────────────── */
  function parseScore(text) {
    var t = String(text || '');
    if (!t) return null;
    var w = t.replace(/20\d{2}\s*학?년?도?/g, ' ').replace(/20\d{2}/g, ' ').replace(/\d+(?:\.\d+)?\s*%/g, ' ');
    var found = [], labels = [];
    function grabNum(label, m, idx) {
      if (!m) return;
      var v = parseFloat(m[idx == null ? 1 : idx]);
      if (isFinite(v) && v >= 0 && v <= 100) { found.push(v); labels.push(label + ' ' + v); }
    }
    grabNum('국어', w.match(/(?:^|[^가-힣])(?:국어|언어)\s*(?:영역|과목|원점수|백분위|표준점수|점수)?\s*[:=]?\s*(\d{1,3}(?:\.\d+)?)/));
    grabNum('수학', w.match(/(?:^|[^가-힣])수학\s*(?:영역|과목|원점수|백분위|표준점수|점수)?\s*[:=]?\s*(\d{1,3}(?:\.\d+)?)/));
    var tq = w.match(/(?:^|[^가-힣])(?:탐구|사탐|과탐|탐)\s*(?:영역|과목|평균|원점수|백분위|표준점수|점수)?\s*[:=]?\s*(\d{1,3}(?:\.\d+)?)(?:\s*[,·\/]\s*(?:탐구|과목)?\s*(\d{1,3}(?:\.\d+)?))?/);
    if (tq) { grabNum('탐구', tq, 1); grabNum('탐구', tq, 2); }
    var eng = w.match(/(?:^|[^가-힣])영어\s*(?:영역|과목|등급)?\s*[:=]?\s*([1-9])(?:\s*등급)?/);
    var engTxt = eng ? ('영어 ' + eng[1] + '등급') : '';

    if (found.length) {
      var sum = 0;
      for (var i = 0; i < found.length; i++) sum += found[i];
      var avg = round1(sum / found.length);
      return { pct: avg, grade: null, kind: 'subject', detail: labels.join('·') + ' → 단순 평균 ' + pct1(avg) + (engTxt ? ' (' + engTxt + ')' : '') };
    }

    var pm = w.match(/백분위\s*(?:는|은|이|가|:|=)?\s*(\d{1,3}(?:\.\d+)?)/)
      || w.match(/(\d{1,3}(?:\.\d+)?)\s*점?\s*백분위/)
      || w.match(/평균\s*(?:백분위\s*)?(?:는|은|이|가|:|=)?\s*(\d{1,3}(?:\.\d+)?)/);
    if (pm) {
      var p = parseFloat(pm[1]);
      if (isFinite(p) && p >= 0 && p <= 100) return { pct: p, grade: null, kind: 'pct', detail: '백분위 ' + numTxt(p) + (engTxt ? ' (' + engTxt + ')' : '') };
    }

    var g = w.match(/(\d(?:\.\d+)?)\s*등급(?!제)/)
      || w.match(/(?:내신|학생부|교과)\s*(?:은|는|이|가|:|=|평균)?\s*([1-9](?:\.\d+)?)/);
    if (g) {
      var gv = parseFloat(g[1]);
      if (isFinite(gv) && gv >= 1 && gv <= 9) return { pct: null, grade: gv, kind: 'grade', detail: '내신 ' + numTxt(gv) + '등급' };
    }
    return null;
  }

  /* ── 지역 추출 ─────────────────────────────────────────── */
  var REGION_WORDS = ['서울', '수도권', '지방', '경기', '인천', '부산', '대구', '광주', '대전', '울산', '세종', '충북', '충남', '전북', '전남', '경북', '경남', '강원', '제주', '충주', '원주', '천안', '청주', '전주', '춘천'];
  function parseRegion(text) {
    var t = String(text || '');
    for (var i = 0; i < REGION_WORDS.length; i++) {
      var c = REGION_WORDS[i];
      if (t.indexOf(c) !== -1) {
        if (c === '서울') return { region: '서울', city: null, label: '서울' };
        if (c === '수도권') return { region: '수도권', city: null, label: '수도권' };
        if (c === '경기' || c === '인천') return { region: '수도권', city: c, label: c };
        if (c === '지방') return { region: '지방', city: null, label: '지방' };
        return { region: '지방', city: c, label: c };
      }
    }
    return null;
  }

  /* ── 학과 필터 추출 ────────────────────────────────────── */
  function extractDeptFilter(text) {
    var msgNorm = norm(text);
    if (!msgNorm) return null;
    var S = window.IpsihanipSearch;
    var table = (S && S.DEPARTMENT_ALIASES) || {};
    var keys = Object.keys(table);
    keys.sort(function (a, b) { return b.length - a.length; });
    var groups = [], labels = [];
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i], nk = norm(k);
      if (!nk) continue;
      if (nk === 'ai' || nk === 'sw') {
        var re = new RegExp('(^|[^a-zA-Z])' + k + '([^a-zA-Z]|$)', 'i');
        if (!re.test(text)) continue;
      } else if (msgNorm.indexOf(nk) === -1) {
        continue;
      }
      if ((nk === '의예' || nk === '의대') && /(?:수의|치의|한의)예/.test(msgNorm)) continue;
      var tier = (nk === '의예' || nk === '의대' || nk === '의예과' || nk === '의예학부') ? '의예' : null;
      var variants = [nk];
      if (nk === '컴공') variants.push('컴퓨터');
      (table[k] || []).forEach(function (a) { var an = norm(a); if (an && variants.indexOf(an) === -1) variants.push(an); });
      var dup = false;
      for (var g = 0; g < groups.length; g++) {
        if (groups[g].tier === tier && groups[g].variants.join(',') === variants.join(',')) { dup = true; break; }
      }
      if (dup) continue;
      groups.push({ tier: tier, variants: variants, key: k });
      labels.push(k);
      if (labels.length >= 3) break;
    }
    // 별칭 사전에 없는 학과명을 직접 적은 경우(예: '수학과')
    if (!groups.length) {
      var toks = String(text || '').split(/[\s,?!.()\[\]{}~·\/]+/);
      for (var t = 0; t < toks.length; t++) {
        var tk = toks[t];
        if (tk.length >= 2 && (/(?:학과|학부|전공|계열)$/.test(tk) || (tk.length >= 3 && /과$/.test(tk)))) {
          var nn = norm(tk);
          if (nn.length >= 2 && !/^(?:대학|입시|전형|내신|수시|정시)/.test(tk)) {
            groups.push({ tier: null, variants: [nn], exact: true, key: tk });
            labels.push(tk);
            break;
          }
        }
      }
    }
    if (!groups.length) return null;
    return { groups: groups, label: labels.slice(0, 2).join('·') };
  }

  function deptNameMatchesFilter(nameNorm, f) {
    if (!f) return true;
    for (var i = 0; i < f.groups.length; i++) {
      var g = f.groups[i];
      if (g.tier === '의예') {
        if (/^(?:의예|의학|의과대학)/.test(nameNorm)) return true;
        continue;
      }
      for (var j = 0; j < g.variants.length; j++) {
        var v = g.variants[j];
        if (g.exact) { if (nameNorm === v || nameNorm.indexOf(v) === 0) return true; }
        else if (nameNorm.indexOf(v) !== -1) return true;
      }
    }
    return false;
  }

  /* ── 이어 묻기 판정 · 이전 질문 맥락 ──────────────────── */
  function isFollowUp(msg) {
    return /^(그럼|그러면|그렇다면|근데|그리고|또|이어서|거기는|거기|그곳|아까|방금|그\s*대학|그\s*학과|그\s*학교|저\s*대학|저\s*학교)/.test(String(msg || '').trim());
  }
  function prevUserTexts() {
    var out = [];
    for (var i = state.history.length - 1; i >= 0 && out.length < 4; i--) {
      if (state.history[i] && state.history[i].role === 'user' && state.history[i].text) out.push(state.history[i].text);
    }
    return out;
  }
  function asksRecommendation(msg) {
    return /(가능|갈\s*수|어디|추천|지원|합격|가면|될까|되나|어때|알려|후보|소신|적정|안정|상향|판정|어느|몇\s*등급|커트|컷)/.test(String(msg || ''));
  }
  function screenPct() {
    if (SECTION !== 'jeongsi') return null;
    var b = blockText('score-basis');
    var m = b.match(/평균\s*백분위\s*([\d.]+)/);
    if (!m) { var s = scoreSummaryText('score-sum'); m = s.match(/(?:종합\s*)?평균\s*백분위\s*([\d.]+)/); }
    if (m) { var v = parseFloat(m[1]); if (isFinite(v)) return v; }
    var sv = parseFloat(valOf('score'));
    if (isFinite(sv) && txtOf('#score-unit') === '백분위') return sv;
    return null;
  }
  function screenGradeSusi() {
    if (SECTION !== 'susi') return null;
    var v = parseFloat(valOf('score'));
    if (!isFinite(v)) return null;
    var scale = txtOf('[data-grade-scale][aria-pressed="true"]');
    return { grade: v, scale5: scale.indexOf('5등급') === 0 };
  }

  /* ── 판정 이름 ─────────────────────────────────────────── */
  function bandJ(diff) { // 내 백분위 − 70% 컷
    if (diff >= 2) return '안정';
    if (diff >= -1) return '적정';
    if (diff >= -4) return '소신';
    return '상향';
  }
  function bandLabel(b) { return b === '상향' ? '상향(어려움)' : b; }

  /* ── 데이터 로더 ───────────────────────────────────────── */
  function loadJeongsiData() {
    if (BUILT_CACHE.jeongsi) return BUILT_CACHE.jeongsi;
    BUILT_CACHE.jeongsi = Promise.all(DATA_URLS.jeongsi.map(loadJsonOnce)).then(function (r) {
      var unis = (r[0] && r[0].universities) || [];
      if (!unis.length) return null;
      var byId = {};
      unis.forEach(function (u) { byId[u.id] = u; });
      return {
        unis: unis, byId: byId,
        depts: (r[1] && r[1].universities) || {},
        cuts: (r[2] && r[2].universities) || {},
        aliasIdx: buildAliasIndex(unis)
      };
    });
    return BUILT_CACHE.jeongsi;
  }
  function loadSusiData() {
    if (BUILT_CACHE.susi) return BUILT_CACHE.susi;
    BUILT_CACHE.susi = Promise.all(DATA_URLS.susi.map(loadJsonOnce)).then(function (r) {
      var unis = (r[0] && r[0].universities) || [];
      if (!unis.length) return null;
      var byId = {};
      unis.forEach(function (u) { byId[u.id] = u; });
      return {
        unis: unis, byId: byId,
        depts: (r[1] && r[1].universities) || {},
        cuts: (r[2] && r[2].universities) || {},
        suneung: r[3] || {},
        aliasIdx: buildAliasIndex(unis)
      };
    });
    return BUILT_CACHE.susi;
  }
  function loadTransferData() {
    if (BUILT_CACHE.transfer) return BUILT_CACHE.transfer;
    BUILT_CACHE.transfer = loadJsonOnce(DATA_URLS.transfer[0]).then(function (j) {
      var list = (j && j.universities) || [];
      if (!list.length) return null;
      var byId = {};
      list.forEach(function (u) { byId[u.id] = u; });
      return { list: list, byId: byId, meta: j.meta || {}, aliasIdx: buildAliasIndex(list) };
    });
    return BUILT_CACHE.transfer;
  }
  function loadGraduateData() {
    if (BUILT_CACHE.graduate) return BUILT_CACHE.graduate;
    BUILT_CACHE.graduate = loadJsonOnce(DATA_URLS.graduate[0]).then(function (j) {
      var list = (j && j.universities) || [];
      if (!list.length) return null;
      var byId = {};
      list.forEach(function (u) { byId[u.id] = u; });
      return { list: list, byId: byId, meta: j.meta || {}, system: j.system || {}, aliasIdx: buildAliasIndex(list) };
    });
    return BUILT_CACHE.graduate;
  }

  /* ── 정시: 학과 컷·후보 선택 ──────────────────────────── */
  function deptRepJ(tracks) {
    var best = null, any = null;
    for (var i = 0; i < tracks.length; i++) {
      var t = tracks[i];
      if (t[3] == null) continue;
      if (!t[1]) { if (best == null || t[3] > best) best = t[3]; }
      else if (any == null || t[3] > any) any = t[3];
    }
    return best != null ? best : any;
  }
  function collectCandsJ(d, filter, region) {
    var out = [];
    var uids = Object.keys(d.depts);
    for (var i = 0; i < uids.length; i++) {
      var uid = uids[i], u = d.byId[uid];
      if (!u) continue;
      if (region) {
        if (u.region !== region.region) continue;
        if (region.city && (String(u.campus || '') + ' ' + u.name).indexOf(region.city) === -1) continue;
      }
      var rows = d.depts[uid] && d.depts[uid].j;
      if (!rows) continue;
      for (var r = 0; r < rows.length; r++) {
        var row = rows[r];
        if (filter && !deptNameMatchesFilter(norm(row[0]), filter)) continue;
        var cut = deptRepJ(row[2] || []);
        if (cut == null) continue;
        out.push({ uid: uid, uni: u, dept: row[0], cut: cut, tracks: row[2] || [] });
      }
    }
    return out;
  }
  // 후보 균형 선택: 적정→소신→상향→안정 라운드로빈, 같은 대학(또는 같은 키) 중복 제외
  function pickBalanced(cands, score, limit, keyFn, bandOrder) {
    var bands = bandOrder || ['적정', '소신', '상향', '안정'];
    var buckets = {};
    bands.forEach(function (b) { buckets[b] = []; });
    cands.forEach(function (c) {
      c.diff = round1(score - c.cut);
      c.band = c.bandFn ? c.bandFn(c.diff) : bandJ(c.diff);
      if (!buckets[c.band]) buckets[c.band] = [];
      buckets[c.band].push(c);
    });
    var allBands = Object.keys(buckets);
    allBands.forEach(function (b) { buckets[b].sort(function (x, y) { return Math.abs(x.diff) - Math.abs(y.diff); }); });
    var picked = [], used = {}, progress = true;
    while (picked.length < limit && progress) {
      progress = false;
      for (var bi = 0; bi < allBands.length && picked.length < limit; bi++) {
        var arr = buckets[allBands[bi]];
        while (arr.length) {
          var c = arr.shift();
          var k = keyFn(c);
          if (used[k]) continue;
          used[k] = true; picked.push(c); progress = true; break;
        }
      }
    }
    return picked;
  }

  function candLineJ(c, i) {
    return (i + 1) + '. ' + c.uni.name + ' ' + c.dept + ' — 2026 70% 컷 ' + pct1(c.cut) + ' · 차이 ' + sgn1(c.diff) + '%p → ' + bandLabel(c.band);
  }

  function deptDetailJ(u, row, score) {
    var tracks = row[2] || [];
    var cut = deptRepJ(tracks);
    var s = '[모집단위] ' + u.name + ' ' + row[0] + ' · 2026 70% 컷 ' + (cut == null ? '미공개' : pct1(cut));
    if (cut != null && score != null) {
      var df = round1(score - cut), b = bandJ(df);
      s += ' · 내 백분위 ' + pct1(score) + ' 대비 ' + sgn1(df) + '%p → ' + bandLabel(b);
    }
    var general = tracks.filter(function (t) { return !t[1] && t[3] != null; }).sort(function (a, b) { return b[3] - a[3]; }).slice(0, 2);
    var special = tracks.filter(function (t) { return t[1] && t[3] != null; }).sort(function (a, b) { return b[3] - a[3]; }).slice(0, 1);
    var tr = general.concat(special).map(function (t) {
      var x = t[0] + (t[1] ? '[특별]' : '') + ' 정원 ' + (t[2] != null ? numTxt(t[2]) : '?') + '명 · 컷 ' + pct1(t[3]);
      var subs = [];
      if (t[4] != null && t[4] > 0) subs.push('국 ' + pct1(t[4]));
      if (t[5] != null && t[5] > 0) subs.push('수 ' + pct1(t[5]));
      if (t[6] != null && t[6] > 0) subs.push('영 ' + numTxt(t[6]) + '등급');
      if (subs.length) x += ' (' + subs.join(' ') + ')';
      return x;
    });
    if (tr.length) s += ' · 전형: ' + tr.join(' / ');
    else s += ' · 전형별 70% 컷 미공개';
    return s;
  }

  function describeJeongsiUni(d, uid, score, dept, out) {
    var u = d.byId[uid];
    if (!u) return;
    var cwrap = d.cuts[uid];
    var cut = cwrap && (cwrap.pct70 || (cwrap.jungsi && cwrap.jungsi.pct70));
    var info = '[대학] ' + u.name + (u.campus ? '(' + u.campus + ')' : '') + ' · 지역 ' + (u.region || '-') + ' · 모집군 ' + ((u.group || []).join('·') || '-');
    if (u.quota) info += ' · 정원 ' + clip(u.quota, 80);
    if (u.schedule) info += ' · 원서접수 ' + clip(u.schedule, 50);
    if (cut) info += ' · 2026 70% 컷 중위 ' + pct1(cut.median) + ' (p20 ' + pct1(cut.p20) + '~p80 ' + pct1(cut.p80) + ', 최저 ' + pct1(cut.min) + '~최고 ' + pct1(cut.max) + ', ' + cut.n + '건)';
    out.push(info);
    if (u.summary) out.push('[전형요약] ' + clip(u.summary, 150));

    var rows = (d.depts[uid] && d.depts[uid].j) || [];
    var matched = [];
    if (dept) {
      rows.forEach(function (row) { if (deptNameMatchesFilter(norm(row[0]), dept)) matched.push(row); });
      if (matched.length) {
        matched.slice(0, 2).forEach(function (row) { out.push(deptDetailJ(u, row, score)); });
      } else {
        out.push('[모집단위] ' + u.name + '에서 ‘' + dept.label + '’ 학과는 입시한입 DB 모집단위 목록에서 확인되지 않음');
      }
    }
    if (!matched.length && rows.length) {
      if (score != null) {
        var cs = [];
        rows.forEach(function (row) {
          var c = deptRepJ(row[2] || []);
          if (c != null) cs.push({ uid: uid, uni: u, dept: row[0], cut: c, tracks: row[2] || [] });
        });
        if (cs.length) {
          var picked = pickBalanced(cs, score, 6, function (c2) { return c2.dept; });
          out.push('[이 대학 학과별 2026 70% 컷·판정] ' + picked.map(candLineJ).join(' / '));
        }
      } else {
        out.push('[모집단위] ' + u.name + ' 등록 학과 ' + rows.length + '개 (예: ' + rows.slice(0, 6).map(function (r) { return r[0]; }).join(', ') + ')');
      }
    }
  }

  function listJeongsiNoScore(d, dept, region) {
    var out = [];
    if (dept) {
      var cs = collectCandsJ(d, dept, region);
      var seen = {}, picked = [];
      cs.sort(function (a, b) { return b.cut - a.cut; });
      for (var i = 0; i < cs.length && picked.length < 8; i++) {
        if (seen[cs[i].uid]) continue; seen[cs[i].uid] = true; picked.push(cs[i]);
      }
      if (picked.length) out.push('[조건에 맞는 모집단위 2026 70% 컷 상위 ' + picked.length + '곳 · 성적을 알려주면 판정] ' + picked.map(function (c, idx) { return (idx + 1) + '. ' + c.uni.name + ' ' + c.dept + ' — 2026 70% 컷 ' + pct1(c.cut); }).join(' / '));
    } else {
      var us = d.unis.filter(function (u) {
        if (!region) return true;
        if (u.region !== region.region) return false;
        if (region.city && (String(u.campus || '') + ' ' + u.name).indexOf(region.city) === -1) return false;
        return true;
      }).filter(function (u) { var cw = d.cuts[u.id]; return cw && (cw.pct70 || (cw.jungsi && cw.jungsi.pct70)); });
      us.sort(function (a, b) {
        var ca = d.cuts[a.id].pct70 || d.cuts[a.id].jungsi.pct70, cb = d.cuts[b.id].pct70 || d.cuts[b.id].jungsi.pct70;
        return cb.median - ca.median || cb.p80 - ca.p80;
      });
      if (us.length) out.push('[조건에 맞는 대학 2026 70% 컷 중위 상위 8곳 · 성적을 알려주면 판정] ' + us.slice(0, 8).map(function (u, idx) {
        var c = d.cuts[u.id].pct70 || d.cuts[u.id].jungsi.pct70;
        return (idx + 1) + '. ' + u.name + ' — 중위 ' + pct1(c.median) + ' (p20 ' + pct1(c.p20) + '~p80 ' + pct1(c.p80) + ')';
      }).join(' / '));
    }
    return out;
  }

  function groundJeongsi(msg, prev, d) {
    var out = [];
    var msgNorm = norm(msg);
    var matched = matchUniversities(msgNorm, d.aliasIdx, d.byId, msg);
    var curDept = extractDeptFilter(msg);
    var curRegion = parseRegion(maskUniTokens(msg, d.aliasIdx));
    var curScore = parseScore(msg);
    var follow = isFollowUp(msg);
    var prevScore = null, prevDept = null, prevRegion = null;
    for (var i = 0; i < prev.length; i++) {
      if (!prevScore) { var ps = parseScore(prev[i]); if (ps && ps.pct != null) prevScore = ps; }
      if (!prevDept) prevDept = extractDeptFilter(prev[i]);
      if (!prevRegion) prevRegion = parseRegion(maskUniTokens(prev[i], d.aliasIdx));
    }

    var score = null, scoreDetail = '', scoreSrc = '';
    if (curScore && curScore.pct != null) { score = curScore.pct; scoreDetail = curScore.detail; scoreSrc = '질문'; }
    else if (prevScore && (follow || curDept || curRegion)) { score = prevScore.pct; scoreDetail = prevScore.detail; scoreSrc = '이전 질문'; }
    else if (follow || curDept || curRegion || asksRecommendation(msg)) {
      var sp = screenPct();
      if (sp != null) { score = sp; scoreDetail = '화면 입력 백분위 ' + numTxt(sp); scoreSrc = '화면 입력'; }
    }

    var dept = curDept, deptSrc = '질문';
    if (!dept && prevDept && !matched.length && (follow || curScore || curRegion)) { dept = prevDept; deptSrc = '이전 질문'; }
    var region = curRegion, regionSrc = '질문';
    if (!region && prevRegion && !matched.length && (follow || curScore || curDept)) { region = prevRegion; regionSrc = '이전 질문'; }

    if (score != null) out.push('질문 분석: ' + (scoreDetail || ('백분위 ' + numTxt(score))) + (scoreSrc !== '질문' ? ' (' + scoreSrc + ' 맥락)' : '') + ' → 판정 기준 백분위 ' + pct1(score) + ' (단순 비교용)');
    else out.push('질문 분석: 성적(백분위)이 질문·화면에 없어 판정은 보류');
    if (dept) out.push('학과·계열 필터: ' + dept.label + (deptSrc !== '질문' ? ' (' + deptSrc + '에서 이어받음)' : ''));
    if (region) out.push('지역 필터: ' + region.label + (regionSrc !== '질문' ? ' (' + regionSrc + '에서 이어받음)' : ''));

    var unk = findUnknownUniversity(msg, d.aliasIdx);
    if (unk) out.push('[DB 미확인 대학] ※ 질문의 대학명(' + unk + ')은 입시한입 DB에서 확인되지 않음');
    if (unk && !matched.length) return out;

    if (matched.length) {
      for (var mi = 0; mi < matched.length; mi++) describeJeongsiUni(d, matched[mi].uid, score, dept, out);
      return out;
    }

    if (score != null && (scoreSrc !== '화면 입력' || asksRecommendation(msg))) {
      var cands = collectCandsJ(d, dept, region);
      if (cands.length) {
        var picked = pickBalanced(cands, score, 12, function (c) { return c.uid; });
        out.push('[후보 ' + picked.length + '곳 · 2026학년도 정시 70% 컷(최종등록자·어디가) · 차이=내 백분위−컷 / 기준: +2.0 이상 안정 · −1.0 이상~+2.0 미만 적정 · −4.0 이상~−1.0 미만 소신 · −4.0 미만 상향(어려움)] ' + picked.map(candLineJ).join(' / '));
      } else {
        out.push('[후보] 조건(' + [dept && dept.label, region && region.label, '2026 70% 컷 공개 학과'].filter(Boolean).join('·') + ')에 맞는 2026 70% 컷 공개 모집단위를 찾지 못함');
      }
    } else if (dept || region) {
      var ns = listJeongsiNoScore(d, dept, region);
      for (var n = 0; n < ns.length; n++) out.push(ns[n]);
    }
    return out;
  }

  /* ── 수시 ──────────────────────────────────────────────── */
  var CUM5 = [0, 10, 34, 66, 90, 100];
  var CUM9 = [0, 4, 11, 23, 40, 60, 77, 89, 96, 100];
  function interpCum(g, cum, maxG) {
    var x = Math.max(0, Math.min(maxG, g));
    var k = Math.min(maxG - 1, Math.floor(x));
    return cum[k] + (x - k) * (cum[k + 1] - cum[k]);
  }
  function pctToGradeCum(p, cum, maxG) {
    var x = Math.max(0, Math.min(100, p));
    for (var i = 1; i <= maxG; i++) { if (x <= cum[i]) return (i - 1) + (x - cum[i - 1]) / (cum[i] - cum[i - 1]); }
    return maxG;
  }
  // 5등급 g는 상위 (g−1)~g% 구간 → 9등급 환산 구간(best~worst). 판정은 구간 중앙값 기준 (susi/app.js g5Range 와 동일).
  function g5Range(g5) {
    var g = Math.max(1, Math.min(5, g5));
    return {
      best: Math.max(1, round2(pctToGradeCum(interpCum(g - 1, CUM5, 5), CUM9, 9))),
      worst: round2(pctToGradeCum(interpCum(g, CUM5, 5), CUM9, 9))
    };
  }
  function g5ToG9(g5) { var r = g5Range(g5); return round2((r.best + r.worst) / 2); }
  function trackKindS(name) {
    var n = String(name || '');
    if (n.indexOf('교과') !== -1) return 'gyogwa';
    if (n.indexOf('종합') !== -1) return 'jonghap';
    return null;
  }
  function repS(tracks, kind) {
    var best = null, any = null;
    for (var i = 0; i < tracks.length; i++) {
      var t = tracks[i];
      if (trackKindS(t[0]) !== kind || t[3] == null) continue;
      if (!t[1]) { if (best == null || t[3] < best) best = t[3]; }
      else if (any == null || t[3] < any) any = t[3];
    }
    return best != null ? best : any;
  }
  function bandS(diff) { // 70% 컷 등급 − 내 내신 등급: +면 내신이 더 좋다
    if (diff >= 0.3) return '안정';
    if (diff >= -0.2) return '적정';
    if (diff >= -0.6) return '소신';
    return '상향';
  }
  function pickSusiSuneung(sn) {
    if (!sn) return '';
    var parts = [];
    ['교과', '종합', '논술', '실기'].forEach(function (tr) {
      var o = sn[tr];
      if (!o) return;
      var cs = (o.criteria || []).map(function (c) {
        var kind = c.kind === 'topN' ? ('상위 ' + c.count + '개 영역 ' + c.limit + '등급 이내') : (c.count + '개 영역 등급합 ' + c.limit + ' 이내');
        return (c.label ? c.label + ' ' : '') + kind;
      });
      var none = (o.none && o.none.length) ? ('미적용: ' + o.none.slice(0, 3).join(', ')) : '';
      if (cs.length || none) parts.push(tr + ' ' + (cs.length ? cs.slice(0, 2).join(' / ') : '기준 미확인') + (none ? ' / ' + none : ''));
    });
    return parts.join(' | ');
  }
  function collectCandsS(d, filter, region, trackPref) {
    var out = [];
    var uids = Object.keys(d.depts);
    for (var i = 0; i < uids.length; i++) {
      var uid = uids[i], u = d.byId[uid];
      if (!u) continue;
      if (region) {
        if (u.region !== region.region) continue;
        if (region.city && (String(u.campus || '') + ' ' + u.name).indexOf(region.city) === -1) continue;
      }
      var rows = d.depts[uid] && d.depts[uid].s;
      if (!rows) continue;
      for (var r = 0; r < rows.length; r++) {
        var row = rows[r];
        if (filter && !deptNameMatchesFilter(norm(row[0]), filter)) continue;
        var tracks = row[2] || [];
        var kinds = trackPref ? [trackPref] : ['gyogwa', 'jonghap'];
        var cut = null, kindUsed = null;
        for (var k = 0; k < kinds.length; k++) {
          var rep = repS(tracks, kinds[k]);
          if (rep != null) { cut = rep; kindUsed = kinds[k]; break; }
        }
        if (cut == null) continue;
        out.push({ uid: uid, uni: u, dept: row[0], cut: cut, kind: kindUsed, tracks: tracks });
      }
    }
    return out;
  }
  function candLineS(c, i, g) {
    var kn = c.kind === 'gyogwa' ? '교과' : '종합';
    var s = (i + 1) + '. ' + c.uni.name + ' ' + c.dept + ' — 2026 수시 70% 컷 ' + kn + ' ' + g2(c.cut);
    if (g != null) {
      var df = round2(c.cut - g);
      s += ' · 내 9등급환산 ' + g2(g) + ' vs 컷−내신 ' + sgn2(df) + '등급 → ' + bandLabel(bandS(df));
    }
    return s;
  }
  function deptDetailS(u, row, g, sn) {
    var tracks = row[2] || [];
    var s = '[모집단위] ' + u.name + ' ' + row[0];
    var reps = [];
    if (repS(tracks, 'gyogwa') != null) reps.push('교과 ' + g2(repS(tracks, 'gyogwa')));
    if (repS(tracks, 'jonghap') != null) reps.push('종합 ' + g2(repS(tracks, 'jonghap')));
    s += ' · 2026 수시 70% 컷 ' + (reps.length ? reps.join(' · ') : '미공개');
    if (g != null) {
      var cutBest = repS(tracks, 'gyogwa'); if (cutBest == null) cutBest = repS(tracks, 'jonghap');
      if (cutBest != null) {
        var df = round2(cutBest - g);
        s += ' · 내 9등급환산 ' + g2(g) + ' 기준 ' + sgn2(df) + '등급 → ' + bandLabel(bandS(df));
      }
    }
    var tr = [];
    var gen = tracks.filter(function (t) { return !t[1] && t[3] != null && trackKindS(t[0]); }).sort(function (a, b) { return a[3] - b[3]; }).slice(0, 3);
    gen.forEach(function (t) { tr.push(t[0] + ' 정원 ' + (t[2] != null ? numTxt(t[2]) : '?') + '명 · 컷 ' + g2(t[3])); });
    if (tr.length) s += ' · 전형: ' + tr.join(' / ');
    return s;
  }
  function describeSusiUni(d, uid, g, dept, out) {
    var u = d.byId[uid]; if (!u) return;
    var cw = d.cuts[uid] || {};
    var info = '[대학] ' + u.name + (u.campus ? '(' + u.campus + ')' : '') + ' · 지역 ' + (u.region || '-') + ' · 전형 ' + ((u.types || []).join('·') || '-');
    if (u.quota) info += ' · 정원 ' + clip(u.quota, 80);
    if (u.schedule) info += ' · 2027 수시 원서접수 ' + clip(u.schedule, 50);
    var cs = [];
    if (cw.gyogwa) cs.push('교과 중위 ' + g2(cw.gyogwa.median) + ' (p20 ' + g2(cw.gyogwa.p20) + '~p80 ' + g2(cw.gyogwa.p80) + ')');
    if (cw.jonghap) cs.push('종합 중위 ' + g2(cw.jonghap.median) + ' (p20 ' + g2(cw.jonghap.p20) + '~p80 ' + g2(cw.jonghap.p80) + ')');
    if (cs.length) info += ' · 2026 수시 70% 컷 ' + cs.join(' · ');
    if (cw.suneung_choejeo) info += ' · 수능최저 ' + clip(cw.suneung_choejeo, 40);
    out.push(info);
    if (u.summary) out.push('[전형요약] ' + clip(u.summary, 150));
    var snTxt = pickSusiSuneung(d.suneung[uid]);
    if (snTxt) out.push('[수능최저 기준] ' + clip(snTxt, 260));

    var rows = (d.depts[uid] && d.depts[uid].s) || [];
    var matched = [];
    if (dept) {
      rows.forEach(function (row) { if (deptNameMatchesFilter(norm(row[0]), dept)) matched.push(row); });
      if (matched.length) matched.slice(0, 2).forEach(function (row) { out.push(deptDetailS(u, row, g, d.suneung[uid])); });
      else out.push('[모집단위] ' + u.name + '에서 ‘' + dept.label + '’ 학과는 입시한입 DB 모집단위 목록에서 확인되지 않음');
    }
    if (!matched.length && rows.length) {
      if (g != null) {
        var cs2 = [];
        rows.forEach(function (row) {
          var tracks = row[2] || [];
          var c = repS(tracks, 'gyogwa'); if (c == null) c = repS(tracks, 'jonghap');
          if (c != null) cs2.push({ uid: uid, uni: u, dept: row[0], cut: c, kind: repS(tracks, 'gyogwa') != null ? 'gyogwa' : 'jonghap' });
        });
        if (cs2.length) {
          var bk = { '적정': [], '소신': [], '상향': [], '안정': [] };
          cs2.forEach(function (c3) { c3.diff = round2(c3.cut - g); c3.band = bandS(c3.diff); if (bk[c3.band]) bk[c3.band].push(c3); });
          Object.keys(bk).forEach(function (b) { bk[b].sort(function (x, y) { return Math.abs(x.diff) - Math.abs(y.diff); }); });
          var picked = [], usedD = {}, prog = true, ord = ['적정', '소신', '상향', '안정'];
          while (picked.length < 6 && prog) {
            prog = false;
            for (var bo = 0; bo < 4 && picked.length < 6; bo++) {
              var ar = bk[ord[bo]];
              while (ar.length) {
                var c4 = ar.shift();
                if (usedD[c4.dept]) continue;
                usedD[c4.dept] = true; picked.push(c4); prog = true; break;
              }
            }
          }
          out.push('[이 대학 학과별 2026 수시 70% 컷·판정] ' + picked.map(function (c6, i4) { return candLineS(c6, i4, g); }).join(' / '));
        }
      } else {
        out.push('[모집단위] ' + u.name + ' 등록 학과 ' + rows.length + '개 (예: ' + rows.slice(0, 6).map(function (r) { return r[0]; }).join(', ') + ')');
      }
    }
  }

  function groundSusi(msg, prev, d) {
    var out = [];
    var msgNorm = norm(msg);
    var matched = matchUniversities(msgNorm, d.aliasIdx, d.byId, msg);
    var curDept = extractDeptFilter(msg);
    var curRegion = parseRegion(maskUniTokens(msg, d.aliasIdx));
    var curScore = parseScore(msg);
    var curGrade = curScore && curScore.grade != null ? curScore.grade : null;
    var follow = isFollowUp(msg);
    var prevGrade = null, prevDept = null, prevRegion = null;
    for (var i = 0; i < prev.length; i++) {
      if (prevGrade == null) { var pg = parseScore(prev[i]); if (pg && pg.grade != null) prevGrade = pg.grade; }
      if (!prevDept) prevDept = extractDeptFilter(prev[i]);
      if (!prevRegion) prevRegion = parseRegion(maskUniTokens(prev[i], d.aliasIdx));
    }
    var grade = curGrade, gradeSrc = '질문', scale5 = /5등급제/.test(msg);
    if (grade == null && prevGrade != null && (follow || curDept || curRegion)) { grade = prevGrade; gradeSrc = '이전 질문'; }
    if (grade == null && (follow || curDept || curRegion || asksRecommendation(msg))) {
      var sg = screenGradeSusi();
      if (sg) { grade = sg.grade; scale5 = sg.scale5; gradeSrc = '화면 입력'; }
    }
    var g9 = null, g5r = null;
    if (grade != null) { if (scale5) { g5r = g5Range(grade); g9 = g5ToG9(grade); } else g9 = grade; }

    var dept = curDept, deptSrc = '질문';
    if (!dept && prevDept && !matched.length && (follow || curGrade != null || curRegion)) { dept = prevDept; deptSrc = '이전 질문'; }
    var region = curRegion, regionSrc = '질문';
    if (!region && prevRegion && !matched.length && (follow || curGrade != null || curDept)) { region = prevRegion; regionSrc = '이전 질문'; }
    var trackPref = /교과/.test(msg) ? 'gyogwa' : (/종합/.test(msg) ? 'jonghap' : null);

    if (grade != null) {
      out.push('질문 분석: 내신 ' + numTxt(grade) + '등급' + (scale5 ? ' (5등급제 → 9등급 환산 ' + g2(g5r.best) + '~' + g2(g5r.worst) + ' 구간, 구간 중앙값 ' + g2(g9) + '등급 기준 판정)' : '') + (gradeSrc !== '질문' ? ' (' + gradeSrc + ' 맥락)' : '') + ' → 2026 수시 70% 컷(9등급제)과 비교');
    } else {
      out.push('질문 분석: 내신 등급이 질문·화면에 없어 판정은 보류');
    }
    if (dept) out.push('학과·계열 필터: ' + dept.label + (deptSrc !== '질문' ? ' (' + deptSrc + '에서 이어받음)' : ''));
    if (region) out.push('지역 필터: ' + region.label + (regionSrc !== '질문' ? ' (' + regionSrc + '에서 이어받음)' : ''));

    var unk = findUnknownUniversity(msg, d.aliasIdx);
    if (unk) out.push('[DB 미확인 대학] ※ 질문의 대학명(' + unk + ')은 입시한입 DB에서 확인되지 않음');
    if (unk && !matched.length) return out;

    if (matched.length) {
      for (var mi = 0; mi < matched.length; mi++) describeSusiUni(d, matched[mi].uid, g9, dept, out);
      return out;
    }

    if (g9 != null && (gradeSrc !== '화면 입력' || asksRecommendation(msg))) {
      var cands = collectCandsS(d, dept, region, trackPref);
      if (cands.length) {
        var picked = [];
        var used = {}, progress = true;
        var buckets = { '적정': [], '소신': [], '상향': [], '안정': [] };
        cands.forEach(function (c) { c.diff = round2(c.cut - g9); c.band = bandS(c.diff); if (buckets[c.band]) buckets[c.band].push(c); });
        Object.keys(buckets).forEach(function (b) { buckets[b].sort(function (x, y) { return Math.abs(x.diff) - Math.abs(y.diff); }); });
        while (picked.length < 12 && progress) {
          progress = false;
          for (var bi = 0; bi < 4 && picked.length < 12; bi++) {
            var arr = buckets[['적정', '소신', '상향', '안정'][bi]];
            while (arr.length) {
              var c = arr.shift();
              if (used[c.uid]) continue;
              used[c.uid] = true; picked.push(c); progress = true; break;
            }
          }
        }
        out.push('[후보 ' + picked.length + '곳 · 2026학년도 수시 70% 컷(최종등록자·어디가·9등급제) · 차이=컷−내신(9등급환산) / 기준: +0.3 이상 안정 · −0.2 이상~+0.3 미만 적정 · −0.6 이상~−0.2 미만 소신 · −0.6 미만 상향(어려움)] ' + picked.map(function (c2, i2) { return candLineS(c2, i2, g9); }).join(' / '));
      } else {
        out.push('[후보] 조건에 맞는 2026 수시 70% 컷 공개 모집단위를 찾지 못함');
      }
    } else if (dept || region) {
      var cs = collectCandsS(d, dept, region, trackPref);
      if (cs.length) {
        var seen = {}, top = [];
        cs.sort(function (a, b) { return a.cut - b.cut; });
        for (var ci = 0; ci < cs.length && top.length < 8; ci++) { if (seen[cs[ci].uid]) continue; seen[cs[ci].uid] = true; top.push(cs[ci]); }
        out.push('[조건에 맞는 모집단위 2026 수시 70% 컷 상위 ' + top.length + '곳 · 내신 등급을 알려주면 판정] ' + top.map(function (c5, i5) { return (i5 + 1) + '. ' + c5.uni.name + ' ' + c5.dept + ' — ' + (c5.kind === 'gyogwa' ? '교과' : '종합') + ' ' + g2(c5.cut); }).join(' / '));
      }
    }
    return out;
  }

  /* ── 편입·대학원 ──────────────────────────────────────── */
  function summarizeTransfer(u) {
    var p = [];
    var head = u.name + (u.campus ? '(' + u.campus + ')' : '') + (u.region ? ' · ' + u.region : '') + (u.baseYear ? ' · ' + u.baseYear + ' 전기' : '');
    p.push(head);
    var q = u.quota || {}, qs = [];
    qs.push(q.general != null ? ('일반편입 ' + q.general + '명') : '일반편입 미시행');
    if (q.bachelor != null) qs.push('학사편입 ' + q.bachelor + '명');
    if (q.other) qs.push(clip(q.other, 40));
    p.push('모집: ' + qs.join(', ') + (q.note ? ' (' + clip(q.note, 60) + ')' : ''));
    var el = u.eligibility || {};
    p.push('자격: 일반 ' + clip(el.general || '확인 불가', 50) + ' / 학사 ' + clip(el.bachelor || '확인 불가', 50) + ' / 선수학점 ' + clip(el.minCredits || '확인 불가', 40));
    var ev = (u.evaluation || []).slice(0, 2).map(function (e) { return clip((e.track === 'bachelor' ? '학사 ' : '일반 ') + (e.score || e.elements || ''), 110); });
    if (ev.length) p.push('전형: ' + ev.join(' / '));
    if (u.english) p.push('공인영어: ' + clip(u.english, 100));
    var sc = u.schedule || {};
    if (sc.application) p.push('원서접수: ' + clip(sc.application, 50));
    if (u.competition && u.competition.note) p.push('경쟁률: ' + clip(u.competition.note, 60));
    if (u.notes) p.push('기타: ' + clip(u.notes, 70));
    return p.join(' · ');
  }
  function summarizeGrad(u) {
    var p = [];
    p.push(u.name + ' ' + (u.gradSchool || '') + (u.division ? '(' + u.division + ')' : '') + (u.term ? ' · ' + u.term : ''));
    var sc = u.schedule || {};
    if (sc.application) p.push('원서접수: ' + clip(sc.application, 50));
    var el = u.eligibility || {};
    if (el.master) p.push('석사 자격: ' + clip(el.master, 90));
    if (u.english) p.push('영어: ' + clip(u.english, 100));
    var ev = (u.evaluation || []).slice(0, 2).map(function (e) { return clip(e.detail || e.scope || '', 100); });
    if (ev.length) p.push('전형: ' + ev.join(' / '));
    if (u.notes) p.push('기타: ' + clip(u.notes, 60));
    return p.join(' · ');
  }
  function groundTransfer(msg, prev, d) {
    var out = [];
    var matched = matchUniversities(norm(msg), d.aliasIdx, d.byId, msg);
    var unk = findUnknownUniversity(msg, d.aliasIdx);
    if (unk && !matched.length) { out.push('[DB 미확인 대학] ※ 질문의 대학명(' + unk + ')은 입시한입 DB에서 확인되지 않음'); return out; }
    if (matched.length) {
      for (var i = 0; i < matched.length; i++) out.push('[편입] ' + summarizeTransfer(d.byId[matched[i].uid]));
    } else {
      out.push('[편입 DB] 2027학년도 전기 편입 모집요강 요약 ' + d.list.length + '개 대학 등록: ' + d.list.map(function (u) { return u.name; }).join(', '));
    }
    return out;
  }
  function groundGraduate(msg, prev, d) {
    var out = [];
    var matched = matchUniversities(norm(msg), d.aliasIdx, d.byId, msg);
    var unk = findUnknownUniversity(msg, d.aliasIdx);
    if (unk && !matched.length) { out.push('[DB 미확인 대학] ※ 질문의 대학명(' + unk + ')은 입시한입 DB에서 확인되지 않음'); return out; }
    if (/일반.*전문|전문.*특수|대학원.*(종류|차이|구분)|대학원.*뭐/.test(msg)) {
      var types = (d.system && d.system.types) || [];
      if (types.length) out.push('[대학원 유형] ' + types.map(function (t) { return t.name + '=' + clip(t.purpose, 45) + ' (' + clip(t.degrees, 20) + ')'; }).join(' / '));
    }
    if (matched.length) {
      for (var i = 0; i < matched.length; i++) out.push('[대학원] ' + summarizeGrad(d.byId[matched[i].uid]));
    } else {
      out.push('[대학원 DB] 2027학년도 전기 일반대학원 모집요강 요약 ' + d.list.length + '개 대학 등록: ' + d.list.map(function (u) { return u.name; }).join(', '));
    }
    return out;
  }

  /* ── 도메인 추론 · 그라운딩 조립 ──────────────────────── */
  function inferDomains(msg) {
    var t = String(msg || '');
    var fJ = /정시|수능|백분위|표준점수|원서접수|원서|70\s*%|컷|등급컷|가군|나군|다군/.test(t);
    var fS = /수시|내신|학생부|5등급|수능최저|학생부교과|학생부종합/.test(t);
    var fT = /편입/.test(t);
    var fG = /대학원|석사|박사|석박|연구계획서|지도교수/.test(t);
    var doms = [];
    if (SECTION === 'home') {
      if (fJ) doms.push('jeongsi');
      if (fS) doms.push('susi');
      if (fT) doms.push('transfer');
      if (fG) doms.push('graduate');
      if (!doms.length) doms.push('jeongsi');
      return doms;
    }
    doms.push(SECTION);
    if (SECTION === 'jeongsi' && /수시|내신|학생부|5등급/.test(t)) doms.push('susi');
    if (SECTION === 'susi' && /정시|백분위|표준점수|원서접수/.test(t)) doms.push('jeongsi');
    if (SECTION !== 'transfer' && fT) doms.push('transfer');
    if (SECTION !== 'graduate' && fG) doms.push('graduate');
    return doms;
  }

  function buildGrounding(message) {
    return ensureSearchJs().then(function () { return buildGroundingInner(message); });
  }
  function buildGroundingInner(message) {
    var doms = inferDomains(message);
    var prev = prevUserTexts();
    var jobs = doms.map(function (dom) {
      if (dom === 'jeongsi') return loadJeongsiData().then(function (d) { return d ? groundJeongsi(message, prev, d) : []; }).catch(function () { return []; });
      if (dom === 'susi') return loadSusiData().then(function (d) { return d ? groundSusi(message, prev, d) : []; }).catch(function () { return []; });
      if (dom === 'transfer') return loadTransferData().then(function (d) { return d ? groundTransfer(message, prev, d) : []; }).catch(function () { return []; });
      if (dom === 'graduate') return loadGraduateData().then(function (d) { return d ? groundGraduate(message, prev, d) : []; }).catch(function () { return []; });
      return [];
    });
    return Promise.all(jobs).then(function (arr) {
      var body = [];
      for (var i = 0; i < arr.length; i++) if (arr[i] && arr[i].length) body = body.concat(arr[i]);
      // 일정·규칙은 항상 맨 앞에
      var head = [FACT_J, FACT_S, RULE_J];
      return '[입시한입 실데이터] ' + head.concat(body).join(' | ');
    }).catch(function () { return '[입시한입 실데이터] ' + [FACT_J, FACT_S, RULE_J].join(' | '); });
  }

  /* ── 상태 ──────────────────────────────────────────────── */
  var state = {
    open: false, busy: false, quotaLoaded: false, quotaLoading: false,
    remaining: null, limit: 500, warn: false, ready: null,
    history: [], introShown: false, restored: false
  };

  /* ── DOM 구성 ──────────────────────────────────────────── */
  var fab, backdrop, panel, msgsEl, chipsEl, form, input, sendBtn, closeBtn, remEl, warnEl, ctxEl, noteEl, countEl, overEl;

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  function build() {
    root.classList.add('aic-on');
    applyAccent();

    fab = el('button', 'aic-fab');
    fab.type = 'button';
    fab.id = 'aic-fab';
    fab.setAttribute('aria-controls', 'aic-panel');
    fab.setAttribute('aria-expanded', 'false');
    fab.setAttribute('aria-label', 'AI 입시 상담 열기');
    fab.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3Z"/><path d="M19 16.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8.8-2.2Z"/></svg>';
    fab.appendChild(el('span', null, 'AI 상담'));

    backdrop = el('div', 'aic-backdrop');
    backdrop.id = 'aic-backdrop';
    backdrop.hidden = true;

    panel = el('section', 'aic-panel');
    panel.id = 'aic-panel';
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-modal', 'true');
    panel.setAttribute('aria-labelledby', 'aic-title');
    panel.hidden = true;

    var head = el('div', 'aic-head');
    var brand = el('div', 'aic-brand');
    brand.appendChild(el('span', 'aic-badge', '✦')).setAttribute('aria-hidden', 'true');
    var titles = el('div', 'aic-titles');
    var h2 = el('h2', 'aic-title', 'AI 입시 상담');
    h2.id = 'aic-title';
    titles.appendChild(h2);
    titles.appendChild(el('p', 'aic-sub', SEC[SECTION].label + ' · 2027/2028 대비 참고용 안내'));
    brand.appendChild(titles);
    closeBtn = el('button', 'aic-x', '✕');
    closeBtn.type = 'button';
    closeBtn.id = 'aic-close';
    closeBtn.setAttribute('aria-label', 'AI 상담 닫기');
    head.appendChild(brand);
    head.appendChild(closeBtn);
    panel.appendChild(head);

    var status = el('div', 'aic-status');
    var left = el('span', 'aic-left');
    left.appendChild(document.createTextNode('오늘 남은 무료 상담 '));
    remEl = el('b', null, '–');
    remEl.id = 'aic-remaining';
    left.appendChild(remEl);
    left.appendChild(document.createTextNode('회'));
    warnEl = el('span', 'aic-warn');
    warnEl.id = 'aic-warn';
    warnEl.hidden = true;
    status.appendChild(left);
    status.appendChild(warnEl);
    panel.appendChild(status);

    ctxEl = el('div', 'aic-ctx');
    ctxEl.id = 'aic-ctx';
    ctxEl.hidden = true;
    panel.appendChild(ctxEl);

    msgsEl = el('div', 'aic-msgs');
    msgsEl.id = 'aic-msgs';
    msgsEl.setAttribute('role', 'log');
    msgsEl.setAttribute('aria-live', 'polite');
    msgsEl.setAttribute('aria-label', 'AI 상담 대화');
    panel.appendChild(msgsEl);

    chipsEl = el('div', 'aic-chips');
    chipsEl.id = 'aic-chips';
    chipsEl.setAttribute('role', 'group');
    chipsEl.setAttribute('aria-label', '빠른 질문');
    (CHIPS[SECTION] || CHIPS.home).forEach(function (text) {
      var b = el('button', 'aic-chip', text);
      b.type = 'button';
      b.addEventListener('click', function () { sendMessage(text); });
      chipsEl.appendChild(b);
    });
    panel.appendChild(chipsEl);

    form = el('form', 'aic-form');
    form.id = 'aic-form';
    form.setAttribute('autocomplete', 'off');
    var lab = el('label', 'aic-sr', '질문 입력');
    lab.setAttribute('for', 'aic-input');
    input = el('textarea', 'aic-input');
    input.id = 'aic-input';
    input.rows = 1;
    // maxlength 로 조용히 자르지 않는다 — 실시간 글자 수 + 초과 시 경고·전송 차단
    input.setAttribute('placeholder', PLACEHOLDER);
    input.setAttribute('enterkeyhint', 'send');
    input.setAttribute('aria-label', '질문 입력');
    input.setAttribute('aria-describedby', 'aic-count aic-over');
    sendBtn = el('button', 'aic-send', '보내기');
    sendBtn.type = 'submit';
    sendBtn.id = 'aic-send';
    sendBtn.disabled = true;
    form.appendChild(lab);
    form.appendChild(input);
    form.appendChild(sendBtn);
    panel.appendChild(form);

    var meta = el('div', 'aic-meta');
    meta.id = 'aic-meta';
    countEl = el('span', 'aic-count', '0/' + MAX_CHARS);
    countEl.id = 'aic-count';
    overEl = el('span', 'aic-over', MAX_CHARS + '자를 넘었어요. ' + MAX_CHARS + '자 이하로 줄여야 보낼 수 있어요.');
    overEl.id = 'aic-over';
    overEl.hidden = true;
    meta.appendChild(overEl);
    meta.appendChild(countEl);
    panel.appendChild(meta);

    noteEl = el('p', 'aic-note', '질문·참고 데이터는 AI 처리에만 쓰이며 서버에 저장하지 않습니다 · 대화는 이 탭에서만 임시 유지. 답변은 참고용이며 최종 기준은 각 대학 입학처 공식 모집요강을 확인하세요.');
    noteEl.id = 'aic-note';
    panel.appendChild(noteEl);

    document.body.appendChild(fab);
    document.body.appendChild(backdrop);
    document.body.appendChild(panel);

    fab.addEventListener('click', openPanel);
    closeBtn.addEventListener('click', closePanel);
    backdrop.addEventListener('click', closePanel);
    input.addEventListener('input', function () { autoGrow(); updateCounter(); renderStatus(); });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        submit();
      }
    });
    form.addEventListener('submit', function (e) { e.preventDefault(); submit(); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && state.open) closePanel();
    });
    window.addEventListener('resize', debounce(layout, 120));
    window.addEventListener('orientationchange', debounce(layout, 200));
  }

  function debounce(fn, ms) {
    var t = null;
    return function () { clearTimeout(t); t = setTimeout(fn, ms); };
  }

  /* ── 레이아웃 실측(하단 탭바·플로팅 버튼·TOP 버튼 간격) ─── */
  function layout() {
    var nav = document.querySelector('.m-nav');
    var tabH = 0;
    if (nav && getComputedStyle(nav).display !== 'none') {
      tabH = Math.round(nav.getBoundingClientRect().height);
    }
    var wide = window.matchMedia('(min-width: 701px)').matches;
    var fabB = tabH > 0 ? tabH + 22 : (wide ? 22 : 18);
    root.style.setProperty('--aic-tab-h', tabH + 'px');
    root.style.setProperty('--aic-fab-b', fabB + 'px');
    root.style.setProperty('--aic-top-b', (fabB + 48) + 'px');
  }

  /* ── 렌더링 도우미 ─────────────────────────────────────── */
  function appendInline(target, text) {
    var parts = String(text).split(/(\*\*[^*]+\*\*)/g);
    for (var i = 0; i < parts.length; i++) {
      var seg = parts[i];
      if (!seg) continue;
      if (/^\*\*[^*]+\*\*$/.test(seg)) {
        target.appendChild(el('strong', null, seg.slice(2, -2)));
      } else {
        target.appendChild(document.createTextNode(seg));
      }
    }
  }

  /* 간단한 마크다운만 DOM 으로: **굵게** · 줄바꿈 · '-'/'•' 목록 (innerHTML 미사용) */
  function appendRichText(target, text) {
    var lines = String(text == null ? '' : text).replace(/\r\n?/g, '\n').split('\n');
    var ul = null;
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i].trim();
      if (!line) { ul = null; continue; }
      var m = line.match(/^(?:[-*•]|\d+[.)])\s+(.*)$/);
      if (m) {
        if (!ul) { ul = el('ul', 'aic-ul'); target.appendChild(ul); }
        var li = el('li');
        appendInline(li, m[1]);
        ul.appendChild(li);
        continue;
      }
      ul = null;
      var p = el('p', 'aic-p');
      appendInline(p, line.replace(/^#{1,6}\s+/, ''));
      target.appendChild(p);
    }
  }

  function appendBubble(role, text) {
    var b = el('div', 'aic-msg ' + (role === 'user' ? 'aic-user' : 'aic-model'));
    if (role === 'user') b.textContent = text;
    else appendRichText(b, text);
    msgsEl.appendChild(b);
    scrollToBottom();
    return b;
  }

  function appendError(text) {
    var b = el('div', 'aic-msg aic-err', text);
    msgsEl.appendChild(b);
    scrollToBottom();
    return b;
  }

  function scrollToBottom() { msgsEl.scrollTop = msgsEl.scrollHeight; }

  function autoGrow() {
    input.style.height = 'auto';
    input.style.height = Math.min(input.scrollHeight || 42, 110) + 'px';
  }

  /* ── 글자 수 표시·초과 경고 ───────────────────────────── */
  function isOverLimit() { return input.value.length > MAX_CHARS; }
  function updateCounter() {
    var n = input.value.length;
    var over = n > MAX_CHARS;
    var near = n >= 500;
    countEl.textContent = n + '/' + MAX_CHARS;
    countEl.classList.toggle('is-warn', near && !over);
    countEl.classList.toggle('is-over', over);
    overEl.hidden = !over;
    if (over) input.setAttribute('aria-invalid', 'true'); else input.removeAttribute('aria-invalid');
  }

  function renderStatus() {
    remEl.textContent = (state.remaining == null) ? '–' : String(state.remaining);
    if (state.remaining === 0) {
      warnEl.hidden = false; warnEl.textContent = '오늘 한도 소진';
    } else if (state.warn) {
      warnEl.hidden = false; warnEl.textContent = '무료 횟수 얼마 안 남음';
    } else {
      warnEl.hidden = true;
    }
    var exhausted = (state.remaining === 0) || (state.ready === false);
    input.disabled = exhausted;
    input.placeholder = exhausted
      ? (state.ready === false ? 'AI 상담 연결이 아직 준비되지 않았어요.' : '오늘 무료 상담 한도를 모두 썼어요. 내일 다시 이용해 주세요.')
      : PLACEHOLDER;
    sendBtn.disabled = exhausted || state.busy || !clean(input.value) || isOverLimit();
    var cs = chipsEl.querySelectorAll('.aic-chip');
    for (var i = 0; i < cs.length; i++) cs[i].disabled = exhausted || state.busy;
  }

  function updateCtxLine(summary) {
    if (summary) {
      ctxEl.hidden = false;
      ctxEl.textContent = '';
      ctxEl.appendChild(document.createTextNode('화면 정보 참고 · '));
      ctxEl.appendChild(el('b', null, summary));
    } else {
      ctxEl.hidden = true;
      ctxEl.textContent = '';
    }
  }

  /* ── 대화 저장(sessionStorage · 같은 탭 새로고침 유지, 탭 닫으면 삭제) ── */
  function loadSession() {
    try {
      var raw = sessionStorage.getItem(SESSION_KEY);
      if (!raw) return [];
      var obj = JSON.parse(raw);
      if (!obj || obj.section !== SECTION || !obj.history || !obj.history.length) return [];
      var arr = [];
      for (var i = 0; i < obj.history.length; i++) {
        var h = obj.history[i];
        if (!h || (h.role !== 'user' && h.role !== 'model')) continue;
        var t = String(h.text == null ? '' : h.text);
        if (!t) continue;
        arr.push({ role: h.role, text: t });
      }
      if (arr.length > 20) arr = arr.slice(arr.length - 20);
      while (arr.length && arr[0].role !== 'user') arr.shift();
      return arr;
    } catch (e) { return []; }
  }
  function saveSession() {
    try {
      var hist = state.history.slice(-20);
      if (!hist.length) { sessionStorage.removeItem(SESSION_KEY); return; }
      sessionStorage.setItem(SESSION_KEY, JSON.stringify({ section: SECTION, history: hist }));
    } catch (e) {}
  }
  function restoreSession() {
    var hist = loadSession();
    if (!hist.length) return false;
    state.history = hist;
    state.introShown = true;
    state.restored = true;
    for (var i = 0; i < hist.length; i++) appendBubble(hist[i].role, hist[i].text);
    return true;
  }

  /* ── 네트워크 ──────────────────────────────────────────── */
  function fetchJson(url, opts, timeoutMs) {
    return new Promise(function (resolve, reject) {
      var ctrl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
      var done = false;
      var timer = setTimeout(function () {
        if (done) return; done = true;
        if (ctrl) { try { ctrl.abort(); } catch (e) {} }
        reject(new Error('timeout'));
      }, timeoutMs || 25000);
      var o = {};
      for (var k in (opts || {})) o[k] = opts[k];
      if (ctrl) o.signal = ctrl.signal;
      fetch(url, o).then(function (res) {
        return res.text().then(function (t) {
          if (done) return;
          done = true; clearTimeout(timer);
          var data = null;
          try { data = JSON.parse(t); } catch (e) { data = null; }
          if (data == null) reject(new Error('bad_response'));
          else resolve(data);
        });
      }).catch(function (err) {
        if (done) return;
        done = true; clearTimeout(timer);
        reject(err);
      });
    });
  }

  function applyQuota(d) {
    if (!d || typeof d !== 'object') return;
    if (typeof d.remaining === 'number') state.remaining = d.remaining;
    if (typeof d.limit === 'number') state.limit = d.limit;
    if (typeof d.warn === 'boolean') state.warn = d.warn;
    if (typeof d.ready === 'boolean') state.ready = d.ready;
    renderStatus();
  }

  function loadQuota() {
    if (state.quotaLoading) return;
    state.quotaLoading = true;
    var url = ENDPOINT + (ENDPOINT.indexOf('?') === -1 ? '?' : '&') + '_ts=' + Date.now();
    fetchJson(url, { method: 'GET', cache: 'no-store' }, 9000).then(function (d) {
      state.quotaLoading = false;
      if (d && d.ok) applyQuota(d);
    }).catch(function () {
      state.quotaLoading = false;   // 남은 횟수 확인 실패: 보내기는 그대로 시도 가능
    });
  }

  /* ── 전송 ──────────────────────────────────────────────── */
  function submit() {
    if (isOverLimit()) { updateCounter(); return; }
    var text = clean(input.value);
    if (!text || state.busy) return;
    if (state.remaining === 0 || state.ready === false) return;
    input.value = '';
    autoGrow();
    updateCounter();
    sendMessage(text);
  }

  function sendMessage(raw) {
    var text = clean(raw);
    if (!text || state.busy) return;
    if (text.length > MAX_CHARS) { updateCounter(); return; }
    if (state.remaining === 0 || state.ready === false) return;

    appendBubble('user', text);
    state.busy = true;
    renderStatus();

    var ctx = buildContext();
    updateCtxLine(ctx.summary);

    var typingEl = el('div', 'aic-msg aic-model aic-typing', '답변을 작성하고 있어요');
    msgsEl.appendChild(typingEl);
    scrollToBottom();

    function removeTyping() {
      if (typingEl && typingEl.parentNode) typingEl.parentNode.removeChild(typingEl);
    }
    function restoreInput() {
      if (!input.value.trim()) { input.value = text; autoGrow(); updateCounter(); renderStatus(); }
    }

    buildGrounding(text).then(function (grounding) {
      var fullCtx = ctx.text;
      if (grounding) fullCtx = (fullCtx ? fullCtx + ' | ' : '') + grounding;
      fullCtx = fullCtx.slice(0, MAX_CONTEXT_CHARS);
      return fetchJson(ENDPOINT, {
        method: 'POST',
        headers: { 'Content-Type': 'text/plain;charset=utf-8' },
        body: JSON.stringify({ message: text, context: fullCtx, history: state.history.slice(-12) }),
        cache: 'no-store'
      }, 45000);
    }).then(function (data) {
      removeTyping();
      state.busy = false;
      if (data && data.ok && data.answer) {
        state.history.push({ role: 'user', text: text });
        state.history.push({ role: 'model', text: String(data.answer) });
        if (state.history.length > 20) state.history = state.history.slice(-20);
        saveSession();
        appendBubble('model', data.answer);
        applyQuota(data);
      } else {
        if (data && typeof data.remaining === 'number') applyQuota(data);
        if (data && data.error === 'daily_limit') { state.remaining = 0; state.warn = true; }
        appendError((data && data.message) ? data.message : '답변을 받지 못했어요. 잠시 후 다시 시도해 주세요.');
        restoreInput();
      }
      renderStatus();
      scrollToBottom();
    }).catch(function () {
      removeTyping();
      state.busy = false;
      renderStatus();
      appendError('AI 상담 서버에 연결하지 못했어요. 인터넷 연결을 확인하고 잠시 후 다시 시도해 주세요.');
      restoreInput();
      scrollToBottom();
    });
  }

  /* ── 열기 / 닫기 ───────────────────────────────────────── */
  function openPanel() {
    if (state.open) return;
    state.open = true;
    layout();
    backdrop.hidden = false;
    panel.hidden = false;
    fab.setAttribute('aria-expanded', 'true');
    root.classList.add('aic-open');
    updateCtxLine(buildContext().summary);
    if (!state.introShown) {
      state.introShown = true;
      appendBubble('model', INTRO[SECTION] || INTRO.home);
    }
    if (!state.quotaLoaded) { state.quotaLoaded = true; loadQuota(); }
    scrollToBottom();
    if (window.matchMedia('(min-width: 701px)').matches) {
      setTimeout(function () { try { input.focus({ preventScroll: true }); } catch (e) { input.focus(); } }, 80);
    }
  }

  function closePanel() {
    if (!state.open) return;
    state.open = false;
    backdrop.hidden = true;
    panel.hidden = true;
    fab.setAttribute('aria-expanded', 'false');
    root.classList.remove('aic-open');
    try { fab.focus({ preventScroll: true }); } catch (e) {}
  }

  /* ── 시작 ──────────────────────────────────────────────── */
  function start() {
    build();
    layout();
    restoreSession();
    updateCounter();
    renderStatus();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
