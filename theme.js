/* 입시한입 공통 테마 (2026-12-31)
   - 사이트 전체가 단 하나의 키(ipsihanip_theme: 'dark' | 'light')만 쓴다.
   - <head>에서 동기 실행돼 첫 페인트 전에 <html data-theme>을 확정한다(흰 화면 번쩍임 방지).
   - 미설정이면 prefers-color-scheme → 없으면 light. 예전 섹션별 키(레거시)는 1회 자동 이전.
   - 클릭 처리: [data-theme-set="light|dark"] 버튼(세그먼트) · #theme-btn.theme / [data-theme-toggle] 버튼(토글).
   - theme-color 메타는 <meta id="meta-theme" data-theme-light="#..." data-theme-dark="#..."> 값으로 바꿔 준다. */
(function () {
  var KEY = 'ipsihanip_theme';
  var LEGACY = ['ipsihanip-theme', 'jeongsihanip-theme', 'susihanip-theme', 'hanip-theme'];
  var root = document.documentElement;

  function norm(v) { return v === 'dark' || v === 'light' ? v : null; }
  function readSaved() {
    var v = null;
    try { v = norm(localStorage.getItem(KEY)); } catch (e) {}
    if (v) return v;
    for (var i = 0; i < LEGACY.length; i++) {
      var lv = null;
      try { lv = norm(localStorage.getItem(LEGACY[i])); } catch (e) {}
      if (lv) {
        try { localStorage.setItem(KEY, lv); } catch (e) {}
        return lv;
      }
    }
    return null;
  }
  function systemTheme() {
    try {
      if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) return 'dark';
    } catch (e) {}
    return 'light';
  }

  var current = readSaved() || systemTheme();
  root.setAttribute('data-theme', current);

  function sync() {
    root.setAttribute('data-theme', current);
    var m = document.getElementById('meta-theme');
    if (m) {
      var l = m.getAttribute('data-theme-light'), d = m.getAttribute('data-theme-dark');
      if (l && d) m.setAttribute('content', current === 'dark' ? d : l);
    }
    var btns = document.querySelectorAll('[data-theme-set]');
    for (var i = 0; i < btns.length; i++) {
      btns[i].setAttribute('aria-pressed', btns[i].getAttribute('data-theme-set') === current ? 'true' : 'false');
    }
    var tgs = document.querySelectorAll('[data-theme-toggle], #theme-btn.theme');
    for (var j = 0; j < tgs.length; j++) {
      if (tgs[j].hasAttribute('data-theme-set')) continue;
      tgs[j].setAttribute('aria-pressed', current === 'dark' ? 'true' : 'false');
      tgs[j].setAttribute('title', current === 'dark' ? '라이트 모드로 전환' : '다크 모드로 전환');
      tgs[j].textContent = current === 'light' ? '\uD83C\uDF19' : '\u2600';
    }
  }

  function set(t) {
    t = norm(t);
    if (!t) return;
    current = t;
    try { localStorage.setItem(KEY, t); } catch (e) {}
    sync();
  }
  function toggle() { set(current === 'dark' ? 'light' : 'dark'); }

  window.IpsTheme = {
    key: KEY,
    legacyKeys: LEGACY.slice(),
    get: function () { return current; },
    set: set,
    toggle: toggle,
    sync: sync
  };

  document.addEventListener('click', function (ev) {
    var el = ev.target && ev.target.closest ? ev.target.closest('[data-theme-set], [data-theme-toggle], #theme-btn.theme') : null;
    if (!el) return;
    if (el.hasAttribute('data-theme-set')) set(el.getAttribute('data-theme-set'));
    else toggle();
  });

  // 다른 탭에서 테마를 바꾸면 이 탭도 즉시 따라간다
  window.addEventListener('storage', function (ev) {
    if (ev.key === KEY || LEGACY.indexOf(ev.key) !== -1) {
      var v = readSaved();
      if (v) { current = v; sync(); }
    }
  });

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', sync);
  else sync();
})();
