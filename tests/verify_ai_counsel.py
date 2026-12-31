# -*- coding: utf-8 -*-
"""입시한입 AI 입시 상담(ai-counsel.js · ai-counsel.css · Apps Script 중계) 검증 — 2026-12-31

  LD_LIBRARY_PATH=/workspace/work/chromium-libs/usr/lib/x86_64-linux-gnu:/workspace/work/chromium-libs/lib/x86_64-linux-gnu \
    python3 tests/verify_ai_counsel.py

  실제 Gemini 호출은 로컬 중계(tools/apps-script/dev_server.py)가 저장소 밖 work/secrets/gemini.key 로만 한다.
  (키 값은 출력·파일·로그 어디에도 쓰지 않는다)

  점검:
  1) 정적·보안: 키 하드코딩 없음 · 저장소에 키 값 없음 · 5개 페이지에서 위젯 로드
  2) 엔드포인트 빈 값이면 버튼 미노출(깨진 버튼 방지)
  3) 5개 페이지 × 모바일 390×844 / PC 1440×900 · 라이트/다크: 배치·겹침·넘침·콘솔 오류·섹션 컬러·칩·안내문
  4) 한도 소진(가짜 응답, 한도 5): 80% 경고 → 소진 후 비활성 + daily_limit 응답 · 입력 길이·history 정제
  5) 오류 처리: 5xx → 한국어 안내 + 입력 복원 → 재시도 성공
  6) 실제 Gemini 왕복: 정시(성적+검색) · 수시(5등급제) · 대문 · 이어 묻기(history) · context 전달 확인
"""
import functools
import http.server
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOT_DIR = "/workspace/attachments/2026-12-31/ai-counsel"
SCRATCH = os.environ.get("AI_COUNSEL_SCRATCH", "/workspace/work/ai-counsel-test")
KEY_FILE = os.environ.get("GEMINI_KEY_FILE", os.path.join(ROOT, "..", "secrets", "gemini.key"))
RELAY = os.path.join(ROOT, "tools", "apps-script", "dev_server.py")
os.makedirs(SHOT_DIR, exist_ok=True)
os.makedirs(SCRATCH, exist_ok=True)

RESULTS = []


def check(name, cond, extra=""):
    RESULTS.append((name, bool(cond)))
    print(("  OK   " if cond else "  FAIL ") + name + ((" — " + str(extra)) if extra and not cond else ""), flush=True)


def inter(a, b):
    if not a or not b:
        return False
    return not (a["x"] + a["width"] <= b["x"] or b["x"] + b["width"] <= a["x"] or
                a["y"] + a["height"] <= b["y"] or b["y"] + b["height"] <= a["y"])


def box(loc):
    try:
        return loc.bounding_box() if loc.count() and loc.is_visible() else None
    except Exception:
        return None


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def start_relay(env_extra):
    port = free_port()
    env = dict(os.environ)
    # 크로미움용 LD_LIBRARY_PATH 를 물려받으면 이 파이썬의 ssl(OpenSSL) 로드가 깨져 https 요청이 실패한다 → 제거
    env.pop("LD_LIBRARY_PATH", None)
    env.update({"PYTHONUNBUFFERED": "1"})
    for k, v in env_extra.items():
        if v is None:
            env.pop(k, None)
        else:
            env[k] = str(v)
    proc = subprocess.Popen([sys.executable, RELAY, "--port", str(port)], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    line = proc.stdout.readline().decode("utf-8", "replace").strip()
    endpoint = "http://127.0.0.1:%d/" % port
    # 준비 확인(GET)
    for _ in range(30):
        try:
            with urllib.request.urlopen(endpoint + "?ts=" + str(time.time()), timeout=5) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.2)
    return {"proc": proc, "port": port, "endpoint": endpoint, "line": line}


def stop_relay(relay):
    if not relay:
        return
    try:
        relay["proc"].terminate()
        relay["proc"].wait(timeout=5)
    except Exception:
        try:
            relay["proc"].kill()
        except Exception:
            pass


