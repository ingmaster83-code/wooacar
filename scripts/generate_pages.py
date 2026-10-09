"""
wooacar.wooahouse.com 페이지 자동 생성 스크립트
자동차정비업체(카센터) + 렌터카업체 + 무인교통단속카메라 3종을 지역별로 안내.

생성 대상:
  docs/index.html
  docs/정비업체.html, docs/렌터카.html, docs/단속카메라.html  — 카테고리 랜딩
  docs/정비업체/{시도}/{시군구}.html 등 — 지역별 목록
  docs/sitemap.xml
"""

import os
import sys
import json
import html
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from urllib.parse import quote

sys.stdout.reconfigure(encoding="utf-8")

ROOT     = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"

KAKAO_MAP_KEY = os.getenv("KAKAO_MAP_KEY", "78e249ab403b2955e4ca71e71f658549")
SITE_URL      = "https://wooacar.wooahouse.com"
CSS_VERSION   = "1"

ADSENSE_PUB   = "ca-pub-6464921081676309"
ADSENSE_SIDE  = "1419180025"
ADSENSE_OTHER = "7080296704"


# ── 유틸 ───────────────────────────────────────────────────


# 쿠팡 파트너스 (고객 관심 기반 추천) — 콘텐츠·애드센스 아래, 페이지 최하단. 고지 문구는 푸터에 표기.
COUPANG_HTML = '''
<div class="coupang-partners" style="margin:36px auto 0;max-width:720px;padding:0 16px 8px;text-align:center;overflow-x:auto;">
  <script src="https://ads-partners.coupang.com/g.js"></script>
  <script>
    new PartnersCoupang.G({"id":980427,"trackingCode":"AF5600192","subId":"car","template":"carousel","width":"680","height":"140"});
  </script>
</div>
'''
COUPANG_DISCLOSURE = '    <p style="margin:6px 0 0;font-size:.7rem;opacity:.55;">이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>\n'

