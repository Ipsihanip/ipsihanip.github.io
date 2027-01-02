# -*- coding: utf-8 -*-
"""입시한입 1차 긴급 수정 회귀 검증 (2026-12-29)

  LD_LIBRARY_PATH=/workspace/work/chromium-libs/usr/lib/x86_64-linux-gnu:/workspace/work/chromium-libs/lib/x86_64-linux-gnu \
    python3 tests/verify_regression_20261229.py

점검:
  - 정적: %% 0 · 원원 0 · 개발 메모 0 · 수능최저 ‘N등급 M개 이상’ 0 · 404.html 존재
  - 수능최저: 충남대 3개 영역 합 12, 경북대 2개 영역 합 5, 건국대 논술 2합5/수의 3합4, 연세대 ‘2개 영역 각 1등급 이내’
  - 강원대/강릉원주대 통합 반영
  - 정시 일정 페이지 건수 일치(178 = 172 + 6)
  - 기준일 고정(데이터 갱신일) · 수시 종료 배너 · 편입·대학원 마감 배지
  - 계산기 범위 밖 입력(정시 150·수시 0·수능 10) → 빨간 테두리 + 오류 문구, 조용히 보정하지 않음
  - 학과 더보기 남은 개수 = total - 40
  - 콘솔 오류 0 · 390px 가로 넘침 0
"""
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.request
import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

from playwright.sync_api import sync_playwright

results = []


def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("  OK   " if cond else "  FAIL ") + name + ((" — " + str(extra)) if extra and not cond else ""), flush=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def all_html():
    out = []
    for dp, dn, fns in os.walk(ROOT):
        if ".git" in dp.split(os.sep):
            continue
        for fn in fns:
            if fn.endswith(".html"):
                out.append(os.path.join(dp, fn))
    return out