def make_static_handler(mode, relay_url):
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/ai-counsel.js" and mode in ("blank", "local"):
                with open(os.path.join(ROOT, "ai-counsel.js"), encoding="utf-8") as fh:
                    js = fh.read()
                target = "" if mode == "blank" else relay_url
                js = re.sub(r"var AI_COUNSEL_ENDPOINT = '[^']*';", "var AI_COUNSEL_ENDPOINT = '%s';" % target, js, count=1)
                data = js.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            return super().do_GET()
    return H


def start_static(mode="prod", relay_url=""):
    class S(http.server.ThreadingHTTPServer):
        allow_reuse_address = True
    srv = S(("127.0.0.1", 0), functools.partial(make_static_handler(mode, relay_url), directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]


def http_json(url, payload=None, timeout=90):
    if payload is None:
        req = urllib.request.Request(url)
    else:
        req = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                     headers={"Content-Type": "text/plain;charset=utf-8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def new_page(browser, vw, vh, mobile):
    ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2 if mobile else 1,
                              is_mobile=mobile, has_touch=mobile)
    pg = ctx.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    return ctx, pg, errs


def wait_remaining(pg, value, timeout=60000):
    pg.wait_for_function("v => (document.querySelector('#aic-remaining') || {}).textContent === v", arg=str(value), timeout=timeout)


def wait_answer(pg, model_bubbles, timeout=60000):
    pg.wait_for_function(
        "n => document.querySelectorAll('#aic-msgs .aic-model:not(.aic-typing)').length >= n && !document.querySelector('#aic-msgs .aic-typing')",
        arg=model_bubbles, timeout=timeout)


# ─────────────────────────────────────────────────────────────
def static_checks():
    print("\n[1] 정적·보안 점검", flush=True)
    files = ["ai-counsel.js", "ai-counsel.css", "tools/apps-script/Code.gs", "tools/apps-script/README.md"]
    check("위젯·중계 파일 4개 존재", all(os.path.isfile(os.path.join(ROOT, f)) for f in files))
    code = open(os.path.join(ROOT, "tools/apps-script/Code.gs"), encoding="utf-8").read()
    check("Code.gs: PropertiesService 로 GEMINI_API_KEY 읽기", "PropertiesService.getScriptProperties()" in code and "GEMINI_API_KEY" in code)
    check("Code.gs: LockService 일일 한도(500) 강제·daily_limit", "LockService" in code and "LIMIT: 500" in code and "daily_limit" in code)
    check("Code.gs: 모델 폴백(gemini-3.5-flash-lite 포함)", "gemini-3.5-flash-lite" in code and "MODELS" in code)
    check("Code.gs: 참고용·공식 모집요강 안내 프롬프트", "공식 모집요강" in code and "합격을 보장하지 않으며" in code)
    check("Code.gs 에 API 키 하드코딩 없음", ("AIza" not in code) and ("x-goog-api-key" in code))

    js = open(os.path.join(ROOT, "ai-counsel.js"), encoding="utf-8").read()
    m = re.search(r"var AI_COUNSEL_ENDPOINT = '([^']*)';", js)
    ep = m.group(1) if m else None
    check("ai-counsel.js: AI_COUNSEL_ENDPOINT 변수 존재", ep is not None)
    check("ai-counsel.js: 엔드포인트는 Apps Script /exec (또는 빈 값)",
          ep == "" or ("script.google.com/macros/s/" in ep and ep.endswith("/exec")))
    check("ai-counsel.js: 안내문(질문·참고 데이터 AI 처리·서버 미저장·탭 임시 유지)",
          "질문·참고 데이터는 AI 처리에만 쓰이며 서버에 저장하지 않습니다 · 대화는 이 탭에서만 임시 유지" in js)
    check("ai-counsel.js: 빈 엔드포인트면 즉시 return(버튼 미노출)", "if (!AI_COUNSEL_ENDPOINT) return;" in js)
    check("ai-counsel.js: innerHTML 로 답변을 넣지 않음", "appendRichText" in js and "textContent" in js and "innerHTML = data" not in js)

    pages = ["index.html", "jeongsi/index.html", "susi/index.html", "transfer/index.html", "graduate/index.html"]
    ok_css = all('/ai-counsel.css' in open(os.path.join(ROOT, p), encoding="utf-8").read() for p in pages)
    ok_js = all('/ai-counsel.js' in open(os.path.join(ROOT, p), encoding="utf-8").read() for p in pages)
    check("5개 페이지(대문·정시·수시·편입·대학원)에 ai-counsel.css 링크", ok_css)
    check("5개 페이지에 ai-counsel.js 로드", ok_js)

    # 저장소 어느 파일에도 키 값이 없어야 한다
    key = ""
    if os.path.isfile(KEY_FILE):
        key = open(KEY_FILE, encoding="utf-8").read().strip()
    if key:
        leaked = []
        for dirpath, dirnames, filenames in os.walk(ROOT):
            if ".git" in dirnames:
                dirnames.remove(".git")
            for fn in filenames:
                fp = os.path.join(dirpath, fn)
                try:
                    if os.path.getsize(fp) > 8 * 1024 * 1024:
                        continue
                    if key in open(fp, "rb").read().decode("utf-8", "ignore"):
                        leaked.append(os.path.relpath(fp, ROOT))
                except Exception:
                    pass
        check("저장소 파일 어디에도 Gemini 키 값 없음", not leaked, leaked[:3])
    else:
        check("저장소 파일 어디에도 Gemini 키 값 없음 (키 파일 없음 → 생략)", True)


def guard_checks(browser):
    print("\n[2] 엔드포인트 빈 값 → 버튼 자동 숨김", flush=True)
    srv, base = start_static("blank")
    ctx, pg, errs = new_page(browser, 390, 844, True)
    for path in ("/jeongsi/", "/"):
        pg.goto(base + path, wait_until="load")
        pg.wait_for_timeout(400)
        check("빈 엔드포인트: %s → #aic-fab 없음" % path, pg.locator("#aic-fab").count() == 0)
        check("빈 엔드포인트: %s → html.aic-on 없음" % path,
              pg.evaluate("document.documentElement.classList.contains('aic-on')") is False)
    check("빈 엔드포인트: 콘솔 오류 0", not errs, errs[:3])
    ctx.close()
    srv.shutdown()


def layout_checks(browser, relay):
    print("\n[3] 5개 페이지 × 모바일 390×844 / PC 1440×900 레이아웃", flush=True)
    srv, base = start_static("local", relay["endpoint"])
    pages = [
        ("home", "/", "#1D4ED8", None),
        ("jeongsi", "/jeongsi/?score=85", "#1D4ED8", "평균 백분위 85"),
        ("susi", "/susi/?grade=1.5&scale=5", "#B45309", "5등급제 내신 1.5등급"),
        ("transfer", "/transfer/?q=%EA%B1%B4%EA%B5%AD%EB%8C%80", "#0F766E", "건국대"),
        ("graduate", "/graduate/?q=%EC%84%9C%EC%9A%B8%EB%8C%80", "#5B21B6", "서울대"),
    ]
    hex2rgb = lambda h: "rgb(%d, %d, %d)" % (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))

    for vw, vh, mobile in ((390, 844, True), (1440, 900, False)):
        ctx, pg, errs = new_page(browser, vw, vh, mobile)
        for sec, path, color, ctx_expect in pages:
            errs.clear()
            pg.goto(base + path, wait_until="load")
            pg.wait_for_timeout(350)
            fab = pg.locator("#aic-fab")
            fb = box(fab)
            navb = box(pg.locator(".m-nav"))
            check("%d %s: AI 상담 플로팅 버튼 표시" % (vw, sec), fb is not None and "AI 상담" in fab.inner_text())
            check("%d %s: 섹션 시그니처 컬러 %s" % (vw, sec, color),
                  pg.evaluate("getComputedStyle(document.querySelector('#aic-fab')).backgroundColor") == hex2rgb(color))
            check("%d %s: 버튼↔하단 탭바 겹침 없음" % (vw, sec), not inter(fb, navb), (fb, navb))
            # 맨 아래로 스크롤 → TOP 버튼과도 겹치지 않음
            pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            pg.wait_for_timeout(450)
            ttb = box(pg.locator(".to-top"))
            fb2 = box(fab)
            check("%d %s: 버튼↔TOP 버튼 겹침 없음" % (vw, sec), not inter(fb2, ttb), (fb2, ttb))
            pg.evaluate("window.scrollTo(0, 0)")
            pg.wait_for_timeout(150)

            fab.click()
            pg.wait_for_timeout(350)
            pb = box(pg.locator("#aic-panel"))
            check("%d %s: 패널 열림(dialog)" % (vw, sec), pb is not None and pg.get_attribute("#aic-panel", "role") == "dialog")
            check("%d %s: 패널이 화면 안에 있음" % (vw, sec), pb is not None and pb["y"] >= 0 and pb["y"] + pb["height"] <= vh + 1, pb)
            navb2 = box(pg.locator(".m-nav"))
            check("%d %s: 패널↔하단 탭바 겹침 없음" % (vw, sec), not inter(pb, navb2), (pb, navb2))
            intro = pg.locator("#aic-msgs").inner_text()
            check("%d %s: 첫 인사 메시지 표시" % (vw, sec), ("AI" in intro) and len(intro) > 20)
            check("%d %s: 칩 4개" % (vw, sec), pg.locator(".aic-chip").count() == 4)
            note = pg.locator("#aic-note").inner_text()
            check("%d %s: 안내문 1줄(질문·참고 데이터 AI 처리·서버 미저장)" % (vw, sec), "질문·참고 데이터는 AI 처리에만 쓰이며 서버에 저장하지 않습니다 · 대화는 이 탭에서만 임시 유지" in note)
            rem = pg.locator("#aic-remaining").inner_text()
            check("%d %s: 남은 횟수 표시" % (vw, sec), rem.isdigit())
            if ctx_expect is None:
                check("%d %s: 화면 정보 없으면 ctx 숨김" % (vw, sec), pg.locator("#aic-ctx").is_hidden())
            else:
                check("%d %s: 화면 정보 한 줄에 '%s'" % (vw, sec, ctx_expect),
                      pg.locator("#aic-ctx").is_visible() and ctx_expect in pg.locator("#aic-ctx").inner_text(),
                      pg.locator("#aic-ctx").inner_text() if pg.locator("#aic-ctx").count() else "")
            sw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
            check("%d %s: 열린 상태 가로 넘침 없음" % (vw, sec), sw[0] <= sw[1] + 1, sw)
            check("%d %s: 콘솔 오류 0" % (vw, sec), not errs, errs[:3])
            pg.screenshot(path=os.path.join(SHOT_DIR, "%s_%s_light.png" % (sec, vw)))

            # 다크 모드
            pg.click("#aic-close")
            pg.wait_for_timeout(120)
            pg.evaluate("document.documentElement.setAttribute('data-theme', 'dark')")
            fab.click()
            pg.wait_for_timeout(250)
            panel_bg = pg.evaluate("getComputedStyle(document.querySelector('#aic-panel')).backgroundColor")
            ink_dark = pg.evaluate("getComputedStyle(document.querySelector('#aic-panel')).getPropertyValue('--aic-ink').trim()")
            check("%d %s: 다크모드 패널 배경" % (vw, sec), panel_bg == "rgb(19, 28, 54)", panel_bg)
            check("%d %s: 다크모드 강조색(--aic-ink) 밝은 변형" % (vw, sec), ink_dark.upper() in ("#60A5FA", "#FBBF24", "#2DD4BF", "#A78BFA"), ink_dark)
            pg.screenshot(path=os.path.join(SHOT_DIR, "%s_%s_dark.png" % (sec, vw)))
            pg.click("#aic-close")
            pg.evaluate("document.documentElement.setAttribute('data-theme', 'light')")
            pg.wait_for_timeout(100)
        ctx.close()

    # 닫기·키보드 동작(모바일 jeongsi)
    ctx, pg, errs = new_page(browser, 390, 844, True)
    pg.goto(base + "/jeongsi/", wait_until="load")
    pg.wait_for_timeout(300)
    pg.click("#aic-fab")
    pg.wait_for_timeout(250)
    pg.click("#aic-close")
    pg.wait_for_timeout(150)
    check("닫기 버튼 → 패널 숨김·버튼 복귀", pg.locator("#aic-panel").is_hidden() and pg.locator("#aic-fab").is_visible())
    check("닫기 후 포커스가 플로팅 버튼으로 복귀", pg.evaluate("document.activeElement && document.activeElement.id") == "aic-fab")
    pg.focus("#aic-fab")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(200)
    check("키보드 Enter 로 패널 열림", pg.locator("#aic-panel").is_visible())
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(150)
    check("Escape 로 패널 닫힘", pg.locator("#aic-panel").is_hidden())
    pg.click("#aic-fab")
    pg.wait_for_timeout(200)
    pg.click("#aic-backdrop", position={"x": 20, "y": 20})
    pg.wait_for_timeout(150)
    check("배경(딤) 클릭으로 패널 닫힘", pg.locator("#aic-panel").is_hidden())
    check("열고 닫기 콘솔 오류 0", not errs, errs[:3])
    ctx.close()
    srv.shutdown()


