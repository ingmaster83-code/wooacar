# -*- coding: utf-8 -*-
"""우아카: 읍면동별 정비업체(카센터) 페이지 + 정비업 종류별(종합·소형·원동기) 지역 페이지.
generate_pages.py 마지막에 실행된다. 단독 실행도 가능(기존 페이지에는 링크 블록만, 여러 번 돌려도 같음)."""
import json
import re
from collections import Counter, defaultdict
from urllib.parse import quote

import generate_pages as g

MIN_ITEMS = 3
FOLDER = "정비업체"
MARK_START, MARK_END = "<!-- area-links -->", "<!-- /area-links -->"
RELATED = (g.ROOT / "scripts" / "related.html").read_text(encoding="utf-8").strip()
# 정비업 종류 코드(표준데이터). 3(전문정비=카센터)은 대부분이라 따로 나누지 않는다.
TYPES = {"1": ("종합정비", "자동차종합정비업"), "2": ("소형정비", "소형자동차종합정비업"), "4": ("원동기정비", "원동기전문정비업")}
TYPE_NAME = {"1": "종합정비", "2": "소형정비", "3": "전문정비", "4": "원동기정비"}


def code(it):
    return (it.get("type") or "").lstrip("0")


def dong_of(addr):
    head = addr.split("(")[0].split()[1:4]
    for t in head:
        if re.fullmatch(r"[가-힣]{1,6}(?:읍|면)", t.strip(",")):
            return t.strip(",")
    for inner in re.findall(r"\(([^)]*)\)", addr):
        for part in re.split(r"[,\s]+", inner):
            if re.fullmatch(r"[가-힣]{1,6}\d{0,2}동|[가-힣]{1,6}\d가", part) and not re.fullmatch(r"(가|나|다|라|마|상가|관리|본|별관|신관|구관|정비|공장|사무)동", part):
                return part
    for t in head:
        if re.fullmatch(r"[가-힣]{2,6}\d{0,2}동|[가-힣]{1,6}\d가", t.strip(",")):
            return t.strip(",")
    return ""


def open_items():
    """휴업·폐업 신고 업체를 뺀 목록. 원본(auto_raw.json)이 없으면 autos.json 그대로."""
    items = (g.load_json(g.DATA_DIR / "autos.json") or {}).get("items", [])
    raw = g.load_json(g.DATA_DIR / "auto_raw.json") or []
    closed = {((d.get("INSPOFC_NM") or "").strip(), (d.get("RDNMADR") or "").strip() or (d.get("LNMADR") or "").strip())
              for d in raw if (d.get("BSN_STTUS") or "").lstrip("0") in ("2", "3")}
    seen, out = set(), []
    for it in items:
        key = (it.get("name", ""), it.get("addr", ""))
        if key in closed or key in seen or not it.get("sido_nm") or not it.get("sggu_nm"):
            continue
        seen.add(key)
        out.append(it)
    return out


def card(it, root):
    kind = TYPE_NAME.get(code(it))
    html = g.auto_card_html(it, root)
    return html.replace(">자동차정비업체</span>", f">{kind}</span>") if kind else html


def facts(items, by_type=True):
    out = []
    kinds = Counter(TYPE_NAME.get(code(i), "") for i in items)
    kinds.pop("", None)
    if by_type and kinds:
        out.append("정비업 종류: " + ", ".join(f"{k} {v}곳" for k, v in kinds.most_common()))
    timed = [i for i in items if re.fullmatch(r"\d{2}:\d{2}", i.get("closeTime") or "") and i["closeTime"] != "00:00"]
    if timed:
        late = sum(i["closeTime"] >= "19:00" for i in timed)
        out.append(f"영업시간이 등록된 곳 {len(timed)}곳" + (f", 그중 19시 이후까지 운영 {late}곳" if late else ""))
    tel = sum(bool(i.get("tel")) for i in items)
    if tel:
        out.append(f"전화번호가 등록된 곳: {tel}곳")
    return out


def chips(pairs):
    return ('<div style="display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 18px;">'
            + "".join(f'<a href="{u}" class="tab-btn">{g.esc(n)} <b>{v}</b></a>' for n, v, u in pairs) + "</div>")


