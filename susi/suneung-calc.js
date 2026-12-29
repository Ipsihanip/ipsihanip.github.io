/* 수시한입 — 수능최저 조합 계산기 (정적 페이지용)
 * 기존 수시한입 메인(app.js)의 수능최저 판정 규칙(bestCombo / topN / flags)을 그대로 옮겨 왔습니다.
 * 데이터: data/suneung.json (대학별 전형 유형[교과·종합·논술·실기] → criteria[])
 *   criterion = { kind:"sum"|"topN", count, limit, label, flags?:{math:"require"|"korormath", hanguksa:N} }
 */
(function () {
  var KINDS = ["교과", "종합", "논술", "실기"];

  function seAreas(v) {
    var out = [];
    if (v.kor != null) out.push({ k: "국", v: v.kor });
    if (v.mat != null) out.push({ k: "수", v: v.mat });
    if (v.eng != null) out.push({ k: "영", v: v.eng });
    var t = null;
    if (v.t1 != null && v.t2 != null) t = Math.min(v.t1, v.t2);
    else if (v.t1 != null) t = v.t1;
    else if (v.t2 != null) t = v.t2;
    if (t != null) out.push({ k: "탐", v: t });
    return out;
  }

  function hasFlag(picks, flags) {
    if (!flags) return true;
    function has(k) { return picks.some(function (p) { return p.k === k; }); }
    if (flags.math === "require" && !has("수")) return false;
    if (flags.math === "korormath" && !has("국") && !has("수")) return false;
    return true;
  }

  /* n개 영역 최고 등급합 (수학 필수 / 국·수 중 1개 포함 조건 반영) — app.js 와 동일한 규칙 */
  function bestCombo(areas, n, flags) {
    if (areas.length < n) return null;
    var best = null, pick = [];
    function rec(start) {
      if (pick.length === n) {
        if (!hasFlag(pick, flags)) return;
        var sum = 0;
        pick.forEach(function (p) { sum += p.v; });
        if (!best || sum < best.sum) best = { sum: sum, picks: pick.slice() };
        return;
      }
      for (var i = start; i < areas.length; i++) { pick.push(areas[i]); rec(i + 1); pick.pop(); }
    }
    rec(0);
    return best;
  }

  function critText(c) {
    var lab = c.label ? "(" + c.label + ")" : "";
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

  function comboText(combo) {
    if (!combo || !combo.length) return "";
    return " (" + combo.map(function (p) { return p.k + " " + p.v; }).join("·") + ")";
  }

  /* 미충족일 때: 이 조합에서 총 gap등급을 올리려면 어느 과목을 몇 등급 올려야 하는지 */
  function advice(combo, gap) {
    if (!combo || gap <= 0) return "";
    var items = combo.slice().sort(function (a, b) { return b.v - a.v; });
    var left = gap, steps = [];
    items.forEach(function (it) {
      if (left <= 0) return;
      var can = it.v - 1;               // 1등급이 최고
      if (can <= 0) return;
      var take = Math.min(can, left);
      steps.push(it.k + " " + it.v + "→" + (it.v - take) + "등급");
      left -= take;
    });
    if (!steps.length) return "현재 입력한 영역의 등급으로는 최고 등급(1등급)이어도 부족합니다. 다른 영역을 포함하거나 기준이 낮은 전형을 확인하세요.";
    var txt = "올리면 충족: " + steps.join(", ");
    if (left > 0) txt += " (그래도 " + left + "등급 부족 — 다른 영역 포함 필요)";
    return txt;
  }

  /* 기준 하나를 내 등급표로 판정 */
  function evalCrit(c, areas) {
    if (c.kind === "topN") {
      if (!areas.length) return { s: "na" };
      var elig = areas.filter(function (a) { return a.v <= c.limit; });
      var f = c.flags || {}, reqK = null;
      if (f.math === "require") reqK = ["수"];
      else if (f.math === "korormath") reqK = ["국", "수"];
      var reqOk = !reqK || elig.some(function (a) { return reqK.indexOf(a.k) !== -1; });
      if (elig.length >= c.count && reqOk) return { s: "met", mine: c.limit + "등급 " + elig.length + "개", gap: elig.length - c.count };
      var need = Math.max(c.count - elig.length, reqOk ? 0 : 1);
      var cand = areas.filter(function (a) { return a.v > c.limit; })
        .sort(function (a, b) { return (a.v - c.limit) - (b.v - c.limit); }).slice(0, need);
      var adv = "올리면 충족: " + cand.map(function (a) { return a.k + " " + a.v + "→" + c.limit + "등급"; }).join(", ");
      if (reqK && !reqOk) adv += " (" + reqK.join("·") + " 중 1개 과목도 " + c.limit + "등급 이내로)";
      return { s: "miss", mine: c.limit + "등급 " + elig.length + "개", gap: need, needN: need, advice: adv };
    }
    if (c.kind !== "sum") return { s: "na" };
    var combo = bestCombo(areas, c.count, c.flags || {});
    if (!combo) return { s: "na", why: "subjects", need: c.count };
    var diff = combo.sum - c.limit;
    if (diff <= 0) return { s: "met", combo: combo.picks, sum: combo.sum, gap: diff };
    return { s: "miss", combo: combo.picks, sum: combo.sum, gap: diff,
      advice: advice(combo.picks, diff) };
  }

  /* 한 전형 유형(교과/종합/논술/실기)을 내 등급표로 판정 — app.js judge() 와 같은 우선순위 */
  function judgeKind(d, areas) {
    if (!d) return null;
    var crit = d.criteria || [];
    var gen = [], nar = [];
    crit.forEach(function (c) { (c.narrow ? nar : gen).push(c); });
    var hasNone = !!(d.none && d.none.length);
    var hasApplied = !!(d.applied && d.applied.length);
    if (!areas.length) {
      if (crit.length) return { s: "noinput" };
      if (hasNone) return { s: "none", d: d };
      if (hasApplied) return { s: "unknown", d: d };
      return { s: "nodata", d: d };
    }
    function run(list) {
      var met = [], miss = [], na = [];
      list.forEach(function (c) {
        var r = evalCrit(c, areas); r.c = c;
        if (r.s === "met") met.push(r); else if (r.s === "miss") miss.push(r); else na.push(r);
      });
      return { met: met, miss: miss, na: na };
    }
    if (gen.length) {
      var g = run(gen);
      if (g.met.length) return { s: "met", best: g.met[0], d: d };
      if (g.miss.length) {
        g.miss.sort(function (a, b) { return a.gap - b.gap; });
        return { s: "miss", closest: g.miss[0], d: d };
      }
      if (g.na.length) return { s: "unknown", d: d, naOnly: true };
    }
    if (nar.length) {
      var n = run(nar);
      if (hasNone) return { s: "none", d: d, narrowMet: n.met[0] || null, narrowMiss: n.miss.length ? n.miss.sort(function (a, b) { return a.gap - b.gap; })[0] : null };
      if (n.met.length) return { s: "met", best: n.met[0], d: d, narrowOnly: true };
      if (n.miss.length) return { s: "unknown", d: d, narrowMiss: n.miss.sort(function (a, b) { return a.gap - b.gap; })[0] };
    }
    if (hasNone) return { s: "none", d: d };
    if (hasApplied) return { s: "unknown", d: d };
    return { s: "nodata", d: d };
  }

  function metText(r) {
    var c = r.c;
    if (c.kind === "topN") return c.limit + "등급 " + r.mine.replace(c.limit + "등급 ", "") + " → " + critText(c) + " 충족";
    var s0 = c.count === 1 ? "내 1개 영역 " + r.sum + "등급" + comboText(r.combo) : "내 " + c.count + "합 " + r.sum + comboText(r.combo);
    return s0 + " → " + critText(c) + " 충족" + (r.gap < 0 ? " (" + Math.abs(r.gap) + "등급 여유)" : " (딱 맞음)") + critExtra(c);
  }
  function missText(r) {
    var c = r.c, head;
    if (c.kind === "topN") head = "내 " + r.mine + " → " + critText(c) + " 미충족 (" + r.needN + "개 영역 부족)";
    else head = "내 " + c.count + "합 " + r.sum + comboText(r.combo) + " → " + critText(c) + " 미충족 (" + r.gap + "등급 부족)";
    return head + (r.advice ? " · " + r.advice : "") + critExtra(c);
  }

  /* 페이지의 입력폼(국·수·영·탐1·탐2) → 등급표 */
  /* 등급 입력 읽기 — 1~9 범위 밖 입력은 조용히 버리지 않고 빨간 테두리 + 오류 문구(#se-err)로 알린다. */
  function readInputs(root) {
    var doc = (root && root.getElementById) ? root : document;
    var map = [["se-kor", "국어"], ["se-mat", "수학"], ["se-eng", "영어"], ["se-t1", "탐구1"], ["se-t2", "탐구2"]];
    var vals = { kor: null, mat: null, eng: null, t1: null, t2: null };
    var msgs = [];
    map.forEach(function (p) {
      var el = doc.querySelector("#" + p[0]);
      if (!el) return;
      var raw = String(el.value).trim();
      var bad = false;
      if (raw !== "") {
        var v = Number(raw);
        if (!isFinite(v) || v < 1 || v > 9 || Math.floor(v) !== v) {
          bad = true;
          msgs.push(p[1] + " 등급은 1~9 사이의 정수여야 합니다. 입력한 " + raw + "은(는) 계산에서 제외했습니다.");
        } else {
          vals[p[0].slice(3)] = v;
        }
      }
      if (bad) { el.classList.add("invalid"); el.setAttribute("aria-invalid", "true"); }
      else { el.classList.remove("invalid"); el.removeAttribute("aria-invalid"); }
    });
    var box = doc.getElementById("se-err");
    if (box) {
      box.hidden = !msgs.length;
      box.innerHTML = msgs.length ? "⚠️ " + esc(msgs.join(" ")) + " 범위 안의 값을 다시 입력해 주세요." : "";
    }
    return seAreas(vals);
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  window.HanipSuneung = {
    KINDS: KINDS, seAreas: seAreas, bestCombo: bestCombo, critText: critText, critExtra: critExtra,
    evalCrit: evalCrit, judgeKind: judgeKind, metText: metText, missText: missText,
    readInputs: readInputs, esc: esc, advice: advice
  };
})();