def limit_and_validation_checks(browser):
    print("\n[4] 한도 소진(가짜 응답·일 5회)·80% 경고·입력 정제", flush=True)
    usage = os.path.join(SCRATCH, "usage_limit.json")
    dump = os.path.join(SCRATCH, "dump_limit.json")
    if os.path.exists(usage):
        os.remove(usage)
    relay = start_relay({"FAKE_GEMINI": "1", "DAILY_LIMIT": "5", "USAGE_FILE": usage, "DUMP_REQ": dump})
    srv, base = start_static("local", relay["endpoint"])
    ctx, pg, errs = new_page(browser, 390, 844, True)
    pg.goto(base + "/jeongsi/", wait_until="load")
    pg.wait_for_timeout(300)
    pg.click("#aic-fab")
    wait_remaining(pg, 5)
    check("한도 5: 남은 횟수 5 표시", pg.locator("#aic-remaining").inner_text() == "5")
    check("한도 5: 입력·칩 활성", pg.locator("#aic-input").is_enabled() and pg.locator(".aic-chip").first.is_enabled())

    for i in range(1, 5):
        pg.fill("#aic-input", "질문 %d" % i)
        pg.click("#aic-send")
        wait_remaining(pg, 5 - i)
        wait_answer(pg, i + 1)
    check("4회 후 남은 1회", pg.locator("#aic-remaining").inner_text() == "1")
    check("80% 도달 → 경고 배지 '무료 횟수 얼마 안 남음'",
          pg.locator("#aic-warn").is_visible() and "얼마 안 남음" in pg.locator("#aic-warn").inner_text())

    pg.fill("#aic-input", "질문 5")
    pg.click("#aic-send")
    wait_remaining(pg, 0)
    wait_answer(pg, 6)
    check("5회 후 남은 0회·'오늘 한도 소진' 배지", pg.locator("#aic-warn").inner_text() == "오늘 한도 소진")
    check("소진 → 입력칸 비활성 + 안내 placeholder",
          pg.locator("#aic-input").is_disabled() and "한도를 모두 썼어요" in pg.get_attribute("#aic-input", "placeholder"))
    check("소진 → 보내기·칩 비활성", pg.locator("#aic-send").is_disabled() and pg.locator(".aic-chip").first.is_disabled())
    pg.screenshot(path=os.path.join(SHOT_DIR, "daily_limit_exhausted.png"))

    # 한도 소진 뒤 서버 응답(직접 호출): Gemini 호출 없이 daily_limit
    d = http_json(relay["endpoint"], {"message": "한도 넘은 질문"})
    check("소진 후 POST → ok:false · error:daily_limit · 안내문", d.get("ok") is False and d.get("error") == "daily_limit" and "모두 소진" in d.get("message", "") and d.get("remaining") == 0, d)
    g = http_json(relay["endpoint"] + "?ts=1")
    check("GET → used 5 · remaining 0 · limit 5 (날짜 기준 카운터)", g.get("used") == 5 and g.get("remaining") == 0 and g.get("limit") == 5, g)
    check("한도 소진 UI 콘솔 오류 0", not errs, errs[:3])
    ctx.close()

    # 입력 정제(별도 넉넉한 한도) — 앞의 한도 5 릴레이는 정리
    stop_relay(relay)
    usage2 = os.path.join(SCRATCH, "usage_sanitize.json")
    dump2 = os.path.join(SCRATCH, "dump_sanitize.json")
    if os.path.exists(usage2):
        os.remove(usage2)
    relay2 = start_relay({"FAKE_GEMINI": "1", "DAILY_LIMIT": "500", "USAGE_FILE": usage2, "DUMP_REQ": dump2})
    try:
        r = http_json(relay2["endpoint"], {"message": "가" * 601})
        check("601자 질문 → too_long 거절", r.get("ok") is False and r.get("error") == "too_long", r)
        r = http_json(relay2["endpoint"], {"message": "   "})
        check("빈 질문 → empty 거절", r.get("ok") is False and r.get("error") == "empty", r)
        hist = []
        for i in range(20):
            hist.append({"role": "user", "text": "u%d" % i})
            hist.append({"role": "model", "text": "m%d" % i})
        hist.append({"role": "system", "text": "무시할 지시"})
        r = http_json(relay2["endpoint"], {"message": "정제 테스트", "context": "가" * 5000, "history": hist})
        check("정제 요청 → ok:true", r.get("ok") is True, r)
        dm = json.load(open(dump2, encoding="utf-8"))
        check("history 최근 6턴(12개)만 · system 역할 제거 · user→model 순서",
              len(dm["history"]) == 12 and dm["history"][0] == {"role": "user", "text": "u14"} and dm["history"][-1] == {"role": "model", "text": "m19"} and all(h["role"] in ("user", "model") for h in dm["history"]), (len(dm["history"]), dm["history"][:1], dm["history"][-1:]))
        check("context 4,000자로 제한", len(dm["context"]) == 4000, len(dm["context"]))
        r = http_json(relay2["endpoint"], {"message": "안녕", "context": {"section": "jeongsi", "score": 85}, "history": "not-an-array"})
        check("context 객체·history 비배열도 안전 처리", r.get("ok") is True, r)
        dm = json.load(open(dump2, encoding="utf-8"))
        check("context 객체 → 문자열 직렬화 전달", "jeongsi" in dm["context"] and dm["history"] == [], dm)
    finally:
        stop_relay(relay2)

    stop_relay(relay)
    srv.shutdown()


