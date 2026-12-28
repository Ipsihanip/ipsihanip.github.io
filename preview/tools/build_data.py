#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
입시한입 디자인 미리보기(preview/)용 실제 데이터 스냅샷 생성기.

운영 사이트 데이터를 읽기만 해서 preview/assets/data.js 로 저장한다. 운영 파일은 건드리지 않는다.
실행:  cd work/ipsihanip-web && python3 preview/tools/build_data.py
"""
import json
import os
import re
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "preview", "assets", "data.js")

# 대표 15개 대학 (미리보기 카드/칩 샘플) — 모든 시안이 같은 순서를 공유한다.
CORE = [
    ("konkuk", "건국대"),
    ("snu", "서울대"),
    ("yonsei", "연세대"),
    ("korea", "고려대"),
    ("skku", "성균관대"),
    ("hanyang", "한양대"),
    ("cau", "중앙대"),
    ("khu", "경희대"),
    ("sogang", "서강대"),
    ("ewha", "이화여대"),
    ("hufs", "한국외대"),
    ("uos", "서울시립대"),
    ("sookmyung", "숙명여대"),
    ("kookmin", "국민대"),
    ("ssu", "숭실대"),
]
CORE_IDS = [c[0] for c in CORE]
SHORT = dict(CORE)

DIVISION_LABEL = {
    "general": "일반대학원",
    "professional": "전문대학원",
    "special": "특수대학원",
}

DATE_RE = re.compile(r"(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.?")


def read_json(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def parse_schedule(text):
    """'2027. 1. 5.(화) ~ 1. 7.(목) 17:00' → 시작/마감 텍스트와 ISO 날짜."""
    s = (text or "").strip()
    if not s:
        return {"full": "", "startText": "", "endText": "", "startDate": None, "endDate": None}
    parts = re.split(r"\s*~\s*", s, maxsplit=1)
    start_text = parts[0].strip() if parts else s
    end_text = parts[1].strip() if len(parts) > 1 else ""
    m1 = DATE_RE.search(start_text)
    start_date = None
    end_date = None
    if m1:
        y, mo, d = int(m1.group(1)), int(m1.group(2)), int(m1.group(3))
        start_date = "%04d-%02d-%02d" % (y, mo, d)
        m2 = DATE_RE.search(end_text)
        if m2:
            y2 = int(m2.group(1)) if m2.group(1) else y
            end_date = "%04d-%02d-%02d" % (y2, int(m2.group(2)), int(m2.group(3)))
        else:
            # '~ 1. 7.(목) 17:00' 처럼 연도가 생략된 마감일
            m3 = re.search(r"(\d{1,2})\.\s*(\d{1,2})\.?", end_text)
            if m3:
                end_date = "%04d-%02d-%02d" % (y, int(m3.group(1)), int(m3.group(2)))
    return {
        "full": s,
        "startText": start_text,
        "endText": end_text,
        "startDate": start_date,
        "endDate": end_date,
    }


def num(v):
    """88.0 → 88, 96.6 → 96.6"""
    if v is None:
        return None
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v


def trim_quota(text, limit=70):
    s = (text or "").strip()
    if len(s) <= limit:
        return s
    return s[: limit - 1].rstrip() + "…"


def main():
    jeongsi = read_json("jeongsi/data/universities.json")
    susi = read_json("susi/data/universities.json")
    jcuts = read_json("jeongsi/data/cutoffs.json")
    scuts = read_json("susi/data/cutoffs.json")
    transfer = read_json("transfer/data/transfer.json")
    grad = read_json("graduate/data/grad.json")

    jmap = {u["id"]: u for u in jeongsi["universities"]}
    smap = {u["id"]: u for u in susi["universities"]}
    jcmap = jcuts["universities"]
    scmap = scuts["universities"]
    tmap = {u["id"]: u for u in transfer["universities"]}
    gmap = {u["id"]: u for u in grad["universities"]}

    jeongsi_items = []
    susi_items = []
    for uid in CORE_IDS:
        u = jmap[uid]
        sch = parse_schedule(u.get("schedule"))
        c = jcmap.get(uid, {}).get("pct70")
        pct = None
        if c:
            pct = {k: num(c.get(k)) for k in ("min", "max", "median", "p20", "p80", "n")}
        campus = (u.get("campus") or "").strip()
        title = (u["name"] + " " + campus).strip()
        jeongsi_items.append({
            "id": "jeongsi:" + uid,
            "uid": uid,
            "cat": "jeongsi",
            "catLabel": "정시",
            "name": u["name"],
            "short": SHORT[uid],
            "campus": campus,
            "title": title,
            "tags": u.get("group") or [],
            "quota": u.get("quota") or "",
            "quotaShort": trim_quota(u.get("quota"), 60),
            "summary": u.get("summary") or "",
            "region": u.get("region") or "",
            "schedule": sch,
            "pct": pct,
            "search": " ".join([u["name"], campus, SHORT[uid], " ".join(u.get("group") or []), u.get("quota") or "", u.get("summary") or "", u.get("region") or "", "정시"]),
        })

        s = smap[uid]
        ssch = parse_schedule(s.get("schedule"))
        sc = scmap.get(uid) or {}
        cut = {
            "gyogwa": sc.get("gyogwa"),
            "jonghap": sc.get("jonghap"),
            "suneung_choejeo": sc.get("suneung_choejeo"),
            "gyogwa_note": sc.get("gyogwa_note"),
            "jonghap_note": sc.get("jonghap_note"),
            "note": sc.get("note"),
        }
        for k in ("gyogwa", "jonghap"):
            if cut[k]:
                cut[k] = {kk: num(vv) for kk, vv in cut[k].items()}
        scampus = (s.get("campus") or "").strip()
        susi_items.append({
            "id": "susi:" + uid,
            "uid": uid,
            "cat": "susi",
            "catLabel": "수시",
            "name": s["name"],
            "short": SHORT[uid],
            "campus": scampus,
            "title": (s["name"] + " " + scampus).strip(),
            "tags": s.get("types") or [],
            "quota": s.get("quota") or "",
            "quotaShort": trim_quota(s.get("quota"), 60),
            "summary": s.get("summary") or "",
            "region": s.get("region") or "",
            "schedule": ssch,
            "susiCut": cut,
            "search": " ".join([s["name"], scampus, SHORT[uid], " ".join(s.get("types") or []), s.get("quota") or "", s.get("summary") or "", s.get("keywords") or "", s.get("region") or "", "수시"]),
        })

    transfer_items = []
    for uid, u in tmap.items():
        sch = parse_schedule((u.get("schedule") or {}).get("application"))
        q = u.get("quota") or {}
        gen, bac, oth = q.get("general"), q.get("bachelor"), q.get("other")
        qparts = []
        if gen is not None:
            qparts.append("일반편입 %s명" % format(gen, ","))
        else:
            qparts.append("일반편입 미시행")
        if bac is not None:
            qparts.append("학사편입 %s명" % format(bac, ","))
        quota_short = " · ".join(qparts)
        if oth and oth not in ("-", "없음"):
            quota_short += " · " + trim_quota(str(oth), 24)
        tags = []
        if u.get("region"):
            tags.append(u["region"])
        if gen is not None:
            tags.append("일반편입")
        if bac is not None:
            tags.append("학사편입")
        campus = (u.get("campus") or "").strip()
        metric = None
        if gen is not None:
            metric = {"value": gen, "unit": "명", "label": "일반편입 모집인원"}
        elif bac is not None:
            metric = {"value": bac, "unit": "명", "label": "학사편입 모집인원"}
        transfer_items.append({
            "id": "transfer:" + uid,
            "uid": uid,
            "cat": "transfer",
            "catLabel": "편입",
            "name": u["name"],
            "short": SHORT.get(uid, u["name"].replace("대학교", "대")),
            "campus": campus,
            "title": (u["name"] + " " + campus).strip(),
            "tags": tags[:3],
            "quota": quota_short + (" — " + str(q.get("note")) if q.get("note") else ""),
            "quotaShort": quota_short,
            "summary": str(q.get("note") or (u.get("eligibility") or {}).get("general") or ""),
            "region": u.get("region") or "",
            "schedule": sch,
            "metric": metric,
            "search": " ".join([u["name"], campus, u.get("region") or "", quota_short, str(q.get("note") or ""), str((u.get("eligibility") or {}).get("general") or ""), "편입"]),
        })

    grad_items = []
    for uid, u in gmap.items():
        sch = parse_schedule((u.get("schedule") or {}).get("application"))
        div_raw = u.get("division") or ""
        divs = [d for d in re.split(r"[+\s,]+", div_raw) if d]
        div_label = "·".join(DIVISION_LABEL.get(d, d) for d in divs) or "대학원"
        campus = (u.get("campus") or "").strip()
        term = u.get("term") or ""
        gs = u.get("gradSchool") or "대학원"
        tags = [d for d in [div_label, term.replace("2027학년도 ", "")] if d][:3]
        grad_items.append({
            "id": "graduate:" + uid,
            "uid": uid,
            "cat": "graduate",
            "catLabel": "대학원",
            "name": u["name"],
            "short": SHORT.get(uid, u["name"].replace("대학교", "대")),
            "campus": campus,
            "title": u["name"],
            "tags": tags,
            "quota": gs + " · " + term,
            "quotaShort": gs + " · " + term,
            "summary": str((u.get("eligibility") or {}).get("master") or u.get("notes") or ""),
            "region": "",
            "schedule": sch,
            "metric": None,
            "search": " ".join([u["name"], gs, div_label, term, str((u.get("eligibility") or {}).get("master") or ""), str(u.get("english") or ""), "대학원"]),
        })

    data = {
        "generatedAt": date.today().isoformat(),
        "coreIds": CORE_IDS,
        "shorts": SHORT,
        "counts": {
            "jeongsi": len(jeongsi["universities"]),
            "susi": len(susi["universities"]),
            "transfer": transfer["meta"].get("university_count", len(transfer_items)),
            "graduate": grad["meta"].get("university_count", len(grad_items)),
        },
        "updated": {
            "jeongsi": jeongsi.get("updated"),
            "susi": susi.get("updated"),
            "transfer": transfer["meta"].get("updated"),
            "graduate": grad["meta"].get("updated"),
        },
        "cutoffMeta": {
            "jeongsi": {"year": "2026학년도", "source": "대입정보포털 어디가(KCUE) 정시 70% 컷", "note": jcuts["meta"].get("disclaimer")},
            "susi": {"year": "2026학년도", "source": "대입정보포털 어디가(KCUE) 수시 70% 컷(학생부 환산등급)", "note": scuts["meta"].get("disclaimer")},
        },
        "jeongsi": jeongsi_items,
        "susi": susi_items,
        "transfer": transfer_items,
        "graduate": grad_items,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("/* 자동 생성 — preview/tools/build_data.py (운영 데이터 실제 스냅샷, %s) */\n" % data["generatedAt"])
        f.write("window.HP_DATA = ")
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    print("wrote", OUT, os.path.getsize(OUT), "bytes")
    print("items:", len(jeongsi_items), len(susi_items), len(transfer_items), len(grad_items))


if __name__ == "__main__":
    main()
