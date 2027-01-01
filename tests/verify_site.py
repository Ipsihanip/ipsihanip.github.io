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

    # ── 1-b) 앱 아이콘·매니페스트 정적 파일 200 + 매니페스트 내용 ──
    asset_bad = []
    for apath in ["/apple-touch-icon.png", "/icons/icon-192.png", "/icons/icon-512.png",
                  "/favicon.ico", "/favicon-32x32.png", "/manifest.webmanifest"]:
        try:
            with urllib.request.urlopen(base + apath, timeout=15) as r:
                body = r.read()
                if r.status != 200 or len(body) < 100:
                    asset_bad.append((apath, r.status, len(body)))
        except Exception as e:
            asset_bad.append((apath, str(e)))
    check("아이콘·매니페스트 6개 파일 200", not asset_bad, asset_bad)
    with urllib.request.urlopen(base + "/manifest.webmanifest", timeout=15) as r:
        mf = json.loads(r.read().decode("utf-8"))
    check("manifest.webmanifest 내용(입시한입·standalone·theme #0d152a·icon 192/512)",
          mf.get("name") == "입시한입" and mf.get("short_name") == "입시한입" and mf.get("start_url") == "/"
          and mf.get("display") == "standalone" and mf.get("theme_color") == "#0d152a" and mf.get("background_color") == "#0d152a"
          and sorted(i.get("sizes") for i in mf.get("icons", [])) == ["192x192", "512x512"], mf)

    # ── 1-c) 전 HTML 페이지 아이콘·매니페스트 head 태그 확인 ──
    head_bad = []
    html_files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        if ".git" in dirpath.split(os.sep):
            continue
        for fn in filenames:
            if fn.endswith(".html"):
                html_files.append(os.path.join(dirpath, fn))
    need = ['rel="icon" href="/favicon.ico"', 'rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png"',
            'rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png"', 'rel="manifest" href="/manifest.webmanifest"',
            'name="apple-mobile-web-app-title" content="입시한입"']
    # 섹션별 시그니처 컬러 theme-color (2026-12-29): 대문·정시 #1D4ED8 / 수시 #B45309 / 편입 #0F766E / 대학원 #5B21B6
    SECTION_THEME = [("susi/", "#B45309"), ("transfer/", "#0F766E"), ("graduate/", "#5B21B6"), ("jeongsi/", "#1D4ED8")]
    for fp in html_files:
        h = open(fp, encoding="utf-8").read()
        rel = os.path.relpath(fp, ROOT).replace(os.sep, "/")
        exp_theme = "#1D4ED8" if rel == "index.html" else "#0d152a"  # 대문=코발트, 통계 대시보드(stats/)는 기존 네이비 유지
        exp_theme = next((col for pre, col in SECTION_THEME if rel.startswith(pre)), exp_theme)
        theme_tag = 'name="theme-color" content="%s"' % exp_theme
        miss = [n for n in need if n not in h] + ([theme_tag] if theme_tag not in h else [])
        if miss:
            head_bad.append((rel, miss))
    check("전 HTML %d개 페이지 아이콘·매니페스트·theme-color 태그" % len(html_files), not head_bad, head_bad[:4])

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

        def open_filter(pg):
            """접이식 필터 패널(2026-12-30 filter-toggle.js)이 닫혀 있으면 연다."""
            t = pg.locator(".filter-toggle")
            if t.count() and t.first.get_attribute("aria-expanded") != "true":
                t.first.click()
                pg.wait_for_timeout(200)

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
        # 첫 카드의 '학과 N개 보기' → 70% 컷이 공개된 첫 학과 row 클릭 → 역산 박스
        # (2026-12-30 한양대 ERICA가 첫 카드가 되면서 첫 학과 국방전략기술공학과는 컷 미공개 → 컷 공개 학과를 고른다)
        pg.click(".dept-toggle")
        pg.wait_for_timeout(300)
        row = pg.locator(".dept-row:has-text('70% 컷')").first
        row.click()
        pg.wait_for_timeout(200)
        rev = pg.eval_on_selector_all(".rev-box", "els => els.map(e => e.innerText)")
        check("정시 학과 역산 박스('이 학과 가려면?') 표시", any("이 학과 가려면?" in r and "안정" in r for r in rev), rev[:2])
        check("정시 역산에 내 백분위 85 반영", any("내 백분위 85" in r for r in rev), rev[:2])
        # 두 번째 클릭 시 역산 박스 닫힘
        row.click()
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
                           ("/transfer/", ["편입한입", "202개 대학", "공인영어", "건국대학교"]),
                           ("/graduate/", ["대학원한입", "대학원 제도 개요", "202개 대학", "서울대학교"])]:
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

        # ── 8) 편입·대학원 허브(검색·필터·초기화·?q= 공유) ──
        import json as _json
        _tr = _json.load(open(os.path.join(ROOT, "transfer", "data", "transfer.json"), encoding="utf-8"))["universities"]
        _gr = _json.load(open(os.path.join(ROOT, "graduate", "data", "grad.json"), encoding="utf-8"))["universities"]
        _seoul = sum(1 for u in _tr if u.get("region") == "서울")
        _bachelor = sum(1 for u in _tr if u.get("quota", {}).get("bachelor"))
        _eng_req = sum(1 for u in _tr if u.get("id") in {"khu", "pusan", "cnu", "cbnu"})

        ctx, pg, errs = new_page(390, 844, True, "light")
        pg.goto(base + "/transfer/?q=건국대", wait_until="networkidle")
        pg.wait_for_timeout(300)
        _gun = [u["name"] for u in _tr if "건국대" in u["name"]]
        check("편입 ?q=건국대 → %d개 대학(건국대·글로컬)" % len(_gun),
              pg.locator("#compare-table tbody tr:visible").count() == len(_gun) and pg.input_value("#q") == "건국대"
              and pg.locator("#compare-table tbody tr:visible .u-link").first.text_content() == "건국대학교",
              pg.locator("#compare-table tbody tr:visible").count())
        check("편입 허브 aria-live·skip·TOP", pg.get_attribute("#count", "aria-live") == "polite"
              and pg.locator("a.skip").count() == 1 and pg.locator(".to-top").count() == 1)
        pg.click("#filter-reset")
        pg.wait_for_timeout(250)
        check("편입 초기화 → %d개 대학" % len(_tr), pg.locator("#compare-table tbody tr:visible").count() == len(_tr)
              and pg.input_value("#q") == "", pg.locator("#compare-table tbody tr:visible").count())
        open_filter(pg)
        pg.click('.chip[data-filter="region"][data-value="서울"]')
        pg.wait_for_timeout(250)
        check("편입 지역=서울 필터 %d개·URL 반영" % _seoul,
              pg.locator("#compare-table tbody tr:visible").count() == _seoul and "region=" in pg.url,
              (pg.locator("#compare-table tbody tr:visible").count(), pg.url))
        pg.click('.chip[data-filter="region"][data-value="전체"]')
        pg.click('.chip[data-filter="eng"][data-value="필수"]')
        pg.wait_for_timeout(250)
        check("편입 공인영어=필수 필터 %d개" % _eng_req, pg.locator("#compare-table tbody tr:visible").count() == _eng_req,
              pg.locator("#compare-table tbody tr:visible").count())
        pg.click("#filter-reset")
        pg.wait_for_timeout(200)
        pg.fill("#q", "zzzz없는대학")
        pg.wait_for_timeout(250)
        check("편입 결과 없음 화면·초기화 버튼", pg.locator("#empty").is_visible() and pg.locator("#empty [data-reset-filters]").count() == 1)
        pg.click("#empty [data-reset-filters]")
        pg.wait_for_timeout(250)
        check("편입 결과 없음 → 초기화 복귀", pg.locator("#compare-table tbody tr:visible").count() == len(_tr))
        info = pg.evaluate(PROBE)
        check("편입 허브 모바일 가로 넘침 없음 · 콘솔 오류 0", info["scrollW"] <= info["clientW"] + 1 and not errs, (info, errs[:2]))
        pg.screenshot(path=os.path.join(SHOT_DIR, "transfer-390-light.png"), full_page=False)
        ctx.close()

        ctx, pg, errs = new_page(1440, 900, False, "light")
        pg.goto(base + "/transfer/", wait_until="networkidle")
        pg.wait_for_timeout(300)
        check("편입 PC 1440 비교표 9열·가로 넘침 없음", pg.locator("#compare-table thead th").count() == 9
              and pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1"),
              pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth"))
        pg.click('#theme-btn')
        pg.wait_for_timeout(150)
        check("편입 다크 테마 전환", pg.evaluate("document.documentElement.getAttribute('data-theme')") == "dark")
        pg.screenshot(path=os.path.join(SHOT_DIR, "transfer-1440-dark.png"))
        ctx.close()

        ctx, pg, errs = new_page(390, 844, True, "light")
        pg.goto(base + "/graduate/?q=서울대", wait_until="networkidle")
        pg.wait_for_timeout(300)
        _seoul_top = [u["name"] for u in _gr if "서울대" in u["name"]]
        check("대학원 ?q=서울대 → %d개 대학·1위 서울대학교" % len(_seoul_top),
              pg.locator("#compare-table tbody tr:visible").count() == len(_seoul_top) and pg.input_value("#q") == "서울대"
              and pg.locator("#compare-table tbody tr:visible .u-link").first.text_content() == "서울대학교",
              pg.locator("#compare-table tbody tr:visible").count())
        pg.click("#filter-reset")
        pg.wait_for_timeout(250)
        check("대학원 초기화 → %d개 대학" % len(_gr), pg.locator("#compare-table tbody tr:visible").count() == len(_gr),
              pg.locator("#compare-table tbody tr:visible").count())
        open_filter(pg)
        pg.click('.chip[data-filter="term"][data-value="extra"]')
        pg.wait_for_timeout(250)
        n_ex = pg.locator("#compare-table tbody tr:visible").count()
        check("대학원 모집 시기=수시·추가 필터 동작·URL 반영", 0 < n_ex < len(_gr) and "term=extra" in pg.url, (n_ex, pg.url))
        pg.click("#filter-reset")
        pg.wait_for_timeout(200)
        pg.click('[data-kw="TEPS"]')
        pg.wait_for_timeout(250)
        check("대학원 인기검색 'TEPS' → 검색어 반영", pg.input_value("#q") == "TEPS")
        pg.click("#filter-reset")
        pg.wait_for_timeout(200)
        check("대학원 허브 aria-live·skip·TOP", pg.get_attribute("#count", "aria-live") == "polite"
              and pg.locator("a.skip").count() == 1 and pg.locator(".to-top").count() == 1)
        info = pg.evaluate(PROBE)
        check("대학원 허브 모바일 가로 넘침 없음 · 콘솔 오류 0", info["scrollW"] <= info["clientW"] + 1 and not errs, (info, errs[:2]))
        pg.screenshot(path=os.path.join(SHOT_DIR, "graduate-390-light.png"))
        ctx.close()

        ctx, pg, errs = new_page(1440, 900, False, "light")
        pg.goto(base + "/graduate/", wait_until="networkidle")
        pg.wait_for_timeout(300)
        check("대학원 PC 1440 비교표 7열·제도 개요 카드 3개·가로 넘침 없음", pg.locator("#compare-table thead th").count() == 7
              and pg.locator("#system .type-card").count() >= 3
              and pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1"),
              pg.locator("#system .type-card").count())
        pg.screenshot(path=os.path.join(SHOT_DIR, "graduate-1440-light.png"))
        ctx.close()

        # ── 9) 편입·대학원 대학별 페이지(샘플) ──
        for path, anchors in [
            ("/transfer/u/konkuk.html", ["#summary", "#eligibility", "#evaluation", "#english", "#schedule", "#competition", "#faq", "#official"]),
            ("/graduate/u/snu.html", ["#summary", "#schedule", "#eligibility", "#evaluation", "#english", "#documents", "#tuition", "#graduation", "#faq", "#official"]),
        ]:
            for w, h, mob in [(390, 844, True), (1440, 900, False)]:
                ctx, pg, errs = new_page(w, h, mob, "light")
                pg.goto(base + path, wait_until="networkidle")
                pg.wait_for_timeout(300)
                check("%s(%d): TOC %d개·앵커·skip·TOP" % (path, w, len(anchors)),
                      pg.locator(".chips a").count() == len(anchors) and all(pg.locator(a).count() == 1 for a in anchors)
                      and pg.locator("a.skip").count() == 1 and pg.locator(".to-top").count() == 1,
                      pg.locator(".chips a").count())
                info = pg.evaluate(PROBE)
                check("%s(%d): 가로 넘침 없음 · 콘솔 오류 0" % (path, w), info["scrollW"] <= info["clientW"] + 1 and not errs,
                      (info, errs[:2]))
                ctx.close()
        # 편입 상세 ↔ 정시·수시·대학원 같은 대학 상호 링크
        ctx, pg, errs = new_page(1440, 900, False, "light")
        pg.goto(base + "/transfer/u/konkuk.html", wait_until="networkidle")
        pg.wait_for_timeout(200)
        check("편입 상세 → 정시/수시/대학원 같은 대학 링크",
              pg.locator('a[href="/jeongsi/u/konkuk.html"]').count() >= 1
              and pg.locator('a[href="/susi/u/konkuk.html"]').count() >= 1
              and pg.locator('a[href="/graduate/u/konkuk.html"]').count() >= 1)
        ctx.close()
        ctx, pg, errs = new_page(1440, 900, False, "light")
        pg.goto(base + "/jeongsi/u/konkuk.html", wait_until="networkidle")
        pg.wait_for_timeout(200)
        check("정시 상세 → 편입 상세 역링크", pg.locator('a[href="/transfer/u/konkuk.html"]').count() >= 1)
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
