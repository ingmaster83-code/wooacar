#!/usr/bin/env python3
"""카테고리 랜딩 페이지(정비업체.html / 렌터카.html / 단속카메라.html) 생성"""
import json
import sys
from pathlib import Path
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"

SIDO_ORDER = ["서울", "경기", "인천", "대전", "대구", "경남", "경북", "강원",
              "전남", "부산", "충남", "전북", "제주", "광주", "충북", "울산", "세종"]

CONFIGS = {
    "정비업체": {
        "file": "autos.json", "icon": "🔧", "label": "자동차정비업체(카센터)",
        "desc_word": "정비업체", "count_label": "34,878곳",
        "intro": "「자동차관리법」에 따라 지방자치단체에 등록된 자동차정비업체 정보입니다. 폐업이 확인된 업체는 제외했습니다.",
    },
    "렌터카": {
        "file": "rentals.json", "icon": "🚗", "label": "렌터카업체",
        "desc_word": "렌터카업체", "count_label": "2,147곳",
        "intro": "「여객자동차 운수사업법」에 따라 지역별로 운영 중인 렌터카업체 정보입니다. 보유차량·요금은 등록 시점 기준이니 예약 전 확인하세요.",
    },
    "단속카메라": {
        "file": "cameras.json", "icon": "📷", "label": "무인교통단속카메라",
        "desc_word": "무인단속카메라", "count_label": "43,347곳",
        "intro": "「도로교통법」에 따라 설치·관리되는 고정식 무인교통단속카메라 정보입니다. 안전운전 참고용으로만 활용하세요.",
    },
    "검사소": {
        "file": "inspects.json", "icon": "🚦", "label": "자동차검사소",
        "desc_word": "자동차검사소", "count_label": "820곳",
        "intro": "「자동차관리법」에 따라 국토교통부 장관·지방자치단체장이 지정한 자동차검사소 정보입니다. 정기검사·튜닝검사·배출가스정밀검사 가능 여부를 확인하세요.",
    },
}


def main():
    for folder, cfg in CONFIGS.items():
        data = json.loads((DATA_DIR / cfg["file"]).read_text(encoding="utf-8"))
        items = data["items"]
        counts = Counter(i["sido_nm"] for i in items)

        links = "".join(
            f'<a href="{folder}/{sido}/index.html" class="tab-btn" style="text-align:center">{sido}</a>\n'
            for sido in SIDO_ORDER if counts.get(sido)
        )

        page = f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{cfg['label']} 찾기 — 지역별 목록 | wooacar</title>
  <meta name="description" content="전국 {cfg['label']} {cfg['count_label']}을 지역별로 찾아보세요.">
  <meta property="og:title" content="{cfg['label']} 찾기 | wooacar">
  <meta property="og:type" content="website">
  <meta property="og:url" content="https://wooacar.wooahouse.com/{folder}.html">
  <link rel="canonical" href="https://wooacar.wooahouse.com/{folder}.html">
  <meta name="naver-site-verification" content="31dbd2101d8aa0ccb408494012e451f3f1317e86" />
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="css/style.css?v=1">
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6464921081676309" crossorigin="anonymous"></script>
  <script async src="https://www.googletagmanager.com/gtag/js?id=G-9ZGENFSXWC"></script>
  <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-9ZGENFSXWC');</script>
</head>
<body>
<header class="site-header">
  <div class="header-inner">
    <a href="index.html" class="logo">wooa<span>car</span></a>
    <div class="header-search">
      <input type="search" placeholder="지역명으로 검색" id="hsi" autocomplete="off">
      <button class="btn-search" aria-label="검색" onclick="doSearch()">
        <svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
      </button>
    </div>
    <nav class="header-nav">
      <a href="정비업체.html" {'style="color:var(--primary)"' if folder=="정비업체" else ""}>정비업체(카센터)</a>
      <a href="렌터카.html" {'style="color:var(--primary)"' if folder=="렌터카" else ""}>렌터카</a>
      <a href="단속카메라.html" {'style="color:var(--primary)"' if folder=="단속카메라" else ""}>무인단속카메라</a>
      <a href="검사소.html" {'style="color:var(--primary)"' if folder=="검사소" else ""}>자동차검사소</a>
    </nav>
  </div>
</header>
<script src="js/wooa-sites-bar.js"></script>
<script src="js/ad-dev-placeholder.js"></script>

<section style="background:linear-gradient(135deg,#1D4ED8 0%,#0D9488 100%);color:#fff;padding:40px 16px;text-align:center;">
  <div class="container">
    <h1 style="font-size:1.9rem;font-weight:800;margin-bottom:8px;">{cfg['icon']} {cfg['label']} 찾기</h1>
    <p style="opacity:.9;">전국 {cfg['count_label']}을 지역별로 확인하세요</p>
  </div>
</section>

<div class="container" style="padding-top:20px">
  <div class="ad-banner ad-top"><ins class="adsbygoogle" style="display:block" data-ad-client="ca-pub-6464921081676309" data-ad-slot="7080296704" data-ad-format="auto" data-full-width-responsive="true"></ins><script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script></div>
</div>

<div class="container section">
<div class="layout-with-sidebar">
<div class="layout-main">

<section class="section" style="background:var(--primary-light);">
  <div class="container">
    <p style="font-size:.9rem;color:var(--text-secondary);line-height:1.7;">{cfg['intro']}</p>
  </div>
</section>

<section class="section" id="region" style="background:#F9FAFB;">
  <div class="container">
    <h2 class="section-title">지역별 {cfg['label']} 찾기</h2>
    <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(100px,1fr));gap:8px;">
      {links}
    </div>
  </div>
</section>

</div>
<aside>
  <div class="sidebar-sticky">
    <div class="ad-banner ad-side"><ins class="adsbygoogle" style="display:block" data-ad-client="ca-pub-6464921081676309" data-ad-slot="1419180025" data-ad-format="auto" data-full-width-responsive="true"></ins><script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script></div>
  </div>
</aside>
</div>
</div>

<footer class="site-footer">
  <div class="footer-inner">
    <div class="footer-logo">wooacar</div>
    <div class="footer-links">
      <a href="privacy.html">개인정보처리방침</a>
      <a href="https://hosppass.wooahouse.com" target="_blank" rel="noopener">병원·약국 정보 → hosppass</a>
    </div>
    <p class="footer-copy">본 서비스는 지방자치단체·경찰청 공공데이터를 활용합니다.<br>정보는 실제와 다를 수 있으므로 방문 전 반드시 전화로 확인하세요.<br>&copy; 2026 wooacar.wooahouse.com</p>
  </div>
</footer>

<script>
document.getElementById('hsi').addEventListener('keydown',e=>{{if(e.key==='Enter')doSearch();}});
function doSearch(){{
  const q=document.getElementById('hsi').value.trim();
  if(!q)return;
  const sidos={json.dumps(SIDO_ORDER, ensure_ascii=False)};
  for(const s of sidos){{if(q.includes(s)){{location.href=`{folder}/${{s}}/index.html`;return;}}}}
}}
</script>
<script src="js/ad-dev-placeholder.js"></script>
</body></html>
"""
        out = DOCS_DIR / f"{folder}.html"
        out.write_text(page, encoding="utf-8")
        print(f"저장: {out}")


if __name__ == "__main__":
    main()
