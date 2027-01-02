// 입시한입 약칭 검색
// 사용법:
//   const { searchUniversities, suggestQuery } = require('./search.js'); // Node
//   // 브라우저에서는 <script src="search.js"></script> 후 window.IpsihanipSearch 사용
//
// 데이터 형태 (유연하게 지원):
//   { name: '건국대학교', departments: ['수의예과', { name: '의예과' }] }
//   { university: '서울대학교', majors: ['컴퓨터공학부'] }
//   { title: '연세대학교', units: [...] } 등 name/university/title 중 하나,
//   departments/majors/units/programs 중 하나면 됩니다. 문자열 배열도 됩니다.

(function (global) {
  'use strict';

  // ---------- 약칭 사전 ----------
  // 키: 정규화된 정식 명칭(공백 제거), 값: 별칭 목록
  var UNIVERSITY_ALIASES = {
    '서울대학교': ['서울대', 'snu', 'seoulnationaluniversity'],
    '연세대학교': ['연대', '연세대', 'yonsei'],
    '고려대학교': ['고대', '고려대', 'koreauniversity', 'ku'],
    '성균관대학교': ['성대', '성균관대', 'skku'],
    '한양대학교': ['한양대', 'hanyang'],
    '서강대학교': ['서강대', 'sogang'],
    '중앙대학교': ['중앙대', '중대', 'cau'],
    '경희대학교': ['경희대', 'khu'],
    '한국외국어대학교': ['외대', '한국외대', 'hufs'],
    '서울시립대학교': ['시립대', '서울시립대', 'uos'],
    '건국대학교': ['건대', '건국대', 'konkuk'],
    '동국대학교': ['동대', '동국대', 'dongguk'],
    '홍익대학교': ['홍대', '홍익대', 'hongik'],
    '국민대학교': ['국민대', 'kookmin'],
    '숭실대학교': ['숭실대', 'soongsil'],
    '세종대학교': ['세종대', 'sejong'],
    '단국대학교': ['단대', '단국대', 'dankook'],
    '인하대학교': ['인하대', 'inha'],
    '아주대학교': ['아주대', 'ajou'],
    '가톨릭대학교': ['가대', '가톨릭대', 'catholic'],
    '이화여자대학교': ['이대', '이화여대', 'ewha'],
    '숙명여자대학교': ['숙대', '숙명여대', 'sookmyung'],
    '성신여자대학교': ['성신여대', 'sungshin'],
    '덕성여자대학교': ['덕성여대'],
    '동덕여자대학교': ['동덕여대'],
    '서울여자대학교': ['서울여대', 'swu'],
    '부산대학교': ['부산대', 'pnu'],
    '경북대학교': ['경북대', 'knu'],
    '전남대학교': ['전남대', 'jnu'],
    '전북대학교': ['전북대', 'jbnu'],
    '충남대학교': ['충남대', 'cnu'],
    '충북대학교': ['충북대', 'cbnu'],
    '강원대학교': ['강원대', 'kangwon'],
    '제주대학교': ['제주대', 'jeju'],
    '경상국립대학교': ['경상대', '경상국립대', 'gnu'],
    '부경대학교': ['부경대', 'pknu'],
    '한국과학기술원': ['카이스트', 'kaist'],
    '포항공과대학교': ['포스텍', 'postech'],
    '울산과학기술원': ['유니스트', 'unist'],
    '광주과학기술원': ['지스트', 'gist'],
    '대구경북과학기술원': ['디지스트', 'dgist'],
    '한국에너지공과대학교': ['켄텍', '한국에너지공대', 'kentech'],
    '서울과학기술대학교': ['과기대', '서울과기대', 'seoultech'],
    '한국기술교육대학교': ['한기대', 'koreatech'],
    '한국항공대학교': ['항공대', 'kau'],
    '한양대학교erica': ['한양대에리카', '에리카', 'erica'],
    '건국대학교글로컬캠퍼스': ['건대글로컬', '건국대글로컬'],
    '연세대학교미래캠퍼스': ['연대미래', '연세대미래'],
    '고려대학교세종캠퍼스': ['고대세종', '고려대세종'],
    '단국대학교천안캠퍼스': ['단대천안', '단국대천안'],
    '동국대학교wise캠퍼스': ['동대와이즈', '동국대wise'],
    '홍익대학교세종캠퍼스': ['홍대세종', '홍익대세종'],
    '가천대학교': ['가천대', 'gachon'],
    '명지대학교': ['명지대', 'myongji'],
    '상명대학교': ['상명대', 'sangmyung'],
    '수원대학교': ['수원대'],
    '용인대학교': ['용인대'],
    '경기대학교': ['경기대'],
    '인천대학교': ['인천대', 'inu'],
    '가톨릭관동대학교': ['관동대', '가톨릭관동대'],
    '을지대학교': ['을지대'],
    '순천향대학교': ['순천향대'],
    '한림대학교': ['한림대'],
    '연세대학교원주의과대학': ['연대원주', '원주의대'],
    '차의과학대학교': ['차의과대', '차대'],
    '고신대학교': ['고신대'],
    '동아대학교': ['동아대'],
    '동의대학교': ['동의대'],
    '영남대학교': ['영남대'],
    '계명대학교': ['계명대'],
    '대구가톨릭대학교': ['대구가톨릭대'],
    '원광대학교': ['원광대'],
    '조선대학교': ['조선대'],
    '호남대학교': ['호남대'],
    '목포대학교': ['목포대'],
    '순천대학교': ['순천대'],
    '군산대학교': ['군산대'],
    '공주대학교': ['공주대'],
    '한밭대학교': ['한밭대'],
    '금오공과대학교': ['금오공대'],
    '창원대학교': ['창원대'],
    '한국해양대학교': ['해양대', '한국해양대'],
    '한국교통대학교': ['교통대', '한국교통대'],
    '안동대학교': ['안동대'],
    '강릉원주대학교': ['강릉원주대'],
    '상지대학교': ['상지대'],
    '서원대학교': ['서원대'],
    '청주대학교': ['청주대'],
    '배재대학교': ['배재대'],
    '목원대학교': ['목원대'],
    '우송대학교': ['우송대'],
    '한남대학교': ['한남대'],
    '건양대학교': ['건양대'],
    '남서울대학교': ['남서울대'],
    '백석대학교': ['백석대'],
    '호서대학교': ['호서대'],
    '선문대학교': ['선문대'],
    '나사렛대학교': ['나사렛대'],
    '서울교육대학교': ['서울교대'],
    '부산교육대학교': ['부산교대'],
    '대구교육대학교': ['대구교대'],
    '광주교육대학교': ['광주교대'],
    '전주교육대학교': ['전주교대'],
    '춘천교육대학교': ['춘천교대'],
    '청주교육대학교': ['청주교대'],
    '공주교육대학교': ['공주교대'],
    '진주교육대학교': ['진주교대'],
    '한국교원대학교': ['교원대', '한국교원대'],
    '경찰대학교': ['경찰대'],
    '육군사관학교': ['육사'],
    '해군사관학교': ['해사'],
    '공군사관학교': ['공사'],
    '국군간호사관학교': ['국간사'],
    '한국전통문화대학교': ['전통문화대'],
    '한국예술종합학교': ['한예종'],
    };

  // 학과/계열 별칭: 검색 토큰이 왼쪽이면 오른쪽 키워드들도 매칭 대상으로 확장
  var DEPARTMENT_ALIASES = {
    // '의예'는 의예과·의예학부·의학과만 — 수의예과/치의예과/한의예과는 별도 학과다
    '의예': ['의예과', '의예학부', '의학과', '의학부', '의과대학'],
    '의대': ['의예과', '의예학부', '의학과', '의학부', '의과대학'],
    '수의예': ['수의예과', '수의학과', '수의과대학'],
    '수의대': ['수의예과', '수의학과', '수의과대학'],
    '치의예': ['치의예과', '치의학과', '치과대학'],
    '치대': ['치의예과', '치의학과', '치과대학'],
    '한의예': ['한의예과', '한의학과', '한의과대학'],
    '한의대': ['한의예과', '한의학과', '한의과대학'],
    '약대': ['약학과', '약학대학', '제약학과'],
    '간호': ['간호학과', '간호대학'],
    '컴공': ['컴퓨터공학과', '컴퓨터공학부', '컴퓨터학과', '소프트웨어학과', '컴퓨터과학과'],
    '컴퓨터': ['컴퓨터공학과', '컴퓨터공학부', '컴퓨터학과', '소프트웨어학과'],
    '소프트웨어': ['소프트웨어학과', '소프트웨어학부', '컴퓨터공학과'],
    '인공지능': ['인공지능학과', '인공지능학부', 'ai학과'],
    'ai': ['인공지능학과', '인공지능학부'],
    '전자': ['전자공학과', '전자공학부', '전기전자공학과'],
    '전기': ['전기공학과', '전기전자공학과'],
    '기계': ['기계공학과', '기계공학부'],
    '화학공학': ['화학공학과', '화공생명공학과'],
    '화공': ['화학공학과', '화공생명공학과'],
    '신소재': ['신소재공학과', '재료공학과'],
    '건축': ['건축학과', '건축공학과', '건축학부'],
    '토목': ['토목공학과', '건설환경공학과'],
    '산업공학': ['산업공학과', '산업경영공학과'],
    '경영': ['경영학과', '경영학부', '경영대학'],
    '경제': ['경제학과', '경제학부'],
    '심리': ['심리학과', '심리학부'],
    '국문': ['국어국문학과', '국문학'],
    '영문': ['영어영문학과', '영문학'],
    '중문': ['중어중문학과', '중국어학과'],
    '일문': ['일어일문학과', '일본어학과'],
    '사범': ['교육학과', '사범대학'],
    '교대': ['초등교육과', '교육대학교'],
    '초등교육': ['초등교육과'],
    '유아교육': ['유아교육과'],
    '특수교육': ['특수교육과'],
    '체육': ['체육학과', '체육교육과', '스포츠학과'],
    '음악': ['음악학과', '음악대학', '성악과', '피아노과'],
    '미술': ['미술학과', '회화과', '조형학과'],
    '디자인': ['디자인학과', '디자인학부', '시각디자인학과', '산업디자인학과'],
    '미디어': ['미디어학과', '미디어학부', '언론정보학과', '신문방송학과'],
    '광고': ['광고홍보학과', '광고학과'],
    '정치외교': ['정치외교학과', '정치학과'],
    '행정': ['행정학과'],
    '사회복지': ['사회복지학과'],
    '식품': ['식품공학과', '식품영양학과'],
    '생명': ['생명과학과', '생명공학과', '생명과학부'],
    '바이오': ['바이오학과', '생명공학과', '바이오공학과'],
    '환경': ['환경공학과', '환경학과'],
    '에너지': ['에너지공학과', '에너지학과'],
    '반도체': ['반도체학과', '반도체공학과', '반도체시스템공학과'],
    '로봇': ['로봇학과', '로봇공학과'],
    '항공': ['항공우주공학과', '항공학과'],
    '자동차': ['자동차공학과', '미래자동차학과'],
    '물리치료': ['물리치료학과'],
    '작업치료': ['작업치료학과'],
    '임상병리': ['임상병리학과'],
    '방사선': ['방사선학과'],
    '치위생': ['치위생학과'],
    '응급구조': ['응급구조학과'],
    '보건': ['보건학과', '보건행정학과']
  };

  // 학과명 정밀 매칭 등급(2026-12-30): '의예' 검색에서 의예과 > 의예학부 > 의학과 > 수의예과 순으로
  // 가중치를 주고, 식물의학과·스포츠의학과·치의예과·한의예과 같은 부분일치 오인은 제외한다.
  // 이름이 패턴과 같거나 패턴으로 시작할 때만 매칭(부분일치 금지).
  var DEPT_TIERS = {
    '의예': [
      ['의예과', 85], ['의예학부', 82],
      ['의학과', 74], ['의학부', 74], ['의과대학', 70],
      ['수의예과', 55], ['수의학과', 52]
    ]
  };
  // 같은 그룹으로 묶어 정밀 매칭할 토큰
  var DEPT_TIER_TOKENS = {
    '의예': '의예', '의대': '의예', '의예과': '의예', '의예학부': '의예'
  };

  function tierForToken(t) {
    return DEPT_TIER_TOKENS[normalize(t)] || null;
  }

  function tierScore(group, deptName) {
    var list = DEPT_TIERS[group];
    if (!list) return 0;
    var nd = normalize(deptName), best = 0;
    for (var i = 0; i < list.length; i++) {
      var pat = list[i][0], base = list[i][1], s = 0;
      if (nd === pat) s = base;
      else if (nd.indexOf(pat) === 0) s = base - 3; // '의예과(자연계열)' 같은 표기
      if (s > best) best = s;
    }
    return best;
  }

  // ---------- 정규화 ----------
  function normalize(str) {
    return String(str == null ? '' : str)
      .toLowerCase()
      .replace(/[\s\-_·.,()\[\]{}'"/\\]/g, '');
  }

  function tokenize(query) {
    return String(query == null ? '' : query)
      .trim()
      .toLowerCase()
      .split(/\s+/)
      .map(normalize)
      .filter(Boolean);
  }

  // 대학명에서 자동 별칭 생성: '건국대학교' -> '건국대', '서울여자대학교' -> '서울여대' 등
  function autoUniversityAliases(name) {
    var n = normalize(name);
    var out = [];
    if (n.endsWith('대학교')) out.push(n.slice(0, -3) + '대');
    if (n.endsWith('여자대학교')) out.push(n.slice(0, -5) + '여대');
    if (n.endsWith('교육대학교')) out.push(n.slice(0, -5) + '교대');
    if (n.endsWith('과학기술원')) out.push(n.slice(0, -5));
    if (n.endsWith('대학교')) out.push(n.slice(0, -3)); // '건국'만 쳐도 검색
    // 캠퍼스 포함 명칭: '건국대학교글로컬캠퍼스' -> '건국대', '건국'
    var m = n.match(/^(.+?)대학교/);
    if (m && !n.endsWith('대학교')) {
      out.push(m[1] + '대');
      out.push(m[1]);
    }
    return out;
  }

  function universityAliases(name) {
    var n = normalize(name);
    var set = {};
    [n].concat(autoUniversityAliases(name)).concat(UNIVERSITY_ALIASES[n] || [])
      .forEach(function (a) { set[normalize(a)] = true; });
    // 캠퍼스 변형은 본교 별칭 상속: '건국대학교글로컬캠퍼스'도 '건대'로 검색
    Object.keys(UNIVERSITY_ALIASES).forEach(function (key) {
      if (key !== n && n.indexOf(key) === 0) {
        UNIVERSITY_ALIASES[key].forEach(function (a) { set[normalize(a)] = true; });
      }
    });
    return Object.keys(set);
  }

  // 토큰 확장: '의예' -> ['의예','의예과','의학과',...]
  function expandToken(token) {
    var t = normalize(token);
    var set = {};
    set[t] = true;
    (DEPARTMENT_ALIASES[t] || []).forEach(function (a) { set[normalize(a)] = true; });
    // 역방향: '의예과'를 쳐도 '의예' 별칭 그룹과 연결
    Object.keys(DEPARTMENT_ALIASES).forEach(function (key) {
      if (DEPARTMENT_ALIASES[key].some(function (a) { return normalize(a) === t; })) {
        set[normalize(key)] = true;
      }
    });
    return Object.keys(set);
  }

  // ---------- 데이터 접근 ----------
  function itemName(item) {
    if (typeof item === 'string') return item;
    return item.name || item.university || item.title || item.school || '';
  }
  function itemDepartments(item) {
    if (typeof item === 'string') return [];
    var list = item.departments || item.majors || item.units || item.programs || item.depts || [];
    return list.map(function (d) {
      return typeof d === 'string' ? d : (d.name || d.title || d.major || '');
    }).filter(Boolean);
  }

  // ---------- 점수 계산 ----------
  // 토큰 하나가 대학/학과 중 어디에, 얼마나 정확히 맞는지
  function tokenScore(token, uniName, uniAliases, deptNames) {
    var variants = expandToken(token);
    var nu = normalize(uniName);
    var best = 0;
    var matchedDept = null;
    var tierGroup = tierForToken(token);

    variants.forEach(function (v) {
      if (nu === v) best = Math.max(best, 100);
      else if (uniAliases.indexOf(v) !== -1) best = Math.max(best, 90);
      else if (nu.indexOf(v) === 0) best = Math.max(best, 70);
      else if (nu.indexOf(v) !== -1) best = Math.max(best, 50);
    });

    deptNames.forEach(function (d) {
      var nd = normalize(d), s = 0;
      if (tierGroup) {
        // 의예·의대: 학과명 정밀 등급(의예과 > 의예학부 > 의학과 > 수의예과), 부분일치 오인 제외
        s = tierScore(tierGroup, d);
      } else {
        variants.forEach(function (v) {
          var x = 0;
          if (nd === v) x = 85;
          else if (nd.indexOf(v) === 0) x = 65;
          else if (nd.indexOf(v) !== -1) x = 45;
          if (x > s) s = x;
        });
      }
      if (s > best) { best = s; matchedDept = d; }
      else if (s > 0 && !matchedDept) matchedDept = d;
    });

    return { score: best, department: matchedDept };
  }

  /**
   * 약칭 검색 실행
   * @param {Array} items 대학 목록
   * @param {string} query 검색어 (예: '건대 의예')
   * @returns {Array<{item, score, matchedDepartments}>} 점수 내림차순.
   *          빈 검색어면 전체를 원래 순서로 반환.
   *          모든 토큰이 맞아야 결과에 포함(AND 검색).
   */
  function searchUniversities(items, query) {
    var tokens = tokenize(query);
    if (!tokens.length) {
      return items.map(function (item) {
        return { item: item, score: 0, matchedDepartments: [] };
      });
    }
    // 공백 없이 붙여 쓴 경우도 처리: '건대의예' -> 토큰 분리 실패 시 전체를 한 토큰으로
    var results = [];
    items.forEach(function (item) {
      var name = itemName(item);
      var aliases = universityAliases(name);
      var depts = itemDepartments(item);
      var total = 0;
      var matched = {};
      var ok = true;

      for (var i = 0; i < tokens.length; i++) {
        var r = tokenScore(tokens[i], name, aliases, depts);
        if (r.score === 0) { ok = false; break; }
        total += r.score;
        if (r.department) matched[r.department] = true;
      }
      if (ok) {
        results.push({
          item: item,
          score: total,
          matchedDepartments: Object.keys(matched)
        });
      }
    });

    results.sort(function (a, b) {
      return b.score - a.score ||
        itemName(a.item).localeCompare(itemName(b.item), 'ko');
    });
    return results;
  }

  // ---------- 오타 제안 ----------
  function editDistance(a, b) {
    var m = a.length, n = b.length;
    if (Math.abs(m - n) > 2) return 99;
    var dp = [];
    for (var i = 0; i <= m; i++) { dp[i] = [i]; }
    for (var j = 0; j <= n; j++) dp[0][j] = j;
    for (i = 1; i <= m; i++) {
      for (j = 1; j <= n; j++) {
        dp[i][j] = Math.min(
          dp[i - 1][j] + 1,
          dp[i][j - 1] + 1,
          dp[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)
        );
      }
    }
    return dp[m][n];
  }

  /**
   * 결과 0건일 때 '혹시 이걸 찾으셨나요?' 제안
   * @returns {string|null} 제안 검색어
   */
  function suggestQuery(items, query) {
    var tokens = tokenize(query);
    if (!tokens.length) return null;
    var candidates = [];
    items.forEach(function (item) {
      var name = itemName(item);
      candidates.push(name);
      universityAliases(name).forEach(function (a) { candidates.push(a); });
      itemDepartments(item).forEach(function (d) { candidates.push(d); });
    });
    var best = null, bestDist = 3;
    tokens.forEach(function (t) {
      candidates.forEach(function (c) {
        var d = editDistance(t, normalize(c));
        if (d > 0 && d < bestDist) { bestDist = d; best = c; }
      });
    });
    return best;
  }

  // 학과 목록 필터용: 정밀 등급 토큰이면 그 점수(0이면 불일치), 아니면 null(호출부가 기존 부분일치 사용)
  function deptTierScore(token, deptName) {
    var g = tierForToken(token);
    if (!g) return null;
    return tierScore(g, deptName);
  }

  var api = {
    searchUniversities: searchUniversities,
    suggestQuery: suggestQuery,
    normalize: normalize,
    deptTierScore: deptTierScore,
    UNIVERSITY_ALIASES: UNIVERSITY_ALIASES,
    DEPARTMENT_ALIASES: DEPARTMENT_ALIASES,
    DEPT_TIERS: DEPT_TIERS
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  global.IpsihanipSearch = api;
})(typeof window !== 'undefined' ? window : globalThis);