def page(rel, depth, crumbs, h1, title, desc, intro, items, extra_title, extra, by_type=True):
    root = "../" * depth
    nav = f'<a href="{root}index.html" style="color:rgba(255,255,255,.8)">홈</a>'
    for text, url in crumbs:
        nav += '<span class="sep">›</span>' + (f'<a href="{url}" style="color:rgba(255,255,255,.8)">{g.esc(text)}</a>' if url
                                              else f'<span style="color:#fff">{g.esc(text)}</span>')
    shown = sorted(items, key=lambda i: i.get("name", ""))[:300]
    cards = [card(i, root) for i in shown]
    if len(cards) > 30:
        cards.insert(30, g.ad_banner("ad-mid"))
    more = f'<p style="color:var(--text-secondary);font-size:.85rem;">전체 {len(items)}곳 중 {len(shown)}곳을 표시합니다.</p>' if len(items) > len(shown) else ""
    lis = "".join(f"<li>{g.esc(f)}</li>" for f in facts(items, by_type))
    extra_html = f'<h2 class="section-title" style="margin-top:28px;">{g.esc(extra_title)}</h2>' + chips(extra) if extra else ""
    html = f"""{g.header_html(title, desc[:155], rel, depth)}
<section style="background:linear-gradient(135deg,#1D4ED8 0%,#0D9488 100%);color:#fff;padding:32px 16px;">
  <div class="container">
    <nav class="breadcrumb" style="color:rgba(255,255,255,.7);margin-bottom:12px;">{nav}</nav>
    <h1 style="font-size:1.6rem;font-weight:800;">🔧 {g.esc(h1)}</h1>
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
      {g.guide_html("auto", h1.rsplit(" ", 1)[0], "정비업체")}
    </div>
    <aside><div class="sidebar-sticky">{g.ad_banner('ad-side')}</div></aside>
  </div>
</div>
{g.footer_html(root).replace("<footer", RELATED + chr(10) + "<footer", 1)}"""
    g.save_html(g.DOCS_DIR / rel, html)


def names_of(items, n=5):
    return ", ".join(i["name"] for i in sorted(items, key=lambda i: i["name"])[:n])


def patch(path, block, anchor):
    s = path.read_text(encoding="utf-8")
    s = re.sub(re.escape(MARK_START) + ".*?" + re.escape(MARK_END), "", s, flags=re.S)
    if block and anchor in s:
        s = s.replace(anchor, MARK_START + block + MARK_END + anchor, 1)
    if "<!-- crosslinks-2026-11 -->" not in s:
        s = s.replace("<footer", RELATED + "\n<footer", 1)
    path.write_text(s, encoding="utf-8")


def section(title, pairs):
    return f'<h2 class="section-title">{g.esc(title)}</h2>' + chips(pairs) if pairs else ""


