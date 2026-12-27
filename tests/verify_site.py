# -*- coding: utf-8 -*-
"""입시한입 통합 사이트 점검 스크립트 (로컬 서버 기준)

  LD_LIBRARY_PATH=/workspace/work/chromium-libs/usr/lib/x86_64-linux-gnu:/workspace/work/chromium-libs/lib/x86_64-linux-gnu \
    python3 tests/verify_site.py

점검:
  - sitemap.xml 전체 URL 200 응답
  - 주요 페이지 렌더(콘솔 오류 0) · 모바일 390px 가로 넘침 0 · PC 1440px
  - ?score=85 계산기 자동 입력, 학과 역산(.rev-box), 수능최저 조합 계산기 동작
  - 모바일 하단 탐색(.m-nav) 표시 / PC 숨김
  - 스크린샷 저장: attachments/2026-12-27/
"""
import functools
import http.server
import json
import os
import socketserver
import sys
import threading
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOT_DIR = "/workspace/attachments/2026-12-27"
os.makedirs(SHOT_DIR, exist_ok=True)

from playwright.sync_api import sync_playwright

results = []


def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("  OK   " if cond else "  FAIL ") + name + ((" — " + str(extra)) if extra and not cond else ""), flush=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    class S(socketserver.TCPServer):
        allow_reuse_address = True
    srv = S(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_address[1]

    # ── 1) sitemap URL 전부 HTTP 200 ──
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    locs = [x.split("<loc>")[1].split("</loc>")[0] for x in sm.split("<url>")[1:]]
    bad = []
    for loc in locs:
        path = loc.replace("https://ipsihanip.github.io", "")
        try:
            with urllib.request.urlopen(base + path, timeout=15) as r:
                code = r.status
                body = r.read()
                if code != 200 or len(body) < 500:
                    bad.append((path, code, len(body)))
        except Exception as e:
            bad.append((path, str(e)))
    check("sitemap URL %d개 모두 200" % len(locs), not bad, bad[:5])

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])

        def new_page(w, h, mobile=False, theme=None):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                is_mobile=mobile, has_touch=mobile)
            if theme:
                ctx.add_init_script("try{localStorage.setItem('hanip-theme','%s');localStorage.setItem('ipsihanip-theme','%s')}catch(e){}" % (theme, theme))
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
          return { scrollW: d.scrollWidth, clientW: d.clientWidth, over, theme: d.getAttribute('data-theme') };
        }"""

        # ── 2) 대문(타일 4개) ──
        for name, w, h, mobile in [("portal-390", 390, 844, True), ("portal-1440", 1440, 900, False)]:
            ctx, pg, errs = new_page(w, h, mobile, "light")
            pg.goto(base + "/", wait_until="networkidle")
            pg.wait_for_timeout(300)
            info = pg.evaluate(PROBE)
            tiles = pg.eval_on_selector_all(".tile", "els => els.map(e => [e.getAttribute('href'), e.querySelector('.t-title').textContent.trim(), Math.round(e.getBoundingClientRect().width), Math.round(e.getBoundingClientRect().height)])")
            check("%s 타일 4개(정시·수시·편입·대학원)" % name,
                  [t[1] for t in tiles] == ["정시", "수시", "편입", "대학원"] and [t[0] for t in tiles] == ["/jeongsi/", "/susi/", "/transfer/", "/graduate/"], tiles)
            check("%s 가로 넘침 없음" % name, info["scrollW"] <= info["clientW"] + 1 and not info["over"], info)
            check("%s 콘솔 오류 0" % name, not errs, errs[:3])
            pg.screenshot(path=os.path.join(SHOT_DIR, name + ".png"))
            ctx.close()

        # ── 3) 정시 메인: ?score=85 + 학과 역산 + 모바일 하단 탐색 ──
        ctx, pg, errs = new_page(390, 844, True, "light")
        pg.goto(base + "/jeongsi/?score=85", wait_until="networkidle")
        pg.wait_for_timeout(800)
        body = pg.inner_text("body")
        check("정시 ?score=85 → 요약에 '평균 백분위 85'", "평균 백분위 85" in body, body[:200])
        info = pg.evaluate(PROBE)
        check("정시 모바일 가로 넘침 없음", info["scrollW"] <= info["clientW"] + 1 and not info["over"], info)
        check("정시 모바일 하단 탐색 표시", pg.eval_on_selector(".m-nav", "e => getComputedStyle(e).display") == "flex")
        # 첫 카드의 '학과 N개 보기' → 첫 학과 row 클릭 → 역산 박스
        pg.click(".dept-toggle")
        pg.wait_for_timeout(300)
        pg.click(".dept-row")
        pg.wait_for_timeout(200)
        rev = pg.eval_on_selector_all(".rev-box", "els => els.map(e => e.innerText)")
        check("정시 학과 역산 박스('이 학과 가려면?') 표시", any("이 학과 가려면?" in r and "안정" in r for r in rev), rev[:2])
        check("정시 역산에 내 백분위 85 반영", any("내 백분위 85" in r for r in rev), rev[:2])
        # 두 번째 클릭 시 역산 박스 닫힘
        pg.click(".dept-row")
        pg.wait_for_timeout(150)
        check("정시 학과 역산 토글 닫힘", pg.eval_on_selector_all(".rev-box", "els => els.length") == 0)
        check("정시 콘솔 오류 0", not errs, errs[:3])
        pg.screenshot(path=os.path.join(SHOT_DIR, "jeongsi-390-light.png"))
        ctx.close()

        ctx, pg, errs = new_page(1440, 900, False, "light")
        pg.goto(base + "/jeongsi/?score=85", wait_until="networkidle")
        pg.wait_for_timeout(800)
        cols = pg.evaluate("() => getComputedStyle(document.getElementById('list')).gridTemplateColumns.split(' ').length")
        check("정시 PC 1440 2단 카드 그리드", cols == 2, cols)
        check("정시 PC 하단 탐색 숨김", pg.eval_on_selector(".m-nav", "e => getComputedStyle(e).display") == "none")
        info = pg.evaluate(PROBE)
        check("정시 PC 가로 넘침 없음", info["scrollW"] <= info["clientW"] + 1, info)
        pg.screenshot(path=os.path.join(SHOT_DIR, "jeongsi-1440-light.png"))
        ctx.close()

        # ── 4) 수시 메인: 학과 역산 + 수능최저 요약 ──
        ctx, pg, errs = new_page(390, 844, True, "light")
        pg.goto(base + "/susi/?score=2.5", wait_until="networkidle")
        pg.wait_for_timeout(800)
        pg.fill("#score", "2.5")
        pg.wait_for_timeout(500)
        pg.click(".dept-toggle")
        pg.wait_for_timeout(300)
        pg.click(".dept-row")
        pg.wait_for_timeout(200)
        rev = pg.eval_on_selector_all(".rev-box", "els => els.map(e => e.innerText)")
        check("수시 학과 역산 박스 표시", any("이 학과 가려면?" in r and "등급" in r for r in rev), rev[:2])
        check("수시 학과 펼침에 수능최저 기준 포함", any("수능최저학력기준" in r for r in rev), [r[:120] for r in rev[:3]])
        info = pg.evaluate(PROBE)
        check("수시 모바일 가로 넘침 없음", info["scrollW"] <= info["clientW"] + 1 and not info["over"], info)
        check("수시 모바일 하단 탐색 표시", pg.eval_on_selector(".m-nav", "e => getComputedStyle(e).display") == "flex")
        check("수시 콘솔 오류 0", not errs, errs[:3])
        pg.screenshot(path=os.path.join(SHOT_DIR, "susi-390-light.png"))
        ctx.close()

        ctx, pg, errs = new_page(1440, 900, False, "light")
        pg.goto(base + "/susi/", wait_until="networkidle")
        pg.wait_for_timeout(800)
        cols = pg.evaluate("() => getComputedStyle(document.getElementById('list')).gridTemplateColumns.split(' ').length")
        check("수시 PC 1440 2단 카드 그리드", cols == 2, cols)
        pg.screenshot(path=os.path.join(SHOT_DIR, "susi-1440-light.png"))
        ctx.close()

        # ── 5) 허브 페이지들 ──
        for path, must in [("/jeongsi/schedule.html", ["2027 정시 원서접수 일정", "서울대학교", "1월 6일"]),
                           ("/jeongsi/score-85.html", ["백분위 85로 갈 수 있는 대학", "70% 컷 기준 참고용"]),
                           ("/susi/suneung.html", ["2027 수시 수능최저학력기준 대학별 정리", "수능최저 조합 계산기"]),
                           ("/susi/suneung/snu.html", ["서울대학교 2027 수시 수능최저학력기준"]),
                           ("/transfer/", ["편입한입", "준비 중"]),
                           ("/graduate/", ["대학원한입", "준비 중"])]:
            ctx, pg, errs = new_page(390, 844, True, "light")
            pg.goto(base + path, wait_until="networkidle")
            pg.wait_for_timeout(300)
            t = pg.inner_text("body")
            check("%s 렌더·문구" % path, all(m in t for m in must), [m for m in must if m not in t])
            info = pg.evaluate(PROBE)
            check("%s 모바일 가로 넘침 없음" % path, info["scrollW"] <= info["clientW"] + 1 and not info["over"], info)
            check("%s 콘솔 오류 0" % path, not errs, errs[:3])
            ctx.close()

        # ── 6) 수능최저 조합 계산기 동작 ──
        ctx, pg, errs = new_page(390, 844, True, "light")
        pg.goto(base + "/susi/suneung/snu.html", wait_until="networkidle")
        for sel, v in [("#se-kor", "2"), ("#se-mat", "3"), ("#se-eng", "2"), ("#se-t1", "3"), ("#se-t2", "4")]:
            pg.fill(sel, v)
        pg.click("#se-run")
        pg.wait_for_timeout(300)
        out = pg.inner_text("#se-out")
        check("수능최저 계산기(서울대) 결과 표시", ("충족" in out or "미충족" in out), out[:200])
        pg.screenshot(path=os.path.join(SHOT_DIR, "suneung-snu-390.png"))
        ctx.close()

        ctx, pg, errs = new_page(390, 844, True, "light")
        pg.goto(base + "/susi/suneung.html", wait_until="networkidle")
        for sel, v in [("#se-kor", "2"), ("#se-mat", "3"), ("#se-eng", "2"), ("#se-t1", "3"), ("#se-t2", "4")]:
            pg.fill(sel, v)
        pg.click("#se-run")
        pg.wait_for_timeout(1200)
        out = pg.inner_text("#se-out")
        check("수능최저 계산기(전체 대학) 결과 표시", "충족 가능 대학" in out and "미충족 대학" in out, out[:200])
        check("수능최저 계산기 콘솔 오류 0", not errs, errs[:3])
        pg.screenshot(path=os.path.join(SHOT_DIR, "suneung-hub-390.png"))
        ctx.close()

        # ── 7) 다크 테마 대문 스크린샷 ──
        ctx, pg, errs = new_page(390, 844, True, "dark")
        pg.goto(base + "/", wait_until="networkidle")
        pg.wait_for_timeout(200)
        check("대문 다크 테마 적용", pg.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark")
        pg.screenshot(path=os.path.join(SHOT_DIR, "portal-390-dark.png"))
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
