# -*- coding: utf-8 -*-
"""우아카: 무인단속카메라 동네별·제한속도별·도로별 페이지.
generate_pages.py 마지막(add_area_pages 다음)에 실행. 단독 실행도 가능(링크 블록은 여러 번 돌려도 같음)."""
import re
from collections import Counter, defaultdict
from urllib.parse import quote

import generate_pages as g
import add_area_pages as aa

FOLDER = "단속카메라"
MIN_DONG, MIN_SPEED, MIN_ROAD = 3, 3, 4
SPEED_OK = {"30", "40", "50", "60", "70", "80", "90", "100", "110"}
KIND_NOTE = {"일반국도": "일반국도", "지방도": "지방도", "특별시도": "특별시도", "시도": "시도", "군도": "군도", "구도": "구도", "고속국도": "고속국도"}


def items_all():
    its = (g.load_json(g.DATA_DIR / "cameras.json") or {}).get("items", [])
    seen, out = set(), []
    for it in its:
        k = (it.get("name", ""), it.get("addr", ""))
        if k in seen or not it.get("sido_nm") or not it.get("sggu_nm"):
            continue
        seen.add(k)
        out.append(it)
    return out


def facts(items):
    out = []
    sp = Counter(i["speedLimit"] for i in items if i.get("speedLimit") in SPEED_OK)
    if sp:
        out.append("제한속도별: " + ", ".join(f"시속 {k}km {v}곳" for k, v in sorted(sp.items(), key=lambda x: -x[1])[:4]))
    rk = Counter(i.get("roadKind") for i in items if i.get("roadKind"))
    if rk:
        out.append("도로 종류: " + ", ".join(f"{k} {v}곳" for k, v in rk.most_common(3)))
    roads = Counter(i["roadName"] for i in items if i.get("roadName"))
    if roads:
        out.append("카메라가 많은 도로: " + ", ".join(f"{k}({v})" for k, v in roads.most_common(3)))
    return out


def page(rel, depth, crumbs, h1, title, desc, intro, items, extra_title, extra):
    root = "../" * depth
    nav = f'<a href="{root}index.html" style="color:rgba(255,255,255,.8)">홈</a>'
    for text, url in crumbs:
        nav += '<span class="sep">›</span>' + (f'<a href="{url}" style="color:rgba(255,255,255,.8)">{g.esc(text)}</a>' if url
                                              else f'<span style="color:#fff">{g.esc(text)}</span>')
    shown = sorted(items, key=lambda i: (i.get("roadName", ""), i.get("name", "")))[:300]
    cards = [g.camera_card_html(i, root) for i in shown]
    if len(cards) > 30:
        cards.insert(30, g.ad_banner("ad-mid"))
    more = f'<p style="color:var(--text-secondary);font-size:.85rem;">전체 {len(items)}곳 중 {len(shown)}곳을 표시합니다.</p>' if len(items) > len(shown) else ""
    lis = "".join(f"<li>{g.esc(f)}</li>" for f in facts(items))
    extra_html = f'<h2 class="section-title" style="margin-top:28px;">{g.esc(extra_title)}</h2>' + aa.chips(extra) if extra else ""
    html = f"""{g.header_html(title, desc[:155], rel, depth)}
<section style="background:linear-gradient(135deg,#1D4ED8 0%,#0D9488 100%);color:#fff;padding:32px 16px;">
  <div class="container">
    <nav class="breadcrumb" style="color:rgba(255,255,255,.7);margin-bottom:12px;">{nav}</nav>
    <h1 style="font-size:1.6rem;font-weight:800;">📷 {g.esc(h1)}</h1>
  </div>
</section>
<div class="container" style="padding-top:20px">{g.ad_banner('ad-top')}</div>
<div class="container section">
  <div class="layout-with-sidebar">
    <div class="layout-main">
      <p style="line-height:1.8;">{g.esc(intro)}</p>
      <ul style="line-height:1.8;font-size:.92rem;padding-left:20px;">{lis}</ul>
      <div class="facility-list">{"".join(cards)}</div>
      {more}
      {extra_html}
      {g.guide_html("camera", h1.rsplit(" ", 1)[0], "무인단속카메라")}
    </div>
    <aside><div class="sidebar-sticky">{g.ad_banner('ad-side')}</div></aside>
  </div>
</div>
{g.footer_html(root).replace("<footer", aa.RELATED + chr(10) + "<footer", 1)}"""
    g.save_html(g.DOCS_DIR / rel, html)


def places(items, n=4):
    c = Counter(i["name"] for i in items)
    return ", ".join(k for k, _ in c.most_common(n))


