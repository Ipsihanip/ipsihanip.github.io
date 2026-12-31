#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""입시한입 AI 입시 상담 — 로컬 테스트 전용 중계 서버 (배포용 아님)

Code.gs(Google Apps Script)의 doGet/doPost 와 같은 규칙을 로컬에서 재현한다.
  GET  /        → { ok, used, remaining, limit, date, warn, ready }
  POST /        → body(text/plain) = JSON { message, context, history }
  OPTIONS /     → CORS 프리플라이트 허용(브라우저는 text/plain 이라 실제로는 보내지 않음)

키는 환경변수 GEMINI_API_KEY 또는 GEMINI_KEY_FILE 파일에서만 읽고 절대 출력하지 않는다.
한도·경고·날짜 기준(Asia/Seoul)은 Code.gs 와 동일하며, 테스트용으로 환경변수로 줄일 수 있다.
  DAILY_LIMIT (기본 500) · USAGE_FILE (기본 /tmp/ipsihanip_ai_usage.json)
  FORCE_FAIL=1 또는 FORCE_FAIL_FILE 파일 존재 → Gemini를 부르지 않고 오류 응답(FORCE_STATUS=429/503)
  FAKE_GEMINI=1 → 외부 호출 없이 가짜 답변(한도·UI 흐름 테스트용)
  DUMP_REQ=경로 → 마지막으로 받은 정제 요청 {message, context, history} 를 그 파일에 기록(테스트 확인용)
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import threading
import urllib.error
import urllib.request

try:
    from zoneinfo import ZoneInfo
    SEOUL = ZoneInfo("Asia/Seoul")
except Exception:  # pragma: no cover
    SEOUL = None

LIMIT = int(os.environ.get("DAILY_LIMIT", "500"))
WARN_RATIO = 0.8
MAX_QUESTION_CHARS = 600
MAX_HISTORY_MESSAGES = 12
MAX_HISTORY_CHARS = 600
MAX_CONTEXT_CHARS = 1200
MAX_OUTPUT_TOKENS = 1200
TEMPERATURE = 0.4
MODELS = ["gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-3.1-flash-lite"]
USAGE_FILE = pathlib.Path(os.environ.get("USAGE_FILE", "/tmp/ipsihanip_ai_usage.json"))

_LOCK = threading.Lock()

SYSTEM_PROMPT = "\n".join([
    "당신은 한국 입시 통합 사이트 '입시한입'(ipsihanip.github.io)의 AI 입시 상담 도우미입니다.",
    "정시·수시·편입·대학원 입시에 대해 학생과 학부모의 질문에 친절하고 간결하게 답합니다.",
    "[반드시 지킬 기준]",
    "- 입시한입의 정보와 판정은 2027학년도/2028학년도 대비 참고용 자료입니다. 합격을 보장하지 않으며, 최종 기준은 각 대학 입학처 공식 모집요강을 확인해야 한다고 안내하세요.",
    "- 대학별 모집인원, 일정, 등급컷, 수준별 컷을 지어내지 마세요.",
    "[답변 형식]",
    "- 한국어 해요체, 결론부터 3~6문장. 강조는 **굵게**만.",
])


def load_key():
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    if k:
        return k
    p = os.environ.get("GEMINI_KEY_FILE", "")
    if p and pathlib.Path(p).is_file():
        return pathlib.Path(p).read_text().strip()
    return ""


def today_str():
    if SEOUL is not None:
        return datetime.datetime.now(SEOUL).strftime("%Y-%m-%d")
    return datetime.datetime.utcnow().strftime("%Y-%m-%d")


def read_usage():
    today = today_str()
    try:
        obj = json.loads(USAGE_FILE.read_text())
        if isinstance(obj, dict) and obj.get("date") == today and isinstance(obj.get("used"), (int, float)) and obj["used"] >= 0:
            return {"date": today, "used": int(obj["used"])}
    except Exception:
        pass
    return {"date": today, "used": 0}


def write_usage(u):
    try:
        USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
        USAGE_FILE.write_text(json.dumps({"date": u["date"], "used": u["used"]}))
    except Exception:
        pass


