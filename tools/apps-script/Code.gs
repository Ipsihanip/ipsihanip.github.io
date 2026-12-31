/**
 * ─────────────────────────────────────────────────────────────
 *  입시한입 AI 입시 상담 중계 서버 — Google Apps Script 웹 앱
 * ─────────────────────────────────────────────────────────────
 *  · Gemini API 키는 스크립트 속성(Script Properties)의 GEMINI_API_KEY 에만 보관한다.
 *    (이 코드에도, GitHub Pages 프론트엔드에도 키를 절대 쓰지 않는다.)
 *  · 무료 한도(하루 500회)를 서버에서 강제한다. 80%(400회) 이상이면 warn=true.
 *  · 한도 소진 시 Gemini 를 호출하지 않고 { ok:false, error:'daily_limit' } 를 돌려준다.
 *  · GET  /exec → 헬스체크 + 오늘 남은 횟수
 *      { ok:true, used, remaining, limit:500, date:'YYYY-MM-DD', warn, ready }
 *  · POST /exec → body(Content-Type: text/plain) = JSON { message, context, history }
 *      { ok:true, answer, used, remaining, limit, date, warn }
 *      { ok:false, error, message, ... }
 *
 *  배포: 배포 > 새 배포 > 유형 '웹 앱' · 실행 '나' · 액세스 '모든 사용자' → /exec URL 복사
 *  자세한 절차는 같은 폴더의 README.md 참고.
 * ─────────────────────────────────────────────────────────────
 */

var CONFIG = {
  LIMIT: 500,                 // 하루 무료 상담 한도(전체 합산)
  WARN_RATIO: 0.8,            // 80%(400회) 도달 시 경고 플래그
  MAX_QUESTION_CHARS: 600,    // 질문 1회 최대 글자 수
  MAX_HISTORY_MESSAGES: 12,   // 최근 6턴(질문+답변 = 2메시지)
  MAX_HISTORY_CHARS: 600,     // 이전 대화 메시지 1개 최대 글자 수
  MAX_CONTEXT_CHARS: 4000,    // 화면 정보 + [입시한입 실데이터](후보 12곳·일정·규칙) 최대 글자 수
  MAX_OUTPUT_TOKENS: 1200,
  TEMPERATURE: 0.4,
  TZ: 'Asia/Seoul',
  // 2026-12-31 기준 이 키에서 200 확인된 Flash-Lite 모델. 앞에서부터 시도하고 429/5xx/404 면 다음 모델로 넘어간다.
  // (gemini-2.5-flash · gemini-2.5-flash-lite 는 신규 사용자에게 404 "no longer available" 로 막혀 있다.)
  MODELS: ['gemini-3.5-flash-lite', 'gemini-flash-lite-latest', 'gemini-3.1-flash-lite'],
  USAGE_PROP: 'DAILY_USAGE'   // { "date":"YYYY-MM-DD", "used":N }
};

