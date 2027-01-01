# -*- coding: utf-8 -*-
"""입시한입 1200×630 OG(Open Graph) 이미지 5장 생성 스크립트.

  LD_LIBRARY_PATH=/workspace/work/chromium-libs/usr/lib/x86_64-linux-gnu:/workspace/work/chromium-libs/lib/x86_64-linux-gnu \
    python3 tools/build_og.py

- HTML 템플릿을 Playwright(chromium, viewport 1200×630, deviceScaleFactor 1)로 렌더해 PNG 로 저장한다.
- 산출물:
    og/og-ipsi.png
    jeongsi/og/og-jeongsi.png
    susi/og/og-susi.png
    transfer/og/og-transfer.png
    graduate/og/og-graduate.png
- 디자인: 07 다이내믹 코발트(섹션 시그니처 컬러 그라데이션 + 화이트 시트 카드 + Pretendard 900)
"""
import base64
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

from playwright.sync_api import sync_playwright

FONT_LINK = (
    "https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/"
    "pretendardvariable-dynamic-subset.min.css"
)


def icon_data_uri():
    with open(os.path.join(ROOT, "icons", "icon-512.png"), "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


GLOBE_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 2.6 2.6 15.4 0 18'
    'M12 3c-2.6 2.6-2.6 15.4 0 18"/></svg>'
)

BASE_CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1200px;height:630px;overflow:hidden}
body{
  font-family:"Pretendard Variable",Pretendard,-apple-system,"Noto Sans CJK KR",sans-serif;
  color:#fff;position:relative;
  background:linear-gradient(152deg,var(--deep) 0%,var(--mid) 52%,var(--bright) 100%);
  -webkit-font-smoothing:antialiased;text-rendering:geometricPrecision;
  word-break:keep-all;
}
.layer{position:absolute;inset:0;pointer-events:none}
.glow{
  background:
    radial-gradient(620px 460px at 88% -12%, rgba(255,255,255,.20), rgba(255,255,255,0) 72%),
    radial-gradient(700px 560px at 106% 112%, var(--glow), rgba(0,0,0,0) 70%);
}
.dots{
  background-image:radial-gradient(rgba(255,255,255,.17) 1.35px, transparent 1.6px);
  background-size:25px 25px;
  -webkit-mask-image:linear-gradient(118deg, transparent 40%, rgba(0,0,0,.95) 100%);
  mask-image:linear-gradient(118deg, transparent 40%, rgba(0,0,0,.95) 100%);
}
.ring{
  right:-190px;top:-230px;width:640px;height:640px;border-radius:50%;
  border:1.5px solid rgba(255,255,255,.10);
}
.ring2{
  right:-110px;top:-150px;width:480px;height:480px;border-radius:50%;
  border:1.5px solid rgba(255,255,255,.08);
}
.wrap{
  position:relative;height:100%;padding:44px 64px 38px;
  display:flex;flex-direction:column;justify-content:space-between;
}