def load_json(path: Path):
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_html(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def esc(s):
    return html.escape(str(s or ""), quote=True)


def json_embed(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def ad_banner(cls: str) -> str:
    slot = ADSENSE_SIDE if cls == "ad-side" else ADSENSE_OTHER
    return (
        f'<div class="ad-banner {cls}">'
        f'<ins class="adsbygoogle" style="display:block"'
        f' data-ad-client="{ADSENSE_PUB}"'
        f' data-ad-slot="{slot}"'
        f' data-ad-format="auto"'
        f' data-full-width-responsive="true"></ins>'
        f'<script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>'
        f'</div>'
    )


# ── 공통 HTML 부품 ─────────────────────────────────────────

def header_html(title: str, desc: str, canonical: str, depth: int = 1, keywords: str = "") -> str:
    root = "../" * depth
    kw_tag = f'\n  <meta name="keywords" content="{esc(keywords)}">' if keywords else ""
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">{kw_tag}
  <meta name="naver-site-verification" content="31dbd2101d8aa0ccb408494012e451f3f1317e86" />
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(desc)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{SITE_URL}/{canonical}">
  <link rel="canonical" href="{SITE_URL}/{canonical}">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{root}css/style.css?v={CSS_VERSION}">
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6464921081676309" crossorigin="anonymous"></script>
  <script async src="https://www.googletagmanager.com/gtag/js?id=G-9ZGENFSXWC"></script>
  <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-9ZGENFSXWC');</script>
</head>
<body>
<header class="site-header">
  <div class="header-inner">
    <a href="{root}index.html" class="logo">wooa<span>car</span></a>
    <div class="header-search">
      <input type="search" placeholder="지역명으로 검색" id="hsi" autocomplete="off">
      <button class="btn-search" aria-label="검색" onclick="doSearch()">
        <svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
          <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
        </svg>
      </button>
    </div>
    <nav class="header-nav">
      <a href="{root}정비업체.html">정비업체(카센터)</a>
      <a href="{root}렌터카.html">렌터카</a>
      <a href="{root}단속카메라.html">무인단속카메라</a>
      <a href="{root}검사소.html">자동차검사소</a>
    </nav>
  </div>
</header>
<script src="{root}js/wooa-sites-bar.js"></script>
<script src="{root}js/ad-dev-placeholder.js"></script>
<script>
document.getElementById('hsi').addEventListener('keydown',function(e){{
  if(e.key==='Enter'){{var q=e.target.value.trim();if(q)location.href='{root}정비업체.html?q='+encodeURIComponent(q);}}
}});
function doSearch(){{var q=document.getElementById('hsi').value.trim();if(q)location.href='{root}정비업체.html?q='+encodeURIComponent(q);}}
</script>"""


def footer_html(root: str = "../") -> str:
    return f"""
{COUPANG_HTML}
<footer class="site-footer">
  <div class="footer-inner">
    <div class="footer-logo">wooacar</div>
    <div class="footer-links">
      <a href="{root}privacy.html">개인정보처리방침</a>
      <a href="https://hosppass.wooahouse.com" target="_blank" rel="noopener">병원·약국 정보 → hosppass</a>
    </div>
    <p class="footer-copy">
      본 서비스는 지방자치단체·경찰청 공공데이터(전국자동차정비업체·전국렌터카업체·전국무인교통단속카메라 표준데이터)를 활용합니다.<br>
      영업 여부·요금·위치 정보는 실제와 다를 수 있으므로 방문 전 반드시 전화로 확인하세요.<br>
      &copy; {datetime.now().year} wooacar.wooahouse.com
    </p>
{COUPANG_DISCLOSURE}  </div>
</footer>
</body></html>"""


# ── 카테고리 공통 지역 페이지 생성기 ───────────────────────

CATEGORY_ICON = {"auto": "🔧", "rental": "🚗", "camera": "📷"}


def generate_category_pages(key: str, folder: str, label: str, items: list, card_fn, extra_map_field=None):
    print(f"[{label}] 페이지 생성 시작 ({len(items):,}건)")

    by_region = defaultdict(list)
    for it in items:
        sido_nm, sggu_nm = it.get("sido_nm", ""), it.get("sggu_nm", "")
        if not sido_nm or not sggu_nm:
            continue
        by_region[(sido_nm, sggu_nm)].append(it)

    sido_map = defaultdict(list)
    count = 0
    for (sido_nm, sggu_nm), region_items in sorted(by_region.items()):
        sido_map[sido_nm].append(sggu_nm)
        _generate_region_page(key, folder, label, sido_nm, sggu_nm, region_items, card_fn)
        count += 1

    for sido_nm, sggus in sido_map.items():
        _generate_sido_index(folder, label, sido_nm, sorted(sggus), by_region)

    print(f"  → {count}개 {label} 지역 페이지 생성 (전체 {len(items):,}건)")


def _generate_region_page(key, folder, label, sido, sggu, items, card_fn):
    root      = "../../"
    canonical = f"{folder}/{sido}/{sggu}.html"
    icon = CATEGORY_ICON.get(key, "📍")
    title     = f"{sggu} {label} 목록 — 위치·전화번호 | wooacar"
    desc      = f"{sggu} {label} {len(items)}곳의 위치, 전화번호 정보를 확인하세요."
    keywords  = f"{sggu} {label}, {sido} {sggu} {label} 위치"

    MAX_CARDS = 400
    shown = items[:MAX_CARDS]
    cards = "".join(card_fn(it, root) for it in shown)
    more_note = (
        f'<p style="color:var(--text-secondary);font-size:.85rem;padding:12px 0;">그 외 {len(items)-MAX_CARDS}곳이 더 있습니다. 지역명·업체명으로 검색해보세요.</p>'
        if len(items) > MAX_CARDS else ""
    )

    coords = [
        {"name": it.get("name", ""), "x": it.get("x", ""), "y": it.get("y", "")}
        for it in shown if it.get("x") and it.get("y")
    ]

    page = f"""{header_html(title, desc, canonical, 2, keywords)}
<section style="background:linear-gradient(135deg,#1D4ED8 0%,#0D9488 100%);color:#fff;padding:32px 16px;">
  <div class="container">
    <nav class="breadcrumb" style="color:rgba(255,255,255,.7);margin-bottom:12px;">
      <a href="{root}index.html" style="color:rgba(255,255,255,.8)">홈</a>
      <span class="sep">›</span>
      <a href="{root}{esc(folder)}.html" style="color:rgba(255,255,255,.8)">{esc(label)}</a>
      <span class="sep">›</span>
      <span style="color:#fff">{esc(sggu)}</span>
    </nav>
    <h1 style="font-size:1.7rem;font-weight:800;margin-bottom:6px;">{icon} {esc(sggu)} {esc(label)}</h1>
    <p style="opacity:.88;font-size:.95rem;">{esc(sido)} {esc(sggu)} 지역 {esc(label)} 위치와 연락처를 확인하세요</p>
  </div>
</section>
<div class="container" style="padding-top:20px">{ad_banner('ad-top')}</div>
<div class="container section">
  <div class="layout-with-sidebar">
    <div class="layout-main">
      <div style="margin-bottom:12px;font-size:.88rem;color:var(--text-secondary);">
        <strong>{len(items)}</strong>곳의 {esc(label)}
      </div>
      <div class="facility-list">{cards}</div>
      {more_note}
      {ad_banner('ad-mid')}
      <div style="margin-top:32px;">
        <h2 class="section-title">{esc(sggu)} {esc(label)} 지도</h2>
        <div class="map-wrap"><div id="map"></div></div>
      </div>
    </div>
    <aside>
      <div class="sidebar-sticky">
        {ad_banner('ad-side')}
      </div>
    </aside>
  </div>
</div>
<script type="text/javascript" src="//dapi.kakao.com/v2/maps/sdk.js?appkey={KAKAO_MAP_KEY}&libraries=services"></script>
<script>
const CENTERS={json_embed(coords)};
function initMap(){{
  if(typeof kakao==='undefined')return;
  if(!CENTERS.length){{document.getElementById('map').innerHTML='<p style="padding:20px;text-align:center;color:var(--text-light);">지도에 표시할 위치 정보가 없습니다.</p>';return;}}
  const first=CENTERS[0];
  const map=new kakao.maps.Map(document.getElementById('map'),{{center:new kakao.maps.LatLng(first.y,first.x),level:6}});
  CENTERS.forEach(c=>{{
    const marker=new kakao.maps.Marker({{map,position:new kakao.maps.LatLng(parseFloat(c.y),parseFloat(c.x)),title:c.name}});
    const iw=new kakao.maps.InfoWindow({{content:`<div style="padding:8px 10px;font-size:13px;font-weight:600;">${{c.name}}</div>`}});
    kakao.maps.event.addListener(marker,'click',()=>iw.open(map,marker));
  }});
}}
document.addEventListener('DOMContentLoaded',initMap);
</script>
{footer_html(root)}"""

    save_html(DOCS_DIR / folder / sido / f"{sggu}.html", page)


def _generate_sido_index(folder, label, sido_nm, sggus, by_region):
    root      = "../"
    canonical = f"{folder}/{sido_nm}/index.html"
    icon = "📍"
    title     = f"{sido_nm} {label} 찾기 — 시군구별 목록 | wooacar"
    desc      = f"{sido_nm} {label}을 시군구별로 확인하세요."
    total     = sum(len(by_region[(sido_nm, sg)]) for sg in sggus)

    links = "".join(
        f'<a href="{esc(s)}.html" class="tab-btn" style="text-align:center;">{esc(s)}</a>'
        for s in sggus
    )
    page = f"""{header_html(title, desc, canonical, 2)}
<section style="background:linear-gradient(135deg,#1D4ED8 0%,#0D9488 100%);color:#fff;padding:32px 16px;">
  <div class="container">
    <h1 style="font-size:1.7rem;font-weight:800;">{icon} {esc(sido_nm)} {esc(label)}</h1>
    <p style="opacity:.88;margin-top:6px;">시군구를 선택하세요 ({total:,}곳)</p>
  </div>
</section>
<div class="container section">
  <div class="layout-with-sidebar">
    <div class="layout-main">
      <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px;">{links}</div>
    </div>
    <aside>
      <div class="sidebar-sticky">
        {ad_banner('ad-side')}
      </div>
    </aside>
  </div>
</div>
{footer_html(root)}"""

    save_html(DOCS_DIR / folder / sido_nm / "index.html", page)


# ── 카드 렌더러 ────────────────────────────────────────────

def _map_btn(it, root):
    if it.get("x") and it.get("y"):
        return (
            f'<a href="{root}map.html?x={esc(it["x"])}&y={esc(it["y"])}&name={quote(str(it.get("name","")))}" '
            f'onclick="openMapPopup(this.href);return false;" rel="noopener" class="btn-call">🗺️ 지도보기</a>'
        )
    return ""


def _tel_btn(it, root):
    if it.get("tel"):
        return f'<a href="tel:{esc(it["tel"])}" class="btn-call" style="background:var(--primary);color:#fff;">📞 {esc(it["tel"])}</a>'
    return ""


def auto_card_html(it: dict, root: str = "") -> str:
    detail_rows = [f'<div class="facility-meta"><span>📍 {esc(it.get("addr",""))}</span></div>']
    if it.get("openTime"):
        detail_rows.append(f'<div class="facility-meta"><span>🕐 {esc(it["openTime"])} ~ {esc(it.get("closeTime",""))}</span></div>')
    return f"""<div class="facility-card">
  <div class="facility-card-body">
    <div class="facility-name">{esc(it.get("name",""))}</div>
    {"".join(detail_rows)}
    <div class="facility-tags"><span class="tag tag-dept">자동차정비업체</span></div>
  </div>
  <div class="facility-card-right">
    {_tel_btn(it, root)}
    {_map_btn(it, root)}
  </div>
</div>"""


def rental_card_html(it: dict, root: str = "") -> str:
    detail_rows = [f'<div class="facility-meta"><span>📍 {esc(it.get("addr",""))}</span></div>']
    if it.get("vehicleCount") and it["vehicleCount"] not in ("0", ""):
        detail_rows.append(f'<div class="facility-meta"><span>🚗 보유차량 {esc(it["vehicleCount"])}대</span></div>')
    if it.get("weekdayOpen"):
        detail_rows.append(f'<div class="facility-meta"><span>🕐 평일 {esc(it["weekdayOpen"])} ~ {esc(it.get("weekdayClose",""))}</span></div>')
    return f"""<div class="facility-card">
  <div class="facility-card-body">
    <div class="facility-name">{esc(it.get("name",""))}</div>
    {"".join(detail_rows)}
    <div class="facility-tags"><span class="tag tag-dept">렌터카업체</span></div>
  </div>
  <div class="facility-card-right">
    {_tel_btn(it, root)}
    {_map_btn(it, root)}
  </div>
</div>"""


def camera_card_html(it: dict, root: str = "") -> str:
    detail_rows = [f'<div class="facility-meta"><span>📍 {esc(it.get("addr",""))}</span></div>']
    if it.get("speedLimit"):
        detail_rows.append(f'<div class="facility-meta"><span>⚠️ 시속 {esc(it["speedLimit"])}km 제한</span></div>')
    return f"""<div class="facility-card">
  <div class="facility-card-body">
    <div class="facility-name">{esc(it.get("name",""))}</div>
    {"".join(detail_rows)}
    <div class="facility-tags"><span class="tag tag-emrg">무인단속카메라</span></div>
  </div>
  <div class="facility-card-right">
    {_map_btn(it, root)}
  </div>
</div>"""


def inspect_card_html(it: dict, root: str = "") -> str:
    detail_rows = [f'<div class="facility-meta"><span>📍 {esc(it.get("addr",""))}</span></div>']
    if it.get("operTime"):
        detail_rows.append(f'<div class="facility-meta"><span>🕐 {esc(it["operTime"])}</span></div>')
    if it.get("services"):
        detail_rows.append(f'<div class="facility-meta"><span>🔧 {" · ".join(esc(s) for s in it["services"])}</span></div>')
    return f"""<div class="facility-card">
  <div class="facility-card-body">
    <div class="facility-name">{esc(it.get("name",""))}</div>
    {"".join(detail_rows)}
    <div class="facility-tags"><span class="tag tag-dept">자동차검사소</span></div>
  </div>
  <div class="facility-card-right">
    {_tel_btn(it, root)}
    {_map_btn(it, root)}
  </div>
</div>"""


# ── sitemap.xml ────────────────────────────────────────────

def _encode_url(path: str) -> str:
    return "/".join(quote(seg, safe="") for seg in path.split("/"))


def generate_sitemap(pages: list):
    print("[sitemap] 생성")
    urls = "\n".join(
        f"  <url><loc>{SITE_URL}/{_encode_url(p)}</loc><changefreq>weekly</changefreq><priority>0.7</priority></url>"
        for p in pages
    )
    sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{SITE_URL}/</loc><changefreq>daily</changefreq><priority>1.0</priority></url>
{urls}
</urlset>"""
    (DOCS_DIR / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    print(f"  → {len(pages)+1}개 URL 등록")


# ── 메인 ───────────────────────────────────────────────────

def main():
    print(f"[wooacar] 페이지 생성 시작 ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})")

    autos = (load_json(DATA_DIR / "autos.json") or {}).get("items", [])
    rentals = (load_json(DATA_DIR / "rentals.json") or {}).get("items", [])
    cameras = (load_json(DATA_DIR / "cameras.json") or {}).get("items", [])
    inspects = (load_json(DATA_DIR / "inspects.json") or {}).get("items", [])

    print(f"  정비업체 {len(autos):,}개 / 렌터카 {len(rentals):,}개 / 단속카메라 {len(cameras):,}개 / 검사소 {len(inspects):,}개 로드")

    if autos:
        generate_category_pages("auto", "정비업체", "자동차정비업체", autos, auto_card_html)
    if rentals:
        generate_category_pages("rental", "렌터카", "렌터카업체", rentals, rental_card_html)
    if cameras:
        generate_category_pages("camera", "단속카메라", "무인교통단속카메라", cameras, camera_card_html)
    if inspects:
        generate_category_pages("inspect", "검사소", "자동차검사소", inspects, inspect_card_html)

    pages = []
    for f in DOCS_DIR.rglob("*.html"):
        rel = f.relative_to(DOCS_DIR).as_posix()
        if rel in ("index.html", "404.html"):
            continue
        pages.append(rel)
    generate_sitemap(pages)

    print("\n[완료] 페이지 생성 완료")


if __name__ == "__main__":
    main()
