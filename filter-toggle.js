// 입시한입 검색 필터 접이식 패널
// 정시·수시·편입·대학원 공통: 펼쳐져 있던 필터 줄들을 "필터" 버튼 하나로 접고,
// 선택된 필터는 버튼 옆 요약과 개수 배지로 보여준다. 기존 필터 로직은 건드리지 않는다.
(function () {
  'use strict';

  var CSS = [
    '.filter-toolbar{display:flex;align-items:center;gap:8px;margin-top:10px;flex-wrap:wrap}',
    '.filter-toggle{display:inline-flex;align-items:center;gap:7px;font:inherit;font-size:13px;font-weight:800;',
    ' padding:9px 16px;border-radius:999px;cursor:pointer;color:var(--text,#0f172a);',
    ' background:var(--card-bg,#fff);border:1px solid var(--line,#e2e8f0);box-shadow:0 1px 2px rgba(15,23,42,.05)}',
    '.filter-toggle .ft-chev{transition:transform .18s;font-size:11px;line-height:1}',
    '.filter-toggle[aria-expanded="true"] .ft-chev{transform:rotate(180deg)}',
    '.filter-toggle .ft-badge{display:none;min-width:20px;height:20px;padding:0 6px;border-radius:999px;',
    ' align-items:center;justify-content:center;font-size:11px;font-weight:800;color:#fff;background:var(--cobalt,#1d4ed8)}',
    '.filter-toggle.has-active .ft-badge{display:inline-flex}',
    '.filter-summary{font-size:12.5px;font-weight:700;color:var(--muted,#64748b);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:55vw}',
    '.filter-toolbar .filter-reset{margin-left:auto}',
    '.filter-panel{margin-top:2px}',
    '.filter-panel[hidden]{display:none!important}',
    '.filter-panel .filters,.filter-panel .fgrid{margin-top:8px}',
    '.filter-row-label{flex:0 0 auto;align-self:center;font-size:11px;font-weight:800;color:var(--dim,#94a3b8);min-width:34px}',
    'html[data-theme="dark"] .filter-toggle{background:#131c36;color:#e2e8f0;border-color:#26335c}',
    '@media (max-width:640px){.filter-summary{max-width:42vw}}'
  ].join('\n');

  function labelOf(row) {
    var aria = row.getAttribute('aria-label') || '';
    return aria.replace(/\(큰 구분\)/g, '').replace(/필터/g, '').trim();
  }

  function init() {
    var root = document.getElementById('search-top');
    if (!root || root.dataset.filterToggle) return;

    var kwRow = root.querySelector('.kw-filters, .fgroup.kw');
    var rows = Array.prototype.slice.call(
      root.querySelectorAll('.filters:not(.kw-filters):not(.filter-reset-row), .fgrid')
    );
    if (!rows.length) return;
    root.dataset.filterToggle = '1';

    var style = document.createElement('style');
    style.textContent = CSS;
    document.head.appendChild(style);

    // 각 필터 줄에 라벨 추가 (편입·대학원은 fg-label이 이미 있음)
    rows.forEach(function (row) {
      if (row.classList.contains('filters') && !row.querySelector('.filter-row-label,.fg-label,.kw-label')) {
        var label = labelOf(row);
        if (label) {
          var span = document.createElement('span');
          span.className = 'filter-row-label';
          span.textContent = label;
          row.insertBefore(span, row.firstChild);
        }
      }
    });

    // 툴바 + 패널 구성
    var toolbar = document.createElement('div');
    toolbar.className = 'filter-toolbar';
    var toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.className = 'filter-toggle';
    toggle.setAttribute('aria-expanded', 'false');
    toggle.setAttribute('aria-controls', 'filter-panel');
    toggle.innerHTML = '<span aria-hidden="true">⚙</span> 필터 <span class="ft-badge" aria-hidden="true"></span>' +
      '<span class="ft-chev" aria-hidden="true">▾</span>';
    var summary = document.createElement('span');
    summary.className = 'filter-summary';
    summary.setAttribute('aria-live', 'polite');
    toolbar.appendChild(toggle);
    toolbar.appendChild(summary);

    var resetBtn = root.querySelector('#filter-reset');
    if (resetBtn) toolbar.appendChild(resetBtn);

    var panel = document.createElement('div');
    panel.className = 'filter-panel';
    panel.id = 'filter-panel';
    panel.hidden = true;

    var anchor = kwRow || root.querySelector('.search');
    anchor.parentNode.insertBefore(toolbar, anchor.nextSibling);
    toolbar.parentNode.insertBefore(panel, toolbar.nextSibling);
    rows.forEach(function (row) { panel.appendChild(row); });
    var resetRow = root.querySelector('.filter-reset-row');
    if (resetRow && !resetRow.contains(resetBtn)) resetRow.remove();

    toggle.addEventListener('click', function () {
      var open = panel.hidden;
      panel.hidden = !open;
      toggle.setAttribute('aria-expanded', String(open));
    });

    var DEFAULTS = ['전체', '계열 전체', '학과 전체'];
    function refresh() {
      var active = [];
      panel.querySelectorAll('.chip[aria-pressed="true"]').forEach(function (chip) {
        var text = chip.textContent.trim();
        if (DEFAULTS.indexOf(text) === -1) active.push(text);
      });
      var badge = toggle.querySelector('.ft-badge');
      badge.textContent = active.length ? String(active.length) : '';
      toggle.classList.toggle('has-active', active.length > 0);
      summary.textContent = active.length ? active.join(' · ') : '';
      toggle.setAttribute('aria-label',
        active.length ? '필터 ' + active.length + '개 선택됨: ' + active.join(', ') : '필터 열기');
    }
    panel.addEventListener('click', function () { setTimeout(refresh, 0); });
    new MutationObserver(refresh).observe(panel, {
      attributes: true, attributeFilter: ['aria-pressed'], subtree: true
    });
    refresh();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
