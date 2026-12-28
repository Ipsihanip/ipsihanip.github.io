/* 07. 다이내믹 코발트 — 인터랙션 */
(function () {
  "use strict";
  var D = window.HP.data;
  var esc = HP.esc;
  var state = { cat: "all", q: "", shown: 10 };

  var chipsEl = document.getElementById("chips");
  var listEl = document.getElementById("list");
  var moreEl = document.getElementById("more");
  var countEl = document.getElementById("count");
  var qEl = document.getElementById("q");
  var qClearEl = document.getElementById("qClear");
  var footNote = document.getElementById("footNote");

  function metricOf(it) {
    if (it.cat === "jeongsi") {
      if (it.pct) return { value: HP.fmtNum(it.pct.median), unit: "", label: "2026 정시 70% 컷 중위(백분위)" };
      return null;
    }
    if (it.cat === "susi") {
      var sc = HP.susiCutOf(it);
      if (sc) return { value: HP.fmtNum(sc.cut.median), unit: "등급", label: "2026 수시 " + sc.label + " 70% 컷 중위" };
      return null;
    }
    if (it.metric) return { value: HP.fmtNum(it.metric.value), unit: it.metric.unit, label: it.metric.label };
    return null;
  }

  function schedHtml(it) {
    var s = it.schedule || {};
    if (!s.full) return "";
    var rows = "";
    if (s.endText) {
      rows += '<div class="sched-row"><span>원서접수</span><b>' + esc(s.startText) + "</b></div>";
      rows += '<div class="sched-row"><span>마감</span><b class="amber">' + esc(s.endText) + "</b></div>";
    } else {
      rows += '<div class="sched-row"><span>원서접수</span><b>' + esc(s.full) + "</b></div>";
    }
    return '<div class="sched">' + rows + "</div>";
  }

  function cardHtml(it) {
    var tags = (it.tags || []).slice(0, 4).map(function (t, i) {
      return '<span class="tag c' + (i % 4) + '">' + esc(t) + "</span>";
    }).join("");
    var m = metricOf(it);
    return '<article class="card">' +
      "<h3>" + esc(it.title) + "</h3>" +
      (tags ? '<div class="tags">' + tags + "</div>" : "") +
      '<p class="quota">' + esc(it.quota || it.summary || "") + "</p>" +
      (m ? '<p class="metric"><b>' + esc(m.value) + "</b><span>" + esc(m.label) + (m.unit ? " · " + esc(m.unit) : "") + "</span></p>" : "") +
      schedHtml(it) +
    "</article>";
  }

  function filtered() {
    var items = HP.allItems();
    if (state.cat !== "all") items = items.filter(function (i) { return i.cat === state.cat; });
    var q = state.q.trim().toLowerCase();
    if (q) items = items.filter(function (i) { return (i.search || "").toLowerCase().indexOf(q) !== -1; });
    return items;
  }

  function render() {
    var items = filtered();
    var slice = items.slice(0, state.shown);
    if (!items.length) {
      listEl.innerHTML = '<div class="empty"><b>검색 결과가 없어요</b>대학명이나 전형 이름을 다르게 입력해보세요.</div>';
    } else {
      listEl.innerHTML = slice.map(cardHtml).join("");
    }
    moreEl.hidden = items.length <= state.shown;
    countEl.textContent = (state.q.trim() ? "검색 " : "") + "총 " + items.length + "개 항목";
    var chips = chipsEl.querySelectorAll(".hchip");
    for (var i = 0; i < chips.length; i++) {
      chips[i].setAttribute("aria-selected", chips[i].getAttribute("data-key") === state.cat ? "true" : "false");
    }
  }

  chipsEl.addEventListener("click", function (e) {
    var b = e.target.closest(".hchip");
    if (!b) return;
    state.cat = b.getAttribute("data-key");
    state.shown = 10;
    render();
  });

  qEl.addEventListener("input", function () {
    state.q = qEl.value; state.shown = 10; qClearEl.hidden = !qEl.value; render();
  });
  qClearEl.addEventListener("click", function () {
    qEl.value = ""; state.q = ""; qClearEl.hidden = true; render(); qEl.focus();
  });

  moreEl.addEventListener("click", function () {
    state.shown += 10;
    render();
  });

  footNote.textContent = "표본: 정시 " + D.counts.jeongsi + "개 대학 중 15곳 · 수시 " + D.counts.susi + "개 대학 중 15곳 · 편입 " + D.counts.transfer + "개 대학 전체 · 대학원 " + D.counts.graduate + "개 대학 전체. 70% 컷은 2026학년도 대입정보포털 어디가 공시 기준 참고용이며, 합격 가능성 예측이 아닙니다.";

  render();
  HP.initTheme();
})();