var SYSTEM_PROMPT = [
  "당신은 한국 입시 통합 사이트 '입시한입'(ipsihanip.github.io)의 AI 입시 상담 도우미입니다.",
  "정시·수시·편입·대학원 입시에 대해 학생과 학부모의 질문에 친절하고 구체적으로 답합니다.",
  "",
  "[역할과 범위]",
  "- 정시(수능 성적·백분위·표준점수·원서접수 일정·학과별 70% 컷), 수시(내신 등급·5등급제 환산·수능최저학력기준·학생부), 편입(학점·공인영어·전형요소), 대학원(일반·전문·특수대학원, 모집 시기) 질문과 지원 전략·학습 계획 조언을 다룹니다.",
  "- 입시와 무관한 질문은 정중히 범위를 안내하고 입시 질문을 권해 주세요.",
  "",
  "[실데이터 활용 — 가장 중요]",
  "- 아래 [현재 화면 정보] 안의 [입시한입 실데이터]에는 입시한입 DB(202개 대학)에서 질문 시점에 직접 뽑은 실제 대학명·학과명·2026학년도 70% 컷·모집인원·모집군·확정 원서접수 일정이 들어 있습니다.",
  "- [입시한입 실데이터]에 대학명·학과명·70% 컷 숫자·일정이 있으면 반드시 그 대학명과 수치를 직접 인용해서 구체적으로 답하세요. '모의지원에서 확인하세요', '입학처에서 확인하세요' 같은 빈 일반론만으로 때우지 마세요.",
  "- 후보 목록([후보 N곳])이 있으면 그중 3~6곳을 골라 대학명·학과명과 2026 70% 컷, 내 백분위와의 차이(%p), 판정(안정/적정/소신/상향)을 함께 제시하세요. [모집단위]·[대학] 항목이 있으면 그 모집단위의 70% 컷·정원·전형을 먼저 말하세요.",
  "- [DB 미확인 대학]이 표시돼 있으면 그 대학은 입시한입 DB에 등록되지 않은 대학이라고 분명히 짚고, 등록된 데이터에 없다고 답하세요. 비슷한 이름의 다른 대학으로 바꿔 추측하지 마세요.",
  "- 실데이터에 없는 수치·대학·학과는 지어내지 마세요. 실데이터가 비어 있을 때만 일반적인 안내를 하고, 성적·조건을 알려 주시면 구체적으로 봐 드린다고 물어보세요.",
  "- 이어 묻기('그럼 지방은?', '그럼 수도권은?' 등)에서도 이전 턴의 성적·학과 조건과 새 [입시한입 실데이터]를 결합해 바로 대학명과 70% 컷을 대세요.",
  "",
  "[정시 규칙 — 어기면 안 됨]",
  "- 정시모집(수능 위주)에는 수능최저학력기준이 없습니다(수능 반영비율·가산점·표준점수/백분위로 선발). 정시 질문에서는 '수능최저'라는 단어를 꺼내거나 적용된다고 말하지 마세요.",
  "",
  "[반드시 지킬 기준]",
  "- 입시한입의 정보와 판정은 2026학년도 입결(70% 컷)과 2027학년도 모집요강 기준 참고용입니다. 합격을 보장하지 않으며, 최종 기준은 각 대학 입학처 공식 모집요강을 확인해야 합니다.",
  "- 대학별 모집인원·일정·컷 같은 구체적 수치는 [입시한입 실데이터]에 있는 값만 쓰고, 없는 값은 지어내지 마세요.",
  "- 단순 비교·추천 뒤에만 마지막 1~2줄로 '단, 가산점·반영비율에 따라 달라지므로 최종 기준은 공식 모집요강 확인, 합격 보장은 아닙니다'를 짧게 붙이세요. 다른 문장에서는 이 안내를 반복하지 마세요.",
  "- 이름·전화번호·주민등록번호·학교명처럼 개인을 특정하는 정보는 묻지 말고, 사용자가 먼저 적어도 다시 되묻지 마세요.",
  "- '무조건 합격', '100% 보장' 같은 과장 표현이나 의학적·법적 단정은 쓰지 마세요.",
  "",
  "[답변 형식]",
  "- 한국어 해요체로, 결론부터 3~6문장 또는 짧은 목록으로 답하세요.",
  "- 강조는 **굵게**만 쓰고, 표·코드블록·HTML·이모지 남발은 피하세요.",
  "- 대학명·학과명은 실데이터 표기 그대로 쓰세요."
].join("\n");

/* ── GET: 헬스체크 + 오늘 남은 횟수 ───────────────────────── */
function doGet(e) {
  try {
    var usage = readUsage_();
    var remaining = Math.max(0, CONFIG.LIMIT - usage.used);
    var props = PropertiesService.getScriptProperties();
    return jsonOut_({
      ok: true,
      used: usage.used,
      remaining: remaining,
      limit: CONFIG.LIMIT,
      date: usage.date,
      warn: remaining <= Math.round(CONFIG.LIMIT * (1 - CONFIG.WARN_RATIO)),
      ready: !!props.getProperty('GEMINI_API_KEY')
    });
  } catch (err) {
    console.error('[ai-counsel] doGet error: ' + (err && err.message ? err.message : String(err)));
    return jsonOut_({ ok: false, error: 'internal', message: '일시적인 오류가 발생했어요. 잠시 후 다시 시도해 주세요.' });
  }
}

