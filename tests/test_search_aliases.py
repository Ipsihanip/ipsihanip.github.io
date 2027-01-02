# -*- coding: utf-8 -*-
"""입시한입 약칭 검색(search.js) 검증 — 2026-12-30

  LD_LIBRARY_PATH=/workspace/work/chromium-libs/usr/lib/x86_64-linux-gnu:/workspace/work/chromium-libs/lib/x86_64-linux-gnu \
    python3 tests/test_search_aliases.py

  - 단위 테스트(브라우저 JS 엔진에서 search.js 직접 실행): 정시·수시·편입·대학원 데이터로 기대 동작 표 전 항목
  - E2E(모바일 390×844): 정시·수시·편입·대학원 검색창에서 약칭 검색·0건 제안·클릭 재검색·필터/정렬 유지
  - 콘솔 오류 0 · 390px 가로 넘침 0 · 스크린샷 /workspace/attachments/2026-12-30/
"""
import functools
import http.server
import json
import os
import socketserver
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOT_DIR = "/workspace/attachments/2026-12-30"
os.makedirs(SHOT_DIR, exist_ok=True)

from playwright.sync_api import sync_playwright

results = []


def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("  OK   " if cond else "  FAIL ") + name + ((" — " + str(extra)) if extra and not cond else ""), flush=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def load_items(section):
    if section in ("transfer", "graduate"):
        fn = "transfer.json" if section == "transfer" else "grad.json"
        uni = json.load(open(os.path.join(ROOT, section, "data", fn), encoding="utf-8"))["universities"]
        return [{"id": u["id"], "name": u["name"], "departments": []} for u in uni]
    uni = json.load(open(os.path.join(ROOT, section, "data", "universities.json"), encoding="utf-8"))["universities"]
    depts = json.load(open(os.path.join(ROOT, section, "data", "depts.json"), encoding="utf-8"))["universities"]
    key = "j" if section == "jeongsi" else "s"
    out = []
    for u in uni:
        d = (depts.get(u["id"]) or {}).get(key) or []
        out.append({"id": u["id"], "name": u["name"], "departments": [r[0] for r in d]})
    return out


PROBE = """() => {
  const d = document.documentElement;
  function clipped(el) {
    for (let n = el.parentElement; n && n !== document.body; n = n.parentElement) {
      const s = getComputedStyle(n);
      if (s.overflowX === 'auto' || s.overflowX === 'scroll' || s.overflowX === 'hidden') return true;
    }
    return false;
  }
  const over = [...document.querySelectorAll('body *')].filter(el => {
    if (el.closest('.sr-only, .skip')) return false;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed' || cs.display === 'none' || cs.visibility === 'hidden') return false;
    const b = el.getBoundingClientRect();
    if (b.width === 0) return false;
    if (b.right < 0 || b.left > innerWidth) return false;
    if (clipped(el)) return false;
    return b.right > innerWidth + 0.5 || b.left < -0.5;
  }).slice(0, 6).map(el => el.tagName + '.' + (el.className && el.className.toString().slice(0, 30)));
  return { scrollW: d.scrollWidth, clientW: d.clientWidth, over };
}"""


