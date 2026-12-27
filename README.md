# 입시한입 — 통합 사이트 (ipsihanip.github.io)

정시한입(`/jeongsi/`)과 수시한입(`/susi/`), 편입(`/transfer/`)·대학원(`/graduate/` 준비 중)을 **하나의 저장소·하나의 도메인**으로 묶은 통합 사이트입니다.
(2026-12-27 통합: 기존 `jeongsihanip.github.io`·`susihanip.github.io`는 새 경로로 넘기는 redirect 저장소로만 남깁니다.)

## 폴더 구조

```
ipsihanip.github.io/
├─ index.html            대문 — 둥근 타일 4개(정시·수시·편입·대학원)
├─ style.css / landing.css
├─ og/og-ipsi.png
├─ robots.txt            /stats/ 만 차단, 전체 허용 + Sitemap
├─ sitemap.xml           전체 URL 513개 (tools/build_sitemap.py 생성)
├─ llms.txt              AI 크롤러용 사이트 요약
├─ transfer/index.html   편입 준비 중 랜딩
├─ graduate/index.html   대학원 준비 중 랜딩
├─ stats/                한입 스탯 대시보드 (noindex, /stats/)
├─ tools/build_sitemap.py        루트 sitemap 생성기
├─ jeongsi/              정시한입 (구 jeongsihanip.github.io)
│  ├─ index.html  data/  u/ (197장)  og/  sitemap.xml  tests/
│  ├─ schedule.html      2027 정시 원서접수 일정·마감 시간 (허브)
│  ├─ score-95/90/85/80/75/70.html   백분위 N으로 갈 수 있는 대학
│  └─ tools/build_u_pages.py  tools/build_hub_pages.py
└─ susi/                 수시한입 (구 susihanip.github.io)
   ├─ index.html  app.js  style.css  data/  u/ (196장)  og/  sitemap.xml  tests/
   ├─ suneung.html        2027 수시 수능최저학력기준 대학별 정리 + 조합 계산기
   ├─ suneung/{uid}.html  대학별 수능최저 정리 (107장) + 대학 전용 계산기
   ├─ suneung-calc.js     조합 계산기 JS
   └─ tools/build_u_pages.py  tools/build_suneung_pages.py
```

## 배포

```bash
cd work/ipsihanip-web
git add -A && git commit -m "..." && git push origin main   # → https://ipsihanip.github.io/
```

## 데이터를 바꿨을 때 (재생성)

| 바꾼 것 | 실행 |
|---|---|
| `jeongsi/data/universities.json`·`cutoffs.json`·`depts.json` | `cd jeongsi && python3 tools/build_u_pages.py` (→ `/u/` 197장 + `jeongsi/sitemap.xml` + `jeongsi/index.html` 대학 링크 + 루트 `sitemap.xml`) → 이어서 `python3 tools/build_hub_pages.py` (→ `schedule.html`·`score-*.html`) |
| `susi/data/universities.json`·`cutoffs.json`·`depts.json`·`suneung.json` | `cd susi && python3 tools/build_u_pages.py` → `python3 tools/build_suneung_pages.py` (→ `suneung.html`·`suneung/*.html`) |
| 루트 sitemap만 | `python3 tools/build_sitemap.py` |

> `build_u_pages.py` 는 빌드 끝에 루트 `tools/build_sitemap.py` 를 자동으로 실행합니다.

## GA4

| 페이지 | 측정 ID |
|---|---|
| 대문 `/`, `/transfer/`, `/graduate/` | `G-MZ5B4J0HXY` (정시한입 속성으로 집계) |
| `/jeongsi/**` | `G-MZ5B4J0HXY` |
| `/susi/**` | `G-S9MYLSQM1V` |

## 외형 원칙

기본 화이트(라이트/다크 토글, localStorage `hanip-theme`), 모바일 좌우 18px 여백, 빨간 유튜브 버튼, 미니멀 카드.
헤더 전환 탭: `정시 | 수시 | 편입 | 대학원 | 대문`. 모바일(≤700px)은 하단 탐색 바, PC(≥1080px)는 2단 카드 그리드.

## 검수

```bash
export LD_LIBRARY_PATH=/workspace/work/chromium-libs/usr/lib/x86_64-linux-gnu:/workspace/work/chromium-libs/lib/x86_64-linux-gnu
python3 tests/verify_site.py        # 링크·200·canonical·JSON-LD·리다이렉트 점검 (통합 저장소 루트 기준)
```
