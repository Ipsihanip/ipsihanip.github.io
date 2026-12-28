/* 14. 하이브리드 대시보드 — 인터랙션 */
(function () {
  "use strict";
  var D = window.HP.data;
  var esc = HP.esc;
  var RANK = { "안정": 0, "적정": 1, "소신": 2 };

  var MODE = {
    pct: { min: 70, max: 100, step: 1, def: 88, label: "내 백분위", unit: "", kicker: "2026학년도 정시 70% 컷(대학 단위) 기준", minLbl: "70", maxLbl: "100" },
    grade: { min: 1.0, max: 9.0, step: 0.1, def: 2.0, label: "내 내신", unit: "등급", kicker: "2026학년도 수시 70% 컷(학생부교과 우선·미운영 대학은 종합) 기준", minLbl: "1.0등급", maxLbl: "9.0등급" },
  };

  var state = { mode: "pct", value: 88, q: "", expanded: false };

  var tabsEl = document.querySelector(".dash-tabs");
  var slider = document.getElementById("slider");
  var valueText = document.getElementById("valueText");
  var valueLabel = document.getElementById("valueLabel");
  var dashKicker = document.getElementById("dashKicker");
  var minLbl = document.getElementById("minLbl");
  var maxLbl = document.getElementById("maxLbl");
  var listEl = document.getElementById("list");
  var countEl = document.getElementById("count");
  var secLabel = document.getElementById("secLabel");
  var viewAll = document.getElementById("viewAll");
  var qEl = document.getElementById("q");
  var qClearEl = document.getElementById("qClear");
  var footNote = document.getElementById("footNote");
  var cta = document.getElementById("cta");

  function valText() {
    return state.mode === "pct" ? String(Math.round(state.value)) : state.value.toFixed(1);
  }

  function updateSliderVisual() {
    var cfg = MODE[state.mode];
    var pct = (state.value - cfg.min) / (cfg.max - cfg.min) * 100;
    slider.style.setProperty("--pct", Math.max(0, Math.min(100, pct)) + "%");
    valueText.textContent = valText() + (state.mode === "grade" ? "등급" : "");
  }

  function results() {
    var out = [];
    if (state.mode === "pct") {
      (D.jeongsi || []).forEach(function (it) {
        if (!it.pct) return;
        var b = HP.bandPct(state.value, it.pct);
        if (b === "어려움" || b === "미등록") return;
        out.push({ it: it, band: b, cut: it.pct });
      });
      out.sort(function (a, b) { return (RANK[a.band] - RANK[b.band]) || (b.cut.median - a.cut.median); });
      var q = state.q.trim().toLowerCase();
      if (q) out = out.filter(function (r) { return (r.it.search || "").toLowerCase().indexOf(q) !== -1; });
      return out;
    }
    (D.susi || []).forEach(function (it) {
      var sc = HP.susiCutOf(it);
      if (!sc) return;
      var b = HP.bandGrade(state.value, sc.cut);
      if (b === "어려움" || b === "미등록") return;
      out.push({ it: it, band: b, cut: sc.cut, type: sc.type, typeLabel: sc.label });
    });
    out.sort(function (a, b) { return (RANK[a.band] - RANK[b.band]) || (a.cut.median - b.cut.median); });
    var q2 = state.q.trim().toLowerCase();
    if (q2) out = out.filter(function (r) { return (r.it.search || "").toLowerCase().indexOf(q2) !== -1; });
    return out;
  }

  function cardHtml(r) {
    var it = r.it;
    var line2, sched;
    if (state.mode === "pct") {
      line2 = "정시 70% 컷 중위 " + HP.fmtNum(r.cut.median) + " · 상위 20% " + HP.fmtNum(r.cut.p80) + " · 최저 " + HP.fmtNum(r.cut.min) + " · 내 백분위 " + valText();
    } else {
      line2 = r.typeLabel + " 70% 컷 중위 " + HP.fmtNum(r.cut.median) + " · 최고 " + HP.fmtNum(r.cut.max) + " · 내신 " + valText() + "등급";
    }
    sched = "원서 " + ((it.schedule && it.schedule.full) || "일정 확인 불가");
    return '<article class="card">' +
      '<div class="card-top"><h3>' + esc(it.title) + '</h3><span class="pill">' + esc(r.band) + "</span></div>" +
      "<p>" + esc(line2) + "</p>" +
      '<p class="sched-line">' + esc(sched) + "</p>" +
    "</article>";
  }

  function render() {
    updateSliderVisual();
    var items = results();
    var shown = state.expanded ? items : items.slice(0, 4);
    if (!items.length) {
      var msg = state.q.trim() ? "검색어를 지우거나 다른 대학명으로 검색해보세요." : (state.mode === "pct" ? "슬라이더를 오른쪽으로 올려보세요." : "슬라이더를 왼쪽으로 옮겨보세요.");
      listEl.innerHTML = '<div class="empty"><b>조건에 맞는 대학이 없어요</b>' + msg + "</div>";
    } else {
      listEl.innerHTML = shown.map(cardHtml).join("");
    }
    var searching = !!state.q.trim();
    secLabel.textContent = searching ? "검색 결과" : "내게 맞는 대학";
    countEl.textContent = items.length + "개 대학";
    viewAll.hidden = items.length <= 4;
    viewAll.innerHTML = state.expanded ? '접기 <span aria-hidden="true">›</span>' : '전체 보기 <span aria-hidden="true">›</span>';

    var cfg = MODE[state.mode];
    valueLabel.textContent = cfg.label;
    dashKicker.textContent = cfg.kicker;
    minLbl.textContent = cfg.minLbl;
    maxLbl.textContent = cfg.maxLbl;

    var tabs = tabsEl.querySelectorAll(".dtab");
    for (var i = 0; i < tabs.length; i++) {
      tabs[i].setAttribute("aria-selected", tabs[i].getAttribute("data-mode") === state.mode ? "true" : "false");
    }
  }

  function applyMode(mode) {
    state.mode = mode === "grade" ? "grade" : "pct";
    var cfg = MODE[state.mode];
    state.value = cfg.def;
    state.expanded = false;
    slider.min = cfg.min;
    slider.max = cfg.max;
    slider.step = cfg.step;
    slider.value = cfg.def;
    slider.setAttribute("aria-label", cfg.label + " 조절");
    render();
  }

  tabsEl.addEventListener("click", function (e) {
    var b = e.target.closest(".dtab");
    if (!b) return;
    applyMode(b.getAttribute("data-mode"));
  });

  slider.addEventListener("input", function () {
    state.value = parseFloat(slider.value);
    render();
  });

  viewAll.addEventListener("click", function () {
    state.expanded = !state.expanded;
    render();
  });

  cta.addEventListener("click", function () {
    var head = document.getElementById("results");
    try { head.scrollIntoView({ behavior: "smooth", block: "start" }); } catch (e) { head.scrollIntoView(); }
    listEl.classList.remove("flash");
    void listEl.offsetWidth;
    listEl.classList.add("flash");
  });

  qEl.addEventListener("input", function () {
    state.q = qEl.value; state.expanded = false; qClearEl.hidden = !qEl.value; render();
  });
  qClearEl.addEventListener("click", function () {
    qEl.value = ""; state.q = ""; qClearEl.hidden = true; render(); qEl.focus();
  });

  footNote.textContent = "백분위는 2026학년도 정시 70% 컷(대입정보포털 어디가 공시, 대학 단위) 기준으로 안정=상위 20% 컷 이상 · 적정=중위 컷 이상 · 소신=최저 컷 이상입니다. 내신은 2026학년도 수시 70% 컷(학생부교과 우선, 교과 미운영 대학은 학생부종합)이며 등급은 낮을수록 좋습니다. 전년도 입결 기준 참고용으로 합격을 보장하지 않습니다.";

  applyMode("pct");
  HP.initTheme();
})();
