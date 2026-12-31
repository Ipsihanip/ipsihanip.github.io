/*!
 * 입시한입 AI 입시 상담 위젯 — ai-counsel.js  (2026-12-31)
 * ─────────────────────────────────────────────────────────────
 * · AI_COUNSEL_ENDPOINT 가 빈 문자열이면 아무 것도 만들지 않는다(깨진 버튼 노출 방지).
 *   값은 Google Apps Script 웹 앱 /exec 주소. API 키는 Apps Script 스크립트 속성에만 있고
 *   이 파일·HTML·저장소에는 절대 들어가지 않는다.
 * · 열린 화면 정보(섹션·검색어·입력한 성적/등급·활성 필터)를 읽기 전용으로 context 에 담아 보낸다.
 * · 대화·성적은 서버에 저장하지 않고 localStorage 에도 쓰지 않는다(탭을 닫으면 사라짐).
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

  /* ── 상태 ──────────────────────────────────────────────── */
  var state = {
    open: false, busy: false, quotaLoaded: false, quotaLoading: false,
    remaining: null, limit: 500, warn: false, ready: null,
    history: [], introShown: false
  };

  /* ── DOM 구성 ──────────────────────────────────────────── */
  var fab, backdrop, panel, msgsEl, chipsEl, form, input, sendBtn, closeBtn, remEl, warnEl, ctxEl, noteEl;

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
    input.maxLength = MAX_CHARS;
    input.setAttribute('placeholder', PLACEHOLDER);
    input.setAttribute('enterkeyhint', 'send');
    input.setAttribute('aria-label', '질문 입력');
    sendBtn = el('button', 'aic-send', '보내기');
    sendBtn.type = 'submit';
    sendBtn.id = 'aic-send';
    sendBtn.disabled = true;
    form.appendChild(lab);
    form.appendChild(input);
    form.appendChild(sendBtn);
    panel.appendChild(form);

    noteEl = el('p', 'aic-note', '질문 내용만 AI 상담 처리에 사용되며 서버에 저장하지 않습니다. 답변은 참고용이며 최종 기준은 각 대학 입학처 공식 모집요강을 확인하세요.');
    noteEl.id = 'aic-note';
    panel.appendChild(noteEl);

    document.body.appendChild(fab);
    document.body.appendChild(backdrop);
    document.body.appendChild(panel);

    fab.addEventListener('click', openPanel);
    closeBtn.addEventListener('click', closePanel);
    backdrop.addEventListener('click', closePanel);
    input.addEventListener('input', function () { autoGrow(); renderStatus(); });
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
    sendBtn.disabled = exhausted || state.busy || !clean(input.value);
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
    var text = clean(input.value);
    if (!text || state.busy) return;
    if (state.remaining === 0 || state.ready === false) return;
    input.value = '';
    autoGrow();
    sendMessage(text);
  }

  function sendMessage(raw) {
    var text = clean(raw).slice(0, MAX_CHARS);
    if (!text || state.busy) return;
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
      if (!input.value.trim()) { input.value = text; autoGrow(); renderStatus(); }
    }

    fetchJson(ENDPOINT, {
      method: 'POST',
      headers: { 'Content-Type': 'text/plain;charset=utf-8' },
      body: JSON.stringify({ message: text, context: ctx.text, history: state.history.slice(-12) }),
      cache: 'no-store'
    }, 45000).then(function (data) {
      removeTyping();
      state.busy = false;
      if (data && data.ok && data.answer) {
        state.history.push({ role: 'user', text: text });
        state.history.push({ role: 'model', text: String(data.answer) });
        if (state.history.length > 12) state.history = state.history.slice(-12);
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
    renderStatus();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