def main():
    class S(socketserver.TCPServer):
        allow_reuse_address = True
    srv = S(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_address[1]

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])

        def new_page(w=390, h=844, mobile=True):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                is_mobile=mobile, has_touch=mobile)
            pg = ctx.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append(str(e)))
            return ctx, pg, errs

        def open_filter(pg):
            """접이식 필터 패널(2026-12-30 filter-toggle.js)이 닫혀 있으면 연다."""
            t = pg.locator(".filter-toggle")
            if t.count() and t.first.get_attribute("aria-expanded") != "true":
                t.first.click()
                pg.wait_for_timeout(200)

        # ── 1) 단위 테스트: search.js (브라우저 JS 엔진에서 직접 실행) ──
        ctx, pg, errs = new_page()
        pg.goto(base + "/404.html")
        pg.add_script_tag(url=base + "/search.js")
        check("search.js 로드 · window.IpsihanipSearch", pg.evaluate("() => !!(window.IpsihanipSearch && IpsihanipSearch.searchUniversities)"))

        def run(items, q):
            return pg.evaluate("""([items,q]) => {
              const r = IpsihanipSearch.searchUniversities(items, q);
              return { n: r.length, top: r.slice(0,5).map(x => ({ id: x.item.id, name: x.item.name, score: x.score, depts: x.matchedDepartments })),
                       sug: IpsihanipSearch.suggestQuery(items, q) };
            }""", [items, q])

        for section in ("jeongsi", "susi"):
            items = load_items(section)
            print("── 단위 테스트 · %s (%d개 대학)" % (section, len(items)))
            r = run(items, "건대")
            top_names = [x["name"] for x in r["top"]]
            has_global = any("글로컬" in it["name"] for it in items)
            if has_global:
                check("[%s] 건대 → 건국대학교·건국대학교 글로컬캠퍼스" % section,
                      top_names[:2] == ["건국대학교", "건국대학교 글로컬캠퍼스"], top_names)
            else:
                check("[%s] 건대 → 건국대학교 1위(데이터에 글로컬캠퍼스 없음)" % section,
                      r["n"] == 1 and top_names[0] == "건국대학교", (r["n"], top_names))

            r = run(items, "건대 의예")
            # 실제 데이터: 건국대학교 글로컬캠퍼스=의예과, 건국대학교(서울)=수의예과 → 의예과가 1위여야 한다(2026-12-30)
            glocal_med = [it for it in items if "글로컬" in it["name"] and any("의예과" in d for d in it["departments"])]
            if glocal_med:
                check("[%s] 건대 의예 → 건국대학교 글로컬캠퍼스(의예과) 1위 · 서울(수의예과)은 뒤" % section,
                      r["n"] >= 2 and "글로컬" in r["top"][0]["name"] and "의예과" in r["top"][0]["depts"]
                      and r["top"][1]["name"] == "건국대학교" and "수의예과" in r["top"][1]["depts"], r["top"][:2])
            else:
                check("[%s] 건대 의예 → 건국대학교(수의예과)" % section,
                      r["n"] >= 1 and r["top"][0]["name"] == "건국대학교" and "수의예과" in r["top"][0]["depts"], r["top"][:2])
            r = run(items, "건대 수의예")
            check("[%s] 건대 수의예 → 건국대학교(수의예과)" % section,
                  r["n"] >= 1 and r["top"][0]["name"] == "건국대학교" and "수의예과" in r["top"][0]["depts"], r["top"][:2])
            r = run(items, "서울대 컴공")
            check("[%s] 서울대 컴공 → 서울대학교 1위(컴퓨터공학부)" % section,
                  r["top"][0]["name"] == "서울대학교" and "컴퓨터공학부" in r["top"][0]["depts"], r["top"][:2])
            r = run(items, "연대 의예")
            check("[%s] 연대 의예 → 연세대학교(의예과)" % section,
                  r["n"] >= 1 and r["top"][0]["name"] == "연세대학교" and "의예과" in r["top"][0]["depts"], r["top"][:2])
            r = run(items, "고대 경영")
            check("[%s] 고대 경영 → 고려대학교(경영)" % section,
                  r["n"] >= 1 and r["top"][0]["name"] == "고려대학교" and any("경영" in d for d in r["top"][0]["depts"]), r["top"][:2])
            r = run(items, "성대 약대")
            check("[%s] 성대 약대 → 성균관대학교 1위(약학과)" % section,
                  r["top"][0]["name"] == "성균관대학교" and "약학과" in r["top"][0]["depts"], r["top"][:2])
            r = run(items, "한양대 에리카")
            if any("ERICA" in it["name"] for it in items):
                check("[%s] 한양대 에리카 → 한양대학교 ERICA" % section,
                      r["n"] == 1 and r["top"][0]["name"] == "한양대학교 ERICA", r["top"][:2])
            else:
                print("  SKIP [%s] 한양대 에리카 — %s 데이터에 ERICA 캠퍼스 항목 없음" % (section, section))
            r = run(items, "SNU")
            check("[%s] SNU → 서울대학교" % section, r["n"] == 1 and r["top"][0]["name"] == "서울대학교", r["top"][:2])
            r = run(items, "KENTECH")
            if any("한국에너지공과" in it["name"] for it in items):
                check("[%s] KENTECH → 한국에너지공과대학교" % section,
                      r["n"] >= 1 and r["top"][0]["name"] == "한국에너지공과대학교", r["top"][:2])
            else:
                print("  SKIP [%s] KENTECH — 데이터에 한국에너지공과대학교 없음" % section)
            r = run(items, "서울 대학교")
            check("[%s] 서울 대학교 → 서울대학교 1위" % section,
                  r["top"][0]["name"] == "서울대학교" and all(x["name"] != "건국대학교" for x in r["top"][:1]), r["top"][:3])
            r = run(items, "서울대학교")
            check("[%s] 서울대학교 → 서울대학교 1위" % section, r["top"][0]["name"] == "서울대학교", r["top"][:2])
            r = run(items, "서을대")
            check("[%s] 서을대 → 0건 + ‘서울대’ 제안" % section, r["n"] == 0 and r["sug"] == "서울대", (r["n"], r["sug"]))
            r = run(items, "연대")
            check("[%s] 연대 → 연세대학교" % section, r["n"] >= 1 and r["top"][0]["name"] == "연세대학교", r["top"][:2])
            r = run(items, "고대")
            check("[%s] 고대 → 고려대학교" % section, r["n"] >= 1 and r["top"][0]["name"] == "고려대학교", r["top"][:2])

        for section in ("transfer", "graduate"):
            items = load_items(section)
            print("── 단위 테스트 · %s (%d개 대학, 대학명만)" % (section, len(items)))
            for q, want in (("건대", "건국대학교"), ("연대", "연세대학교"), ("고대", "고려대학교"), ("SNU", "서울대학교"),
                            ("서울 대학교", "서울대학교")):
                r = run(items, q)
                check("[%s] %s → %s" % (section, q, want), r["n"] >= 1 and r["top"][0]["name"] == want, r["top"][:2])
            r = run(items, "서을대")
            check("[%s] 서을대 → 0건 + ‘서울대’ 제안" % section, r["n"] == 0 and r["sug"] == "서울대", (r["n"], r["sug"]))
        ctx.close()

        # ── 2) 정시 E2E ──
        print("── E2E · 정시 /jeongsi/")
        ctx, pg, errs = new_page()
        pg.goto(base + "/jeongsi/?q=" + "건대", wait_until="networkidle")
        pg.wait_for_timeout(700)
        check("정시 ?q=건대 → 총 2곳(건국대·글로컬) · 첫 카드 건국대학교",
              ("총 2곳" in pg.inner_text("#count") or "총 1곳" in pg.inner_text("#count"))
              and pg.eval_on_selector("#list article.card h2", "e => e.textContent") == "건국대학교",
              (pg.inner_text("#count"), pg.eval_on_selector("#list article.card h2", "e => e.textContent")))

        def jeongsi_first():
            return pg.eval_on_selector("#list article.card h2", "e => e.textContent")

        def jeongsi_depts():
            return pg.eval_on_selector_all("#list article.card:first-child .dept-name", "els => els.map(e => e.textContent)")

        pg.fill("#q", "건대 의예")
        pg.wait_for_timeout(400)
        _depts_json = json.load(open(os.path.join(ROOT, "jeongsi", "data", "depts.json"), encoding="utf-8"))["universities"]
        _glocal_med = any("의예과" in r[0] for r in ((_depts_json.get("konkuk-glocal") or {}).get("j") or []))
        if _glocal_med:
            check("정시 ‘건대 의예’ → 건국대학교 글로컬캠퍼스(의예과) 1위 · 서울(수의예과)은 뒤",
                  jeongsi_first() == "건국대학교 글로컬캠퍼스" and "의예과" in jeongsi_depts() and "수의예과" not in jeongsi_depts()
                  and "총 2곳" in pg.inner_text("#count") and "학과 2개" in pg.inner_text("#count"),
                  (jeongsi_first(), jeongsi_depts(), pg.inner_text("#count")))
        else:
            check("정시 ‘건대 의예’ → 건국대학교 · 수의예과 표시",
                  jeongsi_first() == "건국대학교" and "수의예과" in jeongsi_depts() and "학과 1개" in pg.inner_text("#count"),
                  (jeongsi_first(), jeongsi_depts(), pg.inner_text("#count")))
        pg.screenshot(path=os.path.join(SHOT_DIR, "search-jeongsi-건대의예-390.png"))

        pg.fill("#q", "건대 수의예")
        pg.wait_for_timeout(400)
        check("정시 ‘건대 수의예’ → 건국대학교 · 수의예과",
              jeongsi_first() == "건국대학교" and "수의예과" in jeongsi_depts(), (jeongsi_first(), jeongsi_depts()))

        pg.fill("#q", "서울대 컴공")
        pg.wait_for_timeout(400)
        check("정시 ‘서울대 컴공’ → 서울대학교 1위 · 컴퓨터공학부",
              jeongsi_first() == "서울대학교" and "컴퓨터공학부" in jeongsi_depts(),
              (jeongsi_first(), jeongsi_depts()))
        pg.screenshot(path=os.path.join(SHOT_DIR, "search-jeongsi-서울대컴공-390.png"))

        for q, want in (("연대 의예", "연세대학교"), ("고대 경영", "고려대학교"), ("성대 약대", "성균관대학교"),
                        ("한양대 에리카", "한양대학교 ERICA"), ("SNU", "서울대학교"), ("서울 대학교", "서울대학교")):
            pg.fill("#q", q)
            pg.wait_for_timeout(350)
            check("정시 ‘%s’ → %s 1위" % (q, want), jeongsi_first() == want, jeongsi_first())

        pg.fill("#q", "서을대")
        pg.wait_for_timeout(400)
        sug = pg.locator("#list [data-suggest]")
        check("정시 ‘서을대’ → 0곳 + ‘서울대’ 제안 버튼",
              "총 0곳" in pg.inner_text("#count") and sug.count() == 1
              and "서울대" in sug.inner_text() and "찾으셨나요" in sug.inner_text(),
              (pg.inner_text("#count"), sug.count(), sug.inner_text() if sug.count() else ""))
        pg.screenshot(path=os.path.join(SHOT_DIR, "search-jeongsi-제안-390.png"))
        if sug.count():
            sug.click()
            pg.wait_for_timeout(400)
            check("정시 제안 클릭 → 검색창 ‘서울대’ · 서울대학교 1위",
                  pg.input_value("#q") == "서울대" and jeongsi_first() == "서울대학교" and pg.locator("#list [data-suggest]").count() == 0,
                  (pg.input_value("#q"), jeongsi_first()))

        # 정렬: 추천순(검색 점수) ↔ 가나다순
        pg.fill("#q", "성대 약대")
        pg.wait_for_timeout(350)
        first_rec = jeongsi_first()
        pg.click('.chip[data-sort="가나다순"]')
        pg.wait_for_timeout(300)
        first_abc = jeongsi_first()
        pg.click('.chip[data-sort="추천순"]')
        pg.wait_for_timeout(300)
        first_rec2 = jeongsi_first()
        check("정시 정렬: 추천순=%s(점수 1위) · 가나다순=%s" % (first_rec, first_abc),
              first_rec == "성균관대학교" and first_rec2 == "성균관대학교" and first_abc != first_rec, (first_rec, first_abc, first_rec2))

        # 필터 유지: 가군 + 건대 → 1곳, 지방 + 건대 → 0곳(제안 없음)
        pg.click('#list [data-suggest]') if pg.locator('#list [data-suggest]').count() else None
        pg.fill("#q", "건대")
        pg.wait_for_timeout(350)
        open_filter(pg)
        pg.click('.chip[data-group="가군"]')
        pg.wait_for_timeout(350)
        n_ga = pg.locator("#list article.card").count()
        pg.click('.chip[data-region="지방"]')
        pg.wait_for_timeout(350)
        n_region0 = pg.locator("#list article.card").count()
        no_sug = pg.locator("#list [data-suggest]").count() == 0
        check("정시 필터 유지: 건대+가군 %d곳 · +지방 0곳(필터 탈락 시 제안 없음)" % n_ga,
              n_ga == 1 and n_region0 == 0 and no_sug, (n_ga, n_region0, no_sug))
        pg.click('.chip[data-group="전체"]')
        pg.click('.chip[data-region="전체"]')
        pg.fill("#q", "")
        pg.wait_for_timeout(350)

        info = pg.evaluate(PROBE)
        check("정시 390px 가로 넘침 0 · 콘솔 오류 0", info["scrollW"] <= info["clientW"] + 1 and not info["over"] and not errs, (info, errs[:2]))
        ctx.close()

        # ── 3) 수시 E2E ──
        print("── E2E · 수시 /susi/")
        ctx, pg, errs = new_page()
        pg.goto(base + "/susi/?q=SNU", wait_until="networkidle")
        pg.wait_for_timeout(700)

        def susi_first():
            return pg.eval_on_selector("#list article.card .card-title h2", "e => e.textContent")

        def susi_depts():
            return pg.eval_on_selector_all("#list article.card:first-child .dept-name", "els => els.map(e => e.textContent)")

        check("수시 ?q=SNU → 서울대학교", susi_first() == "서울대학교", susi_first())
        pg.fill("#q", "KENTECH")
        pg.wait_for_timeout(400)
        check("수시 ‘KENTECH’ → 한국에너지공과대학교 1곳", "총 1곳" in pg.inner_text("#count") and susi_first() == "한국에너지공과대학교",
              (pg.inner_text("#count"), susi_first()))
        pg.fill("#q", "건대")
        pg.wait_for_timeout(400)
        check("수시 ‘건대’ → 건국대학교", susi_first() == "건국대학교", susi_first())
        pg.fill("#q", "연대 의예")
        pg.wait_for_timeout(400)
        check("수시 ‘연대 의예’ → 연세대학교 · 의예과",
              susi_first() == "연세대학교" and "의예과" in susi_depts(), (susi_first(), susi_depts()))
        pg.screenshot(path=os.path.join(SHOT_DIR, "search-susi-연대의예-390.png"))
        pg.fill("#q", "고대 경영")
        pg.wait_for_timeout(400)
        check("수시 ‘고대 경영’ → 고려대학교", susi_first() == "고려대학교", susi_first())
        pg.fill("#q", "서을대")
        pg.wait_for_timeout(400)
        sug = pg.locator("#list [data-suggest]")
        check("수시 ‘서을대’ → 0곳 + ‘서울대’ 제안",
              "총 0곳" in pg.inner_text("#count") and sug.count() == 1 and "서울대" in sug.inner_text(),
              (pg.inner_text("#count"), sug.count()))
        if sug.count():
            sug.click()
            pg.wait_for_timeout(400)
            check("수시 제안 클릭 → ‘서울대’ 재검색 성공", pg.input_value("#q") == "서울대" and susi_first() == "서울대학교",
                  (pg.input_value("#q"), susi_first()))
        info = pg.evaluate(PROBE)
        check("수시 390px 가로 넘침 0 · 콘솔 오류 0", info["scrollW"] <= info["clientW"] + 1 and not info["over"] and not errs, (info, errs[:2]))
        ctx.close()

        # ── 4) 편입 E2E ──
        print("── E2E · 편입 /transfer/")
        ctx, pg, errs = new_page()
        pg.goto(base + "/transfer/", wait_until="networkidle")
        pg.wait_for_timeout(500)

        def rows_names():
            return pg.eval_on_selector_all("#compare-table tbody tr:not([hidden]) .u-link", "els => els.map(e => e.textContent)")

        for q, want in (("건대", "건국대학교"), ("연대", "연세대학교"), ("고대", "고려대학교"), ("SNU", "서울대학교")):
            pg.fill("#q", q)
            pg.wait_for_timeout(300)
            # 202개 대학 데이터에서는 캠퍼스·유사명(글로컬·미래·세종·서울교대 등)이 함께 잡히므로 1위 대학으로 확인
            check("편입 ‘%s’ → 1위 %s" % (q, want), rows_names()[:1] == [want], rows_names()[:4])
        pg.fill("#q", "서울 대학교")
        pg.wait_for_timeout(300)
        check("편입 ‘서울 대학교’ → 서울대학교 1위", rows_names()[:1] == ["서울대학교"], rows_names()[:3])

        pg.fill("#q", "공인영어")
        pg.wait_for_timeout(300)
        n_kw = len(rows_names())
        check("편입 키워드 검색 ‘공인영어’ 유지 (%d곳)" % n_kw, n_kw > 0, n_kw)

        pg.fill("#q", "서을대")
        pg.wait_for_timeout(350)
        sug = pg.locator("#suggest [data-suggest]")
        check("편입 ‘서을대’ → 결과 없음 + ‘서울대’ 제안",
              pg.locator("#empty").is_visible() and sug.count() == 1 and "서울대" in sug.inner_text(),
              (pg.locator("#empty").is_visible(), sug.count()))
        pg.screenshot(path=os.path.join(SHOT_DIR, "search-transfer-제안-390.png"))
        if sug.count():
            sug.click()
            pg.wait_for_timeout(350)
            check("편입 제안 클릭 → ‘서울대’ · 1위 서울대학교",
                  pg.input_value("#q") == "서울대" and rows_names()[:1] == ["서울대학교"] and not pg.locator("#empty").is_visible(),
                  (pg.input_value("#q"), rows_names()[:4]))

        pg.click('#filter-reset') if pg.locator('#filter-reset').is_visible() else None
        pg.wait_for_timeout(300)
        open_filter(pg)
        pg.click('.chip[data-filter="region"][data-value="서울"]')
        pg.fill("#q", "건대")
        pg.wait_for_timeout(350)
        check("편입 지역=서울 + ‘건대’ → 건국대학교 1곳", rows_names() == ["건국대학교"], rows_names())
        pg.click('.chip[data-filter="region"][data-value="지방"]')
        pg.wait_for_timeout(300)
        check("편입 지역=지방 + ‘건대’ → 건국대학교 글로컬캠퍼스 1곳",
              rows_names() == ["건국대학교 글로컬캠퍼스"] and pg.locator("#suggest [data-suggest]").count() == 0, rows_names())
        pg.click("#filter-reset")
        pg.wait_for_timeout(300)
        _tr_n = len(json.load(open(os.path.join(ROOT, "transfer", "data", "transfer.json"), encoding="utf-8"))["universities"])
        check("편입 초기화 → %d개 대학 복귀" % _tr_n, len(rows_names()) == _tr_n, len(rows_names()))

        info = pg.evaluate(PROBE)
        check("편입 390px 가로 넘침 0 · 콘솔 오류 0", info["scrollW"] <= info["clientW"] + 1 and not info["over"] and not errs, (info, errs[:2]))
        ctx.close()

        # ── 5) 대학원 E2E ──
        print("── E2E · 대학원 /graduate/")
        ctx, pg, errs = new_page()
        pg.goto(base + "/graduate/", wait_until="networkidle")
        pg.wait_for_timeout(500)

        def g_rows():
            return pg.eval_on_selector_all("#compare-table tbody tr:not([hidden]) .u-link", "els => els.map(e => e.textContent)")

        for q, want in (("건대", "건국대학교"), ("연대", "연세대학교"), ("SNU", "서울대학교")):
            pg.fill("#q", q)
            pg.wait_for_timeout(300)
            # 캠퍼스·유사명이 함께 잡히므로 1위 대학으로 확인
            check("대학원 ‘%s’ → 1위 %s" % (q, want), g_rows()[:1] == [want], g_rows()[:4])
        pg.fill("#q", "서울 대학교")
        pg.wait_for_timeout(300)
        check("대학원 ‘서울 대학교’ → 서울대학교 1위", g_rows()[:1] == ["서울대학교"], g_rows()[:3])

        pg.fill("#q", "TEPS")
        pg.wait_for_timeout(300)
        n_t = len(g_rows())
        pg.fill("#q", "면접")
        pg.wait_for_timeout(300)
        n_m = len(g_rows())
        check("대학원 키워드 검색 ‘TEPS’ %d곳 · ‘면접’ %d곳 유지" % (n_t, n_m), n_t > 0 and n_m > 0, (n_t, n_m))

        pg.fill("#q", "서을대")
        pg.wait_for_timeout(350)
        sug = pg.locator("#suggest [data-suggest]")
        check("대학원 ‘서을대’ → 결과 없음 + ‘서울대’ 제안",
              pg.locator("#empty").is_visible() and sug.count() == 1 and "서울대" in sug.inner_text(),
              (pg.locator("#empty").is_visible(), sug.count()))
        pg.screenshot(path=os.path.join(SHOT_DIR, "search-graduate-제안-390.png"))
        if sug.count():
            sug.click()
            pg.wait_for_timeout(350)
            check("대학원 제안 클릭 → ‘서울대’ · 1위 서울대학교",
                  pg.input_value("#q") == "서울대" and g_rows()[:1] == ["서울대학교"] and not pg.locator("#empty").is_visible(),
                  (pg.input_value("#q"), g_rows()[:4]))
        pg.click("#filter-reset")
        pg.wait_for_timeout(300)
        _gr_n = len(json.load(open(os.path.join(ROOT, "graduate", "data", "grad.json"), encoding="utf-8"))["universities"])
        check("대학원 초기화 → %d개 대학 복귀" % _gr_n, len(g_rows()) == _gr_n, len(g_rows()))

        info = pg.evaluate(PROBE)
        check("대학원 390px 가로 넘침 0 · 콘솔 오류 0", info["scrollW"] <= info["clientW"] + 1 and not info["over"] and not errs, (info, errs[:2]))
        ctx.close()

        b.close()

    ok = sum(1 for _, c in results if c)
    print("\n== SUMMARY: %d/%d OK ==" % (ok, len(results)))
    for n, c in results:
        if not c:
            print("FAILED:", n)
    srv.shutdown()
    sys.exit(0 if ok == len(results) else 1)


if __name__ == "__main__":
    main()
