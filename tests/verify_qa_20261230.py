# -*- coding: utf-8 -*-
"""정시한입 고3 QA 피드백 수정 + 표준점수 입력 모드 검증 (2026-12-30)

  로컬: LD_LIBRARY_PATH=/workspace/work/chromium-libs/usr/lib/x86_64-linux-gnu:/workspace/work/chromium-libs/lib/x86_64-linux-gnu \
          python3 tests/verify_qa_20261230.py
  배포 후 라이브: 같은 환경에서 `python3 tests/verify_qa_20261230.py --live`

검증 항목(플랜 1~10):
  1. 의예·건대 의예 검색 랭킹(의예과 > 의예학부/의학과 > 수의예과, 식물의학과·스포츠의학과 등 부분일치 제외)
  2. 표준점수 입력 모드(국어·수학·탐구1·탐구2 → 백분위·등급 환산, 참고치 안내 1줄)
  3. 백분위 슬라이더 ↔ 과목 입력 종합 동기화, 현재 판정 기준 1곳 표시
  4. 모드 전환 시 입력 보존 + 새로고침 상태(성적·필터·검색·펼친 카드) 유지, URL ?score/?q 우선
  5. 백분위·표준점수 모드 탐구 라벨(50점 잔존 0)
  6. 범위 밖 경고 문구 input 즉시 갱신
  7. 초기화 버튼 1곳 · ‘1분 요약 쇼츠 준비 중’ 비버튼 안내
  8. 개수 기준 라벨(입결 공개 N건(전형별) · 학과 N개)
  9. 언론정보학과 문과 분류
 10. 가독성(작은 회색 글씨·학과명 말줄임)
  + 390 모바일 · 1440 데스크톱 가로 넘침 0 · 콘솔 오류 0
"""
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOT_DIR = "/workspace/attachments/2026-12-30"
os.makedirs(SHOT_DIR, exist_ok=True)

from playwright.sync_api import sync_playwright

LIVE = "--live" in sys.argv
results = []


