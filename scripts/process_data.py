#!/usr/bin/env python3
"""
process_data.py - wooacar 원본 3종 데이터 정제

입력: data/auto_raw.json, data/rental_raw.json, data/camera_raw.json
출력: data/autos.json, data/rentals.json, data/cameras.json (지역별 페이지 생성용)

- 정비업체: 폐업일자(CLSBIZ_DATE)가 있는 곳은 제외(폐업 확정 건만 확실히 필터링)
- 렌터카: 필터 없음(전부 소규모, 폐업 필드 없음)
- 단속카메라: 시도명/시군구명이 원본에 이미 있어 주소 파싱 불필요

사용법:
  python scripts/process_data.py
"""
import json
import sys
from pathlib import Path
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"

DO_MAP = {
    "서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구",
    "인천광역시": "인천", "광주광역시": "광주", "대전광역시": "대전",
    "울산광역시": "울산", "세종특별자치시": "세종", "경기도": "경기",
    "강원특별자치도": "강원", "강원도": "강원",
    "충청북도": "충북", "충청남도": "충남",
    "전북특별자치도": "전북", "전라북도": "전북", "전라남도": "전남",
    "경상북도": "경북", "경상남도": "경남", "제주특별자치도": "제주",
    "전남광주통합특별시": "광주",
}


def extract_sigungu(addr: str) -> str:
    if not addr:
        return ""
    for p in addr.split()[1:3]:
        if p.endswith(("시", "군", "구")):
            return p
    return ""


def load_raw(name: str) -> list:
    p = DATA_DIR / f"{name}_raw.json"
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding="utf-8"))


def process_auto():
    raw = load_raw("auto")
    items, skipped, closed = [], 0, 0
    for d in raw:
        name = (d.get("INSPOFC_NM") or "").strip()
        addr = (d.get("RDNMADR") or "").strip() or (d.get("LNMADR") or "").strip()
        if not name or not addr:
            skipped += 1
            continue
        if (d.get("CLSBIZ_DATE") or "").strip():
            closed += 1
            continue
        do_full = addr.split()[0]
        do_short = DO_MAP.get(do_full)
        if do_short is None:
            skipped += 1
            continue
        items.append({
            "name": name,
            "type": (d.get("INSPOFC_TYPE") or "").strip(),
            "sido_nm": do_short,
            "sggu_nm": extract_sigungu(addr),
            "addr": addr,
            "x": (d.get("LONGITUDE") or "").strip(),
            "y": (d.get("LATITUDE") or "").strip(),
            "openTime": (d.get("OPER_OPEN_HM") or "").strip(),
            "closeTime": (d.get("OPER_CLOSE_HM") or "").strip(),
            "tel": (d.get("PHONE_NUMBER") or "").strip(),
            "institution": (d.get("INSTITUTION_NM") or "").strip(),
            "refDate": (d.get("REFERENCE_DATE") or "").strip(),
        })
    (DATA_DIR / "autos.json").write_text(
        json.dumps({"items": items}, ensure_ascii=False), encoding="utf-8"
    )
    print(f"정비업체: {len(items)}개 저장 (제외 {skipped}, 폐업 {closed})")
    return items


def process_rental():
    raw = load_raw("rental")
    items, skipped = [], 0
    for d in raw:
        name = (d.get("ENTRPS_NM") or "").strip()
        addr = (d.get("RDNMADR") or "").strip() or (d.get("LNMADR") or "").strip()
        if not name or not addr:
            skipped += 1
            continue
        do_full = addr.split()[0]
        do_short = DO_MAP.get(do_full)
        if do_short is None:
            skipped += 1
            continue
        items.append({
            "name": name,
            "type": (d.get("BPLC_TYPE") or "").strip(),
            "sido_nm": do_short,
            "sggu_nm": extract_sigungu(addr),
            "addr": addr,
            "x": (d.get("LONGITUDE") or "").strip(),
            "y": (d.get("LATITUDE") or "").strip(),
            "vehicleCount": (d.get("VHCLE_HOLD_CO") or "").strip(),
            "eleCarCount": (d.get("ELE_CAR_HOLD_CO") or "").strip(),
            "lightCharge": (d.get("LGHVHCL_CHRGE") or "").strip(),
            "compactCharge": (d.get("CMHVHCL_CHRGE") or "").strip(),
            "midCharge": (d.get("MDHVHCL_CHRGE") or "").strip(),
            "weekdayOpen": (d.get("WEEKDAY_OPER_OPEN_HHMM") or "").strip(),
            "weekdayClose": (d.get("WEEKDAY_OPER_COLSE_HHMM") or "").strip(),
            "restDay": (d.get("RSTDE") or "").strip(),
            "homepage": (d.get("HOMEPAGE_URL") or "").strip(),
            "tel": (d.get("PHONE_NUMBER") or "").strip(),
            "refDate": (d.get("REFERENCE_DATE") or "").strip(),
        })
    (DATA_DIR / "rentals.json").write_text(
        json.dumps({"items": items}, ensure_ascii=False), encoding="utf-8"
    )
    print(f"렌터카업체: {len(items)}개 저장 (제외 {skipped})")
    return items