/* ── 헤더 ── */
header{display:flex;align-items:center;gap:16px}
.logo{
  width:62px;height:62px;border-radius:17px;display:block;
  box-shadow:0 0 0 3px rgba(255,255,255,.95), 0 12px 26px rgba(4,12,40,.32);
}
.brand-name{font-size:31px;font-weight:800;letter-spacing:-.7px;line-height:1.12}
.brand-sub{font-size:16px;font-weight:600;letter-spacing:-.1px;color:rgba(255,255,255,.74);margin-top:3px;line-height:1.2}
.head-pill{
  margin-left:auto;display:inline-flex;align-items:center;gap:9px;
  padding:10px 20px;border-radius:999px;
  background:rgba(255,255,255,.13);border:1px solid rgba(255,255,255,.30);
  font-size:19px;font-weight:700;letter-spacing:-.2px;color:#fff;
}
.head-pill i{width:8px;height:8px;border-radius:50%;background:#fff;opacity:.9;display:block}

/* ── 본문 ── */
.main{display:flex;align-items:center;justify-content:space-between;gap:44px;flex:1 1 auto;padding:6px 0 2px}
.left{min-width:0}

/* 허브(입시한입) */
.hub-pre{font-size:44px;font-weight:800;letter-spacing:-1.2px;line-height:1.2;color:rgba(255,255,255,.96)}
.hub-pre i{font-style:normal;color:rgba(255,255,255,.52);margin:0 3px;font-weight:700}
.hub-big{font-size:106px;font-weight:900;letter-spacing:-3.5px;line-height:1.03;margin-top:6px}
.hub-big span{color:var(--tint)}
.hub-sub{font-size:24px;font-weight:500;letter-spacing:-.3px;color:rgba(255,255,255,.84);margin-top:18px}

/* 섹션 */
.sec-h1{font-size:78px;font-weight:900;letter-spacing:-2.6px;line-height:1.08}
.sec-h1 .yr{display:block;font-size:44px;font-weight:800;letter-spacing:-1.2px;color:rgba(255,255,255,.92);margin-bottom:2px}
.sec-h1 .em{color:var(--tint)}
.sec-sub{font-size:36px;font-weight:800;letter-spacing:-1px;color:rgba(255,255,255,.95);margin-top:8px}
.sec-sub b{color:var(--tint);font-weight:900;font-size:44px;letter-spacing:-1.5px}

/* 배지 */
.badges{display:flex;flex-wrap:wrap;gap:12px;margin-top:26px}
.badge{
  display:inline-flex;align-items:center;gap:7px;white-space:nowrap;
  padding:11px 20px;border-radius:999px;
  background:rgba(255,255,255,.13);border:1px solid rgba(255,255,255,.26);
  font-size:21px;font-weight:700;letter-spacing:-.3px;color:#fff;line-height:1.25;
}
.badge.ai{
  background:#fff;border-color:transparent;color:var(--ink);
  font-weight:800;box-shadow:0 10px 24px rgba(4,12,40,.26);
}
.badge.ai .st{color:#F59E0B;font-size:19px;line-height:1}

/* ── 허브 타일 2×2 ── */
.tiles{display:grid;grid-template-columns:repeat(2,172px);gap:14px;flex:0 0 auto}
.tile{
  background:#fff;border-radius:22px;padding:15px 17px 14px;height:132px;
  display:flex;flex-direction:column;box-shadow:0 20px 38px rgba(4,12,40,.30);
  color:#0F172A;
}
.t-ic{
  width:34px;height:34px;border-radius:10px;display:grid;place-items:center;
  color:#fff;font-size:17px;font-weight:900;line-height:1;
}
.t-name{font-size:24px;font-weight:800;letter-spacing:-.7px;line-height:1.1;margin-top:auto}
.t-sub{font-size:14px;font-weight:600;color:#64748B;margin-top:3px;letter-spacing:-.1px}

/* ── 섹션 화이트 카드 ── */
.card{
  flex:0 0 auto;width:352px;background:#fff;border-radius:30px;padding:24px 28px 24px;
  color:#0F172A;box-shadow:0 28px 56px rgba(3,10,36,.36);position:relative;
}
.card-top{display:flex;align-items:center;justify-content:space-between}
.chip{
  display:inline-flex;align-items:center;padding:5px 13px;border-radius:999px;
  font-size:15px;font-weight:800;letter-spacing:-.2px;
  background:var(--soft);color:var(--ink);line-height:1.35;
}
.card-meta{font-size:16px;font-weight:700;color:#64748B;letter-spacing:-.2px}
.big{display:flex;align-items:baseline;gap:6px;margin-top:12px}
.big-num{font-size:110px;font-weight:900;letter-spacing:-5px;line-height:1;color:var(--ink)}
.big-unit{font-size:24px;font-weight:800;color:#475569;letter-spacing:-.3px}
.slider{position:relative;height:12px;border-radius:999px;background:#E2E8F0;margin-top:22px}
.slider .fill{position:absolute;left:0;top:0;bottom:0;border-radius:999px;background:linear-gradient(90deg,var(--deep),var(--bright))}
.slider .knob{
  position:absolute;top:50%;width:34px;height:34px;border-radius:50%;
  transform:translate(-50%,-50%);background:#fff;border:6px solid var(--bright);
  box-shadow:0 6px 14px rgba(15,23,42,.24);
}
.scale{display:flex;justify-content:space-between;margin-top:15px;font-size:15px;font-weight:700;color:#94A3B8}
.card-foot{
  display:flex;align-items:center;gap:8px;margin-top:18px;padding-top:15px;
  border-top:1px solid #E2E8F0;font-size:19px;font-weight:800;letter-spacing:-.3px;color:#0F172A;
}
.card-foot i{width:9px;height:9px;border-radius:50%;background:var(--bright);display:block}

/* 전형/지표 막대 카드 */
.tabs{display:flex;gap:8px;margin-top:16px}
.tab{padding:8px 16px;border-radius:999px;font-size:17px;font-weight:800;letter-spacing:-.2px;background:#F1F5F9;color:#64748B}
.tab.on{background:var(--ink);color:#fff}
.rows{display:flex;flex-direction:column;gap:17px;margin-top:22px}
.row{display:flex;align-items:center;gap:14px}
.rl{width:84px;flex:0 0 84px;font-size:17px;font-weight:700;color:#334155;letter-spacing:-.3px}
.rb{flex:1 1 auto;height:11px;border-radius:999px;background:#E2E8F0;overflow:hidden;display:block}
.rb i{display:block;height:100%;border-radius:999px;background:linear-gradient(90deg,var(--bright),var(--tint2))}

/* ── 푸터 ── */
footer{display:flex;align-items:center;justify-content:space-between}
.url{display:inline-flex;align-items:center;gap:10px;font-size:25px;font-weight:800;letter-spacing:-.2px;color:rgba(255,255,255,.96)}
.url svg{width:24px;height:24px;opacity:.85}
.legend{display:flex;align-items:center;gap:18px;font-size:15px;font-weight:700;letter-spacing:-.1px}
.legend span{display:inline-flex;align-items:center;gap:7px;color:rgba(255,255,255,.55)}
.legend span.on{color:#fff}
.legend b{width:9px;height:9px;border-radius:50%;display:block}
"""

SECTIONS = [
    dict(key="jeongsi", name="정시", color="#1D4ED8"),
    dict(key="susi", name="수시", color="#B45309"),
    dict(key="transfer", name="편입", color="#0F766E"),
    dict(key="graduate", name="대학원", color="#5B21B6"),
]


def legend_html(active=None):
    dots = {"jeongsi": "#7DA2FF", "susi": "#FBBF24", "transfer": "#2DD4BF", "graduate": "#B49CFB"}
    out = []
    for s in SECTIONS:
        cls = ' class="on"' if s["key"] == active else ""
        out.append('<span%s><b style="background:%s"></b>%s</span>' % (cls, dots[s["key"]], s["name"]))
    return "".join(out)


def shell(cfg, body_html, css_vars):
    icon = icon_data_uri()
    css = BASE_CSS + "\n:root{" + css_vars + "}"
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<link rel="stylesheet" href="{FONT_LINK}">
<style>{css}</style></head>
<body>
<div class="layer glow"></div>
<div class="layer dots"></div>
<div class="layer ring"></div>
<div class="layer ring2"></div>
<div class="wrap">
  <header>
    <img class="logo" src="{icon}" alt="">
    <div>
      <div class="brand-name">{cfg['brand']}</div>
      <div class="brand-sub">{cfg['brand_sub']}</div>
    </div>
    <div class="head-pill"><i></i>{cfg['pill']}</div>
  </header>
  <div class="main">
    {body_html}
  </div>
  <footer>
    <div class="url">{GLOBE_SVG}ipsihanip.github.io</div>
    <div class="legend">{legend_html(cfg.get('active'))}</div>
  </footer>
</div>
</body></html>"""


def hub_html():
    tiles = []
    for s, count, sub in [
        ("jeongsi", "202", "202개 대학 · 70% 컷"),
        ("susi", "202", "202개 대학 · 수능최저"),
        ("transfer", "202", "202개 대학"),
        ("graduate", "202", "202개 대학"),
    ]:
        sec = next(x for x in SECTIONS if x["key"] == s)
        tiles.append(
            f'<div class="tile"><span class="t-ic" style="background:{sec["color"]}">{sec["name"][0]}</span>'
            f'<div class="t-name">{sec["name"]}한입</div><div class="t-sub">{sub}</div></div>'
        )
    left = """
    <div class="left">
      <div class="hub-pre"><span style="color:#93C5FD">정시</span><i>·</i><span style="color:#FCD34D">수시</span><i>·</i><span style="color:#5EEAD4">편입</span><i>·</i><span style="color:#C4B5FD">대학원</span></div>
      <div class="hub-big">한눈에 <span>비교</span></div>
      <div class="hub-sub">2027학년도 대학별 모집요강과 전년도 70% 컷을 한 화면에서</div>
      <div class="badges">
        <span class="badge">202개 대학</span>
        <span class="badge">합격 판정</span>
        <span class="badge ai"><span class="st">✦</span> AI 상담</span>
      </div>
    </div>"""
    right = '<div class="tiles">' + "".join(tiles) + "</div>"
    return left + right


HUB = dict(
    brand="입시한입",
    brand_sub="2027 대학 입시 정보",
    pill="통합 대문",
    out="og/og-ipsi.png",
    active=None,
    vars=(
        "--deep:#12266B;--mid:#1B45C0;--bright:#1D4ED8;"
        "--glow:rgba(96,165,250,.42);--tint:#BFDBFE;--ink:#1D4ED8;--soft:#EEF2FF;--tint2:#60A5FA;"
    ),
    build=hub_html,
)


def section_cfg(key, brand, brand_sub, pill, out, vars_, h1_html, sub_html, badges, card_html):
    parts = [f'<div class="left"><div class="sec-h1">{h1_html}</div>']
    if sub_html:
        parts.append(f'<div class="sec-sub">{sub_html}</div>')
    parts.append('<div class="badges">' + "".join(badges) + "</div></div>")
    parts.append(card_html)
    return dict(
        brand=brand, brand_sub=brand_sub, pill=pill, out=out, active=key, vars=vars_,
        build=lambda body="".join(parts): body,
    )


def badge(t):
    return f'<span class="badge">{t}</span>'


AI = '<span class="badge ai"><span class="st">✦</span> AI 상담</span>'


def slider_card(chip, meta, num, unit, pct, lo, hi, foot):
    return f"""
    <div class="card">
      <div class="card-top"><span class="chip">{chip}</span><span class="card-meta">{meta}</span></div>
      <div class="big"><span class="big-num">{num}</span><span class="big-unit">{unit}</span></div>
      <div class="slider"><span class="fill" style="width:{pct}%"></span><span class="knob" style="left:{pct}%"></span></div>
      <div class="scale"><span>{lo}</span><span>{hi}</span></div>
      <div class="card-foot"><i></i>{foot}</div>
    </div>"""


def bars_card(chip, meta, tabs, rows, foot=None):
    t = "".join(
        f'<span class="tab{" on" if i == 0 else ""}">{x}</span>' for i, x in enumerate(tabs)
    )
    rs = "".join(
        f'<div class="row"><span class="rl">{label}</span><span class="rb"><i style="width:{w}%"></i></span></div>'
        for label, w in rows
    )
    ft = f'<div class="card-foot"><i></i>{foot}</div>' if foot else ""
    return f"""
    <div class="card">
      <div class="card-top"><span class="chip">{chip}</span><span class="card-meta">{meta}</span></div>
      <div class="tabs">{t}</div>
      <div class="rows">{rs}</div>
      {ft}
    </div>"""


CONFIGS = [
    HUB,
    section_cfg(
        "jeongsi", "정시한입", "대학별 2027 정시모집요강", "2027학년도",
        "jeongsi/og/og-jeongsi.png",
        "--deep:#12266B;--mid:#1B45C0;--bright:#1D4ED8;"
        "--glow:rgba(96,165,250,.45);--tint:#BFDBFE;--ink:#1D4ED8;--soft:#EEF2FF;--tint2:#60A5FA;",
        '<span class="yr">2027</span>정시모집요강',
        '202개 대학',
        [badge("원점수 · 백분위 · 표준점수"), badge("70% 컷 판정"), AI],
        slider_card("정시한입", "내 수능 백분위", "85", "점", 85, "0", "100", "70% 컷 판정"),
    ),
    section_cfg(
        "susi", "수시한입", "대학별 2027 수시모집요강", "2027학년도",
        "susi/og/og-susi.png",
        "--deep:#6B2E0C;--mid:#92400E;--bright:#B45309;"
        "--glow:rgba(251,191,36,.38);--tint:#FDE68A;--ink:#B45309;--soft:#FEF3C7;--tint2:#F59E0B;",
        '<span class="yr">2027</span>수시모집요강',
        '202개 대학',
        [badge("9등급 · 5등급 전환"), badge("수능최저 계산기"), AI],
        slider_card("수시한입", "내 내신 등급", "2.5", "등급", 19, "1.0", "9.0", "수능최저 계산기"),
    ),
    section_cfg(
        "transfer", "편입한입", "대학별 2027 편입모집요강", "2027 전기",
        "transfer/og/og-transfer.png",
        "--deep:#0E4F4B;--mid:#0F766E;--bright:#0F766E;"
        "--glow:rgba(45,212,191,.36);--tint:#99F6E4;--ink:#0F766E;--soft:#CCFBF1;--tint2:#2DD4BF;",
        '<span class="yr">2027 전기</span>편입모집요강',
        '202개 대학',
        [badge("일반 · 학사편입"), badge("전형 · 일정 비교"), AI],
        bars_card("편입한입", "전형 비교", ["일반편입", "학사편입"],
                  [("모집인원", 74), ("선수학점", 48), ("공인영어", 86), ("원서 마감", 62)],
                  "전형 · 일정 비교"),
    ),
    section_cfg(
        "graduate", "대학원한입", "대학원 제도 · 2027 전기 모집요강", "2027 전기",
        "graduate/og/og-graduate.png",
        "--deep:#3F1580;--mid:#5B21B6;--bright:#5B21B6;"
        "--glow:rgba(167,139,250,.42);--tint:#DDD6FE;--ink:#5B21B6;--soft:#EDE9FE;--tint2:#A78BFA;",
        '<span class="yr">2027 전기</span>대학원모집요강',
        '202개 대학',
        [badge("등록금 · 장학 통계"), badge("일정 · 요건 비교"), AI],
        bars_card("대학원한입", "등록금 · 장학", ["일반대학원", "전문·특수"],
                  [("등록금", 70), ("장학금", 52), ("모집 일정", 82), ("영어 요건", 44)],
                  "등록금 · 장학 통계"),
    ),
]


def render(out_dir=None):
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--font-render-hinting=none"])
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        for cfg in CONFIGS:
            html = shell(cfg, cfg["build"](), cfg["vars"])
            page.set_content(html, wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            ok = page.evaluate("document.fonts.check('900 96px \"Pretendard Variable\"')")
            if not ok:
                print("WARN font not loaded for", cfg["out"], file=sys.stderr)
            # 넘침·잘림 자동 점검(모든 텍스트 요소가 안전 여백 안에 있는지)
            box = page.evaluate("""() => {
              const bad = [];
              document.querySelectorAll('.wrap *').forEach(el => {
                const r = el.getBoundingClientRect();
                if (r.width === 0 || r.height === 0) return;
                if (r.left < 40 || r.right > 1160 || r.top < 24 || r.bottom > 606)
                  bad.push(el.tagName + '.' + (el.className || '') + ' ' + Math.round(r.left) + ',' + Math.round(r.right) + ',' + Math.round(r.top) + ',' + Math.round(r.bottom));
                if (el.scrollWidth > el.clientWidth + 1 && el.children.length === 0 && el.clientWidth > 0)
                  bad.push('overflow ' + el.tagName + '.' + el.className);
              });
              return bad;
            }""")
            if box:
                print("WARN layout", cfg["out"], box, file=sys.stderr)
            out = os.path.join(ROOT, cfg["out"])
            if out_dir:
                out = os.path.join(out_dir, os.path.basename(cfg["out"]))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            page.screenshot(path=out, clip={"x": 0, "y": 0, "width": 1200, "height": 630})
            try:
                from PIL import Image
                im = Image.open(out)
                im.load()
                im.save(out, optimize=True)
            except Exception as e:  # PIL 없어도 통과
                print("WARN optimize", e, file=sys.stderr)
            print("wrote", out, round(os.path.getsize(out) / 1024, 1), "KB")
        browser.close()


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else None
    render(out_dir)
