# 입시한입 — 통합 사이트 (ipsihanip.github.io)

정시한입(`/jeongsi/`), 수시한입(`/susi/`), 편입한입(`/transfer/`, 2027 편입 모집요강 202개 대학), 대학원한입(`/graduate/`, 대학원 제도 개요 + 2027 전기 모집요강 202개 대학)을 **하나의 저장소·하나의 도메인**으로 묶은 통합 사이트입니다.
(2026-12-27 통합: 기존 `jeongsihanip.github.io`·`susihanip.github.io`는 새 경로로 넘기는 redirect 저장소로만 남깁니다.)

## 폴더 구조

```
ipsihanip.github.io/
├─ index.html            대문 — 둥근 타일 4개(정시·수시·편입·대학원)
├─ style.css / landing.css   대문 스타일 / 편입·대학원 허브·대학별 페이지 공용 스타일
├─ og/og-ipsi.png
├─ manifest.webmanifest  앱 매니페스트(name 입시한입, theme/background #0d152a, icons 192/512)
├─ search.js             약칭 검색 공용 스크립트(건대·연대·SNU·의예·컴공… 대학·학과 별칭, 0건 오타 제안) — 정시·수시·편입·대학원 허브가 모두 로드
├─ apple-touch-icon.png · favicon.ico · favicon-32x32.png · icons/icon-192.png · icons/icon-512.png
├─ robots.txt            /stats/ 만 차단, 전체 허용 + Sitemap
├─ sitemap.xml           전체 URL 937개 (tools/build_sitemap.py 생성)
├─ llms.txt              AI 크롤러용 사이트 요약
├─ transfer/             편입한입 (2027 전기 편입학 모집요강 202개 대학)
│  ├─ index.html         검색·필터·비교표 허브 (지역·전형 유형·공인영어 반영 여부, ?q= 공유)
│  ├─ data/transfer.json 조사 데이터(meta + universities 202)
│  ├─ u/{uid}.html       대학별 편입 모집요강 요약 202장
│  ├─ sitemap.xml        허브 + /u/ 202장
│  └─ tools/build_pages.py   허브·/u/·sitemap 생성기 (+ 루트 sitemap 호출)
├─ graduate/             대학원한입 (제도 개요 + 2027 전기 모집요강 202개 대학)
│  ├─ index.html         제도 개요(일반/전문/특수·수업연한·모집시기·표준 지표 12·등록금·장학) + 검색·필터·비교표 허브
│  ├─ data/grad.json     조사 데이터(meta + system + universities 202)
│  ├─ u/{uid}.html       대학별 대학원 모집요강 요약 202장
│  ├─ sitemap.xml        허브 + /u/ 202장
│  └─ tools/build_pages.py   허브·/u/·sitemap 생성기 (+ 루트 sitemap 호출)
├─ stats/                한입 스탯 대시보드 (noindex, /stats/)
├─ tools/build_sitemap.py        루트 sitemap 생성기 (jeongsi·susi·transfer·graduate 섹션 sitemap 합침)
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
| `transfer/data/transfer.json` | `python3 transfer/tools/build_pages.py` (→ `transfer/index.html` 허브 + `/transfer/u/` 202장 + `transfer/sitemap.xml` + 루트 `sitemap.xml`) |
| `graduate/data/grad.json` | `python3 graduate/tools/build_pages.py` (→ `graduate/index.html` 허브 + `/graduate/u/` 202장 + `graduate/sitemap.xml` + 루트 `sitemap.xml`) |
| `jeongsi/data/universities.json`·`cutoffs.json`·`depts.json` | `cd jeongsi && python3 tools/build_u_pages.py` (→ `/u/` 197장 + `jeongsi/sitemap.xml` + `jeongsi/index.html` 대학 링크 + 루트 `sitemap.xml`) → 이어서 `python3 tools/build_hub_pages.py` (→ `schedule.html`·`score-*.html`) |
| `susi/data/universities.json`·`cutoffs.json`·`depts.json`·`suneung.json` | `cd susi && python3 tools/build_u_pages.py` → `python3 tools/build_suneung_pages.py` (→ `suneung.html`·`suneung/*.html`) |
| 루트 sitemap만 | `python3 tools/build_sitemap.py` |

> 편입·대학원 허브와 대학별 페이지는 `transfer/data/transfer.json`·`graduate/data/grad.json`을 고친 뒤 해당 `build_pages.py`만 다시 실행하면 됩니다.
> `build_u_pages.py`·`build_pages.py` 는 빌드 끝에 루트 `tools/build_sitemap.py` 를 자동으로 실행합니다.
> 아이콘 원본은 `downloads/ipsihanip_icon_1_navy.png`(1024×1024)이며 `apple-touch-icon.png`(180)·`icons/icon-192/512.png`·`favicon-32x32.png`·`favicon.ico`(16/32/48)로 리사이즈해 저장했습니다. `theme_color`·`background_color`는 원본 좌상단 64×64 평균 네이비 `#0d152a`입니다.

## GA4

| 페이지 | 측정 ID |
|---|---|
| 대문 `/`, `/transfer/**`, `/graduate/**` | `G-MZ5B4J0HXY` (정시한입 속성으로 집계) |
| `/jeongsi/**` | `G-MZ5B4J0HXY` |
| `/susi/**` | `G-S9MYLSQM1V` |

## 외형 원칙

기본 화이트(라이트/다크 토글, localStorage `hanip-theme`/`ipsihanip-theme`), 모바일 좌우 18px 여백, 빨간 유튜브 버튼, 미니멀 카드.
헤더 전환 탭: `정시 | 수시 | 편입 | 대학원`(대문 탭 없음 — 좌측 상단 학사모 로고가 대문 `/` 링크). 모바일(≤700px)은 상단 전환 탭을 숨기고 모든 페이지에 하단 고정 탭바 `정시 | 수시 | 편입 | 대학원` 4칸을 표시, PC(≥1080px)는 2단 카드 그리드.
편입·대학원 허브는 PC에서 좌우 스크롤 가능한 항목별 비교표, 모바일(≤860px)에서는 카드형으로 전환됩니다.

## 검수

```bash
export LD_LIBRARY_PATH=/workspace/work/chromium-libs/usr/lib/x86_64-linux-gnu:/workspace/work/chromium-libs/lib/x86_64-linux-gnu
python3 tests/verify_site.py        # sitemap 전 URL 200·주요 페이지 렌더·모바일 넘침·콘솔 오류·허브 검색/필터/초기화 점검
python3 tests/test_search_aliases.py  # search.js 단위 테스트 + 정시·수시·편입·대학원 약칭 검색·0건 제안 E2E (2026-12-30)
```