def process_camera():
    raw = load_raw("camera")
    items, skipped = [], 0
    for d in raw:
        do_full = (d.get("CTPRVN_NM") or "").strip()
        sggu = (d.get("SIGNGU_NM") or "").strip()
        addr = (d.get("RDNMADR") or "").strip() or (d.get("LNMADR") or "").strip()
        do_short = DO_MAP.get(do_full, do_full if do_full in DO_MAP.values() else None)
        if not do_short or not addr:
            skipped += 1
            continue
        items.append({
            "name": (d.get("ITLPC") or "").strip() or f"{sggu} 단속카메라",
            "roadKind": (d.get("ROAD_KND") or "").strip(),
            "roadName": (d.get("ROAD_ROUTE_NM") or "").strip(),
            "sido_nm": do_short,
            "sggu_nm": sggu,
            "addr": addr,
            "x": (d.get("LONGITUDE") or "").strip(),
            "y": (d.get("LATITUDE") or "").strip(),
            "regltType": (d.get("REGLT_SE") or "").strip(),
            "speedLimit": (d.get("LMTT_VE") or "").strip(),
            "protectArea": (d.get("PRTCAREA_TYPE") or "").strip(),
            "installYear": (d.get("INSTALLATION_YEAR") or "").strip(),
            "institution": (d.get("INSTITUTION_NM") or "").strip(),
            "refDate": (d.get("REFERENCE_DATE") or "").strip(),
        })
    (DATA_DIR / "cameras.json").write_text(
        json.dumps({"items": items}, ensure_ascii=False), encoding="utf-8"
    )
    print(f"무인단속카메라: {len(items)}개 저장 (제외 {skipped})")
    return items


def process_inspect():
    raw = load_raw("inspect")
    items, skipped = [], 0
    for d in raw:
        name = (d.get("INSPOFC_NM") or "").strip()
        addr = (d.get("RDNMADR") or "").strip() or (d.get("LNMADR") or "").strip()
        if not name or not addr:
            skipped += 1
            continue
        do_full = addr.split()[0]
        do_short = DO_MAP.get(do_full)
        if do_short is None:
            skipped += 1
            continue
        svc = []
        if (d.get("NEW_INSPOFC_YN") or "").strip() == "Y":
            svc.append("신규검사")
        if (d.get("FDRM_INSPOFC_YN") or "").strip() == "Y":
            svc.append("정기검사")
        if (d.get("TUNING_INSPOFC_YN") or "").strip() == "Y":
            svc.append("튜닝검사")
        if (d.get("EXHST_GAS_INSPOFC_YN") or "").strip() == "Y":
            svc.append("배출가스정밀검사")
        items.append({
            "name": name,
            "type": (d.get("INSPOFC_TYPE") or "").strip(),
            "sido_nm": do_short,
            "sggu_nm": extract_sigungu(addr),
            "addr": addr,
            "x": (d.get("LONGITUDE") or "").strip(),
            "y": (d.get("LATITUDE") or "").strip(),
            "operTime": (d.get("OPER_TIME") or "").strip(),
            "services": svc,
            "tel": (d.get("INSPOFC_PHONE_NUMBER") or "").strip(),
            "institution": (d.get("INSTITUTION_NM") or "").strip(),
            "refDate": (d.get("REFERENCE_DATE") or "").strip(),
        })
    (DATA_DIR / "inspects.json").write_text(
        json.dumps({"items": items}, ensure_ascii=False), encoding="utf-8"
    )
    print(f"자동차검사소: {len(items)}개 저장 (제외 {skipped})")
    return items


def main():
    autos = process_auto()
    rentals = process_rental()
    cameras = process_camera()
    inspects = process_inspect()

    for label, items in [("정비업체", autos), ("렌터카", rentals), ("단속카메라", cameras), ("검사소", inspects)]:
        c = Counter(i["sido_nm"] for i in items)
        print(f"\n{label} 지역별 수:")
        for do, cnt in c.most_common(5):
            print(f"  {do}: {cnt}개")


if __name__ == "__main__":
    main()