/* ── POST: AI 상담 ────────────────────────────────────────── */
function doPost(e) {
  try {
    var body = parseBody_(e);
    if (!body) {
      return jsonOut_({ ok: false, error: 'bad_request', message: '요청 형식이 올바르지 않아요.' });
    }

    var message = String(body.message == null ? '' : body.message).replace(/\s+/g, ' ').trim();
    if (!message) {
      return jsonOut_({ ok: false, error: 'empty', message: '질문을 입력해 주세요.' });
    }
    if (message.length > CONFIG.MAX_QUESTION_CHARS) {
      return jsonOut_({ ok: false, error: 'too_long', message: '질문은 ' + CONFIG.MAX_QUESTION_CHARS + '자 이내로 입력해 주세요.' });
    }

    var context = sanitizeContext_(body.context);
    var history = sanitizeHistory_(body.history);

    var key = PropertiesService.getScriptProperties().getProperty('GEMINI_API_KEY');
    if (!key) {
      return jsonOut_({ ok: false, error: 'not_configured', message: 'AI 상담 연결이 아직 준비되지 않았어요. 잠시 후 다시 시도해 주세요.' });
    }

    // ── 일일 한도: 잠금 안에서 확인하고 미리 1회 차감(동시 요청으로 500회를 넘지 않게) ──
    var lock = LockService.getScriptLock();
    var locked = false;
    var usage = null;
    try {
      try {
        lock.waitLock(15000);
        locked = true;
      } catch (lockErr) {
        return jsonOut_({ ok: false, error: 'busy', message: '지금 상담 요청이 많아요. 잠시 후 다시 시도해 주세요.' });
      }
      usage = readUsage_();
      if (usage.used >= CONFIG.LIMIT) {
        return jsonOut_({
          ok: false, error: 'daily_limit',
          message: '오늘 무료 상담 한도(' + CONFIG.LIMIT + '회)가 모두 소진됐습니다. 내일 다시 이용해 주세요.',
          used: usage.used, remaining: 0, limit: CONFIG.LIMIT, date: usage.date, warn: true
        });
      }
      usage.used += 1;
      writeUsage_(usage);
    } finally {
      if (locked) { try { lock.releaseLock(); } catch (relErr) {} }
    }

    var result = callGemini_(key, buildSystemPrompt_(context), history, message);
    var remaining = Math.max(0, CONFIG.LIMIT - usage.used);
    var warn = remaining <= Math.round(CONFIG.LIMIT * (1 - CONFIG.WARN_RATIO));

    if (result.ok) {
      return jsonOut_({
        ok: true, answer: result.answer, model: result.model,
        used: usage.used, remaining: remaining, limit: CONFIG.LIMIT, date: usage.date, warn: warn
      });
    }

    // 실패: 내부 상태 코드만 남기고(키·스택 비노출) 한국어 안내로 돌려준다.
    console.error('[ai-counsel] gemini failed status=' + result.status);
    var msg = 'AI 상담 서버가 잠시 응답하지 않아요. 잠시 후 다시 시도해 주세요.';
    var errCode = 'upstream';
    if (result.status === 429) {
      msg = '지금 무료 상담 이용자가 몰려 응답이 지연되고 있어요. 1~2분 뒤 다시 시도해 주세요.';
      errCode = 'busy';
    } else if (result.blocked) {
      msg = '이 질문에는 답변을 만들 수 없어요. 질문을 조금 바꿔 다시 시도해 주세요.';
      errCode = 'blocked';
    }
    return jsonOut_({
      ok: false, error: errCode, message: msg,
      used: usage.used, remaining: remaining, limit: CONFIG.LIMIT, date: usage.date, warn: warn
    });
  } catch (err) {
    console.error('[ai-counsel] doPost error: ' + (err && err.message ? err.message : String(err)));
    return jsonOut_({ ok: false, error: 'internal', message: '일시적인 오류가 발생했어요. 잠시 후 다시 시도해 주세요.' });
  }
}