def sanitize_context(raw):
    if isinstance(raw, str):
        s = raw
    elif isinstance(raw, (dict, list)):
        try:
            s = json.dumps(raw, ensure_ascii=False)
        except Exception:
            s = ""
    else:
        s = ""
    s = re.sub(r"[\x00-\x1f\x7f]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:MAX_CONTEXT_CHARS]


def sanitize_history(raw):
    arr = []
    if not isinstance(raw, list):
        return arr
    for item in raw:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        if role not in ("user", "model"):
            continue
        text = item.get("text")
        text = "" if text is None else str(text)
        text = re.sub(r"\s+", " ", text).strip()[:MAX_HISTORY_CHARS]
        if text:
            arr.append({"role": role, "text": text})
    if len(arr) > MAX_HISTORY_MESSAGES:
        arr = arr[-MAX_HISTORY_MESSAGES:]
    while arr and arr[0]["role"] != "user":
        arr.pop(0)
    while arr and arr[-1]["role"] != "model":
        arr.pop()
    return arr


def build_system_prompt(context):
    ctx = context if context else "(사용자가 아직 검색어나 성적을 입력하지 않은 상태입니다.)"
    return (SYSTEM_PROMPT + "\n\n[오늘 날짜]\n" + today_str() + " (한국시간)\n\n[현재 화면 정보]\n" + ctx +
            "\n\n위 [현재 화면 정보]는 사용자가 입시한입 화면에서 입력한 참고용 값입니다.")


def call_gemini(key, system_prompt, history, message):
    contents = [{"role": h["role"], "parts": [{"text": h["text"]}]} for h in history]
    contents.append({"role": "user", "parts": [{"text": message}]})
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {"temperature": TEMPERATURE, "topP": 0.9, "maxOutputTokens": MAX_OUTPUT_TOKENS},
    }
    body = json.dumps(payload).encode("utf-8")
    last_status = 0
    for model in MODELS:
        url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
        except urllib.error.HTTPError as e:
            last_status = e.code
            if os.environ.get("DEBUG") == "1":
                try:
                    print("[gemini] %s status=%s %s" % (model, e.code, e.read().decode("utf-8", "replace")[:300].replace(key, "***")), flush=True)
                except Exception:
                    pass
            if e.code in (429, 403, 404) or e.code >= 500:
                continue
            break
        except Exception as ex:
            last_status = 0
            if os.environ.get("DEBUG") == "1":
                print("[gemini] %s exception %s %s" % (model, type(ex).__name__, str(ex)[:200]), flush=True)
            continue
        texts = []
        blocked = False
        for c in data.get("candidates", []) or []:
            fr = c.get("finishReason")
            if fr in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST"):
                blocked = True
            for p in (c.get("content") or {}).get("parts", []) or []:
                if p.get("thought") is True:
                    continue
                if isinstance(p.get("text"), str) and p["text"]:
                    texts.append(p["text"])
        text = "".join(texts).strip()
        if text:
            return {"ok": True, "answer": text, "model": model}
        if blocked:
            return {"ok": False, "status": 200, "blocked": True}
        last_status = 200
    return {"ok": False, "status": last_status}


def answer_json(obj):
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


def handle_get():
    u = read_usage()
    remaining = max(0, LIMIT - u["used"])
    return {
        "ok": True, "used": u["used"], "remaining": remaining, "limit": LIMIT, "date": u["date"],
        "warn": remaining <= round(LIMIT * (1 - WARN_RATIO)),
        "ready": bool(load_key()) or os.environ.get("FAKE_GEMINI") == "1",
    }