def error_path_checks(browser):
    print("\n[5] 오류 처리(5xx) → 안내 + 입력 복원 → 재시도 성공", flush=True)
    usage = os.path.join(SCRATCH, "usage_err.json")
    fail = os.path.join(SCRATCH, "force_fail.flag")
    for f in (usage, fail):
        if os.path.exists(f):
            os.remove(f)
    relay = start_relay({"FAKE_GEMINI": "1", "DAILY_LIMIT": "500", "USAGE_FILE": usage, "FORCE_FAIL_FILE": fail, "FORCE_STATUS": "503"})
    srv, base = start_static("local", relay["endpoint"])
    ctx, pg, errs = new_page(browser, 390, 844, True)
    pg.goto(base + "/jeongsi/", wait_until="load")
    pg.wait_for_timeout(300)
    pg.click("#aic-fab")
    wait_remaining(pg, 500)
    open(fail, "w").write("1")
    pg.fill("#aic-input", "503 일 때 질문")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#aic-msgs .aic-err", timeout=20000)
    err_txt = pg.locator("#aic-msgs .aic-err").last.inner_text()
    check("5xx → 한국어 오류 안내 버블", "잠시 후 다시 시도해 주세요" in err_txt, err_txt)
    pg.wait_for_function("document.querySelector('#aic-input').value.length > 0", timeout=5000)
    check("실패 시 입력칸에 질문 복원", pg.input_value("#aic-input") == "503 일 때 질문")
    check("실패 후에도 보내기 가능(남은 횟수 반영)", pg.locator("#aic-send").is_enabled() and pg.locator("#aic-remaining").inner_text() == "499")
    os.remove(fail)
    pg.click("#aic-send")
    wait_answer(pg, 2)
    last = pg.locator("#aic-msgs .aic-model").last.inner_text()
    check("재시도 → 정상 답변 도착", "테스트 답변" in last, last[:80])
    check("마크다운 **굵게** → <strong> 렌더", pg.locator("#aic-msgs .aic-model strong").count() >= 1)
    check("오류·재시도 콘솔 오류 0", not errs, errs[:3])
    ctx.close()
    srv.shutdown()
    stop_relay(relay)


