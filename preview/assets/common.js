/* 입시한입 디자인 미리보기 공용 도우미 (테마·D-day·판정) — preview/ 전용 */
(function () {
  "use strict";
  var D = window.HP_DATA || { jeongsi: [], susi: [], transfer: [], graduate: [] };
  var THEME_KEY = "hanip-preview-theme";

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function fmtNum(v) {
    if (v == null || v === "") return "—";
    return (Math.round(v * 100) / 100).toString();
  }

  /* ── 테마 (4종 미리보기·허브 공용 저장 키) ── */
  function currentTheme() {
    return document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
  }
  function applyTheme(t) {
    t = t === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", t);
    var btns = document.querySelectorAll("[data-theme-set]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].setAttribute("aria-pressed", btns[i].getAttribute("data-theme-set") === t ? "true" : "false");
    }
    try { localStorage.setItem(THEME_KEY, t); } catch (e) {}
    try { document.dispatchEvent(new CustomEvent("hp-theme", { detail: t })); } catch (e) {}
  }
  function initTheme() {
    var t = "light";
    try { t = localStorage.getItem(THEME_KEY) || "light"; } catch (e) {}
    applyTheme(t);
    var btns = document.querySelectorAll("[data-theme-set]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener("click", function () {
        applyTheme(this.getAttribute("data-theme-set"));
      });
    }
  }

  /* ── KST 날짜·D-day ── */
  function todayKST() {
    try {
      return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Seoul", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
    } catch (e) {
      var n = new Date();
      return n.getFullYear() + "-" + ("0" + (n.getMonth() + 1)).slice(-2) + "-" + ("0" + n.getDate()).slice(-2);
    }
  }
  function daysUntil(iso) {
    if (!iso) return null;
    var a = new Date(todayKST() + "T00:00:00+09:00").getTime();
    var b = new Date(iso + "T00:00:00+09:00").getTime();
    if (isNaN(b)) return null;
    return Math.round((b - a) / 86400000);
  }
  function ddayOf(item) {
    var s = item && item.schedule;
    if (!s || !s.startDate) return null;
    var ds = daysUntil(s.startDate);
    var de = s.endDate ? daysUntil(s.endDate) : null;
    if (ds > 0) return { text: "D-" + ds, days: ds, state: "before" };
    if (ds <= 0 && (de == null || de >= 0)) return { text: "접수중", days: 0, state: "open" };
    return { text: "마감", days: ds, state: "closed" };
  }
  function badgeOf(item) {
    if (item.cat === "jeongsi") {
      var d = ddayOf(item);
      return d ? d.text : "정시";
    }
    if (item.cat === "susi") return "수시";
    if (item.cat === "transfer") return "편입";
    return "대학원";
  }

  /* ── 실제 70% 컷 판정 (운영 사이트와 같은 기준) ── */
  /* 정시 백분위: p80 이상 안정 · median 이상 적정 · min 이상 소신 · 그 외 어려움 */
  function bandPct(p, cut) {
    if (!cut) return "미등록";
    if (p >= cut.p80) return "안정";
    if (p >= cut.median) return "적정";
    if (p >= cut.min) return "소신";
    return "어려움";
  }
  /* 수시 내신(등급은 낮을수록 좋음): p20 이하 안정 · median 이하 적정 · max 이하 소신 · 그 외 어려움 */
  function bandGrade(g, cut) {
    if (!cut) return "미등록";
    if (g <= cut.p20) return "안정";
    if (g <= cut.median) return "적정";
    if (g <= cut.max) return "소신";
    return "어려움";
  }
  function susiCutOf(item) {
    var c = item.susiCut || {};
    if (c.gyogwa) return { cut: c.gyogwa, type: "gyogwa", label: "학생부교과" };
    if (c.jonghap) return { cut: c.jonghap, type: "jonghap", label: "학생부종합" };
    return null;
  }

  function allItems() {
    return [].concat(D.jeongsi || [], D.susi || [], D.transfer || [], D.graduate || []);
  }

  window.HP = {
    data: D,
    esc: esc,
    fmtNum: fmtNum,
    currentTheme: currentTheme,
    applyTheme: applyTheme,
    initTheme: initTheme,
    todayKST: todayKST,
    daysUntil: daysUntil,
    ddayOf: ddayOf,
    badgeOf: badgeOf,
    bandPct: bandPct,
    bandGrade: bandGrade,
    susiCutOf: susiCutOf,
    allItems: allItems,
  };
})();