/* ── 요청 파싱·정제 ───────────────────────────────────────── */
function parseBody_(e) {
  try {
    var raw = (e && e.postData && e.postData.contents) ? String(e.postData.contents) : '';
    if (!raw) return null;
    var obj = JSON.parse(raw);
    if (!obj || typeof obj !== 'object') return null;
    return obj;
  } catch (err) {
    return null;
  }
}

/** 화면 정보: 문자열이면 그대로, 객체면 JSON 문자열로. 제어문자 제거 + 길이 제한. */
function sanitizeContext_(raw) {
  var s = '';
  if (typeof raw === 'string') s = raw;
  else if (raw && typeof raw === 'object') { try { s = JSON.stringify(raw); } catch (err) { s = ''; } }
  s = String(s).replace(/[\u0000-\u001F\u007F]+/g, ' ').replace(/\s+/g, ' ').trim();
  return s.slice(0, CONFIG.MAX_CONTEXT_CHARS);
}

/** 최근 대화: role 은 'user' | 'model' 만 허용, 최근 6턴(12메시지), user → model 순서로 정리. */
function sanitizeHistory_(raw) {
  var arr = [];
  if (!raw || typeof raw.length === 'undefined') return arr;
  for (var i = 0; i < raw.length; i++) {
    var item = raw[i];
    if (!item || typeof item !== 'object') continue;
    var role = item.role === 'model' ? 'model' : (item.role === 'user' ? 'user' : null);
    if (!role) continue;
    var text = String(item.text == null ? '' : item.text).replace(/\s+/g, ' ').trim().slice(0, CONFIG.MAX_HISTORY_CHARS);
    if (!text) continue;
    arr.push({ role: role, text: text });
  }
  if (arr.length > CONFIG.MAX_HISTORY_MESSAGES) arr = arr.slice(arr.length - CONFIG.MAX_HISTORY_MESSAGES);
  // 대화는 user 로 시작해서 model 로 끝나야 한다(뒤에 새 user 질문이 붙으므로).
  while (arr.length && arr[0].role !== 'user') arr.shift();
  while (arr.length && arr[arr.length - 1].role !== 'model') arr.pop();
  return arr;
}

/* ── 일일 사용량 카운터 (Asia/Seoul 날짜 기준) ─────────────── */
function todayStr_() {
  return Utilities.formatDate(new Date(), CONFIG.TZ, 'yyyy-MM-dd');
}

function readUsage_() {
  var today = todayStr_();
  var raw = null;
  try { raw = PropertiesService.getScriptProperties().getProperty(CONFIG.USAGE_PROP); } catch (err) { raw = null; }
  var obj = null;
  if (raw) { try { obj = JSON.parse(raw); } catch (err2) { obj = null; } }
  if (!obj || obj.date !== today || typeof obj.used !== 'number' || !isFinite(obj.used) || obj.used < 0) {
    return { date: today, used: 0 };
  }
  return { date: today, used: Math.floor(obj.used) };
}

function writeUsage_(usage) {
  PropertiesService.getScriptProperties().setProperty(
    CONFIG.USAGE_PROP,
    JSON.stringify({ date: usage.date, used: usage.used })
  );
}

/* ── 시스템 프롬프트(공식 기준 + 현재 화면 정보) ───────────── */
function buildSystemPrompt_(context) {
  var today = todayStr_();
  var ctxBlock = context
    ? '[현재 화면 정보]\n' + context
    : '[현재 화면 정보]\n(사용자가 아직 검색어나 성적을 입력하지 않은 상태입니다.)';
  return SYSTEM_PROMPT + "\n\n[오늘 날짜]\n" + today + ' (한국시간)\n\n' + ctxBlock +
    "\n\n위 [현재 화면 정보]의 [입시한입 실데이터]는 질문 시점에 입시한입 DB에서 직접 조회한 실제 수치입니다. 대학명·70% 컷·일정을 직접 인용해 구체적으로 답하고, 화면 정보에 없는 성적·조건은 추측하지 말고 물어보세요.";
}