def run():
    by_sgg = defaultdict(list)
    for it in items_all():
        by_sgg[(it["sido_nm"], it["sggu_nm"])].append(it)
    new_paths, count = [], Counter()
    for (sido, sggu), items in sorted(by_sgg.items()):
        crumbs0 = [("무인단속카메라", f"../../../{FOLDER}.html"), (sggu, f"../{quote(sggu)}.html")]
        dongs, roads, speeds = defaultdict(list), defaultdict(list), defaultdict(list)
        for it in items:
            d = aa.dong_of(it.get("addr", ""))
            if d:
                dongs[d].append(it)
            if it.get("roadName"):
                roads[it["roadName"]].append(it)
            if it.get("speedLimit") in SPEED_OK:
                speeds[it["speedLimit"]].append(it)
        dongs = {k: v for k, v in dongs.items() if len(v) >= MIN_DONG}
        roads = {k: v for k, v in roads.items() if len(v) >= MIN_ROAD}
        speeds = {k: v for k, v in speeds.items() if len(v) >= MIN_SPEED}
        rd = sorted(dongs, key=lambda k: (-len(dongs[k]), k))
        rr = sorted(roads, key=lambda k: (-len(roads[k]), k))
        rs = sorted(speeds, key=int)
        for d in rd:
            lst = dongs[d]
            rel = f"{FOLDER}/{sido}/{sggu}/{d}.html"
            others = [(k, len(dongs[k]), f"{quote(k)}.html") for k in rd if k != d][:40]
            page(rel, 3, crumbs0 + [(d, None)], f"{sggu} {d} 단속카메라",
                 f"{sido} {sggu} {d} 무인단속카메라 {len(lst)}곳 - 위치·제한속도 | wooacar",
                 f"{sido} {sggu} {d} 무인교통단속카메라 {len(lst)}곳의 위치와 제한속도. {places(lst, 3)} 등.",
                 f"{sido} {sggu} {d}에 등록된 무인교통단속카메라는 {len(lst)}곳입니다. {places(lst)} 등이 있습니다. 주소의 읍·면·동 기준이라 인접 지역 카메라는 시군구 목록에서 확인하세요.",
                 lst, f"{sggu} 다른 동네 단속카메라", others)
            new_paths.append(rel)
            count["dong"] += 1
        for s in rs:
            lst = speeds[s]
            rel = f"{FOLDER}/{sido}/{sggu}/시속{s}km.html"
            page(rel, 3, crumbs0 + [(f"시속 {s}km", None)], f"{sggu} 시속 {s}km 단속카메라",
                 f"{sido} {sggu} 시속 {s}km 제한 단속카메라 {len(lst)}곳 | wooacar",
                 f"{sido} {sggu}에서 제한속도 시속 {s}km로 등록된 무인단속카메라 {len(lst)}곳의 위치. {places(lst, 3)} 등.",
                 f"{sido} {sggu}에는 제한속도 시속 {s}km 구간에 설치된 무인교통단속카메라가 {len(lst)}곳 등록돼 있습니다. {places(lst)} 등이 있습니다. 실제 단속 기준은 현장 표지판을 따르세요.",
                 lst, "", [])
            new_paths.append(rel)
            count["speed"] += 1
        for r in rr:
            lst = roads[r]
            rel = f"{FOLDER}/{sido}/{sggu}/도로-{r}.html"
            kind = Counter(i.get("roadKind") for i in lst if i.get("roadKind")).most_common(1)
            kd = f"({kind[0][0]})" if kind else ""
            page(rel, 3, crumbs0 + [(r, None)], f"{sggu} {r} 단속카메라",
                 f"{sido} {sggu} {r} 단속카메라 {len(lst)}곳 - 위치·제한속도 | wooacar",
                 f"{sido} {sggu} {r}{kd}에 설치된 무인교통단속카메라 {len(lst)}곳의 위치와 제한속도. {places(lst, 3)} 등.",
                 f"{sido} {sggu} {r}{kd}에는 무인교통단속카메라가 {len(lst)}곳 등록돼 있습니다. {places(lst)} 등이 있습니다. 이 도로를 지날 때는 구간별 제한속도 표지판을 확인하세요.",
                 lst, "", [])
            new_paths.append(rel)
            count["road"] += 1
        block = aa.section(f"{sggu} 동네별 단속카메라", [(k, len(dongs[k]), f"{quote(sggu)}/{quote(k)}.html") for k in rd])
        block += aa.section(f"{sggu} 제한속도별", [(f"시속 {s}km", len(speeds[s]), f"{quote(sggu)}/{quote('시속' + s + 'km')}.html") for s in rs])
        block += aa.section(f"{sggu} 도로별 단속카메라", [(r, len(roads[r]), f"{quote(sggu)}/{quote('도로-' + r)}.html") for r in rr[:40]])
        hub = g.DOCS_DIR / FOLDER / sido / f"{sggu}.html"
        if hub.exists():
            aa.patch(hub, block, '<div style="margin-bottom:12px;font-size:.88rem;color:var(--text-secondary);">')
    sm_path = g.DOCS_DIR / "sitemap.xml"
    sm = sm_path.read_text(encoding="utf-8")
    have = set(re.findall(r"<loc>([^<]+)</loc>", sm))
    lines = [f"  <url><loc>{g.SITE_URL}/{g._encode_url(p)}</loc><changefreq>monthly</changefreq><priority>0.6</priority></url>"
             for p in new_paths if f"{g.SITE_URL}/{g._encode_url(p)}" not in have]
    if lines:
        sm_path.write_text(sm.replace("</urlset>", "\n".join(lines) + "\n</urlset>"), encoding="utf-8")
    print(f"  단속카메라: 동네 {count['dong']:,} + 제한속도 {count['speed']:,} + 도로 {count['road']:,} 페이지, 사이트맵 +{len(lines):,}")


if __name__ == "__main__":
    run()
