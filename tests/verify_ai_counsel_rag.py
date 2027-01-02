# -*- coding: utf-8 -*-
"""입시한입 AI 상담 — 실데이터 그라운딩(경량 RAG) + UX 4건 검증 (2026-12-31)

  LD_LIBRARY_PATH=/workspace/work/chromium-libs/usr/lib/x86_64-linux-gnu:/workspace/work/chromium-libs/lib/x86_64-linux-gnu \
    python3 tests/verify_ai_counsel_rag.py

  로컬 중계(dev_server.py, FAKE_GEMINI=1)로 실제 브라우저에서 질문을 보내고,
  DUMP_REQ 로 서버에 도착한 context(실데이터 근거)를 검사한다. (실제 Gemini 호출 없음)

  점검:
  1) 정적: Code.gs 프롬프트·MAX_CONTEXT_CHARS 4000 · ai-counsel.js sessionStorage/글자수 제한 · CSS wrap · 7개 페이지 로드
  2) 그라운딩(대문): 사용자 QA 질문 5개 그대로 → context 에 실제 대학·70% 컷·일정·DB 미확인 포함
  3) 그라운딩(수시·편입·대학원)
  4) UX: 600자 초과 경고·전송 차단(잘림 없음) · 새로고침 유지(sessionStorage) · 탭 닫으면 삭제 · 칩 잘림 0
  5) 일정 페이지(/jeongsi/schedule.html·/susi/suneung.html) AI 상담 버튼 + 콘솔 오류 0
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify_ai_counsel as V  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = V.ROOT
SCRATCH = "/workspace/work/ai-counsel-test"
os.makedirs(SCRATCH, exist_ok=True)


def schedule_nums():
    """jeongsi/data/universities.json에서 2027 정시 원서접수 일정 수치를 계산한다."""
    unis = json.load(open(os.path.join(ROOT, "jeongsi/data/universities.json"), encoding="utf-8"))["universities"]
    starts4 = starts5 = end6 = end7 = s4e7 = 0
    for u in unis:
        m = re.search(r"1\.\s*(\d{1,2})\.\s*\([^)]*\)\s*[0-9:]*\s*[~∼-]\s*1\.\s*(\d{1,2})\.", u.get("schedule", ""))
        if not m:
            continue
        a, b = int(m.group(1)), int(m.group(2))
        if a == 4:
            starts4 += 1
            if b == 7:
                s4e7 += 1
        elif a == 5:
            starts5 += 1
        if b == 6:
            end6 += 1
        elif b == 7:
            end7 += 1
    return starts4, starts5, end6, end7, s4e7


def static_checks():
    print("\n[1] 정적 점검", flush=True)
    code = open(os.path.join(ROOT, "tools/apps-script/Code.gs"), encoding="utf-8").read()
    V.check("Code.gs: MAX_CONTEXT_CHARS 4000", "MAX_CONTEXT_CHARS: 4000" in code)
    V.check("Code.gs: [입시한입 실데이터] 활용 지시", "[입시한입 실데이터]" in code and "직접 인용" in code)
    V.check("Code.gs: [DB 미확인 대학] 지시", "[DB 미확인 대학]" in code and "등록되지 않은 대학" in code)
    V.check("Code.gs: 정시 수능최저 언급 금지", "정시모집(수능 위주)에는 수능최저학력기준이 없습니다" in code and "꺼내거나 적용된다고 말하지 마세요" in code)
    V.check("Code.gs: 이어 묻기 결합 지시", "이어 묻기" in code and "이전 턴의 성적" in code)
    V.check("Code.gs: 마지막 1~2줄 모집요강 안내", "최종 기준은 공식 모집요강 확인, 합격 보장은 아닙니다" in code)

    js = open(os.path.join(ROOT, "ai-counsel.js"), encoding="utf-8").read()
    V.check("ai-counsel.js: sessionStorage 사용 · localStorage 미사용", "sessionStorage" in js and "localStorage" not in js)
    V.check("ai-counsel.js: 조용한 slice 잘림 없음", "clean(raw).slice(0, MAX_CHARS)" not in js and "maxLength = MAX_CHARS" not in js)
    V.check("ai-counsel.js: 600자 초과 경고·차단 로직", "isOverLimit" in js and "aic-over" in js)
    V.check("ai-counsel.js: 새 안내문", "질문·참고 데이터는 AI 처리에만 쓰이며 서버에 저장하지 않습니다 · 대화는 이 탭에서만 임시 유지" in js)
    V.check("ai-counsel.js: 실데이터 JSON 경로 4섹션", all(p in js for p in ["/jeongsi/data/universities.json", "/susi/data/depts.json", "/transfer/data/transfer.json", "/graduate/data/grad.json"]))
    V.check("ai-counsel.js: 정시 규칙 문구(수능최저 언급 금지)", "정시 질문에서 수능최저를 절대 언급하지 마라" in js)
    V.check("ai-counsel.js: DB 미확인 문구", "※ 질문의 대학명(" in js and "은 입시한입 DB에서 확인되지 않음" in js)

    css = open(os.path.join(ROOT, "ai-counsel.css"), encoding="utf-8").read()
    V.check("ai-counsel.css: 칩 flex-wrap", "flex-wrap: wrap" in css and ".aic-chips" in css)
    V.check("ai-counsel.css: 글자 수/경고 스타일", ".aic-meta" in css and ".aic-count" in css and ".aic-over" in css)

    pages = ["index.html", "jeongsi/index.html", "susi/index.html", "transfer/index.html", "graduate/index.html",
             "jeongsi/schedule.html", "susi/suneung.html"]
    for p in pages:
        h = open(os.path.join(ROOT, p), encoding="utf-8").read()
        V.check("페이지 %s: ai-counsel.css·js 로드" % p, "/ai-counsel.css" in h and "/ai-counsel.js" in h)

    # 일정 데이터 수치 재확인(2027 정시 원서접수) — ai-counsel.js FACT_J가 데이터와 일치하는지
    starts4, starts5, end6, end7, s4e7 = schedule_nums()
    fact = re.search(r"var FACT_J = '([^']+)'", js).group(1)
    V.check("정시 일정 데이터: 1/4 시작 %d · 1/5 시작 %d · 1/6 마감 %d · 1/7 마감 %d" % (starts4, starts5, end6, end7),
            ("2027-01-04(월) 시작(%d개교)" % starts4) in fact and ("%d개교 01-07(목) 마감" % s4e7) in fact
            and ("%d개교 01-06(수) 마감" % end6) in fact and ("01-05(화) 시작 %d개교" % starts5) in fact
            and ("01-07(목) 마감 전체 %d개교" % end7) in fact, fact)


def send_and_dump(pg, q, dump, model_bubbles, timeout=60000):
    pg.fill("#aic-input", q)
    pg.click("#aic-send")
    V.wait_answer(pg, model_bubbles, timeout=timeout)
    return json.load(open(dump, encoding="utf-8"))


def grounding_checks(browser, base, dump):
    print("\n[2] 그라운딩 — 사용자 QA 질문 5개 (대문, FAKE 중계)", flush=True)
    s4, s5, e6, e7, s4e7 = schedule_nums()
    ctx, pg, errs = V.new_page(browser, 390, 844, True)
    pg.goto(base + "/", wait_until="load")
    pg.wait_for_timeout(400)
    pg.click("#aic-fab")
    V.wait_remaining(pg, 500)

    dm = send_and_dump(pg, "국어 88, 수학 85, 탐구 86인데 서울 컴공 어디 가능해?", dump, 2)
    c = dm["context"]
    V.check("Q1: 단순 평균 86.3 계산", "단순 평균 86.3" in c, c[:400])
    V.check("Q1: 학과 필터 '컴공' · 지역 필터 '서울'", "학과·계열 필터: 컴공" in c and "지역 필터: 서울" in c)
    V.check("Q1: 후보 12곳 + 2026 70% 컷 수치", "[후보 12곳" in c and c.count("2026 70% 컷") >= 8)
    V.check("Q1: 실제 서울 컴퓨터 계열 대학명 포함",
            sum(1 for n in ["컴퓨터", "소프트웨어"] if n in c) == 2 and ("대학교" in c))
    V.check("Q1: 일정 사실 + 정시 규칙 주입", "2027-01-04" in c and "수능최저" in c and "정시 규칙" in c)
    V.check("Q1: context 4000자 이하", 0 < len(c) <= 4000, len(c))

    dm = send_and_dump(pg, "그럼 지방은?", dump, 3)
    c = dm["context"]
    V.check("Q2: 이전 질문 성적 이어받음(86.3)", "86.3" in c and "이전 질문" in c, c[:500])
    V.check("Q2: 학과(컴공) 이어받음 + 지역 지방", "컴공 (이전 질문에서 이어받음)" in c and "지역 필터: 지방" in c)
    V.check("Q2: 지방 실제 대학명 + 70% 컷", "[후보 12곳" in c and any(n in c for n in ["부산대학교", "경북대학교", "충남대학교", "경상국립대학교"]) and "70% 컷" in c)

    dm = send_and_dump(pg, "건국대 글로컬 의예과 백분위 97이면 가능해?", dump, 4)
    c = dm["context"]
    V.check("Q3: 건국대학교 글로컬캠퍼스 의예과 매칭", "[대학] 건국대학교 글로컬캠퍼스" in c and "[모집단위] 건국대학교 글로컬캠퍼스 의예과" in c, c[:500])
    V.check("Q3: 2026 70% 컷 98.0 · 차이 -1.0%p · 판정", "2026 70% 컷 98.0" in c and "-1.0%p" in c and "적정" in c)
    V.check("Q3: 정원·전형 정보", "정원 9명" in c and "전형:" in c)
    V.check("Q3: 본교(서울캠퍼스)로 오매칭 안 됨", "[대학] 건국대학교(서울캠퍼스)" not in c)
    V.check("Q3: 지역 서울 오염 없음", "지역 필터: 서울" not in c)

    dm = send_and_dump(pg, "정시 원서접수 언제 시작해?", dump, 5)
    c = dm["context"]
    V.check("Q4: 1월 4일 시작 %d개교" % s4, ("2027-01-04(월) 시작(%d개교)" % s4) in c)
    V.check("Q4: %d개교 1/7 마감 · %d개교 1/6 마감" % (s4e7, e6),
            ("%d개교 01-07(목) 마감" % s4e7) in c and ("%d개교 01-06(수) 마감" % e6) in c)
    V.check("Q4: 조기 마감 %d곳 명단" % e6, all(n in c for n in ["연세대", "이화여대", "고려대", "단국대", "서울대", "서울시립대", "GIST"]))

    dm = send_and_dump(pg, "한입대학교 갈 수 있어?", dump, 6)
    c = dm["context"]
    V.check("Q5: DB 미확인 대학 표시", "[DB 미확인 대학]" in c and "※ 질문의 대학명(한입대학교)은 입시한입 DB에서 확인되지 않음" in c, c[-200:])
    V.check("Q5: 없는 대학 후보를 지어내지 않음", "[후보 " not in c)
    V.check("그라운딩 대문 콘솔 오류 0", not errs, errs[:3])
    pg.screenshot(path=os.path.join(V.SHOT_DIR, "rag_home_conversation.png"))
    ctx.close()

    print("\n[3] 그라운딩 — 수시·편입·대학원", flush=True)
    ctx, pg, errs = V.new_page(browser, 390, 844, True)
    pg.goto(base + "/susi/", wait_until="load")
    pg.wait_for_timeout(350)
    pg.click("#aic-fab")
    pg.wait_for_timeout(1200)
    dm = send_and_dump(pg, "내신 1.8등급이면 건국대 경영 가능해?", dump, 2)
    c = dm["context"]
    V.check("수시 Q1: 건국대 경영학과 · 교과 2 · 종합 2.56", "건국대학교 경영학과" in c and "교과 2" in c and "종합 2.56" in c, c[-500:])
    V.check("수시 Q1: 판정(+0.2등급 적정) · 전형 정원", "+0.20등급 → 적정" in c and "정원 15명" in c)
    V.check("수시 Q1: 수능최저 기준 주입", "[수능최저 기준]" in c)
    dm = send_and_dump(pg, "5등급제 1.5등급인데 서울 컴공 어디?", dump, 3)
    c = dm["context"]
    V.check("수시 Q2: 5등급제→9등급 환산 구간(1.14~2.92) · 중앙값 2.03", "9등급 환산 1.14~2.92 구간" in c and "구간 중앙값 2.03" in c, c[:600])
    V.check("수시 Q2: 서울 컴공 후보 12곳", "[후보 12곳" in c and "2026 수시 70% 컷" in c)
    V.check("수시 콘솔 오류 0", not errs, errs[:3])
    ctx.close()

    ctx, pg, errs = V.new_page(browser, 390, 844, True)
    pg.goto(base + "/transfer/", wait_until="load")
    pg.wait_for_timeout(350)
    pg.click("#aic-fab")
    pg.wait_for_timeout(1200)
    dm = send_and_dump(pg, "서울대 편입 조건 알려줘", dump, 2)
    c = dm["context"]
    V.check("편입: 서울대 요강 요약 주입", "[편입] 서울대학교" in c and "학사편입 54명" in c and "2026.12.7" in c)
    ctx.close()

    ctx, pg, errs = V.new_page(browser, 390, 844, True)
    pg.goto(base + "/graduate/", wait_until="load")
    pg.wait_for_timeout(350)
    pg.click("#aic-fab")
    pg.wait_for_timeout(1200)
    dm = send_and_dump(pg, "일반·전문·특수대학원 차이가 뭐야?", dump, 2)
    c = dm["context"]
    V.check("대학원 Q1: 유형 설명 주입", "[대학원 유형]" in c and "일반대학원=" in c)
    V.check("대학원 Q1: '특수대학원'을 DB 미확인 대학으로 오인하지 않음", "DB 미확인" not in c, c[-300:])
    dm = send_and_dump(pg, "서울대 석사 지원 조건 알려줘", dump, 3)
    c = dm["context"]
    V.check("대학원 Q2: 서울대 석사 요건 주입", "[대학원] 서울대학교" in c and "TEPS" in c and "2026.9.28" in c)
    V.check("대학원 콘솔 오류 0", not errs, errs[:3])
    ctx.close()


def ux_checks(browser, base):
    print("\n[4] UX — 600자 초과 경고·전송 차단 · 새로고침 유지 · 탭 닫으면 삭제", flush=True)
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(base + "/jeongsi/", wait_until="load")
    pg.wait_for_timeout(350)
    pg.click("#aic-fab")
    pg.wait_for_timeout(900)
    V.check("글자 수 표시 초기값 0/600", pg.inner_text("#aic-count") == "0/600", pg.inner_text("#aic-count"))
    V.check("초과 경고 초기 숨김", pg.locator("#aic-over").is_hidden())

    pg.fill("#aic-input", "가" * 601)
    pg.wait_for_timeout(150)
    V.check("601자: 입력값이 잘리지 않고 그대로 601자", len(pg.input_value("#aic-input")) == 601, len(pg.input_value("#aic-input")))
    V.check("601자: 카운터 '601/600' + 초과 강조", pg.inner_text("#aic-count") == "601/600" and "is-over" in (pg.get_attribute("#aic-count", "class") or ""))
    V.check("601자: 빨간 경고 문구 표시", pg.locator("#aic-over").is_visible() and "600자" in pg.inner_text("#aic-over"))
    V.check("601자: 전송 버튼 비활성화", pg.locator("#aic-send").is_disabled())
    pg.press("#aic-input", "Enter")
    pg.wait_for_timeout(300)
    V.check("601자: Enter 로도 전송되지 않음", pg.locator("#aic-msgs .aic-user").count() == 0)
    pg.screenshot(path=os.path.join(V.SHOT_DIR, "ux_over_600.png"))

    pg.fill("#aic-input", "가" * 500)
    pg.wait_for_timeout(120)
    V.check("500자: 카운터 '500/600' + 강조(is-warn)", pg.inner_text("#aic-count") == "500/600" and "is-warn" in (pg.get_attribute("#aic-count", "class") or ""))
    V.check("500자: 경고 숨김 · 전송 가능", pg.locator("#aic-over").is_hidden() and pg.locator("#aic-send").is_enabled())

    pg.fill("#aic-input", "가" * 600)
    pg.wait_for_timeout(120)
    V.check("600자: 경고 없음 · 전송 가능", pg.inner_text("#aic-count") == "600/600" and pg.locator("#aic-over").is_hidden() and pg.locator("#aic-send").is_enabled())

    # 정상 질문 → 답변 → 새로고침 유지
    pg.fill("#aic-input", "국어 88 수학 85 탐구 86 서울 컴공")
    pg.click("#aic-send")
    V.wait_answer(pg, 2, timeout=60000)
    V.check("질문 전송 후 입력칸 비움·카운터 0/600", pg.input_value("#aic-input") == "" and pg.inner_text("#aic-count") == "0/600")
    sess = pg.evaluate("sessionStorage.getItem('ipsihanip-aic-session-v1')")
    V.check("sessionStorage 에 대화 2메시지 저장", sess is not None and len(json.loads(sess)["history"]) == 2, (sess or "")[:120])
    V.check("localStorage 에 대화 저장 안 함", pg.evaluate("localStorage.getItem('ipsihanip-aic-session-v1')") is None)

    pg.reload(wait_until="load")
    pg.wait_for_timeout(400)
    pg.click("#aic-fab")
    pg.wait_for_timeout(300)
    V.check("새로고침 후 사용자 질문 유지", pg.locator("#aic-msgs .aic-user").count() == 1 and "서울 컴공" in pg.locator("#aic-msgs .aic-user").first.inner_text())
    V.check("새로고침 후 AI 답변 유지", pg.locator("#aic-msgs .aic-model").count() == 1)
    V.check("새로고침 후 첫 인사 중복 없음", "안녕하세요" not in pg.locator("#aic-msgs").inner_text())
    pg.screenshot(path=os.path.join(V.SHOT_DIR, "ux_reload_kept.png"))

    # 같은 브라우저의 새 탭(=새 sessionStorage)에는 남지 않는다
    pg2 = ctx.new_page()
    pg2.goto(base + "/jeongsi/", wait_until="load")
    pg2.wait_for_timeout(400)
    pg2.click("#aic-fab")
    pg2.wait_for_timeout(300)
    V.check("새 탭에서는 이전 대화 없음(탭 닫으면 삭제)", pg2.locator("#aic-msgs .aic-user").count() == 0 and "안녕하세요" in pg2.locator("#aic-msgs").inner_text())
    pg2.close()
    V.check("UX 콘솔 오류 0", not errs, errs[:3])
    ctx.close()


def chips_checks(browser, base, dump):
    print("\n[5] 칩 잘림 0 (390×844 · 1440×900) + 일정 페이지 버튼", flush=True)
    s4, s5, e6, e7, s4e7 = schedule_nums()
    for vw, vh, mobile in ((390, 844, True), (1440, 900, False)):
        ctx, pg, errs = V.new_page(browser, vw, vh, mobile)
        for path in ("/jeongsi/", "/susi/", "/transfer/", "/graduate/", "/jeongsi/schedule.html", "/susi/suneung.html"):
            errs.clear()
            pg.goto(base + path, wait_until="load")
            pg.wait_for_timeout(400)
            fab = pg.locator("#aic-fab")
            V.check("%d %s: AI 상담 버튼 표시" % (vw, path), fab.count() == 1 and fab.is_visible())
            fab.click()
            pg.wait_for_timeout(350)
            V.check("%d %s: 패널 열림" % (vw, path), pg.locator("#aic-panel").is_visible())
            info = pg.evaluate("""() => {
              const panel = document.querySelector('#aic-panel').getBoundingClientRect();
              const chipsEl = document.querySelector('#aic-chips');
              const cb = chipsEl.getBoundingClientRect();
              const chips = Array.from(document.querySelectorAll('.aic-chip')).map(c => {
                const r = c.getBoundingClientRect();
                return { text: c.textContent, x: r.x, y: r.y, w: r.width, h: r.height, sw: c.scrollWidth, cw: c.clientWidth };
              });
              return { panel: {x: panel.x, right: panel.right, y: panel.y, bottom: panel.bottom},
                       cb: {x: cb.x, right: cb.right, y: cb.y, bottom: cb.bottom},
                       chipsScroll: chipsEl.scrollWidth, chipsClient: chipsEl.clientWidth,
                       vw: window.innerWidth, vh: window.innerHeight, chips };
            }""")
            ok = len(info["chips"]) == 4
            for ch in info["chips"]:
                if ch["x"] < info["cb"]["x"] - 1 or ch["x"] + ch["w"] > info["cb"]["right"] + 1 or ch["y"] + ch["h"] > info["cb"]["bottom"] + 1:
                    ok = False
                if ch["x"] + ch["w"] > info["panel"]["right"] + 1 or ch["x"] < info["panel"]["x"] - 1:
                    ok = False
                if ch["sw"] > ch["cw"] + 1:  # 칩 안에서 텍스트 넘쳐 잘림
                    ok = False
            V.check("%d %s: 칩 4개 모두 패널 안에 잘림 없이 표시" % (vw, path), ok, info)
            V.check("%d %s: 칩 영역 가로 스크롤 없음" % (vw, path), info["chipsScroll"] <= info["chipsClient"] + 1, (info["chipsScroll"], info["chipsClient"]))
            V.check("%d %s: 글자 수 카운터 표시" % (vw, path), pg.locator("#aic-count").is_visible() and pg.inner_text("#aic-count") == "0/600")
            if path in ("/jeongsi/", "/susi/suneung.html"):
                pg.screenshot(path=os.path.join(V.SHOT_DIR, "chips_%s_%d.png" % (path.strip("/").replace("/", "_"), vw)))
            if path == "/jeongsi/schedule.html":
                dm = send_and_dump(pg, "정시 원서접수 언제 시작해?", dump, 2)
                V.check("%d schedule.html: 1/4 시작·1/7 마감 사실 주입" % vw, ("2027-01-04(월) 시작(%d개교)" % s4) in dm["context"] and ("%d개교 01-07(목) 마감" % s4e7) in dm["context"])
            if path == "/susi/suneung.html":
                dm = send_and_dump(pg, "수능최저 기준 알려줘", dump, 2)
                V.check("%d suneung.html: 수시 일정·수능최저 데이터 주입" % vw, "수시 원서접수 종료" in dm["context"] and "입시한입 실데이터" in dm["context"])
            V.check("%d %s: 콘솔 오류 0" % (vw, path), not errs, errs[:3])
            pg.click("#aic-close")
            pg.wait_for_timeout(120)
        ctx.close()


def main():
    static_checks()
    usage = os.path.join(SCRATCH, "usage_rag_test.json")
    dump = os.path.join(SCRATCH, "dump_rag_test.json")
    for f in (usage, dump):
        if os.path.exists(f):
            os.remove(f)
    relay = V.start_relay({"FAKE_GEMINI": "1", "DAILY_LIMIT": "500", "USAGE_FILE": usage, "DUMP_REQ": dump})
    srv, base = V.start_static("local", relay["endpoint"])
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--no-sandbox"])
            grounding_checks(browser, base, dump)
            ux_checks(browser, base)
            chips_checks(browser, base, dump)
            browser.close()
    finally:
        srv.shutdown()
        V.stop_relay(relay)

    ok = sum(1 for _, c in V.RESULTS if c)
    print("\n== SUMMARY: %d/%d OK ==" % (ok, len(V.RESULTS)))
    for n, c in V.RESULTS:
        if not c:
            print("FAILED:", n)
    sys.exit(0 if ok == len(V.RESULTS) else 1)


if __name__ == "__main__":
    main()