def main():
    class S(socketserver.TCPServer):
        allow_reuse_address = True
    srv = S(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_address[1]

    # ── 1) 정적 텍스트 회귀 ──
    files = all_html()
    bad_pct = [os.path.relpath(f, ROOT) for f in files if "%%" in open(f, encoding="utf-8").read()]
    check("전체 HTML %% 0건", not bad_pct, bad_pct[:5])
    bad_won = [os.path.relpath(f, ROOT) for f in files if "원원" in open(f, encoding="utf-8").read()]
    check("전체 HTML ‘원원’ 0건", not bad_won, bad_won[:5])
    bad_memo = [os.path.relpath(f, ROOT) for f in files
                if ("일람표 링크를 우선" in open(f, encoding="utf-8").read()
                    or "<i>english</i>" in open(f, encoding="utf-8").read())]
    check("개발 메모 노출 0건", not bad_memo, bad_memo[:5])
    susi_files = [f for f in files if "/susi/" in f.replace(os.sep, "/") or f.endswith(os.sep + "susi")]
    bad_topn = []
    bad_big = []
    for f in susi_files:
        t = open(f, encoding="utf-8").read()
        if re.search(r"\d+등급 \d+개 이상", t):
            bad_topn.append(os.path.relpath(f, ROOT))
        if re.search(r"(1\d|[2-9]\d)등급 \d+개", t):
            bad_big.append(os.path.relpath(f, ROOT))
    check("수시 페이지 ‘N등급 M개 이상’ 표기 0건", not bad_topn, bad_topn[:5])
    check("수시 페이지 ‘10등급 이상’ 비정상 기준 0건", not bad_big, bad_big[:5])
    check("404.html 존재 · 한국어 대문 이동 버튼", os.path.exists(os.path.join(ROOT, "404.html"))
          and "입시한입 대문으로 이동" in read("404.html") and 'href="/"' in read("404.html"))

    # ── 2) 수능최저 데이터 정정 확인 ──
    cnu = read("susi/suneung/cnu.html")
    check("충남대: ‘3개 영역 합 12’로 복원", "3개 영역 합 12" in cnu and "12등급 3개 이상" not in cnu)
    knu = read("susi/suneung/knu.html")
    check("경북대: ‘2개 영역 합 5’로 복원", "2개 영역 합 5" in knu and "5등급 2개 이상" not in knu)
    cnue = read("susi/suneung/cnue.html")
    check("춘천교대: ‘3개 영역 합 9’로 복원", "3개 영역 합 9" in cnue and "9등급 3개 이상" not in cnue)
    konkuk = read("susi/suneung/konkuk.html")
    check("건국대 논술: 인문·자연 2합5 / 수의예과 3합4", "2개 영역 합 5(인문·자연·KU자유전공)" in konkuk
          and "3개 영역 합 4(수의예과)" in konkuk and "3개 영역 합 4(자연)" not in konkuk)
    yonsei = read("susi/suneung/yonsei.html")
    check("연세대: ‘2개 영역 각 1등급 이내’(의예·치의예·약학)", "2개 영역 각 1등급 이내(의예·치의예·약학)" in yonsei)
    sd = json.loads(read("susi/data/suneung.json"))
    n_topn = sum(1 for k, v in sd.items() if k != "_meta" and isinstance(v, dict)
                 for kk in v.values() if isinstance(kk, dict) for c in (kk.get("criteria") or []) if c.get("kind") == "topN")
    # 2026-12-30: 서강대 교과(1)·연세대 미래 교과(2)·고려대 세종 교과·논술(2) 보강으로 13 → 18건
    check("suneung.json topN 18건(연세대2·단국대1·인하1·가천8·인제1 + 서강대1·연세미래2·고려세종2)", n_topn == 18, n_topn)

    # ── 3) 강원대 / 강릉원주대 통합 반영 ──
    for p in ("jeongsi/data/universities.json", "susi/data/universities.json"):
        d = json.loads(read(p))
        by = {u["id"]: u for u in d["universities"]}
        check("%s: 강릉원주대 → 강원대학교 강릉·원주캠퍼스 명칭 반영" % p,
              by["gwnu"]["name"] == "강원대학교 강릉·원주캠퍼스" and "통합" in by["kangwon"]["summary"])
    for p in ("jeongsi/u/gwnu.html", "susi/u/gwnu.html", "jeongsi/u/kangwon.html"):
        h = read(p)
        check("%s 200·통합 강원대 문구" % p, ("통합 강원대" in h or "강원대학교 강릉·원주캠퍼스" in h))
    for p in ("jeongsi/u/gwnu.html", "susi/u/gwnu.html"):
        try:
            with urllib.request.urlopen(base + "/" + p, timeout=15) as r:
                check("GET /%s → 200" % p, r.status == 200)
        except Exception as e:
            check("GET /%s → 200" % p, False, e)

    # ── 4) 정시 일정 페이지 건수 일치 (데이터에서 계산) ──
    _jd = json.loads(read("jeongsi/data/universities.json"))
    _jupd = _jd["updated"]
    _dotted = _jupd.replace("-", ".")
    _dp = _jupd.split("-")
    if len(_dp) == 3:  # 화면 표시는 2027.1.1처럼 앞자리 0을 뺀다(jeongsi/index.html stat-updated)
        _dotted = "%s.%d.%d" % (_dp[0], int(_dp[1]), int(_dp[2]))
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location("bhp", os.path.join(ROOT, "jeongsi", "tools", "build_hub_pages.py"))
    _bhp = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_bhp)
    _ps = [(u, _bhp.parse_schedule(u.get("schedule"))) for u in _jd["universities"]]
    _st = [(u, ps) for u, ps in _ps if ps]
    _s4 = [(u, ps) for u, ps in _st if ps[0][:2] == (1, 4)]
    _e6 = [(u, ps) for u, ps in _st if ps[1][:2] == (1, 6)]
    _s4e7 = sum(1 for u, ps in _s4 if ps[1][:2] == (1, 7))
    _n_start4 = len(_s4)
    _n_end6 = len(_e6)
    sch = read("jeongsi/schedule.html")
    check("일정: ‘1월 4일(월) 시작 대학 %d곳’ 제목 + %d/%d 분리 표기" % (_n_start4, _s4e7, _n_end6),
          ("1월 4일(월) 시작 대학 %d곳" % _n_start4) in sch and ("%d곳" % _s4e7) in sch and "1월 6일(수)에 먼저 마감" in sch
          and "1월 4일(월) 시작 · 1월 7일(목) 마감 대학" not in sch)
    s4 = sch.split('id="start4"')[1].split("</section>")[0]
    rows4 = re.findall(r'<tr><td class="uni">.*?</tr>', s4, re.S)
    n_rows = len(rows4)
    n_end6_in_table = sum(1 for r in rows4 if "1.6(수)" in r)
    check("일정 표 건수: start4 %d행 · 그중 1.6 마감 %d행" % (_n_start4, _n_end6),
          n_rows == _n_start4 and n_end6_in_table == _n_end6, (n_rows, n_end6_in_table))
    end6_block = sch.split('id="end6"')[1].split("</section>")[0] if 'id="end6"' in sch else ""
    check("일정 1.6 마감 %d곳 목록 = %d항목" % (_n_end6, _n_end6), end6_block.count("<li>") == _n_end6, end6_block.count("<li>"))
    check("일정 기준일 분리: ‘자료 기준일’ 고정 표시 + D-day는 오늘 기준",
          ("자료 기준일 " + _jupd) in sch and "오늘(\" + kst(now)" in sch and "D-day는 지금 보고 있는 날짜(오늘)를 기준으로 자동 계산" in sch)

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])

        def new_page(w, h, mobile=False):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
            pg = ctx.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append(str(e)))
            return ctx, pg, errs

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

        # ── 5) 수시: 종료 배너 · 내신 0 오류 · 수능 10 오류 · 등급합 12 허용 ──
        ctx, pg, errs = new_page(390, 844, True)
        pg.goto(base + "/susi/", wait_until="networkidle")
        pg.wait_for_timeout(500)
        banner = pg.locator(".hero-band .status-banner").first
        bt = banner.inner_text() if banner.count() else ""
        check("수시 상단 ‘원서접수 종료 · 다음 학년도 참고용’ 배너", "수시 원서접수 종료" in bt and "다음 학년도(2028)" in bt, bt)
        pg.fill("#score", "0")
        pg.wait_for_timeout(350)
        err_vis = pg.locator("#field-error").is_visible()
        err_txt = pg.locator("#field-error").inner_text() if err_vis else ""
        inv = pg.eval_on_selector("#score", "e => e.classList.contains('invalid')")
        check("수시 내신 0 → 오류 문구 + 빨간 테두리 + 계산 제외", err_vis and "1.00~9.00" in err_txt and inv
              and "내신 0등급" not in pg.inner_text("#score-sum"), (err_txt, inv))
        pg.fill("#score", "2.5")
        pg.wait_for_timeout(350)
        check("수시 내신 2.5 → 정상 반영(오류 해제)", (not pg.locator("#field-error").is_visible())
              and "2.5등급" in pg.inner_text("#score-sum"))
        pg.fill('[data-se="kor"]', "10")
        pg.wait_for_timeout(250)
        e2 = pg.locator("#field-error").inner_text() if pg.locator("#field-error").is_visible() else ""
        check("수시 수능 국어 10등급 → 오류 문구 + 계산 제외", ("1~9" in e2) and "국어" in e2
              and pg.eval_on_selector('[data-se="kor"]', "e => e.classList.contains('invalid')"), e2)
        pg.fill('[data-se="kor"]', "2")
        pg.wait_for_timeout(200)
        pg.click('[data-se-mode="sum"]')
        pg.fill("#se-val", "12")
        pg.wait_for_timeout(250)
        ssum = pg.inner_text("#score-sum")
        check("수시 등급합 2합 12 → 보정 없이 12로 계산", "2합 12" in ssum and not pg.locator("#field-error").is_visible(), ssum[:120])
        pg.fill("#se-val", "30")
        pg.wait_for_timeout(250)
        e3 = pg.locator("#field-error").inner_text() if pg.locator("#field-error").is_visible() else ""
        check("수시 등급합 2합 30(범위 밖) → 오류 문구", "2~18" in e3, e3)
        info = pg.evaluate(PROBE)
        check("수시 390px 가로 넘침 0 · 콘솔 오류 0", info["scrollW"] <= info["clientW"] + 1 and not info["over"] and not errs, (info, errs[:2]))
        # 학과 더보기 남은 개수 (서울대 카드)
        ctx.close()

        ctx, pg, errs = new_page(390, 844, True)
        pg.goto(base + "/susi/?q=서울대학교", wait_until="networkidle")
        pg.wait_for_timeout(500)
        card = pg.locator('article.card[data-id="snu"]').first
        tog = card.locator(".dept-toggle").first
        tc = tog.inner_text() if tog.count() else ""
        mm = re.search(r"학과\s*(\d+)개", tc)
        if mm and int(mm.group(1)) > 40:
            total = int(mm.group(1))
            tog.click()
            pg.wait_for_timeout(300)
            more = card.locator(".dept-more").inner_text()
            check("수시 학과 더보기 남은 개수 = %d - 40 = %d" % (total, total - 40),
                  ("%d개 더 있습니다" % (total - 40)) in more, more)
        else:
            check("수시 서울대 학과 더보기 40개 초과 카드", False, tc)
        ctx.close()

        # ── 6) 정시: 범위 밖 입력 · 더보기 남은 개수 · 기준일 ──
        ctx, pg, errs = new_page(390, 844, True)
        pg.goto(base + "/jeongsi/", wait_until="networkidle")
        pg.wait_for_timeout(600)
        check("정시 기준일 = 데이터 갱신일(%s) 표시" % _dotted, pg.inner_text("#stat-updated").strip() == _dotted,
              pg.inner_text("#stat-updated"))
        pg.fill("#korean-score", "150")
        pg.wait_for_timeout(350)
        e = pg.locator("#score-err").inner_text() if pg.locator("#score-err").is_visible() else ""
        check("정시 국어 원점수 150 → 오류 + 빨간 테두리 + 계산 제외", "0~100점" in e and "국어" in e
              and pg.eval_on_selector("#korean-score", "e => e.classList.contains('invalid')")
              and pg.locator("#score-sum").is_hidden(), e)
        pg.fill("#korean-score", "88")
        pg.wait_for_timeout(350)
        check("정시 국어 88 → 정상 반영(오류 해제)", (not pg.locator("#score-err").is_visible())
              and pg.inner_text("#out-korean").find("등급") >= 0, pg.inner_text("#out-korean"))
        pg.fill("#inq1-score", "51")
        pg.wait_for_timeout(350)
        e = pg.locator("#score-err").inner_text() if pg.locator("#score-err").is_visible() else ""
        check("정시 탐구1 원점수 51 → 0~50 오류", "0~50점" in e, e)
        pg.fill("#inq1-score", "")
        pg.wait_for_timeout(300)
        # 간편 입력 백분위 150
        pg.click('[data-input-mode="simple"]')
        pg.wait_for_timeout(150)
        pg.fill("#score", "150")
        pg.wait_for_timeout(300)
        e = pg.locator("#score-err").inner_text() if pg.locator("#score-err").is_visible() else ""
        check("정시 간편 입력 평균 백분위 150 → 0~100 오류", "0~100" in e, e)
        pg.click('[data-score-mode="grade"]')
        pg.fill("#score", "0")
        pg.wait_for_timeout(300)
        e = pg.locator("#score-err").inner_text() if pg.locator("#score-err").is_visible() else ""
        check("정시 간편 입력 평균 등급 0 → 1~9 오류", "1~9" in e, e)
        info = pg.evaluate(PROBE)
        check("정시 390px 가로 넘침 0 · 콘솔 오류 0", info["scrollW"] <= info["clientW"] + 1 and not info["over"] and not errs, (info, errs[:2]))
        ctx.close()

        ctx, pg, errs = new_page(390, 844, True)
        pg.goto(base + "/jeongsi/?q=서울대학교", wait_until="networkidle")
        pg.wait_for_timeout(600)
        card = pg.locator('article.card[data-uid="snu"]').first
        tog = card.locator(".dept-toggle").first
        tc = tog.inner_text() if tog.count() else ""
        mm = re.search(r"학과\s*(\d+)개", tc)
        if mm and int(mm.group(1)) > 40:
            total = int(mm.group(1))
            tog.click()
            pg.wait_for_timeout(300)
            more = card.locator(".dept-more").inner_text()
            check("정시 학과 더보기 남은 개수 = %d - 40 = %d" % (total, total - 40),
                  ("%d개 더 있습니다" % (total - 40)) in more, more)
        else:
            check("정시 서울대 학과 더보기 40개 초과 카드", False, tc)
        ctx.close()

        # ── 7) 수능최저 계산기: 연세대 ‘2개 영역 각 1등급 이내’ 판정 ──
        ctx, pg, errs = new_page(390, 844, True)
        pg.goto(base + "/susi/suneung/yonsei.html", wait_until="networkidle")
        pg.wait_for_timeout(300)
        pg.fill("#se-kor", "10")
        pg.click("#se-run")
        pg.wait_for_timeout(300)
        se_err = pg.locator("#se-err").inner_text() if pg.locator("#se-err").is_visible() else ""
        check("수능최저 계산기 국어 10등급 → 오류 문구 + 빨간 테두리", ("1~9" in se_err) and "국어" in se_err
              and pg.eval_on_selector("#se-kor", "e => e.classList.contains('invalid')"), se_err)
        check("수능최저 계산기: 입력값이 있으면 ‘하나라도 입력’ 문구가 뜨지 않음", "하나라도" not in pg.inner_text("#se-out"))
        pg.fill("#se-kor", "1")
        pg.wait_for_timeout(150)
        check("수능최저 계산기: 오류 후 1로 고치면 빨간 테두리 해제",
              not pg.eval_on_selector("#se-kor", "e => e.classList.contains('invalid')"))
        for sel, v in [("#se-kor", "1"), ("#se-mat", "1")]:
            pg.fill(sel, v)
        pg.click("#se-run")
        pg.wait_for_timeout(300)
        out = pg.inner_text("#se-out")
        check("연세대 계산기: 국1·수1 → ‘2개 영역 각 1등급 이내’ 충족", "2개 영역 각 1등급 이내" in out and "충족" in out, out[:200])
        check("연세대 계산기 콘솔 오류 0", not errs, errs[:2])
        ctx.close()

        # ── 8) 편입·대학원 마감 배지 ──
        _today = (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).date().isoformat()  # 사이트 todayISO와 같은 KST 기준
        for path, _hf in (("/transfer/", "transfer/index.html"), ("/graduate/", "graduate/index.html")):
            _dues = re.findall(r'data-due="([0-9-]+)"', read(_hf))
            n_closed, n_open = sum(1 for d in _dues if d < _today), sum(1 for d in _dues if d >= _today)
            ctx, pg, errs = new_page(390, 844, True)
            pg.goto(base + path, wait_until="networkidle")
            pg.wait_for_timeout(500)
            badges = pg.locator(".due-badge.closed").count()
            opens = pg.locator(".due-badge.open").count()
            check("%s 마감 배지 %d행 · 임박/오늘 배지 %d행" % (path, n_closed, n_open), badges == n_closed and opens == n_open, (badges, opens))
            check("%s 콘솔 오류 0" % path, not errs, errs[:2])
            info = pg.evaluate(PROBE)
            check("%s 390px 가로 넘침 0" % path, info["scrollW"] <= info["clientW"] + 1 and not info["over"], info)
            ctx.close()
        ctx, pg, errs = new_page(390, 844, True)
        pg.goto(base + "/transfer/u/snu.html", wait_until="networkidle")
        pg.wait_for_timeout(300)
        check("편입 상세 .fact[data-due] 마감 배지", pg.locator('.fact[data-due] .due-badge.closed').count() >= 1)
        ctx.close()
        ctx, pg, errs = new_page(390, 844, True)
        pg.goto(base + "/graduate/u/snu.html", wait_until="networkidle")
        pg.wait_for_timeout(300)
        check("대학원 상세 .fact[data-due] 마감 배지", pg.locator('.fact[data-due] .due-badge.closed').count() >= 1)
        ctx.close()

        # ── 9) 일정 페이지: D-day 문구가 ‘오늘 기준’으로 바뀌고 기준일은 고정 ──
        ctx, pg, errs = new_page(390, 844, True)
        pg.goto(base + "/jeongsi/schedule.html", wait_until="networkidle")
        pg.wait_for_timeout(300)
        dt = pg.inner_text("#dday-text")
        check("일정 D-day ‘오늘(… ) 기준’ 표시", "오늘(" in dt and "기준" in dt, dt)
        check("일정 페이지 콘솔 오류 0", not errs, errs[:2])
        ctx.close()

        # ── 10) 404 · 기타 페이지 콘솔/넘침 ──
        ctx, pg, errs = new_page(390, 844, True)
        pg.goto(base + "/404.html", wait_until="networkidle")
        pg.wait_for_timeout(200)
        check("404 페이지 렌더 · ‘입시한입 대문으로 이동’ 버튼", "입시한입 대문으로 이동" in pg.inner_text("body"))
        info = pg.evaluate(PROBE)
        check("404 390px 가로 넘침 0", info["scrollW"] <= info["clientW"] + 1 and not info["over"], info)
        ctx.close()

        for path in ("/susi/suneung.html", "/susi/suneung/cnu.html"):
            ctx, pg, errs = new_page(390, 844, True)
            pg.goto(base + path, wait_until="networkidle")
            pg.wait_for_timeout(300)
            check("%s 종료 배너 표시" % path, "원서접수 종료" in pg.inner_text(".status-banner"))
            info = pg.evaluate(PROBE)
            check("%s 390px 가로 넘침 0 · 콘솔 오류 0" % path, info["scrollW"] <= info["clientW"] + 1 and not info["over"] and not errs, (info, errs[:2]))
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
