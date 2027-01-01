/* 한입 스탯 — YouTube Studio 스타일 대시보드 렌더러 (2027-01-01 개편)
   · 탭(개요/웹/유튜브/전체표) + 큰 숫자 카드 + 접기/펼치기(<details>) + 더 보기
   · 인기 페이지 경로는 universities/transfer/graduate 데이터의 id→이름 맵으로 한글 페이지 이름을 표시하고
     원래 경로는 작은 보조 표기로 남긴다. 항목을 누르면 라이브 페이지가 새 탭으로 열린다. */
(function () {
  'use strict';

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const nf = new Intl.NumberFormat('ko-KR');
  const fmt = (n) => (n === null || n === undefined || Number.isNaN(n) ? '—' : nf.format(n));
  const CHEV = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>';

  /* 경량 id → 한글 이름 맵 (정적 스냅샷: jeongsi/data/universities.json · susi/data/universities.json · transfer/data/transfer.json · graduate/data/grad.json) */
  const UNI_MAPS = {"J_UNI":{"konkuk":"건국대","konkuk-glocal":"건국대 글로컬캠퍼스","snu":"서울대","yonsei":"연세대","yonsei-mirae":"연세대 미래캠퍼스","korea":"고려대","korea-sejong":"고려대 세종캠퍼스","kaist":"KAIST","postech":"POSTECH","sogang":"서강대","skku":"성균관대","hanyang":"한양대","hanyang-erica":"한양대 ERICA","cau":"중앙대","khu":"경희대","hufs":"한국외국어대","uos":"서울시립대","ewha":"이화여자대","dongguk":"동국대","dongguk-wise":"동국대 WISE캠퍼스","hongik":"홍익대","hongik-sejong":"홍익대 세종캠퍼스","sookmyung":"숙명여자대","kookmin":"국민대","ssu":"숭실대","sejong":"세종대","dankook":"단국대","ajou":"아주대","inha":"인하대","gist":"GIST","dgist":"DGIST","unist":"UNIST","pusan":"부산대","knu":"경북대","jnu":"전남대","jbnu":"전북대","cnu":"충남대","cbnu":"충북대","kangwon":"강원대","jeju":"제주대","gnu":"경상국립대","pknu":"국립부경대","kmou":"국립한국해양대","seoultech":"서울과학기술대","kw":"광운대","mju":"명지대","smu":"상명대","gachon":"가천대","kyonggi":"경기대","sungshin":"성신여자대","swu":"서울여자대","duksung":"덕성여자대","dongduk":"동덕여자대","catholic":"가톨릭대","kau":"한국항공대","inu":"인천대","hansung":"한성대","skuniv":"서경대","syu":"삼육대","knue":"한국교원대","yu":"영남대","kmu":"계명대","ulsan":"울산대","donga":"동아대","chosun":"조선대","wku":"원광대","kongju":"국립공주대","kunsan":"국립군산대","kumoh":"국립금오공과대","mokpo":"국립목포대","mmu":"국립목포해양대","sunchon":"국립순천대","gyeongguk":"국립경국대","changwon":"국립창원대","hanbat":"국립한밭대","knut":"국립한국교통대","gwnu":"강원대 강릉·원주캠퍼스","hknu":"한경국립대","koreatech":"한국기술교육대","kentech":"한국에너지공과대","tue":"한국공학대","knsu":"한국체육대","karts":"한국예술종합학교","snue":"서울교육대","ginue":"경인교육대","gjue":"공주교육대","gjnue":"광주교육대","dnue":"대구교육대","bnue":"부산교육대","jnue":"전주교육대","cue":"진주교육대","cjue":"청주교육대","cnue":"춘천교육대","hallym":"한림대","sch":"순천향대","hoseo":"호서대","baekseok":"백석대","sunmoon":"선문대","nsu":"남서울대","cju":"청주대","hannam":"한남대","pcu":"배재대","mokwon":"목원대","dju":"대전대","wsu":"우송대","konyang":"건양대","daegu":"대구대","dcatholic":"대구가톨릭대","handong":"한동대","deu":"동의대","ks":"경성대","bufs":"부산외국어대","silla":"신라대","inje":"인제대","kyungnam":"경남대","jeonju":"전주대","suwon":"수원대","yongin":"용인대","gangnam":"강남대","anyang":"안양대","sungkyul":"성결대","hanse":"한세대","hyupsung":"협성대","pyeongtaek":"평택대","shinhan":"신한대","eulji":"을지대","cha":"차의과학대","daejin":"대진대","hwasung":"화성의과학대","cku":"가톨릭관동대","kyungdong":"경동대","sangji":"상지대","halla":"한라대","semyung":"세명대","jungwon":"중원대","uwon":"유원대","keudong":"극동대","seowon":"서원대","chungwoon":"청운대","joongbu":"중부대","nazarene":"나사렛대","hanseo":"한서대","dhu":"대구한의대","kyungwoon":"경운대","kiu":"경일대","dongyang":"동양대","gimcheon":"김천대","singyeongju":"신경주대","uideok":"위덕대","daeguarts":"대구예술대","gaya":"가야대","changshin":"창신대","tongmyong":"동명대","dongseo":"동서대","kosin":"고신대","pusan_catholic":"부산가톨릭대","dongshin":"동신대","chodang":"초당대","sehan":"세한대","youngsan":"영산대","honam":"호남대","gwangjuwomen":"광주여자대","nambu":"남부대","songwon":"송원대","woosuk":"우석대","jejuintl":"제주국제대","kkotdongne":"가톨릭꽃동네대","methodist":"감리교신학대","kangseo":"강서대","gjcatholic":"광주가톨릭대","gwangju":"광주대","geumgang":"금강대","daeshin":"대신대","djcatholic":"대전가톨릭대","djtheology":"대전신학대","luther":"루터대","mpcatholic":"목포가톨릭대","bsjangsin":"부산장신대","seoulchristian":"서울기독대","seoultheology":"서울신학대","seouljangsin":"서울장신대","hanyoung":"서울한영대","skhu":"성공회대","swcatholic":"수원가톨릭대","asin":"아신대","yswbu":"영산선학대","yesu":"예수대","icatholic":"인천가톨릭대","puts":"장로회신학대","seungga":"중앙승가대","chongshin":"총신대","chugye":"추계예술대","calvin":"칼빈대","kbible":"한국성서대","chimrye":"한국침례신학대","hanshin":"한신대","hnth":"호남신학대","howon":"호원대","kwangshin":"광신대","ytus":"영남신학대","hanil":"한일장신대","yewon":"예원예술대"},"S_UNI":{"snu":"서울대","yonsei":"연세대","yonsei-mirae":"연세대 미래캠퍼스","korea":"고려대","korea-sejong":"고려대 세종캠퍼스","sogang":"서강대","skku":"성균관대","hanyang":"한양대","hanyang-erica":"한양대 ERICA","konkuk":"건국대","konkuk-glocal":"건국대 글로컬캠퍼스","kaist":"KAIST","postech":"POSTECH","cau":"중앙대","khu":"경희대","hufs":"한국외국어대","uos":"서울시립대","ewha":"이화여자대","dongguk":"동국대","dongguk-wise":"동국대 WISE캠퍼스","hongik":"홍익대","hongik-sejong":"홍익대 세종캠퍼스","sookmyung":"숙명여자대","kookmin":"국민대","ssu":"숭실대","sejong":"세종대","dankook":"단국대","ajou":"아주대","inha":"인하대","gist":"GIST","dgist":"DGIST","unist":"UNIST","pusan":"부산대","knu":"경북대","jnu":"전남대","jbnu":"전북대","cnu":"충남대","cbnu":"충북대","kangwon":"강원대","jeju":"제주대","gnu":"경상국립대","pknu":"국립부경대","kmou":"국립한국해양대","seoultech":"서울과학기술대","kw":"광운대","mju":"명지대","smu":"상명대","gachon":"가천대","kyonggi":"경기대","sungshin":"성신여자대","swu":"서울여자대","duksung":"덕성여자대","dongduk":"동덕여자대","catholic":"가톨릭대","kau":"한국항공대","inu":"인천대","hansung":"한성대","skuniv":"서경대","syu":"삼육대","knue":"한국교원대","yu":"영남대","kmu":"계명대","ulsan":"울산대","donga":"동아대","chosun":"조선대","wku":"원광대","kongju":"국립공주대","kunsan":"국립군산대","kumoh":"국립금오공과대","mokpo":"국립목포대","mmu":"국립목포해양대","sunchon":"국립순천대","gyeongguk":"국립경국대","changwon":"국립창원대","hanbat":"국립한밭대","knut":"국립한국교통대","gwnu":"강원대 강릉·원주캠퍼스","hknu":"한경국립대","koreatech":"한국기술교육대","kentech":"한국에너지공과대","tue":"한국공학대","knsu":"한국체육대","karts":"한국예술종합학교","snue":"서울교육대","ginue":"경인교육대","gjue":"공주교육대","gjnue":"광주교육대","dnue":"대구교육대","bnue":"부산교육대","jnue":"전주교육대","cue":"진주교육대","cjue":"청주교육대","cnue":"춘천교육대","hallym":"한림대","sch":"순천향대","hoseo":"호서대","baekseok":"백석대","sunmoon":"선문대","nsu":"남서울대","cju":"청주대","hannam":"한남대","pcu":"배재대","mokwon":"목원대","dju":"대전대","wsu":"우송대","konyang":"건양대","daegu":"대구대","dcatholic":"대구가톨릭대","handong":"한동대","deu":"동의대","ks":"경성대","bufs":"부산외국어대","silla":"신라대","inje":"인제대","kyungnam":"경남대","jeonju":"전주대","suwon":"수원대","yongin":"용인대","gangnam":"강남대","anyang":"안양대","sungkyul":"성결대","hanse":"한세대","hyupsung":"협성대","pyeongtaek":"평택대","shinhan":"신한대","eulji":"을지대","cha":"차의과학대","daejin":"대진대","hwasung":"화성의과학대","cku":"가톨릭관동대","kyungdong":"경동대","sangji":"상지대","halla":"한라대","semyung":"세명대","jungwon":"중원대","uwon":"유원대","keudong":"극동대","seowon":"서원대","chungwoon":"청운대","joongbu":"중부대","nazarene":"나사렛대","hanseo":"한서대","dhu":"대구한의대","kyungwoon":"경운대","kiu":"경일대","dongyang":"동양대","gimcheon":"김천대","singyeongju":"신경주대","uideok":"위덕대","daeguarts":"대구예술대","gaya":"가야대","changshin":"창신대","tongmyong":"동명대","dongseo":"동서대","kosin":"고신대","pusan_catholic":"부산가톨릭대","dongshin":"동신대","chodang":"초당대","sehan":"세한대","youngsan":"영산대","honam":"호남대","gwangjuwomen":"광주여자대","nambu":"남부대","songwon":"송원대","woosuk":"우석대","jejuintl":"제주국제대","kkotdongne":"가톨릭꽃동네대","methodist":"감리교신학대","kangseo":"강서대","gjcatholic":"광주가톨릭대","gwangju":"광주대","geumgang":"금강대","daeshin":"대신대","djcatholic":"대전가톨릭대","djtheology":"대전신학대","luther":"루터대","mpcatholic":"목포가톨릭대","bsjangsin":"부산장신대","seoulchristian":"서울기독대","seoultheology":"서울신학대","seouljangsin":"서울장신대","hanyoung":"서울한영대","skhu":"성공회대","swcatholic":"수원가톨릭대","asin":"아신대","yswbu":"영산선학대","yesu":"예수대","icatholic":"인천가톨릭대","puts":"장로회신학대","seungga":"중앙승가대","chongshin":"총신대","chugye":"추계예술대","calvin":"칼빈대","kbible":"한국성서대","chimrye":"한국침례신학대","hanshin":"한신대","hnth":"호남신학대","howon":"호원대","kwangshin":"광신대","ytus":"영남신학대","hanil":"한일장신대","yewon":"예원예술대"},"T_UNI":{"snu":"서울대","yonsei":"연세대","korea":"고려대","skku":"성균관대","hanyang":"한양대","sogang":"서강대","cau":"중앙대","khu":"경희대","ewha":"이화여자대","hufs":"한국외국어대","uos":"서울시립대","dongguk":"동국대","konkuk":"건국대","hongik":"홍익대","kookmin":"국민대","sookmyung":"숙명여자대","sejong":"세종대","ssu":"숭실대","kw":"광운대","seoultech":"서울과학기술대","inha":"인하대","ajou":"아주대","pusan":"부산대","knu":"경북대","jnu":"전남대","cnu":"충남대","jbnu":"전북대","kangwon":"강원대","cbnu":"충북대"},"G_UNI":{"snu":"서울대","yonsei":"연세대","korea":"고려대","skku":"성균관대","hanyang":"한양대","cau":"중앙대","khu":"경희대","sogang":"서강대","ewha":"이화여자대","konkuk":"건국대","dongguk":"동국대","kookmin":"국민대","hongik":"홍익대","sejong":"세종대","sookmyung":"숙명여자대","ssu":"숭실대","inha":"인하대","ajou":"아주대","pusan":"부산대","knu":"경북대","jnu":"전남대","cnu":"충남대"}};
  const J_UNI = UNI_MAPS.J_UNI, S_UNI = UNI_MAPS.S_UNI, T_UNI = UNI_MAPS.T_UNI, G_UNI = UNI_MAPS.G_UNI;

  const SITE_ORIGIN = 'https://ipsihanip.github.io';
  const brandKeyOf = (b) => (b && b.theme === 'gold-yellow' ? 'susihanip' : 'jeongsihanip');
  const brandNameOf = (key) => (key === 'susihanip' ? '수시한입' : '정시한입');

  let DATA = null;

  /* ── 숫자·날짜 표기 ── */
  function trim1(v) { return (Math.round(v * 10) / 10).toFixed(1).replace(/\.0$/, ''); }
  function fmtCompact(n) {
    if (n === null || n === undefined || Number.isNaN(n)) return '—';
    const a = Math.abs(n);
    if (a >= 100000000) return trim1(n / 100000000) + '억';
    if (a >= 10000) return trim1(n / 10000) + '만';
    if (a >= 1000) return trim1(n / 1000) + '천';
    return nf.format(n);
  }
  function axisFmt(v) {
    if (v >= 1000) return fmtCompact(v);
    if (Number.isInteger(v)) return nf.format(v);
    return trim1(v);
  }
  function dayLabel(d) {
    const m = String(d || '').match(/^(\d{1,2})-(\d{1,2})$/);
    return m ? (parseInt(m[1], 10) + '월 ' + parseInt(m[2], 10) + '일') : String(d || '');
  }
  function durLabel(sec) {
    const s = Number(sec) || 0;
    return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
  }
  function shortSource(name) {
    return String(name == null ? '' : name).replace(/\s*\([^)]*\)\s*$/, '').trim() || String(name || '');
  }
  function esc(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  /* ── GA4 경로 → 한글 페이지 이름 + 라이브 주소 ── */
  function resolvePage(rawPath, siteKey) {
    const path = String(rawPath == null ? '/' : rawPath);
    const sk = siteKey === 'susihanip' ? 'susi' : 'jeongsi';
    const site = siteKey === 'susihanip' ? 'susihanip' : 'jeongsihanip';
    const bName = brandNameOf(site);
    const base = SITE_ORIGIN + '/' + sk + '/';
    let m;

    if (path === '/' || path === '') return { label: bName + ' 대문', path, url: base, site };
    if (path === '/jeongsi/' || path === '/jeongsi' || path === '/jeongsi/index.html')
      return { label: '정시한입 모집요강', path, url: SITE_ORIGIN + '/jeongsi/', site: 'jeongsihanip' };
    if (path === '/susi/' || path === '/susi' || path === '/susi/index.html')
      return { label: '수시한입 모집요강', path, url: SITE_ORIGIN + '/susi/', site: 'susihanip' };
    if (path === '/transfer/' || path === '/transfer' || path === '/transfer/index.html')
      return { label: '편입학', path, url: SITE_ORIGIN + '/transfer/', site };
    if (path === '/graduate/' || path === '/graduate' || path === '/graduate/index.html')
      return { label: '대학원', path, url: SITE_ORIGIN + '/graduate/', site };
    if (path === '/stats/' || path === '/stats' || path === '/stats/index.html')
      return { label: '한입 스탯', path, url: SITE_ORIGIN + '/stats/', site };
    if (path === '/jeongsihanip/' || path === '/jeongsihanip')
      return { label: '정시한입 옛 주소', path, url: SITE_ORIGIN + '/jeongsi/', site: 'jeongsihanip' };
    if (path === '/susihanip/' || path === '/susihanip')
      return { label: '수시한입 옛 주소', path, url: SITE_ORIGIN + '/susi/', site: 'susihanip' };

    if ((m = path.match(/^\/(?:jeongsi\/)?schedule\.html$/i)))
      return { label: '정시 원서접수 일정', path, url: SITE_ORIGIN + '/jeongsi/schedule.html', site: 'jeongsihanip' };
    if ((m = path.match(/^\/(?:jeongsi\/)?score-(\d+)\.html$/i)))
      return { label: '정시 백분위 ' + m[1] + '점 추천', path, url: SITE_ORIGIN + '/jeongsi/score-' + m[1] + '.html', site: 'jeongsihanip' };
    if (path === '/susi/suneung.html' || path === '/suneung.html')
      return { label: '수시 수능최저학력기준', path, url: SITE_ORIGIN + '/susi/suneung.html', site: 'susihanip' };

    // 대학 페이지: /u/<id>.html (옛 주소) · /jeongsi/u/ · /susi/u/ · /susi/suneung/ · /transfer/u/ · /graduate/u/
    if ((m = path.match(/^\/u\/([a-z0-9_-]+)\.html$/i))) {
      const id = m[1];
      const own = sk === 'susi' ? S_UNI : J_UNI;
      const other = sk === 'susi' ? J_UNI : S_UNI;
      const nm = own[id] || other[id] || id.toUpperCase();
      return { label: nm + ' · ' + (sk === 'susi' ? '수시' : '정시'), path, url: base + 'u/' + id + '.html', site };
    }
    if ((m = path.match(/^\/jeongsi\/u\/([a-z0-9_-]+)\.html$/i)))
      return { label: (J_UNI[m[1]] || m[1].toUpperCase()) + ' · 정시', path, url: SITE_ORIGIN + '/jeongsi/u/' + m[1] + '.html', site: 'jeongsihanip' };
    if ((m = path.match(/^\/susi\/u\/([a-z0-9_-]+)\.html$/i)))
      return { label: (S_UNI[m[1]] || m[1].toUpperCase()) + ' · 수시', path, url: SITE_ORIGIN + '/susi/u/' + m[1] + '.html', site: 'susihanip' };
    if ((m = path.match(/^\/susi\/suneung\/([a-z0-9_-]+)\.html$/i)))
      return { label: (S_UNI[m[1]] || m[1].toUpperCase()) + ' · 수시 수능최저', path, url: SITE_ORIGIN + '/susi/suneung/' + m[1] + '.html', site: 'susihanip' };
    if ((m = path.match(/^\/transfer\/u\/([a-z0-9_-]+)\.html$/i)))
      return { label: (T_UNI[m[1]] || m[1].toUpperCase()) + ' · 편입', path, url: SITE_ORIGIN + '/transfer/u/' + m[1] + '.html', site: 'jeongsihanip' };
    if ((m = path.match(/^\/graduate\/u\/([a-z0-9_-]+)\.html$/i)))
      return { label: (G_UNI[m[1]] || m[1].toUpperCase()) + ' · 대학원', path, url: SITE_ORIGIN + '/graduate/u/' + m[1] + '.html', site: 'jeongsihanip' };

    // 알 수 없는 경로 fallback: 섹션 이름 + 깔끔한 라벨 (경로를 제목으로 그대로 쓰지 않는다)
    const clean = path.split(/[?#]/)[0];
    const segs = clean.replace(/^\/+|\/+$/g, '').split('/').filter(Boolean);
    const secMap = { jeongsi: '정시', susi: '수시', transfer: '편입', graduate: '대학원', u: '대학' };
    let last = segs[segs.length - 1] || '';
    try { last = decodeURIComponent(last); } catch (e) { /* ignore */ }
    last = last.replace(/\.html?$/i, '').replace(/[-_]+/g, ' ').trim();
    const sec = secMap[segs[0]] || '';
    const label = sec ? sec + ' · ' + (last || '페이지') : (last ? '입시한입 · ' + last : '입시한입 페이지');
    let url;
    if (/^\/[^/]+\.html$/i.test(clean)) url = base + clean.replace(/^\//, '');
    else url = SITE_ORIGIN + clean;
    return { label, path, url, site };
  }

  /* ── 데이터 가공 ── */
  /* MM-DD 라벨에는 연도가 없어 12-31 다음 01-01이 문자열 정렬(localeCompare)로 맨 앞에 뒤집힌다.
     달력에서 가장 긴 빈 구간(집계가 없는 계절) 다음 날짜를 한 해의 시작으로 잡아
     11-21 … 12-31, 01-01 … 02-01 처럼 해 넘김을 이어 시간순으로 정렬한다. */
  function combinedDaily(brands) {
    const map = new Map();
    brands.forEach((b) => {
      ((b.site && b.site.daily) || []).forEach((d) => {
        const cur = map.get(d.date) || { date: d.date, visitors: 0, pageviews: 0 };
        cur.visitors += d.visitors || 0;
        cur.pageviews += d.pageviews || 0;
        map.set(d.date, cur);
      });
    });
    const rows = Array.from(map.values());
    const md = (s) => { const m = String(s || '').match(/^(\d{1,2})-(\d{1,2})$/); return m ? [parseInt(m[1], 10), parseInt(m[2], 10)] : null; };
    const slots = rows.map((r) => md(r.date)).filter(Boolean).map((p) => (p[0] - 1) * 31 + p[1] - 1).sort((a, b) => a - b);
    let startMonth = 1;
    if (slots.length) {
      let gap = 372 - slots[slots.length - 1] + slots[0], cut = 0;
      for (let i = 1; i < slots.length; i++) {
        if (slots[i] - slots[i - 1] > gap) { gap = slots[i] - slots[i - 1]; cut = i; }
      }
      startMonth = Math.floor(slots[cut] / 31) + 1;
    }
    const timeKey = (r) => { const p = md(r.date); return p ? (p[0] < startMonth ? p[0] + 12 : p[0]) * 100 + p[1] : Infinity; };
    return rows.sort((a, b) => (timeKey(a) - timeKey(b)) || String(a.date).localeCompare(String(b.date)));
  }

  function allVideos(brands) {
    const out = [];
    brands.forEach((b) => {
      const key = brandKeyOf(b);
      ((b.youtube && b.youtube.videos) || []).forEach((v) => {
        out.push(Object.assign({}, v, { site: key, brandName: b.name }));
      });
    });
    return out;
  }

  function aggregatePages(brands) {
    const map = new Map();
    brands.forEach((b) => {
      const key = brandKeyOf(b);
      ((b.site && b.site.topPages) || []).forEach((pg) => {
        const r = resolvePage(pg.path, key);
        const cur = map.get(r.url);
        if (cur) {
          cur.views += pg.views || 0;
          cur.users += pg.users || 0;
          if (!cur.pathViews.some((x) => x.path === pg.path)) cur.pathViews.push({ path: pg.path, views: pg.views || 0 });
          cur.brandNames.add(b.name);
          cur.sites.add(r.site);
        } else {
          map.set(r.url, Object.assign({}, r, {
            views: pg.views || 0, users: pg.users || 0,
            pathViews: [{ path: pg.path, views: pg.views || 0 }],
            brandNames: new Set([b.name]), sites: new Set([r.site])
          }));
        }
      });
    });
    const out = Array.from(map.values());
    out.forEach((p) => {
      p.brandLabel = Array.from(p.brandNames).join(' · ');
      const sorted = p.pathViews.slice().sort((a, b) => b.views - a.views);
      const extra = sorted.length - 1;
      p.path = sorted[0].path + (extra > 0 ? ' 외 ' + extra + '개 경로' : '');
      delete p.pathViews;
    });
    return out;
  }

  function combinedRawPages(brands) {
    const out = [];
    brands.forEach((b) => {
      const key = brandKeyOf(b);
      ((b.site && b.site.topPages) || []).forEach((pg) => {
        const r = resolvePage(pg.path, key);
        out.push(Object.assign({}, r, {
          brandName: b.name, brandLabel: b.name, views: pg.views || 0, users: pg.users || 0
        }));
      });
    });
    out.sort((a, b) => (b.views - a.views) || (b.users - a.users));
    return out;
  }

  function combinedSources(brands) {
    const map = new Map();
    let total = 0;
    brands.forEach((b) => {
      ((b.site && b.site.trafficSources) || []).forEach((t) => {
        const nm = shortSource(t.name);
        const u = t.users || 0;
        total += u;
        const cur = map.get(nm) || { name: nm, users: 0 };
        cur.users += u;
        map.set(nm, cur);
      });
    });
    const out = Array.from(map.values()).filter((x) => x.users > 0).sort((a, b) => b.users - a.users);
    out.forEach((x) => { x.value = total ? Math.round((x.users / total) * 1000) / 10 : null; });
    return out;
  }

  /* ── SVG 차트 (열릴 때 실제 폭에 맞춰 그려서 숨김 상태 0×0·글자 확대/축소 문제를 피한다) ── */
  const CHART_SPECS = Object.create(null);

  function niceCeil(v) {
    if (!v || v <= 4) return 4;
    const p = Math.pow(10, Math.floor(Math.log10(v)));
    const n = v / p;
    const m = n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 4 ? 4 : n <= 5 ? 5 : n <= 8 ? 8 : 10;
    return m * p;
  }
  function sparkSize(W) {
    const w = Math.max(200, Math.round(W || 260));
    return { W: w, H: Math.min(126, Math.max(96, Math.round(w * 0.4))) };
  }

  function miniLineChart(pts, opts, width) {
    opts = opts || {};
    const sz = sparkSize(width);
    const W = sz.W, H = sz.H, L = 36, R = 8, T = 8, B = 22;
    const aria = opts.label || '추이 그래프';
    if (!pts.length) {
      return '<svg class="chart spark" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(aria) + '">' +
        '<text x="' + (W / 2) + '" y="' + (H / 2) + '" text-anchor="middle" class="axis">집계 대기</text></svg>';
    }
    const vals = pts.map((p) => p.v || 0);
    const maxV = Math.max.apply(null, vals) || 1;
    const niceMax = niceCeil(maxV);
    const ticks = 4;
    const x = (i) => L + (i * (W - L - R)) / Math.max(1, pts.length - 1);
    const y = (v) => T + (1 - v / niceMax) * (H - T - B);
    let g = '';
    for (let k = 0; k <= ticks; k++) {
      const val = (niceMax / ticks) * k;
      const yy = y(val);
      g += '<line class="grid-line" x1="' + L + '" x2="' + (W - R) + '" y1="' + yy.toFixed(1) + '" y2="' + yy.toFixed(1) + '"/>';
      g += '<text class="axis" x="' + (L - 6) + '" y="' + (yy + 3).toFixed(1) + '" text-anchor="end">' + esc(axisFmt(val)) + '</text>';
    }
    const d = pts.map((p, i) => (i ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(p.v || 0).toFixed(1)).join(' ');
    const area = d + ' L' + x(pts.length - 1).toFixed(1) + ' ' + y(0).toFixed(1) + ' L' + x(0).toFixed(1) + ' ' + y(0).toFixed(1) + ' Z';
    const first = pts[0], last = pts[pts.length - 1];
    return '<svg class="chart spark" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(aria) + '">' +
      g +
      '<path class="sp-area" d="' + area + '"/>' +
      '<path class="sp-line" d="' + d + '"/>' +
      '<circle class="sp-dot" cx="' + x(pts.length - 1).toFixed(1) + '" cy="' + y(last.v || 0).toFixed(1) + '" r="3.2"/>' +
      '<text class="axis" x="' + L + '" y="' + (H - 5) + '" text-anchor="start">' + esc(dayLabel(first.label)) + '</text>' +
      '<text class="axis" x="' + (W - R) + '" y="' + (H - 5) + '" text-anchor="end">' + esc(dayLabel(last.label)) + '</text>' +
      '</svg>';
  }

  function miniBars(items, width) {
    const sz = sparkSize(width);
    const W = sz.W, H = sz.H, L = 8, R = 8, T = 12, B = 12;
    const n = Math.max(1, items.length);
    const maxV = Math.max.apply(null, items.map((i) => i.v || 0).concat([1]));
    const gap = 3;
    const bw = (W - L - R - gap * (n - 1)) / n;
    let bars = '<line class="grid-line" x1="' + L + '" x2="' + (W - R) + '" y1="' + (H - B) + '" y2="' + (H - B) + '"/>';
    items.forEach((it, i) => {
      const h = Math.max(2, ((it.v || 0) / maxV) * (H - T - B));
      const bx = L + i * (bw + gap);
      const by = H - B - h;
      const col = it.site === 'susihanip' ? 'var(--susi)' : 'var(--jeong)';
      bars += '<rect x="' + bx.toFixed(1) + '" y="' + by.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + h.toFixed(1) + '" rx="2.2" fill="' + col + '">' +
        '<title>' + esc((it.label ? it.label + ' · ' : '') + fmt(it.v) + '회') + '</title></rect>';
    });
    return '<svg class="chart spark spark-bars" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="최근 영상 조회수 막대그래프">' + bars + '</svg>';
  }

  function subsBars(items, width) {
    const sz = sparkSize(width);
    const W = sz.W, H = sz.H, L = 8, R = 8, T = 20, B = 24;
    const n = Math.max(1, items.length);
    const maxV = Math.max.apply(null, items.map((i) => i.v).concat([1]));
    const slot = (W - L - R) / n;
    const bw = Math.min(64, slot - 28);
    let out = '<line class="grid-line" x1="' + L + '" x2="' + (W - R) + '" y1="' + (H - B) + '" y2="' + (H - B) + '"/>';
    items.forEach((it, i) => {
      const h = Math.max(3, (it.v / maxV) * (H - T - B));
      const cx = L + (i + 0.5) * slot;
      const bx = cx - bw / 2;
      const by = H - B - h;
      const col = it.site === 'susihanip' ? 'var(--susi)' : 'var(--jeong)';
      out += '<rect x="' + bx.toFixed(1) + '" y="' + by.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + h.toFixed(1) + '" rx="5" fill="' + col + '"/>';
      out += '<text class="sp-val" x="' + cx.toFixed(1) + '" y="' + (by - 6).toFixed(1) + '" text-anchor="middle">' + esc(fmt(it.v)) + '명</text>';
      out += '<text class="sp-lab" x="' + cx.toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle">' + esc(it.name) + '</text>';
    });
    return '<svg class="chart spark spark-bars" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="채널별 구독자 수 비교">' + out + '</svg>';
  }

  function lineChart(daily, live, width) {
    const W = Math.max(240, Math.round(width || 320));
    const H = W >= 640 ? 264 : 172;
    const L = 34, R = 12, T = 14, B = 26;
    const aria = live ? '일별 방문자와 페이지뷰 차트' : '일별 방문자와 페이지뷰 샘플 차트';
    if (!daily.length) {
      return '<svg class="chart chart-line" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + aria + '">' +
        '<text x="' + (W / 2) + '" y="' + (H / 2) + '" text-anchor="middle" class="axis">집계 대기</text></svg>';
    }
    const maxV = Math.max.apply(null, daily.map((d) => Math.max(d.visitors || 0, d.pageviews || 0)));
    const niceMax = niceCeil(maxV);
    const ticks = 4;
    const x = (i) => L + (i * (W - L - R)) / Math.max(1, daily.length - 1);
    const y = (v) => T + (1 - v / niceMax) * (H - T - B);
    let out = '';
    for (let g = 0; g <= ticks; g++) {
      const val = (niceMax / ticks) * g;
      const yy = y(val);
      out += '<line class="grid-line" x1="' + L + '" x2="' + (W - R) + '" y1="' + yy.toFixed(1) + '" y2="' + yy.toFixed(1) + '"/>';
      out += '<text class="axis" x="' + (L - 6) + '" y="' + (yy + 3).toFixed(1) + '" text-anchor="end">' + esc(axisFmt(val)) + '</text>';
    }
    const pathOf = (key) => daily.map((d, i) => (i ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(d[key] || 0).toFixed(1)).join(' ');
    const visPath = pathOf('visitors');
    const areaD = visPath + ' L' + x(daily.length - 1).toFixed(1) + ' ' + y(0).toFixed(1) + ' L' + x(0).toFixed(1) + ' ' + y(0).toFixed(1) + ' Z';
    out += '<path class="area" d="' + areaD + '"/>';
    out += '<path class="line-pv" d="' + pathOf('pageviews') + '"/>';
    out += '<path class="line-vis" d="' + visPath + '"/>';

    // x축 라벨: 폭에 맞는 개수만(휴대폰 3개, 데스크톱 ~8개) 골라 겹치지 않게
    const n = daily.length;
    const pxPer = (W - L - R) / Math.max(1, n - 1);
    const maxLab = Math.max(2, Math.floor((W - L - R) / (W < 500 ? 84 : 104)));
    const step = Math.max(1, Math.ceil((n - 1) / Math.max(1, maxLab - 1)));
    const idxs = [];
    for (let i = 0; i < n; i += step) idxs.push(i);
    if (idxs[idxs.length - 1] !== n - 1) {
      if ((n - 1 - idxs[idxs.length - 1]) * pxPer < 56) idxs.pop();
      idxs.push(n - 1);
    }
    idxs.forEach((i) => {
      const anchor = i === 0 ? 'start' : (i === n - 1 ? 'end' : 'middle');
      out += '<text class="axis" x="' + x(i).toFixed(1) + '" y="' + (H - 7) + '" text-anchor="' + anchor + '">' + esc(dayLabel(daily[i].date)) + '</text>';
    });
    const last = daily[daily.length - 1];
    out += '<circle class="dot" cx="' + x(n - 1).toFixed(1) + '" cy="' + y(last.visitors || 0).toFixed(1) + '" r="3.4"/>';
    return '<svg class="chart chart-line" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + aria + '">' + out + '</svg>';
  }

  function drawChartSpec(spec, W) {
    if (spec.type === 'line') return miniLineChart(spec.pts, { label: spec.label }, W);
    if (spec.type === 'bars') return miniBars(spec.items, W);
    if (spec.type === 'subs') return subsBars(spec.items, W);
    if (spec.type === 'site') return lineChart(spec.daily, spec.live, W);
    return '';
  }

  /* 보이는 차트 홀더를 실제 폭에 맞춰 그린다 (숨김 탭/닫힌 아코디언 안은 폭이 0이라 건너뛰고, 열릴 때 다시 호출) */
  function refreshCharts(root) {
    $$('[data-chart]', root || document).forEach((holder) => {
      const key = holder.getAttribute('data-chart');
      const spec = CHART_SPECS[key];
      if (!spec) return;
      const w = Math.round(holder.clientWidth || 0);
      if (w < 60) return;
      if (holder.dataset.chartW === String(w) && holder.firstChild) return;
      holder.dataset.chartW = String(w);
      holder.innerHTML = drawChartSpec(spec, w);
    });
  }

  /* ── 공통 HTML 조각 ── */
  function kpiCardHtml(c, i) {
    return '<article class="kpi-card" data-tone="' + c.tone + '" data-i="' + i + '" aria-label="' + esc(c.label) + '">' +
      '<div class="kpi-label">' + esc(c.label) + '</div>' +
      '<div class="kpi-value"><span class="kpi-num">' + esc(c.value) + '</span><span class="kpi-unit">' + esc(c.unit) + '</span></div>' +
      '<div class="kpi-cap">' + esc(c.cap) + '</div>' +
      '<div class="kpi-chart" data-chart="' + esc(c.chartKey) + '"></div>' +
      '</article>';
  }

  function videoRowHtml(v, i, opts) {
    opts = opts || {};
    const site = v.site === 'susihanip' ? 'susihanip' : 'jeongsihanip';
    const badge = site === 'susihanip' ? '水' : '正';
    const subBits = [];
    if (opts.showBrand && v.brandName) subBits.push(v.brandName);
    if (v.publishedLabel) subBits.push(v.publishedLabel);
    subBits.push(durLabel(v.durationSec));
    subBits.push('좋아요 ' + fmt(v.likes));
    const extra = opts.limit && i >= opts.limit ? ' is-extra' : '';
    return '<a class="row' + extra + '" href="' + esc(v.url) + '" target="_blank" rel="noopener" title="' + esc(v.title || v.shortTitle || '') + '">' +
      '<span class="row-badge" data-brand="' + site + '" aria-hidden="true">' + badge + '</span>' +
      '<span class="row-main"><span class="row-title">' + esc(v.title || v.shortTitle || '') + '</span><span class="row-sub">' + esc(subBits.join(' · ')) + '</span></span>' +
      '<span class="row-num">' + esc(fmtCompact(v.views)) + '</span>' +
      '</a>';
  }

  function pageRowHtml(p, i, opts) {
    opts = opts || {};
    const subBits = [];
    if (opts.showBrand && p.brandLabel) subBits.push(p.brandLabel);
    subBits.push(p.path);
    if (p.users !== undefined && p.users !== null) subBits.push(fmt(p.users) + '명');
    const extra = opts.limit && i >= opts.limit ? ' is-extra' : '';
    return '<a class="row row-link' + extra + '" href="' + esc(p.url) + '" target="_blank" rel="noopener" title="' + esc(p.label + ' · 새 탭에서 열기') + '">' +
      '<span class="row-rank">' + (i + 1) + '</span>' +
      '<span class="row-main"><span class="row-title">' + esc(p.label) + '</span><span class="row-sub">' + esc(subBits.join(' · ')) + '</span></span>' +
      '<span class="row-num">' + esc(fmtCompact(p.views)) + '</span>' +
      '</a>';
  }

  function sourceRowsHtml(list) {
    if (!list.length) return '<p class="empty">집계 대기</p>';
    return list.map((t) => {
      const known = t.value !== undefined && t.value !== null;
      const pct = known ? Math.max(0, Math.min(100, t.value)) : null;
      const nm = t.shortName || shortSource(t.name);
      const users = t.users;
      return '<div class="src-row" title="' + esc(t.name) + '">' +
        '<div class="src-top"><span class="src-name">' + esc(nm) +
        (users !== undefined ? ' <small>' + fmt(users) + '명</small>' : '') + '</span>' +
        '<span class="src-pct">' + (pct === null ? '—' : pct + '%') + '</span></div>' +
        '<div class="src-track"><span class="src-fill" style="width:' + (pct === null ? 0 : pct) + '%"></span></div>' +
        '</div>';
    }).join('');
  }

  function listWithMore(rowsHtml, total, limit, moreLabel) {
    if (total <= limit) return '<div class="list">' + rowsHtml + '</div>';
    const rest = total - limit;
    const label = moreLabel(rest);
    return '<div class="list-wrap"><div class="list">' + rowsHtml + '</div>' +
      '<button type="button" class="more-btn" aria-expanded="false" data-label="' + esc(label) + '">' + esc(label) + '</button></div>';
  }

  function accShell(o) {
    return '<details class="acc"' + (o.brand ? ' data-brand="' + o.brand + '"' : '') + (o.kind ? ' data-kind="' + o.kind + '"' : '') + '>' +
      '<summary class="acc-sum">' +
      '<span class="acc-ico" aria-hidden="true">' + (o.icon || '') + '</span>' +
      '<h2 class="acc-title">' + esc(o.title) + (o.tag ? ' <span class="section-tag ' + (o.tagClass || '') + '">' + esc(o.tag) + '</span>' : '') + '</h2>' +
      '<span class="acc-meta" title="' + esc(o.meta) + '">' + esc(o.meta) + '</span>' +
      '<span class="acc-arrow" aria-hidden="true">' + CHEV + '</span>' +
      '</summary>' +
      '<div class="acc-body">' + o.body + '</div>' +
      '</details>';
  }

  function subAcc(title, meta, body) {
    return '<details class="sub-acc">' +
      '<summary class="sub-sum">' +
      '<h3 class="sub-title">' + esc(title) + '</h3>' +
      '<span class="sub-meta" title="' + esc(meta) + '">' + esc(meta) + '</span>' +
      '<span class="acc-arrow sm" aria-hidden="true">' + CHEV + '</span>' +
      '</summary>' +
      '<div class="sub-body">' + body + '</div>' +
      '</details>';
  }

  /* ── 개요 탭 ── */
  function renderOverview() {
    const s = DATA.s, brands = DATA.brands;
    const daily = combinedDaily(brands);
    const vids = allVideos(brands);
    const recent = vids.slice().sort((a, b) => String(a.publishedAt || '').localeCompare(String(b.publishedAt || ''))).slice(-16);
    const period = s.websitePeriodLabel ? ' · GA4 ' + s.websitePeriodLabel : '';
    const subsCap = brands.map((b) => b.name + ' ' + fmt(((b.youtube || {}).subscribers)) + '명').join(' · ');
    CHART_SPECS['ov-visitors'] = { type: 'line', pts: daily.map((d) => ({ label: d.date, v: d.visitors })), label: '일별 웹사이트 방문자 추이' };
    CHART_SPECS['ov-pageviews'] = { type: 'line', pts: daily.map((d) => ({ label: d.date, v: d.pageviews })), label: '일별 페이지뷰 추이' };
    CHART_SPECS['ov-ytbars'] = {
      type: 'bars',
      items: recent.map((v) => ({
        v: v.views || 0, site: v.site, label: (v.brandName || '') + ' ' + (v.shortTitle || v.title || '')
      }))
    };
    CHART_SPECS['ov-subs'] = {
      type: 'subs',
      items: brands.map((b) => ({ name: b.name, v: ((b.youtube || {}).subscribers) || 0, site: brandKeyOf(b) }))
    };
    const cards = [
      {
        tone: 'jeong', label: '총 웹사이트 방문자', value: fmt(s.websiteVisitors), unit: '명',
        cap: '두 사이트 합계' + period, chartKey: 'ov-visitors'
      },
      {
        tone: 'jeong', label: '총 페이지뷰', value: fmt(s.pageviews), unit: '회',
        cap: '두 사이트 합계' + period, chartKey: 'ov-pageviews'
      },
      {
        tone: 'susi', label: '총 유튜브 조회수', value: fmt(s.youtubeViews), unit: '회',
        cap: '영상 ' + fmt(s.videoCount) + '편 · 좋아요 ' + fmt(s.likes) + '개', chartKey: 'ov-ytbars'
      },
      {
        tone: 'susi', label: '총 구독자 수', value: fmt(s.subscribers), unit: '명',
        cap: subsCap, chartKey: 'ov-subs'
      }
    ];
    const rail = $('#kpiRail');
    rail.innerHTML = cards.map(kpiCardHtml).join('');
    const dots = $('#kpiDots');
    dots.innerHTML = cards.map((c, i) =>
      '<button type="button" class="dot' + (i === 0 ? ' is-on' : '') + '" data-dot="' + i + '" aria-label="' + esc(c.label) + ' 카드 보기" aria-pressed="' + (i === 0) + '"></button>'
    ).join('');

    // 인기 콘텐츠 TOP 5
    const topV = vids.slice().sort((a, b) => (b.views || 0) - (a.views || 0)).slice(0, 5);
    $('#ovVideoList').innerHTML = topV.length ? topV.map((v, i) => videoRowHtml(v, i, { showBrand: true })).join('') : '<p class="empty">영상이 없습니다.</p>';

    // 인기 페이지 TOP 5 (같은 라이브 주소로 이어지는 옛/새 경로는 합산)
    const topP = aggregatePages(brands).sort((a, b) => (b.views - a.views) || (b.users - a.users)).slice(0, 5);
    $('#ovPageList').innerHTML = topP.length ? topP.map((p, i) => pageRowHtml(p, i, { showBrand: true })).join('') : '<p class="empty">페이지 데이터가 없습니다.</p>';

    // 유입 경로 (두 사이트 합계 · 방문자 수 기준)
    $('#ovSourceList').innerHTML = sourceRowsHtml(combinedSources(brands));

    initDots();
    requestAnimationFrame(() => refreshCharts($('#panel-overview')));
  }

  /* ── 웹 탭 ── */
  function renderWeb() {
    const s = DATA.s, brands = DATA.brands, data = DATA.data;
    $('#webToolsLabel').textContent = 'GA4 실측' + (s.websitePeriodLabel ? ' · ' + s.websitePeriodLabel : '') + ' · 사이트별 상세';

    const html = brands.map((b) => {
      const site = b.site || {};
      const key = brandKeyOf(b);
      const sample = (data.sample && data.sample[key]) || {};
      const live = Array.isArray(site.daily) && site.daily.length > 0;
      const daily = live ? site.daily : (sample.daily || []);
      const sources = (live ? site.trafficSources : sample.trafficSources) || [];
      const pages = site.topPages || [];
      const unis = site.topUniversities || [];
      const badge = live
        ? '<span class="badge badge-live">GA4 실측</span>'
        : '<span class="badge badge-sample">샘플</span>';

      // 1) 일별 추이 차트
      const last = daily.length ? daily[daily.length - 1] : null;
      const chartMeta = last ? ('최근 ' + last.date + ' · 방문자 ' + fmt(last.visitors) + '명 · 조회 ' + fmt(last.pageviews) + '회') : '집계 대기';
      CHART_SPECS['site-' + key] = { type: 'site', daily: daily, live: live };
      let chartBody = '<div class="chart-holder" data-chart="site-' + key + '"></div>' +
        '<div class="legend"><span><i class="lg-vis"></i>방문자</span><span><i class="lg-pv"></i>페이지뷰</span></div>';
      if (live) {
        chartBody += '<p class="chart-note">' + esc(site.periodLabel || '') + ' · 활성 사용자 ' + fmt(site.visitors) + '명 · 조회수 ' + fmt(site.pageviews) +
          (site.latestDate ? ' · 최근 집계일 ' + esc(site.latestDate) : '') +
          (site.pendingNote ? ' · ' + esc(site.pendingNote) : '') + '</p>';
      }
      const subChart = subAcc('일별 방문자 · 페이지뷰', chartMeta, chartBody);

      // 2) 유입 경로
      let srcMeta, srcBody;
      if (sources.length) {
        const top = sources[0];
        srcMeta = '1위 ' + shortSource(top.name) + ' ' + (top.value == null ? '—' : top.value + '%') + ' · ' + sources.length + '개';
        srcBody = '<div class="src-list">' + sourceRowsHtml(sources) + '</div>';
      } else {
        srcMeta = '집계 대기';
        srcBody = '<p class="empty">유입 경로 집계 대기 중입니다.</p>';
      }
      const subSrc = subAcc('유입 경로', srcMeta, srcBody);

      // 3) 인기 페이지 (한글 페이지 이름 + 작은 경로 + 새 탭 링크) / 인기 대학 클릭
      let subPages;
      if (pages.length) {
        const resolved = pages.map((pg) => Object.assign({}, resolvePage(pg.path, key), { views: pg.views || 0, users: pg.users || 0 }))
          .sort((a, b) => (b.views - a.views) || (b.users - a.users));
        const first = resolved[0];
        const pagesMeta = '총 ' + fmt(pages.length) + '개 · 1위 ' + first.label;
        const rows = resolved.map((p, i) => pageRowHtml(p, i, { limit: 8 })).join('');
        const listHtml = listWithMore(rows, resolved.length, 8, (n) => '남은 페이지 ' + fmt(n) + '개 더 보기');
        const note = site.topUniversitiesNote
          ? '<p class="panel-note">대학 카드 클릭 집계는 ' + esc(site.topUniversitiesNote) + '</p>' : '';
        subPages = subAcc('인기 페이지', pagesMeta, listHtml + note);
      } else if (unis.length) {
        const rows = unis.map((u, i) =>
          '<div class="row row-static"><span class="row-rank">' + (i + 1) + '</span>' +
          '<span class="row-main"><span class="row-title">' + esc(u.name) + '</span><span class="row-sub">대학 카드 클릭</span></span>' +
          '<span class="row-num">' + esc(fmtCompact(u.clicks)) + '</span></div>'
        ).join('');
        subPages = subAcc('인기 대학 클릭 TOP 5', '총 ' + fmt(unis.length) + '곳', '<div class="list">' + rows + '</div>');
      } else {
        subPages = subAcc('인기 대학 클릭 TOP 5', '집계 준비',
          '<p class="panel-note">' + esc(site.topUniversitiesNote || '대학 카드 클릭 이벤트 수집 전입니다.') + '</p>');
      }

      const siteState = site.status === 'pending' ? (site.statusLabel || '') : (site.source || site.statusLabel || '');
      const body = '<div class="site-top">' +
          '<div class="site-info"><b>' + esc(site.title || (b.name + ' 사이트')) + '</b>' +
          '<span>대학 ' + fmt(site.universityCount) + '곳 · ' + esc(siteState) + '</span></div>' +
          '<div class="site-side">' + badge + '<a class="site-open" href="' + esc(site.url || '') + '" target="_blank" rel="noopener">사이트 열기 ↗</a></div>' +
        '</div>' +
        subChart + subSrc + subPages +
        '<p class="yt-note">' + (live
          ? 'GA4 실측값입니다. 방문자는 사이트별 순 활성 사용자, 조회수는 페이지뷰(화면 조회) 기준입니다.'
          : '샘플 데이터 · 실제 집계 아님. GA4 연동 후 실수치로 대체됩니다.') + '</p>';

      const meta = '방문자 ' + fmt(site.visitors) + '명 · 페이지뷰 ' + fmt(site.pageviews) + '회 · 대학 ' + fmt(site.universityCount) + '곳';
      return accShell({
        brand: key, icon: key === 'susihanip' ? '水' : '正',
        title: b.name + ' 사이트', tag: live ? 'GA4 실측' : '샘플', tagClass: live ? 'tag-live' : 'tag-sample',
        meta: meta, body: body
      });
    }).join('');
    $('#webAcc').innerHTML = html;
  }

  /* ── 유튜브 탭 ── */
  function renderYt() {
    const brands = DATA.brands;
    $('#ytToolsLabel').textContent = 'YouTube 공개 데이터 실측 · 영상 ' + fmt(DATA.s.videoCount) + '편 · 채널 ' + brands.length + '곳';

    const html = brands.map((b) => {
      const y = b.youtube || {};
      const key = brandKeyOf(b);
      const subs = y.subscribers === 0 ? '0' : fmt(y.subscribers);
      const vids = (y.videos || []).slice().sort((a, c) => (c.views || 0) - (a.views || 0));
      let vidBlock;
      if (vids.length) {
        const rows = vids.map((v, i) => videoRowHtml(Object.assign({}, v, { site: key, brandName: b.name }), i, { limit: 5 })).join('');
        vidBlock = subAcc('영상별 상세', '조회수순 · ' + vids.length + '편', listWithMore(rows, vids.length, 5, (n) => '남은 영상 ' + fmt(n) + '편 더 보기'));
      } else {
        vidBlock = '<div class="vid-empty"><b>아직 업로드된 영상이 없습니다.</b><br>' + esc(y.nextUp || '') +
          ' 첫 영상이 올라오면 조회수·좋아요가 여기에 자동으로 표시됩니다.</div>';
      }
      const noteBits = ['영상 ' + fmt(y.videoCount || 0) + '편', '조회수 ' + fmt(y.totalViews || 0) + '회'];
      if (y.checkedAt) noteBits.push('확인 ' + String(y.checkedAt).replace('T', ' ').slice(0, 16));
      const body = '<div class="chan-top">' +
          '<span class="chan-logo" data-brand="' + key + '" aria-hidden="true">' + (key === 'susihanip' ? '水' : '正') + '</span>' +
          '<div class="chan-id"><b>' + esc(b.name) + '</b><span>' + esc(b.handle || '') + '</span></div>' +
          '<a class="site-open" href="' + esc(y.url || '') + '" target="_blank" rel="noopener">채널 열기 ↗</a>' +
        '</div>' +
        '<div class="stat-grid">' +
          '<div class="stat"><span>구독자</span><b>' + subs + '</b><small>' + (y.subscribersStatus === 'public_hidden' ? '공개 미표시' : '명') + '</small></div>' +
          '<div class="stat"><span>총 조회수</span><b>' + fmt(y.totalViews) + '</b><small>회</small></div>' +
          '<div class="stat"><span>좋아요</span><b>' + fmt(y.likes) + '</b><small>개</small></div>' +
        '</div>' +
        vidBlock +
        '<p class="yt-note">' + esc(noteBits.join(' · ')) + '</p>';

      const meta = '구독자 ' + fmt(y.subscribers) + '명 · 영상 ' + fmt(y.videoCount) + '편 · 조회수 ' + fmt(y.totalViews) + '회';
      return accShell({
        brand: key, icon: key === 'susihanip' ? '水' : '正',
        title: b.name + ' 유튜브', tag: '실측', tagClass: 'tag-live', meta: meta, body: body
      });
    });

    // 업로드 일정
    const schMetaBits = brands.map((b) => {
      const sc = String((b.youtube || {}).schedule || '').replace(/\s*\(.*?\)\s*/g, ' ').trim() || '일정 미정';
      return String(b.name || '').replace(/한입$/, '') + ' ' + sc;
    });
    let nextStr = '';
    for (let i = 0; i < brands.length; i++) {
      const m = String((brands[i].youtube || {}).nextUp || '').match(/다음 업로드\s*(\d{2}-\d{2}\s+\d{2}:\d{2})/);
      if (m) { nextStr = ' · 다음 ' + m[1]; break; }
    }
    const schBody = '<div class="schedule-grid">' + brands.map((b) => {
      const y = b.youtube || {};
      const key = brandKeyOf(b);
      return '<div class="sch" data-brand="' + key + '"><span class="sch-badge">' + esc(b.name) + '</span>' +
        '<div><b>' + esc(y.schedule || '') + '</b><p>' + esc(y.nextUp || '') + '</p></div></div>';
    }).join('') + '</div>';
    html.push(accShell({
      kind: 'sch', icon: '🗓', title: '업로드 일정', tag: '계획', tagClass: 'tag-plan',
      meta: schMetaBits.join(' · ') + nextStr, body: schBody
    }));

    $('#ytAcc').innerHTML = html.join('');
  }

  /* ── 전체표 탭 ── */
  function renderAll() {
    const s = DATA.s, brands = DATA.brands;
    const allV = allVideos(brands).sort((a, b) => (b.views || 0) - (a.views || 0));
    const rawPages = combinedRawPages(brands);
    const pageCount = rawPages.length;

    $('#allToolsLabel').textContent = '전체 영상 ' + fmt(allV.length) + '편 · 전체 페이지 ' + fmt(pageCount) + '개 항목 · 집계 기준';

    const vRows = allV.map((v, i) => videoRowHtml(v, i, { showBrand: true, limit: 10 })).join('');
    const vAcc = accShell({
      kind: 'vid', icon: '▶', title: '전체 영상 목록', tag: '실측', tagClass: 'tag-live',
      meta: '두 채널 ' + fmt(allV.length) + '편 · 조회수 ' + fmt(s.youtubeViews) + '회',
      body: listWithMore(vRows, allV.length, 10, (n) => '남은 영상 ' + fmt(n) + '편 더 보기')
    });

    const pRows = rawPages.map((p, i) => pageRowHtml(p, i, { showBrand: true, limit: 10 })).join('');
    const counts = brands.map((b) => String(b.name || '').replace(/한입$/, '') + ' ' + fmt(((b.site || {}).topPages || []).length)).join(' · ');
    const pAcc = accShell({
      kind: 'page', icon: '◔', title: '전체 인기 페이지', tag: 'GA4 실측', tagClass: 'tag-live',
      meta: '총 ' + fmt(pageCount) + '개 항목 · ' + counts,
      body: listWithMore(pRows, pageCount, 10, (n) => '남은 페이지 ' + fmt(n) + '개 더 보기')
    });

    $('#allAccDynamic').innerHTML = vAcc + pAcc;
  }

  /* ── 헤더·요약·안내 텍스트 ── */
  function shortUpdated(label) {
    const m = String(label || '').match(/(\d{4})-(\d{2})-(\d{2})[ T](\d{2}:\d{2})/);
    return m ? (m[2] + '-' + m[3] + ' ' + m[4] + ' 갱신') : String(label || '—');
  }

  function render(data) {
    const s = data.summary || {};
    const brands = [data.jeongsihanip, data.susihanip].filter(Boolean);
    DATA = { data, s, brands };

    const updLabel = data.updatedAtLabel || data.updatedAt || '—';
    $('#updatedAt').textContent = '업데이트 ' + updLabel;
    $('#updatedAtShort').textContent = shortUpdated(updLabel);

    const infoMeta = $('#infoMeta');
    if (infoMeta) {
      const bits = ['기준 ' + updLabel];
      if (s.websitePeriodLabel) bits.push('GA4 ' + s.websitePeriodLabel);
      infoMeta.textContent = bits.join(' · ');
      infoMeta.title = bits.join(' · ');
    }

    const noteParts = [];
    if (s.youtubeNote) noteParts.push('유튜브 — ' + s.youtubeNote);
    if (s.websiteNote) noteParts.push('웹사이트 — ' + s.websiteNote);
    $('#statusNote').textContent = noteParts.join('  ·  ');

    if (data.source) {
      $('#footSource').textContent =
        '유튜브: ' + data.source.youtube + ' · 최종 확인 ' + (data.updatedAtLabel || '') +
        ' / 웹사이트: ' + data.source.website;
    }

    renderOverview();
    renderWeb();
    renderYt();
    renderAll();
    refreshCharts($('#panel-overview'));
  }

  /* ── KPI 가로 스와이프 점 인디케이터 ── */
  function initDots() {
    const rail = $('#kpiRail');
    if (!rail) return;
    const dots = $$('#kpiDots .dot');
    let raf = false;
    const sync = () => {
      raf = false;
      const cards = $$('.kpi-card', rail);
      if (!cards.length) return;
      let best = 0, bd = Infinity;
      const center = rail.scrollLeft + rail.clientWidth / 2;
      cards.forEach((c, i) => {
        const cc = c.offsetLeft + c.offsetWidth / 2;
        const dist = Math.abs(cc - center);
        if (dist < bd) { bd = dist; best = i; }
      });
      dots.forEach((d, i) => {
        const on = i === best;
        d.classList.toggle('is-on', on);
        d.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    };
    rail.addEventListener('scroll', () => {
      if (!raf) { raf = true; requestAnimationFrame(sync); }
    }, { passive: true });
    window.addEventListener('resize', () => {
      if (!raf) { raf = true; requestAnimationFrame(sync); }
    });
    dots.forEach((d) => {
      d.addEventListener('click', () => {
        const i = Number(d.dataset.dot);
        const c = $$('.kpi-card', rail)[i];
        if (!c) return;
        rail.scrollTo({ left: c.offsetLeft - (rail.clientWidth - c.offsetWidth) / 2, behavior: 'smooth' });
      });
    });
    sync();
  }

  /* ── 탭 전환 ── */
  const TAB_PANELS = { overview: 'panel-overview', web: 'panel-web', yt: 'panel-yt', all: 'panel-all' };
  function activateTab(name, opts) {
    opts = opts || {};
    if (!TAB_PANELS[name]) name = 'overview';
    $$('.tab').forEach((t) => {
      const on = t.dataset.tab === name;
      t.classList.toggle('is-on', on);
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.tabIndex = on ? 0 : -1;
    });
    $$('.panel').forEach((p) => { p.hidden = p.dataset.panel !== name; });
    try { history.replaceState(null, '', '#' + name); } catch (e) { /* ignore */ }
    requestAnimationFrame(() => { refreshCharts($('#panel-' + name)); });
    if (opts.scroll) {
      const bar = $('.tabs');
      if (bar) {
        const y = bar.getBoundingClientRect().top + window.scrollY - 4;
        window.scrollTo({ top: Math.max(0, y), behavior: opts.instant ? 'auto' : 'smooth' });
      }
    }
  }

  function initTabs() {
    const tabs = $$('.tab');
    tabs.forEach((t) => {
      t.addEventListener('click', () => activateTab(t.dataset.tab));
      t.addEventListener('keydown', (ev) => {
        if (['ArrowRight', 'ArrowLeft', 'Home', 'End'].indexOf(ev.key) === -1) return;
        ev.preventDefault();
        const i = tabs.indexOf(t);
        let ni = i;
        if (ev.key === 'ArrowRight') ni = (i + 1) % tabs.length;
        else if (ev.key === 'ArrowLeft') ni = (i - 1 + tabs.length) % tabs.length;
        else if (ev.key === 'Home') ni = 0;
        else ni = tabs.length - 1;
        tabs[ni].focus();
        activateTab(tabs[ni].dataset.tab);
      });
    });
    function fromHash() {
      const h = String(location.hash || '').replace(/^#\/?/, '');
      if (TAB_PANELS[h] && h !== 'overview') activateTab(h, { scroll: false });
    }
    window.addEventListener('hashchange', fromHash);
    fromHash();
  }

  /* ── 공통 클릭 처리: 더 보기 · 모두 펼치기/접기 · 탭 이동 ── */
  function bindCharts() {
    // <details> toggle 이벤트는 버블하지 않으므로 capture로 받는다
    document.addEventListener('toggle', (ev) => {
      const d = ev.target;
      if (d && d.tagName === 'DETAILS' && d.open) refreshCharts(d);
    }, true);
    let rt = null;
    window.addEventListener('resize', () => {
      clearTimeout(rt);
      rt = setTimeout(() => refreshCharts(document), 160);
    });
  }

  function bindClicks() {
    document.addEventListener('click', (ev) => {
      const t = ev.target;
      if (!t || !t.closest) return;

      const go = t.closest('[data-gototab]');
      if (go) {
        activateTab(go.dataset.gototab, { scroll: true });
        return;
      }

      const more = t.closest('.more-btn');
      if (more) {
        const wrap = more.closest('.list-wrap');
        const list = wrap && wrap.querySelector('.list');
        if (!list) return;
        const expanded = list.classList.toggle('is-expanded');
        more.setAttribute('aria-expanded', expanded ? 'true' : 'false');
        more.textContent = expanded ? '접기' : (more.dataset.label || '더 보기');
        return;
      }

      const openBtn = t.closest('[data-open-all]');
      const closeBtn = t.closest('[data-close-all]');
      if (openBtn || closeBtn) {
        const panel = (openBtn || closeBtn).closest('.panel');
        if (!panel) return;
        const open = !!openBtn;
        $$('details', panel).forEach((d) => { d.open = open; });
        $$('.more-btn', panel).forEach((b) => {
          const isExp = b.getAttribute('aria-expanded') === 'true';
          if (open !== isExp) b.click();
        });
      }
    });
  }

  /* ── 시작 ── */
  async function boot() {
    try {
      const res = await fetch('data/stats.json', { cache: 'no-store' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      render(data);
    } catch (err) {
      const msg = '통계 데이터(data/stats.json)를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요. (' + err.message + ')';
      const le = $('#loadError');
      if (le) { le.textContent = msg; le.hidden = false; }
      const sn = $('#statusNote');
      if (sn) sn.textContent = msg;
      const im = $('#infoMeta');
      if (im) im.textContent = '불러오기 실패';
    }
  }

  initTabs();
  bindClicks();
  bindCharts();
  boot();
})();