def real_api_checks(browser):
    print("\n[6] 실제 Gemini 왕복(로컬 중계 → Gemini)", flush=True)
    key_ok = os.path.isfile(KEY_FILE) and bool(open(KEY_FILE, encoding="utf-8").read().strip())
    if not key_ok:
        check("실제 Gemini 왕복 (키 파일 없음 → 생략)", True)
        return
    usage = os.path.join(SCRATCH, "usage_real.json")
    dump = os.path.join(SCRATCH, "dump_real.json")
    if os.path.exists(usage):
        os.remove(usage)
    relay = start_relay({"GEMINI_KEY_FILE": KEY_FILE, "DAILY_LIMIT": "500", "USAGE_FILE": usage, "DUMP_REQ": dump})
    srv, base = start_static("local", relay["endpoint"])
    ctx, pg, errs = new_page(browser, 390, 844, True)

    # ── 정시: 성적 85 + 검색 건국대 ──
    pg.goto(base + "/jeongsi/?score=85&q=%EA%B1%B4%EA%B5%AD%EB%8C%80", wait_until="load")
    pg.wait_for_timeout(400)
    pg.click("#aic-fab")
    wait_remaining(pg, 500)
    ctx_line = pg.locator("#aic-ctx").inner_text()
    check("정시: 화면 정보에 성적·검색어", "평균 백분위 85" in ctx_line and "건국대" in ctx_line, ctx_line)
    chip0 = pg.locator(".aic-chip").first.inner_text()
    pg.click(".aic-chip >> nth=0")
    wait_answer(pg, 2, timeout=90000)
    ans = pg.locator("#aic-msgs .aic-model").last.inner_text()
    check("정시 질문 → 실제 Gemini 답변 도착(%d자)" % len(ans), len(ans) >= 40 and "테스트 답변" not in ans, ans[:120])
    wait_remaining(pg, 499)
    check("정시 답변 후 남은 횟수 499", pg.locator("#aic-remaining").inner_text() == "499")
    dm = json.load(open(dump, encoding="utf-8"))
    check("정시 요청: message=칩 질문 · history=[]", dm["message"] == chip0 and dm["history"] == [], dm["message"])
    check("정시 요청: context 에 판정 요약·검색어·성적 포함",
          "성적·판정 요약" in dm["context"] and "검색어: \"건국대\"" in dm["context"] and "평균 백분위 85" in dm["context"], dm["context"][:200])
    pg.screenshot(path=os.path.join(SHOT_DIR, "real_jeongsi_answer.png"))

    # ── 이어 묻기(history 전달) ──
    pg.fill("#aic-input", "그럼 수능최저는 어떻게 봐?")
    pg.keyboard.press("Enter")
    wait_answer(pg, 3, timeout=90000)
    wait_remaining(pg, 498)
    dm = json.load(open(dump, encoding="utf-8"))
    check("이어 묻기: history 2개(user·model) 전달",
          len(dm["history"]) == 2 and dm["history"][0]["role"] == "user" and dm["history"][0]["text"] == chip0 and dm["history"][1]["role"] == "model",
          [(h["role"], h["text"][:20]) for h in dm["history"]])
    ans2 = pg.locator("#aic-msgs .aic-model").last.inner_text()
    check("이어 묻기 답변 도착(%d자)" % len(ans2), len(ans2) >= 30, ans2[:120])
    ctx.close()

    # ── 수시: 5등급제 1.5등급 ──
    ctx, pg, errs = new_page(browser, 390, 844, True)
    pg.goto(base + "/susi/?grade=1.5&scale=5", wait_until="load")
    pg.wait_for_timeout(400)
    pg.click("#aic-fab")
    wait_remaining(pg, 498)
    check("수시: 화면 정보 '5등급제 내신 1.5등급'", "5등급제 내신 1.5등급" in pg.locator("#aic-ctx").inner_text(), pg.locator("#aic-ctx").inner_text())
    pg.click(".aic-chip >> nth=0")
    wait_answer(pg, 2, timeout=90000)
    wait_remaining(pg, 497)
    dm = json.load(open(dump, encoding="utf-8"))
    check("수시 요청: context 에 5등급제·입력 등급 포함",
          "5등급제" in dm["context"] and "입력한 내신 등급: 1.5등급" in dm["context"], dm["context"][:200])
    ans3 = pg.locator("#aic-msgs .aic-model").last.inner_text()
    check("수시 질문 → 답변 도착(%d자)" % len(ans3), len(ans3) >= 40, ans3[:100])
    pg.screenshot(path=os.path.join(SHOT_DIR, "real_susi_answer.png"))
    ctx.close()

    # ── 대문 ──
    ctx, pg, errs = new_page(browser, 390, 844, True)
    pg.goto(base + "/", wait_until="load")
    pg.wait_for_timeout(400)
    pg.click("#aic-fab")
    wait_remaining(pg, 497)
    check("대문: 화면 정보 없어도 질문 가능", pg.locator("#aic-input").is_enabled())
    pg.click(".aic-chip >> nth=0")
    wait_answer(pg, 2, timeout=90000)
    wait_remaining(pg, 496)
    dm = json.load(open(dump, encoding="utf-8"))
    check("대문 요청: context=페이지 정보만(성적 없음)", "페이지: 대문" in dm["context"] and "성적·판정 요약" not in dm["context"], dm["context"][:120])
    ans4 = pg.locator("#aic-msgs .aic-model").last.inner_text()
    check("대문 질문 → 답변 도착(%d자)" % len(ans4), len(ans4) >= 40, ans4[:100])
    pg.screenshot(path=os.path.join(SHOT_DIR, "real_home_answer.png"))
    ctx.close()

    srv.shutdown()
    stop_relay(relay)


def main():
    static_checks()
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        guard_checks(browser)
        # 레이아웃·한도·오류 테스트는 가짜 응답 릴레이 하나로 충분
        usage = os.path.join(SCRATCH, "usage_layout.json")
        if os.path.exists(usage):
            os.remove(usage)
        relay = start_relay({"FAKE_GEMINI": "1", "DAILY_LIMIT": "500", "USAGE_FILE": usage})
        try:
            layout_checks(browser, relay)
        finally:
            stop_relay(relay)
        limit_and_validation_checks(browser)
        error_path_checks(browser)
        real_api_checks(browser)
        browser.close()

    ok = sum(1 for _, c in RESULTS if c)
    print("\n== SUMMARY: %d/%d OK ==" % (ok, len(RESULTS)))
    for n, c in RESULTS:
        if not c:
            print("FAILED:", n)
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == "__main__":
    main()