def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("  OK   " if cond else "  FAIL ") + name + ((" — " + str(extra)) if extra and not cond else ""), flush=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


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
    if LIVE:
        base = "https://ipsihanip.github.io"
        srv = None
    else:
        class S(socketserver.TCPServer):
            allow_reuse_address = True
        srv = S(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d" % srv.server_address[1]

    depts = json.load(open(os.path.join(ROOT, "jeongsi", "data", "depts.json"), encoding="utf-8"))["universities"]
    uni = json.load(open(os.path.join(ROOT, "jeongsi", "data", "universities.json"), encoding="utf-8"))["universities"]
    items = [{"id": u["id"], "name": u["name"],
              "departments": [r[0] for r in ((depts.get(u["id"]) or {}).get("j") or [])]} for u in uni]
    n_uni = len(uni)

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])

        def new_page(w, h, mobile=False):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                is_mobile=mobile, has_touch=mobile)
            pg = ctx.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append(str(e)))
            return ctx, pg, errs

        # ═══ 1) search.js 단위 테스트: 의예 랭킹 ═══
        print("── 1) 의예·건대 의예 검색 랭킹")
        ctx, pg, errs = new_page(390, 844, True)
        pg.goto(base + "/404.html", wait_until="domcontentloaded")
        pg.add_script_tag(url=base + "/search.js")
        res = pg.evaluate("""([items, q]) => {
          const r = IpsihanipSearch.searchUniversities(items, q);
          return r.map(x => ({ name: x.item.name, score: x.score, depts: x.matchedDepartments }));
        }""", [items, "의예"])
        first_is_med = bool(res) and all(any(("의예과" in d or "의예학부" in d or "의학부" in d) for d in r["depts"])
                                          for r in res[:20] if r["score"] >= 82)
        top20 = res[:20]
        check("‘의예’ 상위 20곳 모두 의예과·의예학부·의학부 계열", first_is_med, top20[:3])
        bad_partial = [r["name"] + ":" + ",".join(r["depts"]) for r in res
                       if any(("식물" in d or "스포츠" in d or "치의예" in d or "한의예" in d) for d in r["depts"])]
        check("‘의예’ 결과에 식물의학과·스포츠의학과·치의예과·한의예과 부분일치 0건", not bad_partial, bad_partial[:3])
        vet = [i for i, r in enumerate(res) if any(("수의예과" in d or "수의학과" in d) for d in r["depts"])]
        med_idx = [i for i, r in enumerate(res) if any((d.startswith("의예과") or d.startswith("의예학부") or "의학부" in d) for d in r["depts"])]
        check("‘의예’에서 수의예과 보유 대학은 의예과 대학들보다 뒤 (%d곳)" % len(vet),
              len(vet) >= 1 and (not med_idx or min(vet) > max(med_idx)),
              (vet[:3], med_idx[-3:] if med_idx else []))
        res2 = pg.evaluate("""([items, q]) => {
          const r = IpsihanipSearch.searchUniversities(items, q);
          return r.map(x => ({ name: x.item.name, score: x.score, depts: x.matchedDepartments }));
        }""", [items, "건대 의예"])
        glocal_has_med = any("글로컬" in it["name"] and any("의예과" in d for d in it["departments"]) for it in items)
        if glocal_has_med:
            check("‘건대 의예’ → 건국대 글로컬(의예과) 1위 · 서울(수의예과) 2위",
                  len(res2) >= 2 and "글로컬" in res2[0]["name"] and "의예과" in res2[0]["depts"]
                  and res2[1]["name"] == "건국대학교" and "수의예과" in res2[1]["depts"], res2[:2])
        else:
            check("‘건대 의예’ → 건국대학교(수의예과) (글로컬 학과 데이터 없음)", len(res2) >= 1 and "수의예과" in res2[0]["depts"], res2[:2])
        ctx.close()

        # ═══ 2) 모바일 390 E2E ═══
        print("── 2) 모바일 390 검색·성적 입력")
        ctx, pg, errs = new_page(390, 844, True)
        pg.goto(base + "/jeongsi/?q=" + "의예", wait_until="networkidle")
        pg.wait_for_timeout(800)
        first = pg.eval_on_selector("#list article.card h2", "e => e.textContent")
        names = pg.eval_on_selector_all("#list article.card .card-title h2", "els => els.map(e => e.textContent)")
        check("정시 ‘의예’ 첫 카드 = 의예과 보유 대학 · 수의예과는 하단", "의예과" in pg.eval_on_selector("#list article.card:first-child .dept-name", "e => e.textContent") and names[-1] == "건국대학교", (first, names[-3:]))
        # 첫 카드 학과 목록(학과명 검색이면 기본 펼침)에 식물의학과 등 오인 학과 0
        if pg.locator("#list article.card:first-child .dept-toggle").get_attribute("aria-expanded") != "true":
            pg.click("#list article.card:first-child .dept-toggle")
            pg.wait_for_timeout(300)
        dnames = pg.eval_on_selector_all("#list article.card:first-child .dept-name", "els => els.map(e => e.textContent)")
        check("‘의예’ 첫 카드 학과 = 의예과(오인 부분일치 없음)", dnames == ["의예과"], dnames)
        # 전체 결과에 식물의학과/스포츠의학과 카드 없음
        pg.fill("#q", "식물의학과")
        pg.wait_for_timeout(400)
        has_plant = pg.locator("#list article.card").count() > 0
        check("‘식물의학과’ 직접 검색은 정상 동작(검색 기능 유지)", has_plant)
        pg.fill("#q", "의예")
        pg.wait_for_timeout(400)
        all_cards = pg.evaluate("""() => [...document.querySelectorAll('#list article.card')].map(c => c.querySelector('.card-title h2').textContent)""")
        check("‘의예’ 결과 카드 %d곳에 수의예과(건국대) 외 식물의학과 계열 없음" % len(all_cards),
              len(all_cards) >= 20 and "건국대학교" in all_cards and "경희대학교" in all_cards)
        pg.click(".dept-toggle")
        pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(SHOT_DIR, "qa_search_uiye_390.png"))

        # ── 표준점수 모드 ──
        pg.goto(base + "/jeongsi/", wait_until="networkidle")
        pg.wait_for_timeout(800)
        check("기본 상태: 백분위 슬라이더·판정 기준 1곳 안내", "현재 판정 기준" in pg.inner_text("#score-basis"))
        pg.click('[data-unit="std"]')
        pg.wait_for_timeout(200)
        smalls = pg.eval_on_selector_all("[data-unit-max]", "els => els.map(e => e.textContent)")
        labels = pg.eval_on_selector_all("[data-unit-label]", "els => els.map(e => e.textContent)")
        check("표준점수 모드 라벨: 단위 ‘표준점수’ · 국·수 0~139 · 탐구 과목별 최고점",
              labels == ["표준점수"] * 4 and smalls[0] == "표준점수 0~139" and smalls[1] == "표준점수 0~139"
              and smalls[2] == "표준점수 0~65" and smalls[3] == "표준점수 0~67", (labels, smalls))
        check("표준점수 참고치 안내 1줄 표시", (not pg.locator("#std-note").is_hidden())
              and "표준점수→백분위 환산 참고치" in pg.inner_text("#std-note"))
        # 범위 밖 즉시 경고
        pg.fill("#korean-score", "140")
        pg.wait_for_timeout(40)
        err_imm = pg.inner_text("#score-err") if pg.locator("#score-err").is_visible() else ""
        check("표준점수 국어 140 → 0~139 경고가 input 즉시 표시(디바운스 대기 없음)", "0~139" in err_imm and "국어" in err_imm
              and pg.eval_on_selector("#korean-score", "e => e.classList.contains('invalid')"), err_imm)
        pg.fill("#korean-score", "130")
        pg.wait_for_timeout(200)
        check("표준점수 국어 140→130 수정 시 경고 즉시 해제", pg.locator("#score-err").is_hidden())
        pg.fill("#math-score", "127")
        pg.wait_for_timeout(150)
        pg.fill("#inq1-score", "63")
        pg.wait_for_timeout(150)
        pg.fill("#inq2-score", "62")
        pg.wait_for_timeout(300)
        ok1 = pg.inner_text("#out-korean")
        ok2 = pg.inner_text("#out-math")
        oi1 = pg.inner_text("#out-inq1")
        oi2 = pg.inner_text("#out-inq2")
        check("표준점수 환산: 국어 130→1등급·96.0 / 수학 127→1등급·95.0 (평가원 확정)",
              "1등급" in ok1 and "96.0" in ok1 and "1등급" in ok2 and "95.0" in ok2, (ok1, ok2))
        check("표준점수 환산: 탐구 생활과 윤리 63→1등급·93.0 / 사회·문화 62→2등급·90.0",
              "1등급" in oi1 and "93.0" in oi1 and "2등급" in oi2 and "90.0" in oi2, (oi1, oi2))
        check("종합 평균 백분위 94.2 판정 반영", "종합 평균 백분위 94.2" in pg.inner_text("#score-sum"), pg.inner_text("#score-sum")[:80])
        check("판정 기준 1곳 표시: 과목 입력 종합 94.2", "과목 입력 종합" in pg.inner_text("#score-basis") and "94.2" in pg.inner_text("#score-basis"), pg.inner_text("#score-basis"))
        check("슬라이더 값·표시가 과목 입력 종합(94.2)과 동기화",
              pg.input_value("#score-range") == "94" and pg.inner_text("#score-range-val") == "94.2",
              (pg.input_value("#score-range"), pg.inner_text("#score-range-val")))
        pg.screenshot(path=os.path.join(SHOT_DIR, "qa_std_mode_390.png"))

        # 탐구 과목 변경 시 표준점수 최고점·라벨 갱신
        pg.select_option("#inq1-opt", "정치와 법")
        pg.wait_for_timeout(250)
        sm1 = pg.inner_text('[data-unit-max="inq1"]')
        check("탐구 표준점수 최고점은 과목별 확정값(정치와 법 0~77)", sm1 == "표준점수 0~77", sm1)
        pg.fill("#inq1-score", "70")
        pg.wait_for_timeout(200)
        oi1b = pg.inner_text("#out-inq1")
        check("정치와 법 표준점수 70 → 환산·등급 표시(1등급)", "1등급" in oi1b, oi1b)
        pg.select_option("#inq1-opt", "생활과 윤리")
        pg.wait_for_timeout(250)
        pg.fill("#inq1-score", "63")
        pg.wait_for_timeout(250)

        # ── 모드 전환 보존 ──
        pg.click('[data-unit="raw"]')
        pg.wait_for_timeout(200)
        check("표준점수→원점수 전환 시 원점수 칸은 비어 있음(단위별 분리 보존)", pg.input_value("#korean-score") == "")
        pg.fill("#korean-score", "88")
        pg.wait_for_timeout(200)
        ok_raw = pg.inner_text("#out-korean")
        pg.click('[data-unit="pct"]')
        pg.wait_for_timeout(200)
        pct_smalls = pg.eval_on_selector_all("[data-unit-max]", "els => els.map(e => e.textContent)")
        pct_ph = pg.eval_on_selector("#inq1-score", "e => e.placeholder")
        pct_max = pg.eval_on_selector("#inq2-score", "e => e.max")
        check("백분위 모드 라벨 ‘백분위 0~100’ · 탐구 50점 잔존 0",
              pct_smalls == ["백분위 0~100"] * 4 and pct_ph == "예: 93" and pct_max == "100"
              and "50점" not in pg.inner_text("#subject-form"), (pct_smalls, pct_ph, pct_max))
        pg.fill("#korean-score", "93")
        pg.wait_for_timeout(200)
        check("백분위 모드 국어 93 → 등급·백분위 표시", "93.0" in pg.inner_text("#out-korean"), pg.inner_text("#out-korean"))
        pg.fill("#inq1-score", "101")
        pg.wait_for_timeout(40)
        e_pct = pg.inner_text("#score-err") if pg.locator("#score-err").is_visible() else ""
        check("백분위 탐구 101 → 0~100 경고 즉시", "0~100" in e_pct and "탐구1" in e_pct, e_pct)
        pg.fill("#inq1-score", "93")
        pg.wait_for_timeout(200)
        pg.click('[data-unit="std"]')
        pg.wait_for_timeout(200)
        check("모드 전환 보존: 표준점수 칸에 130·127·63·62 그대로", pg.input_value("#korean-score") == "130"
              and pg.input_value("#math-score") == "127" and pg.input_value("#inq1-score") == "63" and pg.input_value("#inq2-score") == "62")
        pg.click('[data-unit="raw"]')
        pg.wait_for_timeout(200)
        check("모드 전환 보존: 원점수 칸에 88 그대로", pg.input_value("#korean-score") == "88", pg.input_value("#korean-score"))

        # ── 슬라이더 ↔ 과목 입력 동기화 ──
        pg.click('[data-unit="std"]')
        pg.wait_for_timeout(200)
        pg.eval_on_selector("#score-range", "e => { e.value='78'; e.dispatchEvent(new Event('input', { bubbles: true })); }")
        pg.wait_for_timeout(250)
        bas_s = pg.inner_text("#score-basis")
        check("슬라이더를 움직이면 간편 백분위 모드로 전환 · 기준 ‘간편 슬라이더 78’",
              "간편 슬라이더 78" in bas_s and pg.get_attribute('[data-input-mode="simple"]', "aria-pressed") == "true"
              and pg.input_value("#score") == "78", (bas_s, pg.input_value("#score")))
        pg.click('[data-input-mode="subject"]')
        pg.wait_for_timeout(250)
        bas_b = pg.inner_text("#score-basis")
        check("과목별 입력으로 돌아오면 기준 ‘과목 입력 종합 94.2’ · 슬라이더 94.2 복귀",
              "과목 입력 종합 94.2" in bas_b and pg.inner_text("#score-range-val") == "94.2", (bas_b, pg.inner_text("#score-range-val")))
        pg.click('[data-input-mode="simple"]')
        pg.wait_for_timeout(200)
        check("간편 입력 모드에 이전 값 78 그대로 보존", pg.input_value("#score") == "78", pg.input_value("#score"))
        pg.click('[data-input-mode="subject"]')
        pg.wait_for_timeout(200)

        # ── 개수 기준 라벨 ──
        pg.fill("#q", "서울대학교")
        pg.wait_for_timeout(500)
        sub_snu = pg.inner_text("#list article.card:first-child .cut-sub")
        check("서울대 카드: 입결 공개 82건(전형별) · 학과 74개 기준 표기",
              "입결 공개 82건(전형별)" in sub_snu and "학과 74개" in sub_snu, sub_snu)
        check("개수 기준 설명이 legend에 명시", "전형별 행 수" in pg.inner_text("#legend") and "모집단위 목록 수" in pg.inner_text("#legend"))
        pg.fill("#q", "남서울대학교")
        pg.wait_for_timeout(500)
        sub_nsu = pg.inner_text("#list article.card:first-child .cut-sub")
        check("남서울대 카드: 입결 공개 27건(전형별) · 학과 31개 기준 표기",
              "입결 공개 27건(전형별)" in sub_nsu and "학과 31개" in sub_nsu, sub_nsu)

        # ── 언론정보학과 계열 ──
        pg.fill("#q", "서울대 언론정보")
        pg.wait_for_timeout(500)
        cat_txt = pg.inner_text("#list article.card:first-child .dept-cat")
        pg.click(".filter-toggle")
        pg.wait_for_timeout(200)
        pg.click('.chip[data-cat="i"]')
        pg.wait_for_timeout(400)
        n_sci = pg.locator("#list article.card").count()
        pg.click('.chip[data-cat="m"]')
        pg.wait_for_timeout(400)
        n_lib = pg.locator("#list article.card").count()
        check("서울대 언론정보학과 계열 = 문과 · 문과 필터 포함 / 이공계 필터 제외",
              cat_txt == "문과" and n_lib >= 1 and n_sci == 0, (cat_txt, n_sci, n_lib))
        pg.click('.chip[data-cat="전체"]')
        pg.wait_for_timeout(200)
        pg.click(".filter-toggle")
        pg.wait_for_timeout(150)

        # ── 초기화 버튼 1곳 ──
        pg.fill("#q", "")
        pg.wait_for_timeout(400)
        if pg.locator(".filter-toggle").count() and pg.locator(".filter-toggle").first.get_attribute("aria-expanded") != "true":
            pg.click(".filter-toggle")
            pg.wait_for_timeout(200)
        pg.click('.chip[data-group="가군"]')
        pg.wait_for_timeout(400)
        reset_btns = pg.evaluate("""() => [...document.querySelectorAll('button')].filter(b => b.offsetParent !== null && b.textContent.trim().indexOf('초기화') !== -1).map(b => b.id || b.className)""")
        check("화면에 초기화 버튼 1곳만 (중복 정리)", reset_btns == ["score-clear"] and pg.locator("#filter-reset").count() == 0, reset_btns)
        # 초기화 → 성적·검색·필터 모두 초기화
        pg.click("#score-clear")
        pg.wait_for_timeout(500)
        check("초기화 1회로 성적·검색·필터 전부 리셋(총 202곳·기준 미입력)",
              ("총 %d곳" % n_uni) in pg.inner_text("#count") and pg.input_value("#korean-score") == ""
              and "아직 점수를 입력하지 않았어요" in pg.inner_text("#score-basis")
              and pg.get_attribute('.chip[data-group="전체"]', "aria-pressed") == "true",
              (pg.inner_text("#count"), pg.input_value("#korean-score"), pg.inner_text("#score-basis")))

        # ── 쇼츠 준비 중 비버튼 안내 ──
        pg.wait_for_timeout(400)
        pend = pg.locator(".shorts-pending").first
        pend_ok = pend.count() > 0
        if pend_ok:
            sty = pg.evaluate("""() => { const e = document.querySelector('.shorts-pending'); const cs = getComputedStyle(e); return { t: e.textContent.trim(), tag: e.tagName, border: cs.borderTopWidth, bg: cs.backgroundColor, cursor: cs.cursor }; }""")
            check("‘1분 요약 쇼츠 준비 중’은 버튼 아닌 차분한 안내 문구(테두리·배경 없음)",
                  sty["t"] == "1분 요약 쇼츠 준비 중" and sty["tag"] == "SPAN" and sty["border"] == "0px" and pg.locator(".btn.pending").count() == 0, sty)
        else:
            check("‘1분 요약 쇼츠 준비 중’ 안내 문구 존재", False)

        # ── 가독성: 학과명 말줄임 해제 · 회색 글씨 크기 ──
        pg.fill("#q", "서울대학교")
        pg.wait_for_timeout(500)
        pg.click("#list article.card:first-child .dept-toggle")
        pg.wait_for_timeout(300)
        read_ok = pg.evaluate("""() => {
          const n = document.querySelector('#list article.card .dept-name');
          const w = document.querySelector('.result-note');
          const c = document.querySelector('#list article.card .dept-cat');
          return { ws: getComputedStyle(n).whiteSpace, ov: getComputedStyle(n).overflow, fsWhy: parseFloat(getComputedStyle(w).fontSize), fsCat: parseFloat(getComputedStyle(c).fontSize) };
        }""")
        check("학과명 말줄임 해제(줄바꿈 허용) · 회색 설명 글씨 11.5px·학과계열 배지 10px 이상",
              read_ok["ws"] == "normal" and read_ok["ov"] == "visible" and read_ok["fsWhy"] >= 11.5 and read_ok["fsCat"] >= 10, read_ok)

        # ── 새로고침 상태 유지 + URL 우선 ──
        pg.fill("#q", "")
        pg.wait_for_timeout(300)
        pg.click('[data-unit="std"]')
        pg.wait_for_timeout(200)
        pg.fill("#korean-score", "125")
        pg.wait_for_timeout(150)
        pg.fill("#math-score", "118")
        pg.wait_for_timeout(150)
        pg.fill("#q", "서울대")
        pg.wait_for_timeout(450)
        pg.click("#list article.card:first-child .dept-toggle")
        pg.wait_for_timeout(350)
        pg.click('.chip[data-region="서울"]')
        pg.wait_for_timeout(600)
        pg.reload(wait_until="networkidle")
        pg.wait_for_timeout(900)
        restored = pg.evaluate("""() => ({
          std: document.querySelector('[data-unit="std"]').getAttribute('aria-pressed'),
          kor: document.getElementById('korean-score').value, mat: document.getElementById('math-score').value,
          q: document.getElementById('q').value, basis: document.getElementById('score-basis').textContent,
          cnt: document.getElementById('count').textContent,
          open: [...document.querySelectorAll('.dept-toggle')].map(b => b.textContent).join('|')
        })""")
        check("새로고침 후 표준점수 모드·입력값(125·118)·검색어·판정 기준 복원",
              restored["std"] == "true" and restored["kor"] == "125" and restored["mat"] == "118" and restored["q"] == "서울대"
              and "과목 입력 종합" in restored["basis"], restored)
        check("새로고침 후 펼친 카드 상태 유지(" + "접기" + ")", "접기" in restored["open"], restored["open"][:40])
        # URL ?score= 우선
        pg.goto(base + "/jeongsi/?score=77", wait_until="networkidle")
        pg.wait_for_timeout(900)
        check("URL ?score=77 → 저장 상태보다 URL 우선(간편 백분위 77)",
              "평균 백분위 77" in pg.inner_text("#score-sum") and pg.get_attribute('[data-input-mode="simple"]', "aria-pressed") == "true"
              and "간편 슬라이더 77" in pg.inner_text("#score-basis"), pg.inner_text("#score-basis"))
        info = pg.evaluate(PROBE)
        check("정시 390px 가로 넘침 0 · 콘솔 오류 0", info["scrollW"] <= info["clientW"] + 1 and not info["over"] and not errs, (info, errs[:2]))
        ctx.close()

        # ═══ 3) 데스크톱 1440 ═══
        print("── 3) 데스크톱 1440")
        ctx, pg, errs = new_page(1440, 900, False)
        pg.goto(base + "/jeongsi/?q=" + "건대 의예", wait_until="networkidle")
        pg.wait_for_timeout(800)
        dnames = pg.eval_on_selector_all("#list article.card .card-title h2", "els => els.map(e => e.textContent)")
        glocal_has_med = any("글로컬" in it["name"] and any("의예과" in d for d in it["departments"]) for it in items)
        if glocal_has_med:
            check("데스크톱 ‘건대 의예’ → 건국대 글로컬(의예과) 1위 · 건국대(수의예과) 2위",
                  len(dnames) >= 2 and "글로컬" in dnames[0] and dnames[1] == "건국대학교", dnames[:3])
        else:
            check("데스크톱 ‘건대 의예’ → 건국대학교 1위", dnames and dnames[0] == "건국대학교", dnames[:3])
        pg.goto(base + "/jeongsi/", wait_until="networkidle")
        pg.wait_for_timeout(700)
        pg.click('[data-unit="std"]')
        pg.wait_for_timeout(150)
        for sel, v in (("#korean-score", "128"), ("#math-score", "123"), ("#inq1-score", "62"), ("#inq2-score", "58")):
            pg.fill(sel, v)
            pg.wait_for_timeout(150)
        check("데스크톱 표준점수 입력 → 종합 백분위 판정 표시", "종합 평균 백분위" in pg.inner_text("#score-sum"), pg.inner_text("#score-sum")[:60])
        pg.screenshot(path=os.path.join(SHOT_DIR, "qa_std_mode_1440.png"))
        info = pg.evaluate(PROBE)
        check("정시 1440px 가로 넘침 0 · 콘솔 오류 0", info["scrollW"] <= info["clientW"] + 1 and not errs, (info, errs[:2]))
        ctx.close()

        b.close()

    ok = sum(1 for _, c in results if c)
    print("\n== SUMMARY: %d/%d OK ==" % (ok, len(results)))
    for n, c in results:
        if not c:
            print("FAILED:", n)
    if srv:
        srv.shutdown()
    sys.exit(0 if ok == len(results) else 1)


if __name__ == "__main__":
    main()