def handle_post(raw_bytes):
    try:
        body = json.loads(raw_bytes.decode("utf-8"))
        if not isinstance(body, dict):
            raise ValueError
    except Exception:
        return {"ok": False, "error": "bad_request", "message": "요청 형식이 올바르지 않아요."}

    message = re.sub(r"\s+", " ", str(body.get("message") if body.get("message") is not None else "")).strip()
    if not message:
        return {"ok": False, "error": "empty", "message": "질문을 입력해 주세요."}
    if len(message) > MAX_QUESTION_CHARS:
        return {"ok": False, "error": "too_long", "message": "질문은 %d자 이내로 입력해 주세요." % MAX_QUESTION_CHARS}

    context = sanitize_context(body.get("context"))
    history = sanitize_history(body.get("history"))
    dump = os.environ.get("DUMP_REQ")
    if dump:
        try:
            pathlib.Path(dump).write_text(json.dumps({"message": message, "context": context, "history": history}, ensure_ascii=False))
        except Exception:
            pass
    key = load_key()
    fake = os.environ.get("FAKE_GEMINI") == "1"
    if not key and not fake:
        return {"ok": False, "error": "not_configured", "message": "AI 상담 연결이 아직 준비되지 않았어요. 잠시 후 다시 시도해 주세요."}

    with _LOCK:
        u = read_usage()
        if u["used"] >= LIMIT:
            return {
                "ok": False, "error": "daily_limit",
                "message": "오늘 무료 상담 한도(%d회)가 모두 소진됐습니다. 내일 다시 이용해 주세요." % LIMIT,
                "used": u["used"], "remaining": 0, "limit": LIMIT, "date": u["date"], "warn": True,
            }
        u["used"] += 1
        write_usage(u)

    remaining = max(0, LIMIT - u["used"])
    warn = remaining <= round(LIMIT * (1 - WARN_RATIO))

    fail_file = os.environ.get("FORCE_FAIL_FILE")
    force_fail = os.environ.get("FORCE_FAIL") == "1" or (fail_file and pathlib.Path(fail_file).exists())
    if force_fail:
        code = int(os.environ.get("FORCE_STATUS", "503"))
        result = {"ok": False, "status": code}
    elif fake:
        result = {"ok": True, "answer": "테스트 답변입니다. **" + message[:30] + "** 질문을 확인했어요.", "model": "fake"}
    else:
        result = call_gemini(key, build_system_prompt(context), history, message)

    if result.get("ok"):
        return {"ok": True, "answer": result["answer"], "model": result.get("model", ""),
                "used": u["used"], "remaining": remaining, "limit": LIMIT, "date": u["date"], "warn": warn}

    msg = "AI 상담 서버가 잠시 응답하지 않아요. 잠시 후 다시 시도해 주세요."
    err = "upstream"
    if result.get("status") == 429:
        msg = "지금 무료 상담 이용자가 몰려 응답이 지연되고 있어요. 1~2분 뒤 다시 시도해 주세요."
        err = "busy"
    elif result.get("blocked"):
        msg = "이 질문에는 답변을 만들 수 없어요. 질문을 조금 바꿔 다시 시도해 주세요."
        err = "blocked"
    return {"ok": False, "error": err, "message": msg, "used": u["used"], "remaining": remaining,
            "limit": LIMIT, "date": u["date"], "warn": warn}


class Handler:
    """http.server.BaseHTTPRequestHandler 처럼 쓰이는 작은 핸들러(외부 의존성 없음)."""
    def __init__(self, server):
        self.server = server


def make_handler_class(quiet=True):
    from http.server import BaseHTTPRequestHandler

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            if not quiet:
                super().log_message(*a)

        def _cors(self):
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Cache-Control", "no-store")

        def _send(self, code, data):
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self._cors()
            self.end_headers()
            self.wfile.write(data)

        def do_OPTIONS(self):
            self.send_response(204)
            self._cors()
            self.end_headers()

        def do_GET(self):
            self._send(200, answer_json(handle_get()))

        def do_POST(self):
            try:
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n) if n > 0 else b""
                self._send(200, answer_json(handle_post(raw)))
            except Exception:
                self._send(200, answer_json({"ok": False, "error": "internal", "message": "일시적인 오류가 발생했어요. 잠시 후 다시 시도해 주세요."}))
    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()
    from http.server import ThreadingHTTPServer
    srv = ThreadingHTTPServer((args.host, args.port), make_handler_class())
    print("ai-counsel dev relay on http://%s:%d (limit=%d, key_loaded=%s)" % (args.host, args.port, LIMIT, bool(load_key())), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
