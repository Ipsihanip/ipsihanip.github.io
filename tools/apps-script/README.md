# 입시한입 AI 입시 상담 — Google Apps Script 중계 서버

> **배포 완료 (2026-12-31)** — 스크립트 프로젝트 `입시한입 AI 상담 중계`, 웹 앱 `/exec` 주소는 `../../ai-counsel.js` 의 `AI_COUNSEL_ENDPOINT` 에 연결되어 있습니다.
> (프로젝트 ID `1AzeyqeOC72YRco3zFWIrEAzMYKSau5PMm7M0KhrRGBmNMpSw-gpO3mtg` · 실행: 나 · 액세스: 모든 사용자 · 스크립트 속성 `GEMINI_API_KEY` 등록 · 일 500회)

입시한입은 GitHub Pages(공개 정적 호스팅)라서 API 키를 숨길 서버가 없습니다.
그래서 **Gemini API 키는 Google Apps Script 의 스크립트 속성(Script Properties)에만** 두고,
사이트(`ai-counsel.js`)는 Apps Script 웹 앱 `/exec` 주소로만 요청합니다.
키는 저장소·HTML·JS 어디에도 들어가지 않습니다.

## 구성

| 파일 | 역할 |
|---|---|
| `Code.gs` | 웹 앱 본체 — `doGet`(헬스체크·남은 횟수) / `doPost`(AI 상담) · 일 500회 한도 · 모델 폴백 |
| `dev_server.py` | **로컬 테스트 전용** 중계 서버(같은 규칙을 Python 으로 재현). 배포하지 않음 |
| `tests/verify_ai_counsel.py` | 위젯·중계 동작을 실제 Chromium 으로 검증 |

## 동작 규칙

- **한도**: 하루 **500회**(한국시간 `yyyy-MM-dd` 기준). `DAILY_USAGE` 속성에 `{"date":"…","used":N}` 저장.
  - `LockService` 로 잠가 동시 요청에도 500회를 넘지 않게 미리 1회 차감합니다.
  - 400회(80%) 이상 남으면 응답에 `warn:true` → 화면에 "남은 횟수가 얼마 안 남았어요" 안내.
  - 소진 시 Gemini 를 부르지 않고 `{ ok:false, error:'daily_limit', message:'오늘 무료 상담 한도(500회)가 모두 소진됐습니다. 내일 다시 이용해 주세요.' }`.
- **입력 제한**: 질문 600자 · 이전 대화 최근 6턴(12메시지, 메시지당 600자) · 화면 정보 + `[입시한입 실데이터]` 4,000자 · 출력 `maxOutputTokens` 1,200.
- **모델**: `MODELS` 배열 순서대로 시도, 429·5xx·404 면 다음 모델로 폴백.
  - 2026-12-31 이 키로 확인: `gemini-3.5-flash-lite` · `gemini-flash-lite-latest` · `gemini-3.1-flash-lite` → 200.
  - `gemini-2.5-flash` · `gemini-2.5-flash-lite` 는 신규 사용자에게 404(`no longer available`) — 쓰지 않음.
- **안내문**: 시스템 프롬프트에 "2027/2028학년도 대비 참고용, 합격 보장 아님, 최종 기준은 각 대학 입학처 공식 모집요강" 을 넣습니다.
- **오류**: 내부 상태 코드(`console.error('[ai-counsel] gemini failed status=…')`)만 로그에 남기고, 응답은 한국어 안내만(`upstream`/`busy`/`blocked`/`internal`). 키·스택은 절대 내보내지 않습니다.
- **프론트 호출 형식**: CORS 프리플라이트를 피하려고 `POST /exec` 에 `Content-Type: text/plain;charset=utf-8` 로 JSON 문자열을 보냅니다.
  - 요청: `{ "message": "질문", "context": "현재 화면 정보(문자열)", "history": [{"role":"user|model","text":"…"}] }`
  - 응답: `{ "ok":true, "answer":"…", "used":N, "remaining":N, "limit":500, "date":"YYYY-MM-DD", "warn":false }`

## 배포 절차 (브라우저, 1회)

1. <https://script.google.com/> 에서 **새 프로젝트** → 이름을 `입시한입 AI 상담 중계` 로.
2. 기본 `Code.gs` 를 지우고 이 폴더의 `Code.gs` 전체를 붙여넣고 저장(Ctrl+S).
3. 왼쪽 **프로젝트 설정(⚙)** → 아래 **스크립트 속성** → **스크립트 속성 추가**:
   - 속성: `GEMINI_API_KEY`
   - 값: 발급받은 Gemini API 키 (화면에 노출되므로 붙여넣기 후 다른 탭을 보지 말 것)
4. **배포 ▸ 새 배포** → 유형 선택(⚙) **웹 앱**
   - 설명: `v1 AI 상담`
   - 다음 사용자로 실행: **나**
   - 액세스 권한이 있는 사용자: **모든 사용자**
   - **배포** → 최초 1회 **액세스 승인**(자기 계정 → 고급 → 이동 → 허용).
5. 생성된 **웹 앱 URL(`https://script.google.com/macros/s/…/exec`)** 을 복사.
6. 사이트 쪽 연결: `work/ipsihanip-web/ai-counsel.js` 맨 위
   `var AI_COUNSEL_ENDPOINT = '';` 의 따옴표 안에 복사한 `/exec` URL 을 넣고 `origin main` 에 push.
   (빈 문자열이면 위젯 버튼이 아예 나타나지 않으므로 깨진 버튼이 노출되지 않습니다.)

## 배포 후 확인

- 브라우저로 `<exec URL>` 을 열면 `{"ok":true,"used":0,"remaining":500,"limit":500,"date":"…","warn":false,"ready":true}` 가 보입니다.
- `runSelfCheck()` 를 편집기에서 실행하면 실행 로그에 키 등록 여부(`keyConfigured`)만 찍힙니다(키 값은 출력하지 않음).
- `python3 tools/apps-script/dev_server.py` 로 로컬에서 같은 규칙을 미리 시험할 수 있습니다.

## 로컬 테스트 서버 (`dev_server.py`)

```bash
# 저장소 밖 work/secrets/gemini.key 를 환경변수로만 읽는다(파일에는 키를 쓰지 않음)
cd work/ipsihanip-web
GEMINI_KEY_FILE=../secrets/gemini.key python3 tools/apps-script/dev_server.py --port 8787
# 다른 터미널 (LD_LIBRARY_PATH 는 Playwright 크로미움용 — 테스트가 릴레이에서는 자동으로 빼 준다):
LD_LIBRARY_PATH=/workspace/work/chromium-libs/usr/lib/x86_64-linux-gnu:/workspace/work/chromium-libs/lib/x86_64-linux-gnu \
  python3 tests/verify_ai_counsel.py
```

> 주의: Chromium용 `LD_LIBRARY_PATH` 가 걸린 셸에서 `dev_server.py` 를 그대로 띄우면 파이썬 `ssl` 이 깨져 Gemini https 호출이 `unknown url type: https` 로 실패합니다. 그럴 때는 `env -u LD_LIBRARY_PATH python3 tools/apps-script/dev_server.py --port 8787` 처럼 실행하세요.

`dev_server.py` 는 `Code.gs` 와 같은 한도·정제 규칙을 따르며, 테스트에서는 `DAILY_LIMIT`·`USAGE_FILE` 로 임시 한도를 줄여 소진 상황까지 확인합니다.
