#!/usr/bin/env python3
"""
fetch_data.py - wooacar 데이터 수집
전국 자동차정비업체(카센터) + 렌터카업체 + 무인교통단속카메라
3개 표준데이터셋을 data.go.kr 표준데이터 다운로드(활용신청 불필요)로 수집.

사용법:
  python scripts/fetch_data.py            # 3종 모두 수집
  python scripts/fetch_data.py --only auto     # 정비업체만
  python scripts/fetch_data.py --only rental   # 렌터카만
  python scripts/fetch_data.py --only camera   # 단속카메라만
"""
import argparse
import sys
import time
from pathlib import Path

import requests

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

DATASETS = {
    "auto": {
        "label": "자동차정비업체",
        "pk": "15028204",
        "table": "tn_pubr_public_auto_maintenance_company_api",
        "columns": [
            "INSPOFC_NM", "INSPOFC_TYPE", "RDNMADR", "LNMADR", "LATITUDE", "LONGITUDE",
            "BIZRNO_DATE", "AR", "BSN_STTUS", "CLSBIZ_DATE", "SSS_BEGIN_DATE", "SSS_END_DATE",
            "OPER_OPEN_HM", "OPER_CLOSE_HM", "PHONE_NUMBER", "INSTITUTION_NM",
            "INSTITUTION_PHONE_NUMBER", "REFERENCE_DATE",
        ],
        "out": DATA_DIR / "auto_raw.json",
    },
    "rental": {
        "label": "렌터카업체",
        "pk": "15025689",
        "table": "tn_pubr_public_car_rental_api",
        "columns": [
            "ENTRPS_NM", "BPLC_TYPE", "RDNMADR", "LNMADR", "LATITUDE", "LONGITUDE",
            "GARAGE_RDNMADR", "GARAGE_LNMADR", "VHCLE_HOLD_CO", "CAR_HOLD_CO", "VANS_HOLD_CO",
            "ELE_CAR_HOLD_CO", "LGHVHCL_CHRGE", "CMHVHCL_CHRGE", "MDHVHCL_CHRGE",
            "LGSHVHCL_CHRGE", "VAHVHCL_CHRGE", "WEEKDAY_OPER_OPEN_HHMM", "WEEKDAY_OPER_COLSE_HHMM",
            "WKEND_OPER_OPEN_HHMM", "WKEND_OPER_CLOSE_HHMM", "RSTDE", "HOMEPAGE_URL",
            "PHONE_NUMBER", "REFERENCE_DATE",
        ],
        "out": DATA_DIR / "rental_raw.json",
    },
    "camera": {
        "label": "무인교통단속카메라",
        "pk": "15028200",
        "table": "tn_pubr_public_unmanned_traffic_camera_api",
        "columns": [
            "CTPRVN_NM", "SIGNGU_NM", "ROAD_KND", "ROAD_ROUTE_NM", "RDNMADR", "LNMADR",
            "LATITUDE", "LONGITUDE", "ITLPC", "REGLT_SE", "LMTT_VE", "PRTCAREA_TYPE",
            "INSTALLATION_YEAR", "INSTITUTION_NM", "REFERENCE_DATE",
        ],
        "out": DATA_DIR / "camera_raw.json",
    },
    "inspect": {
        "label": "자동차검사소",
        "pk": "15021107",
        "table": "tn_pubr_public_car_inspofc_api",
        "columns": [
            "INSPOFC_NM", "INSPOFC_TYPE", "RDNMADR", "LNMADR", "LATITUDE", "LONGITUDE",
            "INSPOFC_PHONE_NUMBER", "OPER_TIME", "NEW_INSPOFC_YN", "FDRM_INSPOFC_YN",
            "TUNING_INSPOFC_YN", "EXHST_GAS_INSPOFC_YN", "INSTITUTION_NM", "REFERENCE_DATE",
        ],
        "out": DATA_DIR / "inspect_raw.json",
    },
}


def fetch_page(pk: str, table: str, columns: list, page: int, per_page: int) -> list:
    params = [("publicDataPk", pk)]
    params += [("colNmList", c) for c in columns]
    params += [
        ("totalCount", "99999"),
        ("svcTableNm", table),
        ("perPage", str(per_page)),
        ("page", str(page)),
    ]
    resp = requests.get(
        "https://www.data.go.kr/download/standard.json",
        params=params, timeout=60,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    resp.raise_for_status()
    data = resp.json()
    if isinstance(data, dict):
        return []
    return data


def fetch_one(key: str):
    cfg = DATASETS[key]
    print(f"=== {cfg['label']} 수집 시작 ===")
    all_items = []
    page = 1
    per_page = 10000
    while True:
        items = fetch_page(cfg["pk"], cfg["table"], cfg["columns"], page, per_page)
        if not items:
            break
        all_items.extend(items)
        print(f"  페이지 {page}: {len(items)}개 (누적 {len(all_items)})")
        if len(items) < per_page:
            break
        page += 1
        time.sleep(0.3)

    if not all_items:
        print(f"  ⚠ {cfg['label']} 수집된 데이터 없음")
        return

    import json
    cfg["out"].write_text(json.dumps(all_items, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  완료: {cfg['out']} ({len(all_items)}개)\n")


def main():
    parser = argparse.ArgumentParser(description="wooacar 데이터 수집")
    parser.add_argument("--only", choices=list(DATASETS.keys()), help="특정 카테고리만 수집")
    args = parser.parse_args()

    keys = [args.only] if args.only else list(DATASETS.keys())
    for k in keys:
        fetch_one(k)


if __name__ == "__main__":
    main()