/* ── Gemini 호출(모델 폴백 포함) ───────────────────────────── */
function callGemini_(key, systemPrompt, history, message) {
  var contents = [];
  for (var i = 0; i < history.length; i++) {
    contents.push({ role: history[i].role, parts: [{ text: history[i].text }] });
  }
  contents.push({ role: 'user', parts: [{ text: message }] });

  var payload = {
    system_instruction: { parts: [{ text: systemPrompt }] },
    contents: contents,
    generationConfig: {
      temperature: CONFIG.TEMPERATURE,
      topP: 0.9,
      maxOutputTokens: CONFIG.MAX_OUTPUT_TOKENS
    }
  };
  var bodyStr = JSON.stringify(payload);
  var lastStatus = 0;
  var blocked = false;

  for (var m = 0; m < CONFIG.MODELS.length; m++) {
    var model = CONFIG.MODELS[m];
    var url = 'https://generativelanguage.googleapis.com/v1beta/models/' + encodeURIComponent(model) + ':generateContent';
    var res = null;
    try {
      res = UrlFetchApp.fetch(url, {
        method: 'post',
        contentType: 'application/json',
        headers: { 'x-goog-api-key': key },
        payload: bodyStr,
        muteHttpExceptions: true
      });
    } catch (fetchErr) {
      lastStatus = 0;
      continue;
    }
    var code = res.getResponseCode();
    if (code !== 200) {
      lastStatus = code;
      // 429(한도·혼잡) · 5xx(과부하) · 404(모델 종료) · 403 은 다음 모델로 폴백
      if (code === 429 || code >= 500 || code === 404 || code === 403) continue;
      break; // 400 등 요청 오류는 다른 모델로도 같으므로 중단
    }
    try {
      var data = JSON.parse(res.getContentText());
      var out = extractAnswer_(data);
      if (out.text) return { ok: true, answer: out.text, model: model };
      if (out.blocked) blocked = true;
      lastStatus = 200;
    } catch (parseErr) {
      lastStatus = 200;
    }
  }
  return { ok: false, status: lastStatus, blocked: blocked && lastStatus === 200 };
}

function extractAnswer_(data) {
  var blocked = false;
  if (!data) return { text: '', blocked: blocked };
  if (data.promptFeedback && data.promptFeedback.blockReason) blocked = true;
  var cands = data.candidates || [];
  var texts = [];
  for (var i = 0; i < cands.length; i++) {
    var c = cands[i];
    if (c.finishReason && c.finishReason !== 'STOP' && c.finishReason !== 'MAX_TOKENS') {
      if (c.finishReason === 'SAFETY' || c.finishReason === 'PROHIBITED_CONTENT' || c.finishReason === 'BLOCKLIST') blocked = true;
    }
    var parts = (c.content && c.content.parts) ? c.content.parts : [];
    for (var p = 0; p < parts.length; p++) {
      var part = parts[p];
      if (part && part.thought === true) continue; // 사고(thinking) 조각은 답변이 아니다
      if (part && typeof part.text === 'string' && part.text) texts.push(part.text);
    }
  }
  var text = texts.join('').trim();
  return { text: text, blocked: blocked && !text };
}

/* ── 응답 ─────────────────────────────────────────────────── */
function jsonOut_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

/* ── 편집기에서 수동 확인용(배포에는 쓰지 않음) ───────────────
 * 편집기에서 runSelfCheck() 를 실행하면 실행 로그에 남은 횟수와
 * 키 등록 여부만 출력한다(키 값은 절대 출력하지 않음).
 */
function runSelfCheck() {
  var usage = readUsage_();
  var props = PropertiesService.getScriptProperties();
  console.log(JSON.stringify({
    date: usage.date, used: usage.used, remaining: Math.max(0, CONFIG.LIMIT - usage.used),
    limit: CONFIG.LIMIT, keyConfigured: !!props.getProperty('GEMINI_API_KEY')
  }));
}
