/* 11. 스마트 핀테크 플랫 — 인터랙션 */
(function () {
  "use strict";
  var D = window.HP.data;
  var esc = HP.esc;
  var state = { cat: "susi", q: "", expanded: false };

  var HEADLINE = {
    jeongsi: "대학별 정시모집요강",
    susi: "대학별 수시모집요강",
    transfer: "대학별 편입모집요강",
    graduate: "대학별 대학원 모집요강",
  };
  var CAT_LABEL = { jeongsi: "정시", susi: "수시", transfer: "편입", graduate: "대학원" };

  var tilebar = document.getElementById("tilebar");
  var listEl = document.getElementById("list");
  var countEl = document.getElementById("count");
  var secLabel = document.getElementById("secLabel");
  var viewAll = document.getElementById("viewAll");
  var headline2 = document.getElementById("headline2");
  var qEl = document.getElementById("q");
  var qClearEl = document.getElementById("qClear");
  var footNote = document.getElementById("footNote");

  function filtered() {
    var items = HP.allItems().filter(function (i) { return i.cat === state.cat; });
    var q = state.q.trim().toLowerCase();
    if (q) items = items.filter(function (i) { return (i.search || "").toLowerCase().indexOf(q) !== -1; });
    return items;
  }

  function cardHtml(it) {
    var line2 = [(it.tags || []).join(" · "), it.quotaShort].filter(Boolean).join(" · ");
    var line3 = "일정 · " + ((it.schedule && it.schedule.full) || "확인 불가");
    return '<article class="card">' +
      '<div class="card-top"><h3>' + esc(it.title) + '</h3><span class="pill">' + esc(HP.badgeOf(it)) + "</span></div>" +
      "<p>" + esc(line2) + "</p>" +
      '<p class="sched-line">' + esc(line3) + "</p>" +
    "</article>";
  }

  function render() {
    var items = filtered();
    var shown = state.expanded ? items : items.slice(0, 5);
    if (!items.length) {
      listEl.innerHTML = '<div class="empty"><b>검색 결과가 없어요</b>이 구분의 다른 대학명·키워드로 검색해보세요.</div>';
    } else {
      listEl.innerHTML = shown.map(cardHtml).join("");
    }
    var searching = !!state.q.trim();
    secLabel.textContent = searching ? "검색 결과" : "주요 대학";
    countEl.textContent = items.length + "개" + (searching ? "" : " 대학");
    viewAll.hidden = items.length <= 5;
    viewAll.innerHTML = state.expanded ? '접기 <span aria-hidden="true">›</span>' : '전체 보기 <span aria-hidden="true">›</span>';

    headline2.textContent = HEADLINE[state.cat];

    var tiles = tilebar.querySelectorAll(".qtile");
    for (var i = 0; i < tiles.length; i++) {
      tiles[i].setAttribute("aria-pressed", tiles[i].getAttribute("data-cat") === state.cat ? "true" : "false");
    }

    footNote.textContent = "운영 사이트에는 " + CAT_LABEL[state.cat] + " " + (D.counts[state.cat] || 0) + "개 대학 데이터가 있으며, 미리보기는 그중 15개 대학 표본을 보여줍니다. 일정·모집인원·70% 컷은 실제 데이터 기준 참고 자료입니다.";
  }

  tilebar.addEventListener("click", function (e) {
    var b = e.target.closest(".qtile");
    if (!b) return;
    state.cat = b.getAttribute("data-cat");
    state.expanded = false;
    render();
  });

  viewAll.addEventListener("click", function () {
    state.expanded = !state.expanded;
    render();
  });

  qEl.addEventListener("input", function () {
    state.q = qEl.value; state.expanded = false; qClearEl.hidden = !qEl.value; render();
  });
  qClearEl.addEventListener("click", function () {
    qEl.value = ""; state.q = ""; qClearEl.hidden = true; render(); qEl.focus();
  });

  render();
  HP.initTheme();
})();