def run():
    by_sgg, by_sido = defaultdict(list), defaultdict(list)
    for it in open_items():
        by_sgg[(it["sido_nm"], it["sggu_nm"])].append(it)
        by_sido[it["sido_nm"]].append(it)

    new_paths, count = [], Counter()
    type_regions = defaultdict(list)  # (sido, code) -> [(sggu, n)]
    for (sido, sggu), items in sorted(by_sgg.items()):
        dongs = defaultdict(list)
        for it in items:
            d = dong_of(it.get("addr", ""))
            if d:
                dongs[d].append(it)
        dongs = {k: v for k, v in dongs.items() if len(v) >= MIN_ITEMS}
        ranked = sorted(dongs, key=lambda k: (-len(dongs[k]), k))
        for d in ranked:
            lst = dongs[d]
            rel = f"{FOLDER}/{sido}/{sggu}/{d}.html"
            others = [(k, len(dongs[k]), f"{quote(k)}.html") for k in ranked if k != d][:40]
            page(rel, 3, [("자동차정비업체", f"../../../{FOLDER}.html"), (sggu, f"../{quote(sggu)}.html"), (d, None)],
                 f"{sggu} {d} 카센터·정비업체", f"{sido} {sggu} {d} 카센터·자동차정비소 {len(lst)}곳 - 전화번호·위치 | wooacar",
                 f"{sido} {sggu} {d} 자동차정비업체 {len(lst)}곳. {names_of(lst, 3)} 등의 주소와 전화번호를 확인하세요.",
                 f"{sido} {sggu} {d}에 등록된 자동차정비업체는 {len(lst)}곳입니다. {names_of(lst)} 등이 있습니다. 도로명주소의 법정동 기준이라 일부 업체는 빠질 수 있으니 시군구 목록도 함께 확인하세요.",
                 lst, f"{sggu} 다른 동네 카센터", others)
            new_paths.append(rel)
            count["dong"] += 1

        types = []
        for c, (slug, label) in TYPES.items():
            lst = [i for i in items if code(i) == c]
            if len(lst) < MIN_ITEMS:
                continue
            rel = f"{FOLDER}/{sido}/{sggu}/{slug}.html"
            type_regions[(sido, c)].append((sggu, len(lst)))
            page(rel, 3, [("자동차정비업체", f"../../../{FOLDER}.html"), (sggu, f"../{quote(sggu)}.html"), (slug, None)],
                 f"{sggu} {slug} 업체", f"{sido} {sggu} {label}({slug}) {len(lst)}곳 - 전화번호·위치 | wooacar",
                 f"{sido} {sggu} {label} {len(lst)}곳. {names_of(lst, 3)} 등의 주소와 전화번호를 확인하세요.",
                 f"{sido} {sggu}에서 {label}으로 등록된 곳은 {len(lst)}곳입니다. {names_of(lst)} 등이 있습니다.",
                 lst, "", [], by_type=False)
            new_paths.append(rel)
            types.append((slug, len(lst), f"{quote(sggu)}/{quote(slug)}.html"))
            count["type"] += 1

        block = section(f"{sggu} 동네별 카센터", [(k, len(dongs[k]), f"{quote(sggu)}/{quote(k)}.html") for k in ranked])
        block += section(f"{sggu} 정비업 종류별", types)
        hub = g.DOCS_DIR / FOLDER / sido / f"{sggu}.html"
        if hub.exists():
            patch(hub, block, '<div style="margin-bottom:12px;font-size:.88rem;color:var(--text-secondary);">')

    for sido, items in sorted(by_sido.items()):
        types = []
        for c, (slug, label) in TYPES.items():
            lst = [i for i in items if code(i) == c]
            if len(lst) < MIN_ITEMS:
                continue
            rel = f"{FOLDER}/{sido}/{slug}.html"
            regions = [(s, n, f"{quote(s)}/{quote(slug)}.html") for s, n in sorted(type_regions[(sido, c)], key=lambda x: -x[1])]
            page(rel, 2, [("자동차정비업체", f"../../{FOLDER}.html"), (sido, "index.html"), (slug, None)],
                 f"{sido} {slug} 업체", f"{sido} {label}({slug}) {len(lst)}곳 - 시군구별 목록 | wooacar",
                 f"{sido} {label} {len(lst)}곳의 주소와 전화번호를 시군구별로 확인하세요.",
                 f"{sido}에 {label}으로 등록된 곳은 {len(lst)}곳입니다. 시군구를 고르면 해당 지역 업체만 볼 수 있습니다.",
                 lst, f"시군구별 {slug}", regions, by_type=False)
            new_paths.append(rel)
            types.append((slug, len(lst), f"{quote(slug)}.html"))
            count["sido"] += 1
        hub = g.DOCS_DIR / FOLDER / sido / "index.html"
        if hub.exists():
            patch(hub, section(f"{sido} 정비업 종류별", types), '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px;">')

    for p in g.DOCS_DIR.rglob("*.html"):
        s = p.read_text(encoding="utf-8")
        if "<!-- crosslinks-2026-11 -->" not in s and '<footer class="site-footer">' in s:
            p.write_text(s.replace("<footer", RELATED + "\n<footer", 1), encoding="utf-8")

    sm_path = g.DOCS_DIR / "sitemap.xml"
    sm = sm_path.read_text(encoding="utf-8")
    have = set(re.findall(r"<loc>([^<]+)</loc>", sm))
    lines = [f"  <url><loc>{g.SITE_URL}/{g._encode_url(p)}</loc><changefreq>monthly</changefreq><priority>0.6</priority></url>"
             for p in new_paths if f"{g.SITE_URL}/{g._encode_url(p)}" not in have]
    if lines:
        sm_path.write_text(sm.replace("</urlset>", "\n".join(lines) + "\n</urlset>"), encoding="utf-8")
    print(f"  동네 {count['dong']:,} + 시군구 종류별 {count['type']:,} + 시도 종류별 {count['sido']:,} 페이지, 사이트맵 +{len(lines):,}")


if __name__ == "__main__":
    run()
