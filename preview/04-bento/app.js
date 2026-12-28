/* 04. 벤토 그리드 — 인터랙션 */
(function () {
  "use strict";
  var D = window.HP.data;
  var esc = HP.esc;
  var state = { key: "all", q: "", shown: 10 };

  var chipsEl = document.getElementById("chips");
  var listEl = document.getElementById("list");
  var moreEl = document.getElementById("more");
  var countEl = document.getElementById("count");
  var qEl = document.getElementById("q");
  var qClearEl = document.getElementById("qClear");
  var searchWrap = document.getElementById("searchWrap");
  var footNote = document.getElementById("footNote");

  var CHIPS = [
    { key: "all", label: "전체" },
    { key: "cat:susi", label: "수시" },
    { key: "cat:jeongsi", label: "정시" },
    { key: "cat:transfer", label: "편입" },
    { key: "cat:graduate", label: "대학원" },
  ].concat((D.coreIds || []).map(function (uid) {
    return { key: "uni:" + uid, label: D.shorts[uid] };
  }));

  function renderChips() {
    chipsEl.innerHTML = CHIPS.map(function (c) {
      return '<button type="button" class="chip" role="tab" data-key="' + esc(c.key) + '" aria-selected="' + (state.key === c.key ? "true" : "false") + '">' + esc(c.label) + "</button>";
    }).join("");
  }

  function filtered() {
    var items = HP.allItems();
    if (state.key.indexOf("cat:") === 0) {
      var cat = state.key.slice(4);
      items = items.filter(function (i) { return i.cat === cat; });
    } else if (state.key.indexOf("uni:") === 0) {
      var uid = state.key.slice(4);
      items = items.filter(function (i) { return i.uid === uid; });
    }
    var q = state.q.trim().toLowerCase();
    if (q) {
      items = items.filter(function (i) { return (i.search || "").toLowerCase().indexOf(q) !== -1; });
    }
    return items;
  }

  function cardHtml(it) {
    var line2 = it.quotaShort || it.summary || "";
    return '<article class="card">' +
      '<div class="card-main">' +
        "<h3>" + esc(it.title) + "</h3>" +
        '<p class="meta">' + esc(it.catLabel) + " · " + esc((it.schedule && it.schedule.full) || "일정 확인 불가") + "</p>" +
        (line2 ? '<p class="meta sub">' + esc(line2) + "</p>" : "") +
      "</div>" +
      '<span class="pill">' + esc(HP.badgeOf(it)) + "</span>" +
    "</article>";
  }

  function render() {
    var items = filtered();
    var slice = items.slice(0, state.shown);
    if (!items.length) {
      listEl.innerHTML = '<div class="empty"><b>조건에 맞는 항목이 없어요</b>다른 칩을 고르거나 검색어를 지워보세요.</div>';
    } else {
      listEl.innerHTML = slice.map(cardHtml).join("");
    }
    moreEl.hidden = items.length <= state.shown;
    countEl.textContent = (state.q.trim() ? "검색 " : "") + "총 " + items.length + "개";
    // 타일 상태 표시
    var tiles = document.querySelectorAll(".tile");
    for (var i = 0; i < tiles.length; i++) {
      var a = tiles[i].getAttribute("data-action");
      var on = (a === "cat" && state.key === "cat:" + tiles[i].getAttribute("data-cat"));
      tiles[i].setAttribute("data-on", on ? "true" : "false");
    }
    // 칩 활성 표시 갱신
    var chips = chipsEl.querySelectorAll(".chip");
    for (var j = 0; j < chips.length; j++) {
      chips[j].setAttribute("aria-selected", chips[j].getAttribute("data-key") === state.key ? "true" : "false");
    }
  }

  function setKey(key, scroll) {
    state.key = key;
    state.shown = 10;
    render();
    if (scroll) {
      var head = document.querySelector(".filter-head");
      if (head) head.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  chipsEl.addEventListener("click", function (e) {
    var b = e.target.closest(".chip");
    if (!b) return;
    setKey(b.getAttribute("data-key"));
  });

  moreEl.addEventListener("click", function () {
    state.shown += 10;
    render();
  });

  qEl.addEventListener("input", function () {
    state.q = qEl.value;
    state.shown = 10;
    qClearEl.hidden = !qEl.value;
    render();
  });
  qClearEl.addEventListener("click", function () {
    qEl.value = ""; state.q = ""; qClearEl.hidden = true; render(); qEl.focus();
  });

  // 타일 동작
  document.querySelector(".bento").addEventListener("click", function (e) {
    var t = e.target.closest(".tile");
    if (!t) return;
    var action = t.getAttribute("data-action");
    if (action === "cat") {
      setKey("cat:" + t.getAttribute("data-cat"), true);
    } else if (action === "search") {
      searchWrap.hidden = false;
      qEl.focus();
    } else if (action === "calc") {
      openCalc();
    }
  });

  // 계산기 시트
  var sheet = document.getElementById("calcSheet");
  var backdrop = document.getElementById("calcBackdrop");
  function openCalc() { sheet.hidden = false; backdrop.hidden = false; document.getElementById("calcClose").focus(); }
  function closeCalc() { sheet.hidden = true; backdrop.hidden = true; }
  document.getElementById("calcClose").addEventListener("click", closeCalc);
  backdrop.addEventListener("click", closeCalc);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !sheet.hidden) closeCalc(); });

  footNote.textContent = "표본: 정시 " + D.counts.jeongsi + "개 대학 중 15곳 · 수시 " + D.counts.susi + "개 대학 중 15곳 · 편입 " + D.counts.transfer + "개 대학 전체 · 대학원 " + D.counts.graduate + "개 대학 전체. 카드의 일정·모집인원은 2027학년도 모집요강 요약(실제 데이터)이며, 합격 가능성 예측이 아닌 참고 자료입니다.";

  renderChips();
  render();
  HP.initTheme();
})();
