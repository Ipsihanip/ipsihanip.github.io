(function () {
  var state = {
    items: [], cuts: {}, sunj: {},
    q: "", type: "전체", region: "전체", sort: "추천순", band: "전체",
    cat: "전체", vband: "전체", open: {}, focusUid: null,
    track: "gyogwa", grade: null, scale: 9,
    seMode: "subject", se: { kor: null, mat: null, eng: null, t1: null, t2: null },
    seN: 2, seVal: null,
    ready: false
  };
  var listEl = document.getElementById("list");
  var countEl = document.getElementById("count");
  var qEl = document.getElementById("q");
  var clearEl = document.getElementById("clear");
  var scoreEl = document.getElementById("score");
  var scoreClear = document.getElementById("score-clear");
  var bandWrap = document.getElementById("band-filters");
  var vbandWrap = document.getElementById("dept-band-filters");
  var scoreSum = document.getElementById("score-sum");
  var legendEl = document.getElementById("legend");
  var resetBtn = document.getElementById("filter-reset");
  var seSubjEl = document.getElementById("se-subj");
  var seSumEl = document.getElementById("se-sum");
  var seNEl = document.getElementById("se-n");
  var seValEl = document.getElementById("se-val");
  var fieldErrEl = document.getElementById("field-error");
  var fieldErrs = {};
  /* 범위 밖 입력은 조용히 잘라 계산하지 않는다 — 빨간 테두리 + 오류 문구로 알리고 계산에서 제외한다. */
  function setFieldErr(key, el, msg) {
    if (msg) {
      fieldErrs[key] = msg;
      if (el) { el.classList.add("invalid"); el.setAttribute("aria-invalid", "true"); }
    } else {
      delete fieldErrs[key];
      if (el) { el.classList.remove("invalid"); el.removeAttribute("aria-invalid"); }
    }
    if (!fieldErrEl) return;
    var keys = Object.keys(fieldErrs);
    fieldErrEl.hidden = !keys.length;
    fieldErrEl.innerHTML = keys.length ? "⚠️ " + keys.map(function (k) { return esc(fieldErrs[k]); }).join("<br>⚠️ ") + " 범위 안의 값을 다시 입력해 주세요." : "";
  }
  function clearFieldErrs() {
    setFieldErr("grade", scoreEl, null);
    Array.prototype.forEach.call(document.querySelectorAll("[data-se]"), function (i) { setFieldErr("se-" + i.dataset.se, i, null); });
    if (seValEl) setFieldErr("se-val", seValEl, null);
  }

  var TYPE_CLASS = { "학생부교과": "", "학생부종합": "t2", "논술": "t3" };
  var TRACK_NAME = { gyogwa: "학생부교과", jonghap: "학생부종합" };
  var TRACK_KEY = { gyogwa: "교과", jonghap: "종합" };
  var BAND_RANK = { "안정": 0, "적정": 1, "소신": 2, "어려움": 3, "미등록": 4 };

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function fmt(v) { return v == null ? "-" : (Math.round(v * 100) / 100).toFixed(2); }
  function f1(v) { return (Math.round(v * 10) / 10).toFixed(1); }
  function gapTxt(v) {
    var a = Math.abs(v);
    return (Math.abs(a - Math.round(a)) < 0.005 ? String(Math.round(a)) : fmt(a)) + "등급";
  }
  // 부호를 붙인 등급 차이 (컷 − 내신: +면 내신이 더 좋아 여유)
  function gapSigned(v) {
    var a = Math.abs(v);
    var s = (Math.abs(a - Math.round(a)) < 0.005) ? String(Math.round(a)) : fmt(a);
    return (v >= 0 ? "+" : "-") + s + "등급";
  }

  /* ── 내신 등급제 전환 (9등급제 2027 ↔ 5등급제 2028~) ──
     교육부 「2028 대학입시제도 개편 확정안」(2023.12.27.) 누적비율
       5등급제: 1등급 10% · 2등급 34% · 3등급 66% · 4등급 90% · 5등급 100%
       9등급제: 1등급 4% · 2등급 11% · 3등급 23% · 4등급 40% · 5등급 60% · 6등급 77% · 7등급 89% · 8등급 96% · 9등급 100%

     2026-12-31 수정 — 5등급제 '평균 등급'은 점수가 아니라 구간이다.
       5등급 g의 학생은 상위 누적 (g−1)%~g% 구간에 속한다 (예: 5등급 1.00 = 전과목 1등급 = 상위 0~10%).
       그래서 5등급 → 9등급 환산은 한 숫자가 아니라 '구간(best~worst)'으로 보여 준다.
         1.00 → 1.00~1.86 · 1.50 → 1.14~2.92 · 2.00 → 1.86~3.65 · 3.00 → 3.65~5.35 · 4.00 → 5.35~7.14 · 5.00 → 7.14~9.00
       예전에는 구간 끝(10% = 9등급 1.86)만 단일 숫자로 찍어 5등급 1.00(만점 내신)이
       9등급 1.86처럼 보이고 최상위권이 '어려움'으로 판정되는 오해가 있었다.
       판정에는 구간의 중앙값을 쓰고, 구간 양 끝에서 판정이 갈리는 대학은 '변별 구간'으로 따로 표시한다. */
  var CUM5 = [0, 10, 34, 66, 90, 100];
  var CUM9 = [0, 4, 11, 23, 40, 60, 77, 89, 96, 100];
  function interpPct(g, cum, maxG) {
    var x = Math.max(0, Math.min(maxG, g));
    var k = Math.min(maxG - 1, Math.floor(x));
    return cum[k] + (x - k) * (cum[k + 1] - cum[k]);
  }
  function pctToGrade(p, cum, maxG) {
    var x = Math.max(0, Math.min(100, p));
    for (var i = 1; i <= maxG; i++) {
      if (x <= cum[i]) return (i - 1) + (x - cum[i - 1]) / (cum[i] - cum[i - 1]);
    }
    return maxG;
  }
  function pctToG5(p) { return pctToGrade(p, CUM5, 5); }
  function pctToG9(p) { return pctToGrade(p, CUM9, 9); }
  // 5등급 g의 백분위 구간 [시작, 끝] — 예: 1.00 → [0%, 10%], 1.50 → [5%, 22%]
  function g5PctRange(g5) {
    var g = Math.max(1, Math.min(5, g5));
    return [interpPct(g - 1, CUM5, 5), interpPct(g, CUM5, 5)];
  }
  // 5등급 g → 9등급 환산 구간 { best, worst, p0, p1 }
  function g5Range(g5) {
    var r = g5PctRange(g5);
    var lo = Math.max(1, Math.round(pctToG9(r[0]) * 100) / 100);
    var hi = Math.round(pctToG9(r[1]) * 100) / 100;
    return { best: lo, worst: hi, p0: r[0], p1: r[1] };
  }
  // 판정용 대표값 = 환산 구간의 중앙값 (5등급 1.00 → 9등급 1.00~1.86의 중앙 1.43)
  function g5ToG9(g5) {
    var r = g5Range(g5);
    return Math.round(((r.best + r.worst) / 2) * 100) / 100;
  }
  // 9등급 → 5등급 (같은 중앙값이 되는 5등급 값, 이분탐색)
  function g9ToG5(g9) {
    var lo = 1, hi = 5;
    for (var i = 0; i < 30; i++) {
      var mid = (lo + hi) / 2;
      if (g5ToG9(mid) < g9) lo = mid; else hi = mid;
    }
    return Math.round(((lo + hi) / 2) * 100) / 100;
  }
  // 입결(9등급제)과 비교할 때 쓰는 내신 값. 5등급제면 환산 구간 중앙값, 9등급제면 입력값 그대로
  function effGrade() {
    if (state.grade == null) return null;
    return state.scale === 5 ? g5ToG9(state.grade) : state.grade;
  }
  function scaleMax() { return state.scale === 5 ? 5 : 9; }
  function pctTxt(p) {
    var v = Math.round(p * 10) / 10;
    return (Math.abs(v - Math.round(v)) < 0.05 ? String(Math.round(v)) : v.toFixed(1)) + "%";
  }
  function pctRangeTxt(p0, p1) { return pctTxt(p0).replace("%", "") + "~" + pctTxt(p1); }
  // "9등급 환산 1.00~1.86 구간(중앙 1.43)"
  function g5RangeTxt(g5) {
    var r = g5Range(g5);
    return "9등급 환산 " + fmt(r.best) + "~" + fmt(r.worst) + " 구간(중앙 " + fmt(g5ToG9(g5)) + ")";
  }
  // 화면 표시용 내신 문구: 5등급제면 “5등급 1.00 → 9등급 환산 1.00~1.86 구간(중앙 1.43)”
  function mineGradeTxt(g) {
    return state.scale === 5 ? "5등급 " + fmt(state.grade) + " → " + g5RangeTxt(state.grade) : "내 " + fmt(g);
  }

  /* ── 입결 컷 데이터 ── */
  function cutOf(u) {
    var c = state.cuts[u.id];
    if (!c) return null;
    if (c.susi) c = c.susi;
    if (!c.gyogwa && !c.jonghap) return null;
    return c;
  }
  function trackCut(u) {
    var c = cutOf(u);
    if (!c) return null;
    return c[state.track] || null;
  }
  function cutNote(u, key) {
    var c = state.cuts[u.id];
    if (!c) return null;
    if (c.susi) c = c.susi;
    if (key && c[key]) return c[key];
    return c.note || null;
  }
  function bandAt(g, c) {
    if (g == null) return null;
    if (!c) return "미등록";
    if (g <= c.p20) return "안정";
    if (g <= c.median) return "적정";
    if (g <= c.max) return "소신";
    return "어려움";
  }
  function bandOf(u) {
    if (state.grade == null) return null;
    return bandAt(effGrade(), trackCut(u));
  }
  // 5등급제만: 환산 구간(1.00~1.86) 양 끝에서 판정이 갈리면 '변별 구간'. 예) 9등급 1.00이면 안정, 1.86이면 어려움.
  function bandSpan(u) {
    if (state.scale !== 5 || state.grade == null) return null;
    var c = trackCut(u);
    if (!c) return null;
    var r = g5Range(state.grade);
    var b1 = bandAt(r.best, c), b2 = bandAt(r.worst, c);
    if (b1 === b2) return null;
    return { best: b1, worst: b2, bestG: r.best, worstG: r.worst, cut: c };
  }
  function varyCount() {
    if (state.scale !== 5 || state.grade == null) return 0;
    var n = 0;
    state.items.forEach(function (u) { if (bandSpan(u)) n++; });
    return n;
  }
  function bandClass(b) {
    return b === "안정" ? "b-stable" : b === "적정" ? "b-fit" : b === "소신" ? "b-bold" : b === "어려움" ? "b-hard" : "b-none";
  }

  /* ── 수능 등급 입력 ── */
  function gradeVal(v) {
    var n = parseFloat(v);
    if (!isFinite(n) || n < 1 || n > 9) return null;
    return n;
  }
  function seSumRange() {
    var n = state.seN || 2;
    return { min: n, max: n * 9 };
  }
  function hasSe() {
    if (state.seMode === "sum") return state.seVal != null;
    var s = state.se;
    return s.kor != null || s.mat != null || s.eng != null || s.t1 != null || s.t2 != null;
  }
  function seAreas() {
    var s = state.se, out = [];
    if (s.kor != null) out.push({ k: "국", v: s.kor });
    if (s.mat != null) out.push({ k: "수", v: s.mat });
    if (s.eng != null) out.push({ k: "영", v: s.eng });
    var t = null;
    if (s.t1 != null && s.t2 != null) t = Math.min(s.t1, s.t2);
    else if (s.t1 != null) t = s.t1;
    else if (s.t2 != null) t = s.t2;
    if (t != null) out.push({ k: "탐", v: t });
    return out;
  }
  /* n개 영역 최고 등급합 (수학 필수 / 국·수 중 1개 포함 조건 반영) */
  function bestCombo(areas, n, flags) {
    if (areas.length < n) return null;
    var best = null;
    var pick = [];
    function ok(picks) {
      if (!flags) return true;
      var has = function (k) { return picks.some(function (p) { return p.k === k; }); };
      if (flags.math === "require" && !has("수")) return false;
      if (flags.math === "korormath" && !has("국") && !has("수")) return false;
      return true;
    }
    function rec(start) {
      if (pick.length === n) {
        if (!ok(pick)) return;
        var sum = pick.reduce(function (a, p) { return a + p.v; }, 0);
        if (!best || sum < best.sum) best = { sum: sum, picks: pick.slice() };
        return;
      }
      for (var i = start; i < areas.length; i++) {
        pick.push(areas[i]); rec(i + 1); pick.pop();
      }
    }
    rec(0);
    return best;
  }
  function shortLabel(l) {
    if (!l) return "";
    l = l.replace(/\s*\([^)]*외\)$/, "").replace(/\s+/g, " ").trim();
    return l.length > 15 ? l.slice(0, 14) + "…" : l;
  }
  function critText(c) {
    var lab = c.label ? "(" + shortLabel(c.label) + ")" : "";
    if (c.kind === "sum") {
      if (c.count === 1) return "1개 영역 " + c.limit + "등급 이내" + lab;
      return c.count + "개 영역 합 " + c.limit + lab;
    }
    if (c.count === 1) return "1개 영역 " + c.limit + "등급 이내" + lab;
    return c.count + "개 영역 각 " + c.limit + "등급 이내" + lab;
  }
  function critExtra(c) {
    var f = c.flags || {}, out = [];
    if (f.math === "require") out.push("수학 필수");
    if (f.math === "korormath") out.push("국·수 중 1개 포함");
    if (f.hanguksa) out.push("한국사 " + f.hanguksa + "등급");
    return out.length ? " · " + out.join(" · ") : "";
  }
  function evalCrit(c) {
    if (c.kind === "topN") {
      var ar = seAreas();
      if (!ar.length) return { s: "na" };
      if (state.seMode === "sum") return { s: "na" };
      var elig = ar.filter(function (a) { return a.v <= c.limit; });
      var f = c.flags || {}, reqK = null;
      if (f.math === "require") reqK = ["수"];
      else if (f.math === "korormath") reqK = ["국", "수"];
      var reqOk = !reqK || elig.some(function (a) { return reqK.indexOf(a.k) !== -1; });
      var need = Math.max(c.count - elig.length, reqOk ? 0 : 1);
      return { s: (elig.length >= c.count && reqOk) ? "met" : "miss", gap: need, mine: c.limit + "등급 " + elig.length + "개" };
    }
    if (c.kind !== "sum") return { s: "na", why: "subjects" };
    if (state.seMode === "sum") {
      if (state.seVal == null) return { s: "na", why: "count", need: c.count };
      if (state.seN !== c.count) return { s: "na", why: "count", need: c.count };
      var d = state.seVal - c.limit;
      return { s: d <= 0 ? "met" : "miss", gap: d, mine: String(state.seVal), combo: null };
    }
    var combo = bestCombo(seAreas(), c.count, c.flags || {});
    if (!combo) return { s: "na", why: "subjects", need: c.count };
    var diff = combo.sum - c.limit;
    return { s: diff <= 0 ? "met" : "miss", gap: diff, mine: combo.sum, combo: combo.picks };
  }
  function comboText(r) {
    if (!r.combo || !r.combo.length) return "";
    return " (" + r.combo.map(function (p) { return p.k + " " + p.v; }).join("·") + ")";
  }
  function sunOf(u) {
    var s = state.sunj[u.id];
    if (!s) return null;
    return s[TRACK_KEY[state.track]] || null;
  }
  /* 판정: met / miss / none(최저 미적용) / unknown(적용·수치 미확인) / nodata / noinput */
  function judge(u) {
    var d = sunOf(u);
    if (!d) return { s: "nodata", d: null };
    var crit = d.criteria || [];
    var gen = [], nar = [];
    crit.forEach(function (c) { (c.narrow ? nar : gen).push(c); });
    var hasNone = !!(d.none && d.none.length);
    var hasApplied = !!(d.applied && d.applied.length);
    if (!hasSe()) {
      if (crit.length) return { s: "noinput", d: d };
      if (hasNone) return { s: "none", d: d };
      if (hasApplied) return { s: "unknown", d: d };
      return { s: "nodata", d: d };
    }
    function run(list) {
      var met = [], miss = [], na = [];
      list.forEach(function (c) {
        var r = evalCrit(c);
        r.c = c;
        if (r.s === "met") met.push(r);
        else if (r.s === "miss") miss.push(r);
        else na.push(r);
      });
      return { met: met, miss: miss, na: na };
    }
    if (gen.length) {
      var g = run(gen);
      if (g.met.length) return { s: "met", best: g.met[0], d: d, nar: nar };
      if (g.miss.length) {
        g.miss.sort(function (a, b) { return a.gap - b.gap; });
        return { s: "miss", closest: g.miss[0], d: d, na: g.na.length, nar: nar };
      }
      if (g.na.length) return { s: "unknown", d: d, naOnly: true, reasons: g.na };
    }
    if (nar.length) {
      var n = run(nar);
      if (hasNone) {
        var nm = n.met.length ? n.met[0] : null;
        var nx = n.miss.length ? n.miss.sort(function (a, b) { return a.gap - b.gap; })[0] : null;
        return { s: "none", d: d, narrowMet: nm, narrowMiss: nx };
      }
      if (n.met.length) return { s: "met", best: n.met[0], d: d, narrowOnly: true };
      if (n.miss.length) {
        n.miss.sort(function (a, b) { return a.gap - b.gap; });
        return { s: "unknown", d: d, narrowMiss: n.miss[0] };
      }
    }
    if (hasNone) return { s: "none", d: d };
    if (hasApplied) return { s: "unknown", d: d };
    return { s: "nodata", d: d };
  }

  /* ── 사유 문장 ── */
  function gradeLine(u) {
    var c = trackCut(u);
    var g = effGrade();
    if (!c || g == null) return null;
    if (g <= c.p20) return mineGradeTxt(g) + " vs 상위 20% 컷 " + fmt(c.p20) + " → " + gapTxt(c.p20 - g) + " 여유 (중위 " + fmt(c.median) + " 대비 " + gapTxt(c.median - g) + " 여유)";
    if (g <= c.median) return mineGradeTxt(g) + " vs 중위 컷 " + fmt(c.median) + " → " + gapTxt(c.median - g) + " 여유 (상위 20% 컷 " + fmt(c.p20) + "보다 " + gapTxt(g - c.p20) + " 낮음)";
    if (g <= c.max) return mineGradeTxt(g) + " vs 중위 컷 " + fmt(c.median) + " → " + gapTxt(g - c.median) + " 부족 · 최고 컷 " + fmt(c.max) + " 이내(" + gapTxt(c.max - g) + " 여유)";
    return mineGradeTxt(g) + " vs 최고 컷 " + fmt(c.max) + " → " + gapTxt(g - c.max) + " 초과 (중위 " + fmt(c.median) + " 대비 " + gapTxt(g - c.median) + " 부족)";
  }
  function sunLine(u, j) {
    if (!j) return null;
    if (j.s === "noinput") return "수능 등급을 넣으면 최저 충족 여부까지 판정";
    if (j.s === "nodata") return "수능최저 정보 미등록 — 요강 확인";
    if (j.s === "none") {
      var nm2 = j.d.none.slice(0, 2).map(shortLabel).join(" · ") + (j.d.none.length > 2 ? " 외 " + (j.d.none.length - 2) + "개" : "");
      var base = "수능최저 미적용 전형 있음 — " + nm2;
      if (j.narrowMiss || j.narrowMet) {
        var nc = (j.narrowMet || j.narrowMiss).c;
        base += " · 일부 모집단위는 " + critText(nc) + " 별도 적용";
      }
      return base;
    }
    if (j.s === "unknown") {
      if (j.narrowMiss) return "일부 모집단위만 최저 적용(" + critText(j.narrowMiss.c) + ") — 내 " + (j.narrowMiss.c.kind === "sum" ? j.narrowMiss.c.count + "합 " + j.narrowMiss.mine : j.narrowMiss.mine) + "로는 미달, 대상 모집단위는 요강 확인";
      if (j.naOnly && j.reasons && j.reasons.length) {
        var cnt = j.reasons.filter(function (r) { return r.why === "count"; })[0];
        var sub = j.reasons.filter(function (r) { return r.why === "subjects"; })[0];
        var c0 = (j.d.criteria || [])[0];
        if (cnt) return "이 대학 기준은 " + (cnt.need || 3) + "개 영역 합 " + (c0 ? c0.limit : "-") + " — " + (cnt.need || 3) + "합으로 입력해야 비교돼";
        if (sub) return "과목 " + (sub.need || 2) + "개 이상 입력해야 비교할 수 있어";
      }
      if (j.d.applied && j.d.applied.length) return "수능최저 적용 — 전형별 기준은 요강 확인 (" + j.d.applied.slice(0, 2).map(shortLabel).join(" · ") + ")";
      return "수능최저 기준을 비교할 수 없음 — 요강 확인";
    }
    if (j.s === "met") {
      var b = j.best;
      var s0 = b.c.kind !== "sum" ? "내 " + b.mine : (b.c.count === 1 ? "내 1개 영역 " + b.mine + "등급" + comboText(b) : "내 " + b.c.count + "합 " + b.mine + comboText(b));
      var s = s0 + " → " + critText(b.c) + (j.narrowOnly ? " 기준 충족(일부 모집단위)" : " 기준 충족");
      if (b.gap < 0) s += " (" + gapTxt(b.gap) + " 여유)";
      if (j.d && j.d.none && j.d.none.length) s += " · 최저 없는 전형: " + j.d.none.slice(0, 2).map(shortLabel).join("·") + (j.d.none.length > 2 ? " 외" : "");
      return s + critExtra(b.c);
    }
    if (j.s === "miss") {
      var m = j.closest;
      var m0 = m.c.kind !== "sum" ? "내 " + m.mine : (m.c.count === 1 ? "내 1개 영역 " + m.mine + "등급" + comboText(m) : "내 " + m.c.count + "합 " + m.mine + comboText(m));
      var t = m0 + " → " + critText(m.c) + " 기준 미충족 (" + gapTxt(m.gap) + " 부족)";
      if (j.nar && j.nar.length) t += " · 일부 모집단위는 별도 기준(" + critText(j.nar[0]) + ")";
      if (j.d && j.d.none && j.d.none.length) t += " · 최저 없는 전형: " + j.d.none.slice(0, 2).map(shortLabel).join("·") + (j.d.none.length > 2 ? " 외" : "");
      return t + critExtra(m.c);
    }
    return null;
  }
  function verdict(u, band, j) {
    var c = trackCut(u);
    var other = state.track === "gyogwa" ? "jonghap" : "gyogwa";
    var otherCut = (function () {
      var cc = cutOf(u);
      if (!cc) return null;
      return cc[other] || null;
    })();
    if (!c) {
      var note = cutNote(u, state.track === "gyogwa" ? "gyogwa_note" : "jonghap_note") || cutNote(u);
      var shortNote = note && note.length > 46 ? note.slice(0, 44) + "…" : note;
      if (note && note.indexOf("미운영") !== -1) {
        return { tone: "info", text: TRACK_NAME[state.track] + " 전형을 운영하지 않아 — " + TRACK_NAME[other] + " 기준으로 확인해야 해." };
      }
      if (note) return { tone: "info", text: "이 전형 입결이 공개되지 않았어(" + shortNote + "). 정확한 판단은 입학처 요강에서 확인해줘." };
      return { tone: "info", text: "이 전형의 2026학년도 70% 컷이 공개되지 않았어. 입학처 공지·요강에서 확인해줘." };
    }
    var g = effGrade();
    var seMiss = j && j.s === "miss";
    var seMet = j && j.s === "met";
    var seNone = j && j.s === "none";
    var seUnknown = j && (j.s === "nodata" || (j.s === "unknown" && !j.naOnly));
    if (band === "안정" || band === "적정") {
      if (seUnknown) return { tone: "good", text: "내신은 " + band + " 범위야. 다만 이 전형의 수능최저 기준이 공개되지 않아(요강 확인) 최저 충족 여부는 따로 봐야 해." };
      if (seMiss) return { tone: "warn", text: "내신은 " + band + " 범위인데 수능최저를 못 맞추면 그 단계에서 불합격이야. 최저가 없거나 기준이 낮은 전형·학과를 같이 봐야 해." };
      if (seMet) {
        var t0 = j.narrowOnly
          ? "내신은 " + band + " 범위이고 수능최저는 일부 모집단위에만 적용돼. 해당 학과가 그 대상인지 요강에서 확인해줘."
          : "내신·수능최저 모두 기준 안이야. 단, 대학 단위 컷이라 학과별로 ±0.5등급 차이가 크니 해당 학과 컷은 따로 확인해줘.";
        return { tone: "good", text: t0 };
      }
      if (seNone) return { tone: "good", text: "내신은 " + band + " 범위이고, 수능최저 없는 전형이 있어." };
      return { tone: "good", text: "내신은 " + band + " 범위야. 수능 등급까지 넣으면 최저 충족 여부도 판정해 줄게." };
    }
    if (band === "소신") {
      if (seMiss) return { tone: "warn", text: "내신은 최고 컷 이내(소신)지만 수능최저를 못 맞춰. 최저만 충족하면 충분히 노려볼 만해." };
      return { tone: "warn", text: "내신이 중위 컷보다 " + gapTxt(g - c.median) + " 높은 소신 구간이야. 수능최저 충족이 관건이야." };
    }
    if (g > c.max) {
      var extra = otherCut && g <= otherCut.max ? " " + TRACK_NAME[other] + " 기준으로는 최고 컷 " + fmt(otherCut.max) + " 이내라 그쪽은 볼 만해." : "";
      return { tone: "bad", text: "내신이 최고 컷(" + fmt(c.max) + ")보다 " + gapTxt(g - c.max) + " 높아. 이 전형은 어려워." + extra };
    }
    return { tone: "warn", text: "내신이 최고 컷 근처(소신~어려움 경계)야." };
  }

  /* ── 렌더 ── */
  function haystack(u) {
    return [u.name, u.campus, (u.types || []).join(" "), u.quota, u.schedule, u.summary, u.keywords || ""]
      .join(" ").toLowerCase();
  }
  /* ── 학과(모집단위) 데이터: 카드 안에서 학과별 70% 컷과 판정을 보여준다 ── */
  var DEPTS = {};
  var DEPT_CATS = { m: "문과", i: "이공계", s: "의약·보건", e: "사범·교육", a: "예체능", f: "자유전공·융합", x: "기타" };

  // 전형명 → 교과/종합 구분
  function trackKind(name) {
    var n = String(name);
    if (n.indexOf("교과") !== -1) return "gyogwa";
    if (n.indexOf("종합") !== -1) return "jonghap";
    return null;
  }
  function deptRows(uid) {
    var d = DEPTS[uid];
    return (d && d.s && d.s.length) ? d.s : null;
  }
  // 학과 목록(선택한 전형 기준). 그 전형이 아예 없는 대학은 전체 모집단위를 보여준다
  function deptPool(uid) {
    var rows = deptRows(uid);
    if (!rows) return null;
    var picked = [], anyKind = false;
    rows.forEach(function (row) {
      var kt = (row[2] || []).filter(function (t) { return trackKind(t[0]) === state.track; });
      if (kt.length) { anyKind = true; picked.push({ name: row[0], cat: row[1], catName: DEPT_CATS[row[1]] || "기타", all: row[2] || [], kt: kt }); }
    });
    if (anyKind) return picked;
    return rows.map(function (row) {
      return { name: row[0], cat: row[1], catName: DEPT_CATS[row[1]] || "기타", all: row[2] || [], kt: [] };
    });
  }
  // 대표 컷: 일반전형 중 가장 좋은(낮은) 등급, 없으면 특별전형
  function deptRep(o) {
    var best = null, any = null;
    o.kt.forEach(function (t) {
      if (t[3] == null) return;
      if (!t[1]) { if (best == null || t[3] < best) best = t[3]; }
      else if (any == null || t[3] < any) any = t[3];
    });
    return best != null ? best : any;
  }
  function deptIsSpecialOnly(o) {
    var any = false;
    for (var i = 0; i < o.kt.length; i++) {
      if (o.kt[i][3] == null) continue;
      if (!o.kt[i][1]) return false;
      any = true;
    }
    return any;
  }
  // 컷(합격자 70% 등급) − 내 내신: +면 내신이 더 좋다
  function deptBand(cutV, g) {
    if (cutV == null || g == null) return "미등록";
    var d = cutV - g;
    if (d >= 0.3) return "안정";
    if (d >= -0.2) return "적정";
    if (d >= -0.6) return "소신";
    return "어려움";
  }
  // 검색어를 공백 단위 토큰으로 나눈다 ('서울대 경영'처럼 대학명+학과명을 함께 입력해도 찾도록)
  function qTokens() {
    var q = state.q.trim().toLowerCase();
    return q ? q.split(/\s+/).filter(Boolean) : [];
  }
  /* ── 약칭 검색(search.js): 대학 별칭(건대·연대·SNU…) + 학과 별칭(의예·컴공·약대…) ── */
  var SEARCH_ITEMS = [];
  var searchCache = { q: null, res: null };
  function buildSearchItems() {
    SEARCH_ITEMS = state.items.map(function (u) {
      var rows = deptRows(u.id) || [];
      return { id: u.id, name: u.name, departments: rows.map(function (r) { return String(r[0]); }) };
    });
    searchCache = { q: null, res: null };
  }
  // 검색어 → { uid: {item, score, matchedDepartments} }
  function searchMap(query) {
    var key = String(query || "").trim().toLowerCase();
    if (searchCache.q === key && searchCache.res) return searchCache.res;
    var map = {};
    if (key && window.IpsihanipSearch && SEARCH_ITEMS.length) {
      IpsihanipSearch.searchUniversities(SEARCH_ITEMS, key).forEach(function (r) { map[r.item.id] = r; });
    }
    searchCache = { q: key, res: map };
    return map;
  }
  function searchSuggest(query) {
    if (!window.IpsihanipSearch || !SEARCH_ITEMS.length) return null;
    return IpsihanipSearch.suggestQuery(SEARCH_ITEMS, query);
  }
  // 대학명·학과명 외 키워드(전형·일정·요약 등)는 예전처럼 검색되도록 보완
  function keywordHit(u) {
    var tokens = qTokens();
    if (!tokens.length) return false;
    var h = haystack(u);
    return tokens.every(function (t) { return h.indexOf(t) !== -1; });
  }
  // 학과명 검색 토큰 확장: '컴공' → 컴퓨터공학과·컴퓨터공학부…, '의예' → 의예과·의학과·수의예과…
  function deptTokenVariants(t) {
    var S = window.IpsihanipSearch;
    var n = S ? S.normalize(t) : String(t).toLowerCase();
    var out = [n];
    if (S && S.DEPARTMENT_ALIASES[n]) {
      S.DEPARTMENT_ALIASES[n].forEach(function (a) {
        var an = S.normalize(a);
        if (out.indexOf(an) === -1) out.push(an);
      });
    }
    return out.filter(Boolean);
  }
  function deptNorm(name) {
    var S = window.IpsihanipSearch;
    return S ? S.normalize(name) : String(name || "").toLowerCase();
  }
  // 이 대학 학과명에 그 토큰(또는 별칭 확장)이 걸리는지
  function deptNameHit(uid, variants) {
    var vs = Object.prototype.toString.call(variants) === "[object Array]" ? variants : deptTokenVariants(variants);
    if (!vs.length) return false;
    var rows = deptRows(uid);
    if (!rows) return false;
    for (var i = 0; i < rows.length; i++) {
      var nd = deptNorm(rows[i][0]);
      for (var j = 0; j < vs.length; j++) { if (nd.indexOf(vs[j]) !== -1) return true; }
    }
    return false;
  }
  // 토큰이 모두 들어간(별칭 확장 포함) 학과가 이 대학에 있는지 (dq는 확장 배열의 배열, 비면 false)
  function deptQueryHit(uid, dq) {
    if (!dq || !dq.length) return false;
    var rows = deptRows(uid);
    if (!rows) return false;
    for (var i = 0; i < rows.length; i++) {
      var nd = deptNorm(rows[i][0]), ok = true;
      for (var j = 0; j < dq.length; j++) {
        var any = false;
        for (var k = 0; k < dq[j].length; k++) { if (nd.indexOf(dq[j][k]) !== -1) { any = true; break; } }
        if (!any) { ok = false; break; }
      }
      if (ok) return true;
    }
    return false;
  }
  // 학과명에 하나라도 걸리는 검색 토큰만 학과 목록을 거른다(전체 학과 기준, 검색어별 캐시).
  // 대학명에만 걸리는 검색어('건국대')로 학과 목록을 0개로 만들지 않기 위한 구분
  var deptQCache = { q: null, v: [] };
  function deptSearchQ() {
    var ts = qTokens();
    var key = ts.join(" ");
    if (deptQCache.q === key) return deptQCache.v;
    var ids = Object.keys(DEPTS), v = [];
    ts.forEach(function (t) {
      var vs = deptTokenVariants(t);
      for (var a = 0; a < ids.length; a++) {
        if (deptNameHit(ids[a], vs)) { v.push(vs); break; }
      }
    });
    deptQCache = { q: key, v: v };
    return v;
  }
  function deptFilterOn() {
    return state.cat !== "전체" || state.vband !== "전체";
  }
  function matchDept(o, dq, g) {
    if (state.cat !== "전체" && o.cat !== state.cat) return false;
    if (dq && dq.length) {
      var nm = deptNorm(o.name);
      for (var i = 0; i < dq.length; i++) {
        var any = false;
        for (var j = 0; j < dq[i].length; j++) { if (nm.indexOf(dq[i][j]) !== -1) { any = true; break; } }
        if (!any) return false;
      }
    }
    if (state.vband !== "전체" && deptBand(deptRep(o), g) !== state.vband) return false;
    return true;
  }
  function deptMatches(uid, q, g) {
    var pool = deptPool(uid);
    if (!pool) return null;
    // 학과명에 걸리는 검색어만 학과 목록을 거른다 (대학명 검색 시 학과 0개 방지)
    var dq = deptSearchQ();
    return pool.filter(function (o) { return matchDept(o, dq, g); });
  }
  function deptCounts(uid, g) {
    var pool = deptPool(uid), n = { "안정": 0, "적정": 0, "소신": 0, "어려움": 0, "미등록": 0 };
    if (!pool) return n;
    pool.forEach(function (o) { n[deptBand(deptRep(o), g)]++; });
    return n;
  }

  function filtered() {
    var q = state.q.trim().toLowerCase();
    var tokens = qTokens();
    var g = effGrade();
    var smap = tokens.length ? searchMap(q) : null;
    // 검색어가 대학명·학과명(별칭 포함)에 전혀 안 걸리면 예전 키워드 검색으로 보완
    var kwFallback = !!tokens.length && !Object.keys(smap).length;
    var rows = state.items.filter(function (u) {
      if (state.focusUid && u.id !== state.focusUid) return false;
      var okType = state.type === "전체" || (u.types || []).indexOf(state.type) !== -1;
      var okRegion = state.region === "전체" || u.region === state.region;
      var okQuery = !tokens.length || !!smap[u.id] || (kwFallback && keywordHit(u));
      var b = bandOf(u);
      var okBand = state.band === "전체" || b === state.band || b === "미등록";
      if (!okType || !okRegion || !okQuery || !okBand) return false;
      if (state.cat !== "전체" || state.vband !== "전체") {
        var ms = deptMatches(u.id, q, g) || [];
        var pass = ms.some(function (o) {
          if (state.cat !== "전체" && o.cat !== state.cat) return false;
          if (state.vband !== "전체" && deptBand(deptRep(o), g) !== state.vband) return false;
          return true;
        });
        if (!pass) return false;
      }
      return true;
    });
    if (state.sort === "가나다순") {
      rows.sort(function (a, b) { return String(a.name || "").localeCompare(String(b.name || ""), "ko"); });
    } else if (tokens.length) {
      // 추천순이면 검색어가 있을 때 search.js 점수 순서를 우선 (동점이면 기존 추천 기준)
      rows.sort(function (a, b) {
        var sa = smap[a.id] ? smap[a.id].score : 0, sb = smap[b.id] ? smap[b.id].score : 0;
        if (sa !== sb) return sb - sa;
        if (state.grade != null) {
          var ra = BAND_RANK[bandOf(a)] || 0, rb = BAND_RANK[bandOf(b)] || 0;
          if (ra !== rb) return ra - rb;
          var ca = trackCut(a), cb = trackCut(b);
          var da = ca ? Math.abs(ca.median - g) : 99, db = cb ? Math.abs(cb.median - g) : 99;
          if (da !== db) return da - db;
        }
        return 0;
      });
    } else if (state.grade != null) {
      rows.sort(function (a, b) {
        var ra = BAND_RANK[bandOf(a)] || 0, rb = BAND_RANK[bandOf(b)] || 0;
        if (ra !== rb) return ra - rb;
        var ca = trackCut(a), cb = trackCut(b);
        var da = ca ? Math.abs(ca.median - g) : 99, db = cb ? Math.abs(cb.median - g) : 99;
        return da - db;
      });
    }
    return rows;
  }

  function extIcon() {
    return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M7 17 17 7M9 7h8v8"/></svg>';
  }

  function cutBlock(u) {
    var b = bandOf(u);
    var c = cutOf(u);
    var shortName = state.track === "gyogwa" ? "교과" : "종합";
    if (!c) {
      return '<div class="cut">' +
        (b ? '<span class="badge b-none">입결 데이터 미등록</span>' : '') +
        '<span class="cut-empty">' + (b ? "직접 확인" : "2026학년도 수시 70% 컷 미공개") + "</span></div>";
    }
    var line = function (label, t) {
      if (!t) return '<span class="cut-main">' + label + ' <span class="cut-sub">70% 컷 미공개</span></span>';
      return '<span class="cut-main">' + label + " <b>" + fmt(t.median) + "</b>등급" +
        ' <span class="cut-sub">' + fmt(t.min) + "~" + fmt(t.max) + " · " + t.n + "개 모집단위</span></span>";
    };
    var badge;
    if (!b) badge = "";
    else if (b === "미등록") badge = '<span class="badge b-none">' + shortName + " 미등록</span>";
    else badge = '<span class="badge ' + bandClass(b) + '">' + esc(b) + "</span>";
    return '<div class="cut">' +
      '<div class="cut-head">' + badge + '<span class="cut-sub">2026 수시 70% 컷(최종등록자)</span></div>' +
      '<div class="cut-lines">' + line("교과", c.gyogwa) + line("종합", c.jonghap) + "</div>" +
      "</div>";
  }

  function whyBlock(u, band) {
    if (state.grade == null && !hasSe()) return "";
    var j = judge(u);
    var g = gradeLine(u);
    var sl = sunLine(u, j);
    var v = verdict(u, band, j);
    var rows = [];
    if (g) rows.push('<div class="why-row"><span class="why-k">내신</span><span class="why-v">' + esc(g) + "</span></div>");
    var sp = bandSpan(u);
    if (sp) rows.push('<div class="why-row"><span class="why-k">변별 구간</span><span class="why-v">5등급 ' + fmt(state.grade) + '은 9등급 ' + fmt(sp.bestG) + "~" + fmt(sp.worstG) + " 구간 — " + fmt(sp.bestG) + "이면 " + sp.best + ", " + fmt(sp.worstG) + "이면 " + sp.worst + " (구간 중앙값 " + fmt(effGrade()) + " 기준 판정)</span></div>");
    else if (state.grade != null && !trackCut(u)) {
      var n0 = cutNote(u, state.track === "gyogwa" ? "gyogwa_note" : "jonghap_note") || "";
      rows.push('<div class="why-row"><span class="why-k">내신</span><span class="why-v">' +
        (n0.indexOf("미운영") !== -1 ? esc(TRACK_NAME[state.track]) + " 전형 미운영" : esc(TRACK_NAME[state.track]) + " 입결 컷 없음") +
        "</span></div>");
    }
    if (sl) rows.push('<div class="why-row"><span class="why-k">수능최저</span><span class="why-v">' + esc(sl) + "</span></div>");
    var alt = "";
    if (trackCut(u) == null) {
      var oc = cutOf(u) || {};
      var ocut = oc[state.track === "gyogwa" ? "jonghap" : "gyogwa"];
      if (ocut) alt = '<button type="button" class="why-alt" data-alt-track="' + (state.track === "gyogwa" ? "jonghap" : "gyogwa") + '">' + TRACK_NAME[state.track === "gyogwa" ? "jonghap" : "gyogwa"] + "으로 보기</button>";
    }
    return '<div class="why why-' + v.tone + '">' +
      '<div class="why-rows">' + rows.join("") + "</div>" +
      '<p class="why-verdict">' + esc(v.text) + "</p>" + alt +
      "</div>";
  }

  function itemById(uid) {
    for (var i = 0; i < state.items.length; i++) if (state.items[i].id === uid) return state.items[i];
    return null;
  }

  function deptTracksHtml(o, g, uid) {
    var out = [];
    // 선택한 전형(교과/종합) 줄을 먼저, 다른 전형 줄은 뒤에 보여준다
    var ts = o.all.slice().sort(function (a, b) {
      var ka = trackKind(a[0]) === state.track ? 0 : 1, kb = trackKind(b[0]) === state.track ? 0 : 1;
      if (ka !== kb) return ka - kb;
      if (!!a[1] !== !!b[1]) return a[1] ? 1 : -1;
      return 0;
    });
    ts.forEach(function (t) {
      if (ts.length > 6 && t[1] && t[3] == null) return;
      var cutTxt = t[3] == null ? "컷 미공개" : "70% 컷 " + fmt(t[3]) + "등급";
      var diff = (t[3] != null && g != null) ? " (" + gapSigned(t[3] - g) + ")" : "";
      out.push("<li><span class=\"tk\">" + esc(t[0]) + (t[1] ? " <span class=\"sp\">특별</span>" : "") + "</span><span>" + cutTxt + diff + "</span></li>");
    });
    var listHtml = out.length ? '<ul class="dept-tracks">' + out.join("") + "</ul>" : "";
    return listHtml + deptRevHtml(o, g) + sunCritHtml(uid);
  }

  // 학과 역산: "이 학과 가려면 몇 등급?" — 70% 컷과 기존 deptBand 기준을 거꾸로 뒤집어 필요 내신 구간을 보여준다.
  function deptRevHtml(o, g) {
    var cut = deptRep(o);
    if (cut == null) return '<p class="rev-box">70% 컷이 공개되지 않아 이 학과의 필요 등급을 계산할 수 없습니다. 대학 입학처 입시결과에서 확인하세요.</p>';
    // deptBand(cut, g): cut - g >= 0.3 안정 · >= -0.2 적정 · >= -0.6 소신 · 그 밖은 어려움
    var a = cut - 0.3, b = cut + 0.2, d = cut + 0.6;
    var mine = "";
    if (g != null) mine = '<span>· ' + (state.scale === 5 ? g5RangeTxt(state.grade) : '내 내신 ' + fmt(g)) + ' → <b>' + deptBand(cut, g) + '</b></span>';
    return '<p class="rev-box"><b>이 학과 가려면?</b> 2026 70% 컷 <b>' + fmt(cut) + '</b>등급 기준' +
      '<span class="rv"><span><b>안정</b> ' + fmt(a) + ' 이하</span><span><b>적정</b> ' + fmt(a + 0.01) + '~' + fmt(b) + '</span>' +
      '<span><b>소신</b> ' + fmt(b + 0.01) + '~' + fmt(d) + '</span><span><b>어려움</b> ' + fmt(d + 0.01) + ' 이상</span>' + mine + '</span>' +
      '<span class="rv-note">전년도 70% 컷 기준 참고용 · 등급은 낮을수록 좋습니다.</span></p>';
  }

  // 이 대학의 수능최저 기준 요약 + 대학별 정적 정리 페이지 링크
  function sunCritHtml(uid) {
    var u = uid ? itemById(uid) : null;
    if (!u) return "";
    var d = sunOf(u);
    if (!d) return "";
    var crit = d.criteria || [];
    var bits = crit.map(function (c) { return critText(c) + critExtra(c); });
    var txt;
    if (bits.length) txt = bits.join(" / ");
    else if (d.none && d.none.length) txt = "이 전형은 수능최저 미적용 전형이 있습니다 (" + d.none.slice(0, 2).map(shortLabel).join(" · ") + (d.none.length > 2 ? " 외" : "") + ")";
    else if (d.applied && d.applied.length) txt = "수능최저 적용 — 전형별 기준은 요강 확인 (" + d.applied.slice(0, 2).map(shortLabel).join(" · ") + ")";
    else txt = "공시된 수능최저 정보가 없습니다. 요강 확인이 필요합니다";
    return '<p class="rev-box sun-crit"><b>수능최저학력기준</b> ' + esc(txt) +
      '<span class="rv-note">전형·모집단위별로 기준이 다를 수 있습니다. <a href="/susi/suneung/' + esc(u.id) + '.html">' + esc(u.name) + ' 수능최저 조합 계산기·자세히 보기 →</a></span></p>';
  }

  function deptBox(u) {
    var pool = deptPool(u.id);
    if (!pool || !pool.length) return "";
    var g = effGrade();
    var q = state.q.trim().toLowerCase();
    var filterOn = deptFilterOn();
    // 학과명에 실제로 걸린 검색어만 학과 목록을 거른다 (대학명 검색 시 '학과 0개'가 되던 문제)
    var dq = deptSearchQ();
    var qHit = dq.length > 0 && deptQueryHit(u.id, dq);
    var focus = filterOn || dq.length > 0;
    var open = typeof state.open[u.id] === "boolean" ? state.open[u.id] : qHit;
    var list = pool.filter(function (o) { return matchDept(o, dq, g); });
    if (focus && !list.length) return "";
    if (state.vband !== "전체" && g == null) list = pool;

    var n = deptCounts(u.id, g);
    var sum = [];
    if (g != null) {
      ["안정", "적정", "소신", "어려움"].forEach(function (b) {
        if (n[b]) sum.push('<span class="s">' + b + " " + n[b] + "</span>");
      });
      if (n["미등록"]) sum.push('<span class="s">미등록 ' + n["미등록"] + "</span>");
    } else {
      var cc = {};
      pool.forEach(function (o) { cc[o.catName] = (cc[o.catName] || 0) + 1; });
      Object.keys(cc).forEach(function (k) { sum.push('<span class="s">' + esc(k) + " " + cc[k] + "</span>"); });
    }

    var j = g != null || hasSe() ? judge(u) : null;
    var sunMiss = j && j.s === "miss";
    var sunTxt = "";
    if (sunMiss) {
      var sl = sunLine(u, j) || "수능최저 미충족";
      sunTxt = ' <span class="warn">· 수능최저 미충족 — ' + esc(sl) + "</span>";
    }

    var head = '<div class="dept-head">' +
      '<button class="dept-toggle" type="button" data-dept-toggle="' + esc(u.id) + '" aria-expanded="' + (open ? "true" : "false") + '">' +
      (open ? "학과 " + list.length + "개 접기" : "학과 " + list.length + "개 보기") +
      '<span class="arw">' + (open ? "▲" : "▼") + "</span></button>" +
      '<div class="dept-sum">' + sum.join("") + "</div></div>";

    if (!open) return '<div class="dept-box">' + head + "</div>";

    var LIMIT = 40;
    var items = list.slice(0, LIMIT).map(function (o) {
      var cut = deptRep(o);
      var b = deptBand(cut, g);
      var cutTxt = cut == null ? "컷 미공개" : "70% 컷 " + fmt(cut) + "등급";
      var diff = (cut != null && g != null)
        ? (state.scale === 5 ? "9등급 환산 " + fmt(g) + " 기준" : "내 " + fmt(g)) + " vs 컷 " + fmt(cut) + " (" + gapSigned(cut - g) + ")"
        : (cut == null ? (o.kt.length ? "입결(70% 컷)이 공개되지 않았습니다" : "이 전형에서는 모집하지 않습니다") : "내신을 넣으면 이 학과 컷과 비교합니다");
      var extra = "";
      if (g != null && sunMiss) extra = ' <span class="warn">· 수능최저 미충족 — ' + esc(sunLine(u, j) || "기준 확인 필요") + "</span>";
      return '<li class="dept-item" data-uid="' + esc(u.id) + '" data-dept="' + esc(o.name) + '">' +
        '<button class="dept-row" type="button" aria-label="' + esc(o.name) + ' 전형별 컷 보기">' +
        '<span class="dept-name">' + esc(o.name) + "</span>" +
        '<span class="dept-cat">' + esc(o.catName) + "</span>" +
        '<span class="dept-cut">' + esc(cutTxt) + "</span>" +
        (g != null ? '<span class="badge ' + bandClass(b) + '">' + esc(b) + (o.kt.length > 1 && deptIsSpecialOnly(o) ? "*" : "") + "</span>" : "") +
        (o.all.length > 1 ? '<span class="dept-arw" aria-hidden="true">▾</span>' : "") +
        "</button>" +
        (g != null || extra ? '<p class="dept-why">' + esc(diff) + extra + "</p>" : "") +
        "</li>";
    }).join("");

    var more = list.length > LIMIT ? '<div class="dept-more">학과가 ' + (list.length - LIMIT) + "개 더 있습니다. 학과명을 검색하거나 계열·판정 필터로 좁혀 보세요.</div>" : "";
    var dn = DEPTS[u.id] || {};
    var note = (dn.note || dn.ns) ? '<p class="dept-note">※ ' + esc(dn.note || dn.ns) + "</p>" : "";
    return '<div class="dept-box">' + head + '<ul class="dept-list">' + items + "</ul>" + more + note + "</div>";
  }

  function card(u) {
    var types = (u.types || []).map(function (t) {
      return '<span class="g ' + (TYPE_CLASS[t] || "") + '">' + esc(t) + "</span>";
    }).join("");

    var solo = !!u.noticeUrl && !u.pdfUrl;
    var links = [];
    if (u.noticeUrl) links.push('<a class="btn notice-link' + (solo ? " solo" : "") + '" href="' + esc(u.noticeUrl) + '" target="_blank" rel="noopener">' +
      (solo ? '<span class="ic" aria-hidden="true">🏛️</span>입학처 공지 바로가기' : "입학처 공지") + extIcon() + "</a>");
    if (u.pdfUrl) links.push('<a class="btn pdf" href="' + esc(u.pdfUrl) + '" target="_blank" rel="noopener">요강 PDF' + extIcon() + "</a>");
    if (u.shortsUrl) links.push('<a class="btn shorts" href="' + esc(u.shortsUrl) + '" target="_blank" rel="noopener">1분 요약 쇼츠 보기' + extIcon() + "</a>");
    else links.push('<span class="btn pending" aria-disabled="true">1분 요약 쇼츠 준비 중</span>');

    var band = bandOf(u);
    // 2027학년도 수시 원서접수는 2026-09-11 마감 — 모든 카드가 이미 끝난 전형임을 한눈에 알 수 있게 뮤트 톤 '마감' 배지
    var closedBadge = '<span class="closed-badge" title="2027학년도 수시 원서접수 마감 (2026. 9. 7.~9. 11.)">마감</span>';
    return '' +
      '<article class="card" data-id="' + esc(u.id) + '" data-uid="' + esc(u.id) + '">' +
        '<div class="card-head">' +
          '<div class="card-title">' +
            '<div class="title-row"><h2>' + esc(u.name) + "</h2>" + closedBadge + "</div>" +
            (u.campus ? '<span class="campus">' + esc(u.campus) + "</span>" : "") +
          "</div>" +
          '<div class="groups">' + types + "</div>" +
        "</div>" +
        cutBlock(u) +
        whyBlock(u, band) +
        deptBox(u) +
        '<dl class="facts">' +
          (u.quota ? '<div class="fact"><dt>모집인원</dt><dd>' + esc(u.quota) + "</dd></div>" : "") +
          (u.schedule ? '<div class="fact"><dt>원서접수</dt><dd class="strong">' + esc(u.schedule) + "</dd></div>" : "") +
        "</dl>" +
        (u.summary
          ? '<div class="summary"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 7h16M4 12h10M4 17h13"/></svg><span>' + esc(u.summary) + "</span></div>"
          : "") +
        '<div class="actions' + (solo ? " solo" : "") + '">' + links.join("") + "</div>" +
      "</article>";
  }

  function bandCounts() {
    var n = { "안정": 0, "적정": 0, "소신": 0, "어려움": 0, "미등록": 0 };
    state.items.forEach(function (u) { var b = bandOf(u); if (b) n[b]++; });
    return n;
  }
  function sunCounts() {
    var n = { met: 0, miss: 0, none: 0, unknown: 0, nodata: 0, noinput: 0 };
    if (!hasSe()) return null;
    state.items.forEach(function (u) {
      var j = judge(u);
      if (n[j.s] != null) n[j.s]++;
    });
    return n;
  }

  function updateScoreUI() {
    var on = state.grade != null;
    updateScaleLive();
    bandWrap.hidden = !on;
    scoreSum.hidden = !on && !hasSe();
    legendEl.hidden = !on;
    scoreClear.hidden = state.grade == null && !hasSe();
    if (vbandWrap) vbandWrap.hidden = !on;
    if (!on) {
      state.band = "전체";
      Array.prototype.forEach.call(bandWrap.querySelectorAll(".chip"), function (c) {
        c.setAttribute("aria-pressed", String(c.dataset.band === "전체"));
      });
      state.vband = "전체";
      state.open = {};
      if (vbandWrap) Array.prototype.forEach.call(vbandWrap.querySelectorAll(".chip"), function (c) {
        c.setAttribute("aria-pressed", String(c.dataset.vband === "전체"));
      });
    }
    if (!on && !hasSe()) { scoreSum.innerHTML = ""; return; }
    var parts = [];
    if (on) {
      var n = bandCounts();
      var gv = effGrade();
      var r5 = state.scale === 5 ? g5Range(state.grade) : null;
      var mineTxt = state.scale === 5
        ? "내신(5등급제) <b>" + fmt(state.grade) + "등급</b> → 9등급 환산 <b>" + fmt(r5.best) + "~" + fmt(r5.worst) + " 구간</b>(중앙 " + fmt(gv) + ") · 상위 " + pctRangeTxt(r5.p0, r5.p1) + " · "
        : "내신 <b>" + state.grade + "등급</b> · ";
      parts.push(mineTxt + esc(TRACK_NAME[state.track]) + " 기준 · " +
        '<span class="pill" style="color:var(--b-stable-fg);border-color:var(--b-stable-bd);background:var(--b-stable-bg)">안정 ' + n["안정"] + "</span> " +
        '<span class="pill" style="color:var(--b-fit-fg);border-color:var(--b-fit-bd);background:var(--b-fit-bg)">적정 ' + n["적정"] + "</span> " +
        '<span class="pill" style="color:var(--b-bold-fg);border-color:var(--b-bold-bd);background:var(--b-bold-bg)">소신 ' + n["소신"] + "</span> " +
        '<span class="pill" style="color:var(--b-hard-fg);border-color:var(--b-hard-bd);background:var(--b-hard-bg)">어려움 ' + n["어려움"] + "</span> " +
        (state.scale === 5 && varyCount() ? '<span class="pill" title="5등급 환산 구간 양 끝에서 판정이 갈리는 대학 — 실제 등급 위치에 따라 달라져요">변별 구간 ' + varyCount() + "</span> " : "") +
        '<span class="pill">입결 미등록 ' + n["미등록"] + "</span>");
    }
    var sc = sunCounts();
    if (sc) {
      var subj = state.seMode === "sum" ? "등급합 " + state.seN + "합 " + state.seVal : "과목별";
      parts.push("수능최저(" + subj + ") · " +
        '<span class="pill" style="color:var(--b-stable-fg);border-color:var(--b-stable-bd);background:var(--b-stable-bg)">충족 ' + sc.met + "</span> " +
        '<span class="pill" style="color:var(--b-hard-fg);border-color:var(--b-hard-bd);background:var(--b-hard-bg)">미충족 ' + sc.miss + "</span> " +
        '<span class="pill">미적용 ' + sc.none + "</span> " +
        '<span class="pill">확인 필요 ' + (sc.unknown + sc.nodata) + "</span>");
    }
    scoreSum.innerHTML = parts.join("<br>");
  }

  function filtersActive() {
    return !!(state.q.trim() || state.type !== "전체" || state.region !== "전체" ||
      state.cat !== "전체" || state.band !== "전체" || state.vband !== "전체");
  }
  function syncResetUI() {
    if (resetBtn) resetBtn.hidden = !filtersActive();
  }

  function render() {
    if (!state.ready) return;
    syncResetUI();
    var rows = filtered();
    var q2 = state.q.trim().toLowerCase();
    var deptN = 0;
    if (deptFilterOn() || q2) {
      rows.forEach(function (u) {
        var ms = deptMatches(u.id, q2, effGrade());
        if (ms) deptN += ms.length;
      });
    }
    countEl.hidden = false;
    countEl.innerHTML = "총 <b>" + rows.length + "</b>곳" +
      ((deptFilterOn() || q2) ? " · 학과 <b>" + deptN + "</b>개" : "") +
      (state.cat === "전체" ? "" : " · " + esc(DEPT_CATS[state.cat] || state.cat)) +
      (state.vband === "전체" ? "" : " · " + esc(state.vband) + " 학과") +
      (state.type === "전체" ? "" : " · " + esc(state.type)) +
      (state.region === "전체" ? "" : " · " + esc(state.region)) +
      (state.band === "전체" ? "" : " · " + esc(state.band)) +
      (state.q.trim() ? " · ‘" + esc(state.q.trim()) + "’ 검색" : "") +
      (state.grade != null && state.band !== "전체" ? ' <span style="color:var(--muted)">(입결 미등록 대학은 하단에 별도 표시)</span>' : "");

    if (!rows.length) {
      var sug = null;
      if (state.q.trim()) {
        var sm0 = searchMap(state.q);
        var anyHit = Object.keys(sm0).length > 0 || state.items.some(keywordHit);
        if (!anyHit) sug = searchSuggest(state.q);
      }
      listEl.innerHTML = '<div class="empty"><b>해당하는 대학이 없어요</b>' +
        (state.q.trim()
          ? "다른 대학명이나 키워드로 검색해 보세요.<br>새 대학은 쇼츠가 올라오면 계속 추가됩니다."
          : (state.grade != null ? "등급을 조금 낮추거나 다른 구간·전형을 선택해 보세요.<br>입결이 공개되지 않은 대학은 ‘입결 데이터 미등록’으로 표시됩니다." : "이 전형으로 등록된 대학이 아직 없습니다.")) +
        (sug ? '<div class="suggest-row"><button type="button" class="chip suggest" data-suggest="' + esc(sug) + '">‘' + esc(sug) + '’를 찾으셨나요?</button></div>' : "") +
        (filtersActive() ? '<br><button type="button" class="chip" data-reset-filters>검색·필터 초기화</button>' : "") + "</div>";
      return;
    }
    listEl.innerHTML = rows.map(card).join("");
  }

  /* ── 이벤트 ── */
  function wireChips(attr, apply) {
    var chips = document.querySelectorAll(".chip[data-" + attr + "]");
    Array.prototype.forEach.call(chips, function (chip) {
      chip.addEventListener("click", function () {
        apply(chip.dataset[attr]);
        Array.prototype.forEach.call(chips, function (c) {
          c.setAttribute("aria-pressed", String(c === chip));
        });
        if (attr === "track") updateScoreUI();
        render();
      });
    });
  }
  wireChips("type", function (v) { state.type = v; });
  wireChips("region", function (v) { state.region = v; });
  wireChips("sort", function (v) { state.sort = v; });
  wireChips("band", function (v) { state.band = v; });
  wireChips("cat", function (v) { state.cat = v; state.open = {}; });
  wireChips("vband", function (v) { state.vband = v; state.open = {}; });

  // 카드 안 학과 목록: 토글 · 학과별 전형 내역 펼치기
  listEl.addEventListener("click", function (e) {
    var t = e.target.closest ? e.target.closest("[data-dept-toggle]") : null;
    if (t) {
      var uid = t.getAttribute("data-dept-toggle");
      state.open[uid] = !(t.getAttribute("aria-expanded") === "true");
      var art = t.closest("article.card");
      var u = itemById(uid);
      if (art && u) {
        var tmp = document.createElement("div");
        tmp.innerHTML = card(u);
        art.replaceWith(tmp.firstElementChild);
      }
      return;
    }
    var r = e.target.closest ? e.target.closest(".dept-row") : null;
    if (r) {
      var item = r.parentNode;
      var olds = item.querySelectorAll(".dept-tracks, .rev-box");
      if (olds.length) { Array.prototype.forEach.call(olds, function (n) { n.remove(); }); return; }
      var u2 = item.getAttribute("data-uid"), dn = item.getAttribute("data-dept");
      var pool = deptPool(u2) || [];
      for (var i = 0; i < pool.length; i++) {
        if (pool[i].name === dn) {
          var html = deptTracksHtml(pool[i], effGrade(), u2);
          if (html) item.insertAdjacentHTML("beforeend", html);
          return;
        }
      }
    }
  });

  Array.prototype.forEach.call(document.querySelectorAll("[data-track]"), function (btn) {
    btn.addEventListener("click", function () {
      state.track = btn.dataset.track;
      Array.prototype.forEach.call(document.querySelectorAll("[data-track]"), function (b) {
        b.setAttribute("aria-pressed", String(b === btn));
      });
      updateScoreUI(); render();
    });
  });

  /* ── 내 내신 등급 슬라이더 ↔ 숫자 입력 양방향 동기화 ── */
  var rangeEl = document.getElementById("grade-range");
  var rangeVal = document.getElementById("grade-range-val");
  var scaleBtns = document.querySelectorAll("[data-grade-scale]");
  var scaleBanner = document.getElementById("scale-banner");
  var scaleLive = document.getElementById("scale-live");
  var rMinLab = document.getElementById("range-min-label");
  var rMaxLab = document.getElementById("range-max-label");
  function rangeFill() {
    if (!rangeEl) return;
    var min = parseFloat(rangeEl.min) || 1, max = parseFloat(rangeEl.max) || 9, v = parseFloat(rangeEl.value) || 1;
    rangeEl.style.setProperty("--pct", Math.max(0, Math.min(100, ((v - min) / (max - min)) * 100)) + "%");
    if (rangeVal) rangeVal.innerHTML = (Math.round(v * 10) / 10).toFixed(1) + "<small>등급</small>";
  }
  function setRangeSilent(g) {
    if (!rangeEl || g == null) return;
    var mx = scaleMax();
    rangeEl.value = String(Math.min(mx, Math.max(1, Math.round(g * 10) / 10)));
    rangeFill();
  }
  // 등급제 토글·배너·입력 범위(9등급제 1~9 / 5등급제 1~5)를 state.scale에 맞춘다
  function updateScaleUI() {
    var is5 = state.scale === 5;
    var mx = scaleMax();
    Array.prototype.forEach.call(scaleBtns, function (b) {
      b.setAttribute("aria-pressed", String(parseInt(b.dataset.gradeScale, 10) === state.scale));
    });
    if (scoreEl) {
      scoreEl.min = "1"; scoreEl.max = String(mx);
      scoreEl.placeholder = is5 ? "예: 1.5" : "예: 2.5";
      scoreEl.setAttribute("aria-label", is5 ? "내 내신 5등급제 등급 입력" : "내 내신 등급 입력");
    }
    if (rangeEl) {
      rangeEl.min = "1"; rangeEl.max = String(mx);
      if (parseFloat(rangeEl.value) > mx) rangeEl.value = String(mx);
      rangeFill();
    }
    if (rMinLab) rMinLab.textContent = "1.0 (좋음)";
    if (rMaxLab) rMaxLab.textContent = mx.toFixed(1);
    if (scaleBanner) scaleBanner.hidden = !is5;
  }
  // 5등급제 배너 안의 현재 입력 환산 줄
  function updateScaleLive() {
    if (!scaleLive) return;
    if (state.scale !== 5) { scaleLive.innerHTML = ""; return; }
    if (state.grade == null) {
      scaleLive.innerHTML = "5등급제 평균 등급을 넣으면 9등급 환산 등급과 2026 입결 기준 판정을 함께 보여줘요.";
      return;
    }
    var r5 = g5Range(state.grade);
    scaleLive.innerHTML = "내 5등급 <b>" + fmt(state.grade) + "등급</b> → 상위 " + pctRangeTxt(r5.p0, r5.p1) + " 구간 → <b>9등급 환산 " + fmt(r5.best) + "~" + fmt(r5.worst) + " 구간</b> · 판정 기준 중앙값 <b>" + fmt(g5ToG9(state.grade)) + "등급</b>";
  }
  Array.prototype.forEach.call(scaleBtns, function (b) {
    b.addEventListener("click", function () {
      var sc = parseInt(b.dataset.gradeScale, 10) === 5 ? 5 : 9;
      if (sc === state.scale) return;
      var prev = state.grade;
      state.scale = sc;
      // 입력값이 있으면 같은 백분위 위치의 새 등급제 값으로 바꿔 이어서 보여준다 (9등급 2.50 → 5등급 1.29)
      if (prev != null) {
        var nv = sc === 5 ? g9ToG5(prev) : g5ToG9(prev);
        nv = Math.max(1, Math.min(sc, Math.round(nv * 100) / 100));
        state.grade = nv;
        scoreEl.value = nv.toFixed(2);
        setRangeSilent(nv);
      }
      setFieldErr("grade", scoreEl, null);
      updateScaleUI();
      syncUrl();
      updateScoreUI(); render();
    });
  });
  if (rangeEl) {
    rangeEl.addEventListener("input", function () {
      var v = parseFloat(rangeEl.value);
      rangeFill();
      if (!isFinite(v)) return;
      var g = Math.min(Math.max(v, 1), scaleMax());
      scoreEl.value = g.toFixed(1);
      state.grade = g;
      setFieldErr("grade", scoreEl, null);
      clearTimeout(st);
      syncUrl();
      updateScoreUI(); render();
    });
    rangeFill();
  }

  var st = null;
  scoreEl.addEventListener("input", function () {
    clearTimeout(st);
    st = setTimeout(function () {
      var raw = String(scoreEl.value).trim();
      var v = parseFloat(raw);
      var mx = scaleMax();
      var rngTxt = "1.00~" + mx + ".00";
      if (raw === "") { state.grade = null; setFieldErr("grade", scoreEl, null); }
      else if (!isFinite(v)) { state.grade = null; setFieldErr("grade", scoreEl, "내신 등급에는 숫자만 입력할 수 있습니다."); }
      else if (v < 1 || v > mx) { state.grade = null; setFieldErr("grade", scoreEl, (state.scale === 5 ? "5등급제 내신 등급은 " : "내신 등급은 ") + rngTxt + " 범위입니다. 입력한 " + raw + "은(는) 계산에 반영하지 않았습니다."); }
      else { state.grade = v; setFieldErr("grade", scoreEl, null); setRangeSilent(v); }
      syncUrl();
      updateScoreUI(); render();
    }, 120);
  });
  scoreClear.addEventListener("click", function () {
    scoreEl.value = ""; state.grade = null; state.band = "전체";
    if (rangeEl) { rangeEl.value = "2.5"; rangeFill(); }
    state.se = { kor: null, mat: null, eng: null, t1: null, t2: null };
    state.seVal = null;
    Array.prototype.forEach.call(document.querySelectorAll("[data-se]"), function (i) { i.value = ""; });
    if (seValEl) seValEl.value = "";
    clearFieldErrs();
    Array.prototype.forEach.call(bandWrap.querySelectorAll(".chip"), function (c) {
      c.setAttribute("aria-pressed", String(c.dataset.band === "전체"));
    });
    updateScoreUI(); render(); scoreEl.focus(); syncUrl();
  });

  // 수능 등급 입력
  Array.prototype.forEach.call(document.querySelectorAll("[data-se]"), function (inp) {
    inp.addEventListener("input", function () {
      var key = "se-" + inp.dataset.se;
      var raw = String(inp.value).trim();
      var nm = (inp.getAttribute("aria-label") || "수능 등급").replace(/\s*등급$/, "");
      var v = parseFloat(raw);
      if (raw === "") { state.se[inp.dataset.se] = null; setFieldErr(key, inp, null); }
      else if (!isFinite(v)) { state.se[inp.dataset.se] = null; setFieldErr(key, inp, nm + " 등급에는 숫자만 입력할 수 있습니다."); }
      else if (v < 1 || v > 9) { state.se[inp.dataset.se] = null; setFieldErr(key, inp, nm + " 등급은 1~9 사이여야 합니다. 입력한 " + raw + "은(는) 계산에 반영하지 않았습니다."); }
      else { state.se[inp.dataset.se] = gradeVal(raw); setFieldErr(key, inp, null); }
      updateScoreUI(); render();
    });
  });
  seNEl.addEventListener("change", function () {
    state.seN = parseInt(seNEl.value, 10) || 2;
    if (seValEl && String(seValEl.value).trim() !== "") validateSeVal();
    updateScoreUI(); render();
  });
  function validateSeVal() {
    var raw = String(seValEl.value).trim();
    var rg = seSumRange();
    var v = parseFloat(raw);
    if (raw === "") { state.seVal = null; setFieldErr("se-val", seValEl, null); return; }
    if (!isFinite(v)) { state.seVal = null; setFieldErr("se-val", seValEl, "등급합에는 숫자만 입력할 수 있습니다."); return; }
    if (v < rg.min || v > rg.max) {
      state.seVal = null;
      setFieldErr("se-val", seValEl, state.seN + "합 등급합은 " + rg.min + "~" + rg.max + " 범위입니다. 입력한 " + raw + "은(는) 계산에 반영하지 않았습니다.");
      return;
    }
    state.seVal = v;
    setFieldErr("se-val", seValEl, null);
  }
  seValEl.addEventListener("input", function () {
    validateSeVal();
    updateScoreUI(); render();
  });
  Array.prototype.forEach.call(document.querySelectorAll("[data-se-mode]"), function (b) {
    b.addEventListener("click", function () {
      state.seMode = b.dataset.seMode;
      Array.prototype.forEach.call(document.querySelectorAll("[data-se-mode]"), function (x) {
        x.setAttribute("aria-pressed", String(x === b));
      });
      var sum = state.seMode === "sum";
      seSubjEl.hidden = sum;
      seSumEl.hidden = !sum;
      clearFieldErrs();
      updateScoreUI(); render();
    });
  });

  document.addEventListener("click", function (e) {
    var btn = e.target.closest && e.target.closest("[data-alt-track]");
    if (!btn) return;
    var t = btn.dataset.altTrack;
    state.track = t;
    Array.prototype.forEach.call(document.querySelectorAll("[data-track]"), function (b) {
      b.setAttribute("aria-pressed", String(b.dataset.track === t));
    });
    updateScoreUI(); render();
  });

  var t = null;
  qEl.addEventListener("input", function () {
    clearFocus();
    state.q = qEl.value;
    state.open = {};
    clearEl.classList.toggle("show", !!qEl.value);
    clearTimeout(t);
    t = setTimeout(function () { render(); syncUrl(); }, 90);
  });
  clearEl.addEventListener("click", function () {
    clearFocus();
    qEl.value = ""; state.q = ""; state.open = {}; clearEl.classList.remove("show"); qEl.focus(); render(); syncUrl();
  });
  qEl.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { clearFocus(); qEl.value = ""; state.q = ""; state.open = {}; clearEl.classList.remove("show"); render(); syncUrl(); }
  });

  // ── 검색·필터 초기화 · 인기 검색어 · '/' 검색 단축키 · ?q= 검색어 ──
  function resetAllFilters() {
    clearFocus();
    qEl.value = ""; state.q = ""; state.open = {};
    if (clearEl) clearEl.classList.remove("show");
    state.type = "전체"; state.region = "전체"; state.cat = "전체"; state.sort = "추천순";
    state.band = "전체"; state.vband = "전체";
    ["type", "region", "cat", "sort", "band", "vband"].forEach(function (a) {
      Array.prototype.forEach.call(document.querySelectorAll(".chip[data-" + a + "]"), function (c) {
        c.setAttribute("aria-pressed", String(c.dataset[a] === state[a]));
      });
    });
    updateScoreUI(); render(); syncUrl();
  }
  if (resetBtn) resetBtn.addEventListener("click", resetAllFilters);
  document.addEventListener("click", function (e) {
    var k = e.target.closest ? e.target.closest("[data-kw]") : null;
    if (k) {
      clearFocus();
      qEl.value = k.getAttribute("data-kw");
      state.q = qEl.value; state.open = {};
      clearEl.classList.toggle("show", true);
      render(); syncUrl();
      return;
    }
    var sg = e.target.closest ? e.target.closest("[data-suggest]") : null;
    if (sg) {
      clearFocus();
      qEl.value = sg.getAttribute("data-suggest");
      state.q = qEl.value; state.open = {};
      clearEl.classList.toggle("show", true);
      render(); syncUrl();
      return;
    }
    var r = e.target.closest ? e.target.closest("[data-reset-filters]") : null;
    if (r) resetAllFilters();
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey) return;
    var t2 = e.target || {};
    var tag = (t2.tagName || "").toLowerCase();
    if (tag === "input" || tag === "textarea" || tag === "select" || t2.isContentEditable) return;
    e.preventDefault();
    qEl.focus();
    if (qEl.select) qEl.select();
  });
  function applyQParam() {
    var qv = null;
    try { qv = new URLSearchParams(location.search).get("q"); } catch (e) { return false; }
    if (qv == null) return false;
    qv = qv.trim();
    if (!qv) return false;
    qEl.value = qv;
    state.q = qv;
    if (clearEl) clearEl.classList.add("show");
    return true;
  }
  function applyScoreParam() {
    var sp = null;
    try { sp = new URLSearchParams(location.search); } catch (e) { return; }
    // ?scale=5 → 5등급제(2028~) 모드로 시작 (?grade=1.5와 함께 쓸 수 있음)
    state.scale = sp.get("scale") === "5" ? 5 : 9;
    updateScaleUI();
    var sv = sp.get("score") || sp.get("grade");
    if (sv == null) return;
    var v = parseFloat(sv);
    if (!isFinite(v) || v < 1 || v > scaleMax()) return;
    state.grade = v;
    scoreEl.value = String(Math.round(v * 100) / 100);
    setRangeSilent(v);
  }
  function syncUrl() {
    if (!window.history || !history.replaceState) return;
    try {
      var sp = new URLSearchParams(location.search);
      if (state.q.trim()) sp.set("q", state.q.trim()); else sp.delete("q");
      if (state.focusUid) sp.set("u", state.focusUid); else sp.delete("u");
      if (state.scale === 5) {
        sp.set("scale", "5");
        if (state.grade != null) sp.set("grade", String(state.grade)); else sp.delete("grade");
      } else {
        sp.delete("scale");
      }
      var qs = sp.toString();
      history.replaceState(null, "", location.pathname + (qs ? "?" + qs : "") + location.hash);
    } catch (e) {}
  }

  // ── 테마 ── 공통 /theme.js(키 ipsihanip_theme)가 <head>에서 적용·클릭 처리한다.

  function clearFocus() {
    if (!state.focusUid) return;
    state.focusUid = null;
    var n = document.getElementById("uparam-note");
    if (n) n.remove();
  }
  // ── 대학별 정적 페이지(/u/{uid}.html)의 "내 점수로 계산하기" 버튼으로 들어오면
  //    그 대학만 검색·펌침해서 바로 보여준다 (?u=konkuk)
  function applyUParam() {
    var uid = null;
    try { uid = new URLSearchParams(location.search).get("u"); } catch (e) { return null; }
    if (!uid) return null;
    var u = null;
    for (var i = 0; i < state.items.length; i++) if (state.items[i].id === uid) { u = state.items[i]; break; }
    if (!u) return null;
    state.focusUid = u.id;
    state.q = "";
    qEl.value = "";
    if (clearEl) clearEl.classList.remove("show");
    state.type = "전체"; state.region = "전체"; state.band = "전체";
    state.cat = "전체"; state.vband = "전체"; state.sort = "추천순";
    ["type", "region", "band", "cat", "vband", "sort"].forEach(function (a) {
      Array.prototype.forEach.call(document.querySelectorAll(".chip[data-" + a + "]"), function (c) {
        c.setAttribute("aria-pressed", String(c.dataset[a] === state[a]));
      });
    });
    state.open[u.id] = true;
    var old = document.getElementById("uparam-note");
    if (old) old.remove();
    var note = document.createElement("div");
    note.id = "uparam-note";
    note.className = "uparam-note";
    note.innerHTML = '🔎 <b>' + esc(u.name) + '</b> 카드로 바로 이동했어요. 학과 목록은 카드 안에서 펼쳐 볼 수 있어요.' +
      '<button type="button" id="uparam-clear">전체 ' + state.items.length + '개 대학 보기</button>';
    var countRow = countEl.closest(".count-row") || countEl;
    countRow.parentNode.insertBefore(note, countRow);
    note.querySelector("#uparam-clear").addEventListener("click", function () {
      qEl.value = ""; state.q = ""; clearEl.classList.remove("show");
      state.open = {};
      state.focusUid = null;
      note.remove();
      render(); syncUrl();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
    return uid;
  }
  function scrollToUParam(uid) {
    if (!uid) return;
    var art = document.getElementById("uparam-note") || document.querySelector('article.card[data-uid="' + uid + '"]');
    if (!art) return;
    var hd = document.querySelector("header.top");
    var ct = document.querySelector(".controls");
    var off = (hd ? hd.offsetHeight : 0) + (ct ? ct.offsetHeight : 0) + 8;
    window.scrollTo({ top: art.getBoundingClientRect().top + window.pageYOffset - off, behavior: "auto" });
  }

  Promise.all([
    fetch("data/universities.json", { cache: "no-cache" }).then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); }),
    fetch("data/cutoffs.json", { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : { universities: {} }; }).catch(function () { return { universities: {} }; }),
    fetch("data/suneung.json", { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; }),
    fetch("data/depts.json", { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; })
  ]).then(function (res) {
    var data = res[0], cuts = res[1], sunj = res[2];
    DEPTS = (res[3] && res[3].universities) || {};
    deptQCache = { q: null, v: "" };
    if (res[3] && res[3].cats) DEPT_CATS = res[3].cats;
    state.items = (data.universities || []).slice();
    state.cuts = (cuts && cuts.universities) || {};
    state.sunj = sunj || {};
    buildSearchItems();
    state.ready = true;
    document.getElementById("stat-count").textContent = state.items.length;
    if (data.updated) {
      var d = String(data.updated).split("-");
      document.getElementById("stat-updated").textContent =
        d.length === 3 ? d[0] + "." + Number(d[1]) + "." + Number(d[2]) : data.updated;
    }
    applyScoreParam();
    updateScoreUI();
    var qParam = applyQParam();
    var uidParam = applyUParam();
    render();
    if (qParam) {
      var stEl = document.getElementById("search-top");
      if (stEl && stEl.scrollIntoView) stEl.scrollIntoView({ block: "start" });
    } else {
      scrollToUParam(uidParam);
    }
  }).catch(function () {
    listEl.innerHTML = '<div class="empty"><b>목록을 불러오지 못했어요</b>' +
      "잠시 후 새로고침해 주세요. 계속 안 되면 수시한입 채널에 알려 주세요.</div>";
  });

  // ── 맨 위로 버튼(긴 목록 접근성) ──
  var toTop = document.createElement("button");
  toTop.type = "button";
  toTop.className = "to-top";
  toTop.setAttribute("aria-label", "페이지 맨 위로");
  toTop.textContent = "↑ 맨 위로";
  document.body.appendChild(toTop);
  var reduceMotion = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  toTop.addEventListener("click", function () {
    window.scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" });
  });
  var topShown = false;
  window.addEventListener("scroll", function () {
    var on = (window.pageYOffset || document.documentElement.scrollTop || 0) > 700;
    if (on !== topShown) { topShown = on; toTop.classList.toggle("show", on); }
  }, { passive: true });
})();
