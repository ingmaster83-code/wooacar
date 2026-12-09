# -*- coding: utf-8 -*-
"""우아카: 정비업체·렌터카·검사소 업체별 상세 페이지 (+ 동네/시군구 페이지의 상세 링크 블록).
generate_pages.py 마지막(add_camera_pages 다음)에 실행. 단독 실행도 가능(링크 블록은 여러 번 돌려도 같음).
URL: /정비업체/업체/{이름-해시}.html, /렌터카/업체/..., /검사소/업체/..."""
import hashlib
import re
import shutil
from collections import defaultdict
from urllib.parse import quote

import generate_pages as g
import add_area_pages as aa

MARK_START, MARK_END = "<!-- biz-links -->", "<!-- /biz-links -->"
NEAR_N = 8
LIST_N = 40


def eun(w):
    c = (w or " ")[-1]
    return ("은" if (ord(c) - 0xAC00) % 28 else "는") if "가" <= c <= "힣" else "은(는)"


def slug_of(it):
    name = re.sub(r'[\\/:*?"<>|#%&\s]+', "-", (it.get("name") or "업체").strip()).strip("-.")[:60]
    h = hashlib.md5(f'{it.get("name","")}|{it.get("addr","")}'.encode("utf-8")).hexdigest()[:6]
    return f"{name}-{h}"


def num(v):
    s = str(v or "").strip().replace(",", "")
    return int(s) if s.isdigit() else 0


def won(n):
    return f"{n:,}원"


def hm(s, e):
    s, e = (s or "").strip(), (e or "").strip()
    return f"{s} ~ {e}" if s and e else (s or e)


# ── 업종별 내용 ────────────────────────────────────────────

def auto_info(it):
    kind = aa.TYPE_NAME.get(aa.code(it), "정비업")
    rows = [("업종", f"자동차{kind}업" if kind != "정비업" else "자동차정비업"), ("영업시간", hm(it.get("openTime"), it.get("closeTime")) if it.get("openTime") not in ("", None, "00:00") else "")]
    summary = f"{kind} 정비업체"
    text = f"{kind} 정비업으로 등록된 업체입니다."
    faq = [("영업시간은 어떻게 확인하나요?", "등록된 영업시간이 있으면 표에 표시합니다. 정비소는 예약 작업이 많아 방문 전 전화로 영업 여부와 가능한 작업을 확인하는 것이 좋습니다."),
           ("정비업 종류는 무엇이 다른가요?", "종합정비업은 자동차 전반을, 소형정비업은 소형 자동차를, 전문정비업은 일부 분야(카센터 등)를, 원동기정비업은 엔진 분야를 다룹니다. 업체마다 가능한 작업이 다릅니다.")]
    return rows, summary, text, faq


def rental_info(it):
    rows = [("업체 구분", it.get("type") or ""), ("보유 차량", f'{num(it.get("vehicleCount"))}대' if num(it.get("vehicleCount")) else ""),
            ("전기차 보유", f'{num(it.get("eleCarCount"))}대' if num(it.get("eleCarCount")) else ""),
            ("평일 영업", hm(it.get("weekdayOpen"), it.get("weekdayClose"))), ("휴무", it.get("restDay") or ""), ("홈페이지", it.get("homepage") or "")]
    ch = [(lab, num(it.get(k))) for lab, k in (("경형", "lightCharge"), ("소형", "compactCharge"), ("중형", "midCharge")) if num(it.get(k))]
    if ch:
        rows.append(("등록된 대여요금", ", ".join(f"{a} {won(b)}" for a, b in ch)))
    n = num(it.get("vehicleCount"))
    summary = "렌터카 업체" + (f" · 보유 {n}대" if n else "")
    t = it.get("type") or "렌터카"
    text = f"{t}{'으로' if (ord(t[-1]) - 0xAC00) % 28 else '로'} 등록된 자동차대여업체입니다."
    if n:
        text += f" 보유 차량은 {n}대"
        text += f"(전기차 {num(it.get('eleCarCount'))}대 포함)입니다." if num(it.get("eleCarCount")) else "입니다."
    if ch:
        text += " 등록된 대여요금은 " + ", ".join(f"{a} {won(b)}" for a, b in ch) + "입니다."
    faq = [("대여요금은 정확한가요?", "표준데이터에 등록된 값이라 시즌·요일·차종·보험 조건에 따라 실제 요금과 다를 수 있습니다. 예약 전 업체에 확인하세요."),
           ("대여할 때 무엇이 필요한가요?", "보통 운전면허증과 일정 운전 경력, 보험 가입 조건이 필요합니다. 연령·경력 제한과 자기부담금은 업체마다 다릅니다.")]
    return rows, summary, text, faq


def inspect_info(it):
    sv = it.get("services") or []
    rows = [("운영 구분", it.get("type") or ""), ("검사 종류", ", ".join(sv)), ("운영시간", it.get("operTime") or "")]
    summary = "자동차검사소" + (f" · {', '.join(sv[:2])}" if sv else "")
    text = f"{it.get('type') or ''} 자동차검사소로 등록돼 있습니다.".strip()
    if sv:
        text += " 등록된 검사 종류는 " + ", ".join(sv) + "입니다."
    faq = [("검사 때 무엇을 가져가야 하나요?", "자동차등록증, 신분증, 검사 안내문을 챙기고 책임보험에 가입돼 있어야 합니다. 예약이 필요한 검사소도 있어 방문 전 전화로 확인하세요."),
           ("운영시간은 어떻게 확인하나요?", "등록된 운영시간을 표에 표시합니다. 점심시간·접수 마감은 따로 있을 수 있습니다.")]
    return rows, summary, text, faq


KINDS = {
    "정비업체": ("autos.json", auto_info, "🔧", "정비업체", "auto"),
    "렌터카": ("rentals.json", rental_info, "🚗", "렌터카업체", "rental"),
    "검사소": ("inspects.json", inspect_info, "🧾", "자동차검사소", "inspect"),
}


def page(folder, it, slug, near, area_links):
    _, info_fn, icon, label, gkey = KINDS[folder]
    root = "../../"
    name = (it.get("name") or "").strip()
    sido, sggu, addr = it["sido_nm"], it["sggu_nm"], (it.get("addr") or "").strip()
    rows, summary, text, faq = info_fn(it)
    rows = [("주소", addr), ("전화번호", (it.get("tel") or "").strip())] + rows + [("관리기관", (it.get("institution") or "").strip()), ("데이터 기준일", (it.get("refDate") or "").strip())]
    rel = f"{folder}/업체/{slug}.html"
    short = f"{sido} {sggu}"
    title = f"{name} - {short} {label} 전화번호·위치 | wooacar"
    desc = f"{short} {name} {label}의 주소와 전화번호, {summary}. {text}"[:155]
    info_html = "".join(f'<tr><th style="text-align:left;padding:8px 10px;width:130px;background:#F9FAFB;border:1px solid #E5E7EB;">{g.esc(k)}</th>'
                        f'<td style="padding:8px 10px;border:1px solid #E5E7EB;">{g.esc(v)}</td></tr>' for k, v in rows if v)
    intro = f"{name}{eun(name)} {short}에 있는 {label}입니다. 주소는 {addr}입니다. {text}"
    btns = f'<div style="display:flex;gap:8px;flex-wrap:wrap;margin:14px 0;">{g._tel_btn(it, root)}{g._map_btn(it, root)}</div>'
    near_html = ""
    if near:
        lis = "".join(f'<li><a href="{quote(s)}.html">{g.esc(n)}</a></li>' for s, n in near)
        near_html = f'<h2 class="section-title" style="margin-top:26px;">{g.esc(sggu)} 다른 {label}</h2><ul style="line-height:1.9;padding-left:20px;">{lis}</ul>'
    back = "".join(f'<a href="{u}" class="tab-btn">{g.esc(t)}</a> ' for t, u in area_links)
    back_html = f'<div style="margin-top:18px;display:flex;flex-wrap:wrap;gap:6px;">{back}</div>' if back else ""
    faq_html = "".join(f'<details style="margin-bottom:8px;"><summary style="font-weight:700;">{g.esc(q)}</summary><p>{g.esc(a)}</p></details>' for q, a in faq)
    nav = (f'<a href="{root}index.html" style="color:rgba(255,255,255,.8)">홈</a><span class="sep">›</span>'
           f'<a href="{root}{folder}.html" style="color:rgba(255,255,255,.8)">{label}</a><span class="sep">›</span>'
           f'<a href="../{quote(sido)}/{quote(sggu)}.html" style="color:rgba(255,255,255,.8)">{g.esc(sggu)}</a><span class="sep">›</span><span style="color:#fff">{g.esc(name)}</span>')
    html = f"""{g.header_html(title, desc, g._encode_url(rel), 2)}
<section style="background:linear-gradient(135deg,#1D4ED8 0%,#0D9488 100%);color:#fff;padding:32px 16px;">
  <div class="container">
    <nav class="breadcrumb" style="color:rgba(255,255,255,.7);margin-bottom:12px;">{nav}</nav>
    <h1 style="font-size:1.6rem;font-weight:800;">{icon} {g.esc(name)}</h1>
  </div>
</section>
<div class="container" style="padding-top:20px">{g.ad_banner('ad-top')}</div>
<div class="container section">
  <div class="layout-with-sidebar">
    <div class="layout-main">
      <p style="line-height:1.8;">{g.esc(intro)}</p>
      {btns}
      <table style="border-collapse:collapse;width:100%;font-size:.93rem;">{info_html}</table>
      <p style="color:#6B7280;font-size:.82rem;margin-top:8px;">공공데이터 기준 정보라 실제와 다를 수 있으니 방문 전 전화로 확인하세요.</p>
      {near_html}
      <h2 class="section-title" style="margin-top:26px;">자주 묻는 질문</h2>
      {faq_html}
      {back_html}
      {g.guide_html(gkey, sggu, label)}
    </div>
    <aside><div class="sidebar-sticky">{g.ad_banner('ad-side')}</div></aside>
  </div>
</div>
{g.footer_html(root).replace("<footer", aa.RELATED + chr(10) + "<footer", 1)}"""
    return rel, html


def load(folder):
    fn = KINDS[folder][0]
    if folder == "정비업체":
        items = aa.open_items()
        return [i for i in items if (i.get("tel") or "").strip() or (i.get("openTime") or "").strip()]
    its = (g.load_json(g.DATA_DIR / fn) or {}).get("items", [])
    seen, out = set(), []
    for it in its:
        k = (it.get("name", ""), it.get("addr", ""))
        if k in seen or not it.get("sido_nm") or not it.get("sggu_nm"):
            continue
        seen.add(k)
        out.append(it)
    return out


def block_html(title, lots, folder, prefix):
    lis = "".join(f'<li><a href="{prefix}{quote(folder)}/업체/{quote(s)}.html">{g.esc(n)}</a></li>' for s, n in lots)
    return f'<h2 class="section-title">{g.esc(title)}</h2><ul style="columns:2;line-height:1.9;padding-left:20px;">{lis}</ul>'


def run():
    new_paths, total = [], 0
    for folder in KINDS:
        base = g.DOCS_DIR / folder / "업체"
        if base.exists():
            shutil.rmtree(base)
        base.mkdir(parents=True)
        items = load(folder)
        by_sgg = defaultdict(list)
        for it in items:
            by_sgg[(it["sido_nm"], it["sggu_nm"])].append(it)
        for (sido, sggu), lst in by_sgg.items():
            lst = sorted(lst, key=lambda i: (i.get("name", ""), i.get("addr", "")))
            slugs = [slug_of(i) for i in lst]
            by_dong = defaultdict(list)
            for i, s in zip(lst, slugs):
                d = aa.dong_of(i.get("addr", "")) if folder == "정비업체" else ""
                if d:
                    by_dong[d].append((s, i.get("name", "")))
            for k, (it, s) in enumerate(zip(lst, slugs)):
                near = [(slugs[(k + j) % len(lst)], lst[(k + j) % len(lst)].get("name", "")) for j in range(1, min(NEAR_N, len(lst) - 1) + 1)]
                area = [(f"{sggu} {KINDS[folder][3]} 전체", f"../{quote(sido)}/{quote(sggu)}.html")]
                d = aa.dong_of(it.get("addr", "")) if folder == "정비업체" else ""
                if d and (g.DOCS_DIR / folder / sido / sggu / f"{d}.html").exists():
                    area.append((f"{d} {KINDS[folder][3]}", f"../{quote(sido)}/{quote(sggu)}/{quote(d)}.html"))
                rel, html = page(folder, it, s, near, area)
                (base / f"{s}.html").write_text(html, encoding="utf-8")
                new_paths.append(rel)
                total += 1
            # 시군구·동네 페이지에 상세 링크 블록 (최대 LIST_N)
            hub = g.DOCS_DIR / folder / sido / f"{sggu}.html"
            top = [(s, i.get("name", "")) for s, i in zip(slugs, lst)][:LIST_N]
            blk = block_html(f"{sggu} {KINDS[folder][3]} 상세 정보", top, folder, "../../")
            patch_to(hub, blk)
            for d, ls in by_dong.items():
                dp = g.DOCS_DIR / folder / sido / sggu / f"{d}.html"
                if dp.exists():
                    blk = block_html(f"{d} {KINDS[folder][3]} 상세 정보", ls[:LIST_N], folder, "../../../")
                    patch_to(dp, blk)
    sm_path = g.DOCS_DIR / "sitemap.xml"
    sm = sm_path.read_text(encoding="utf-8")
    have = set(re.findall(r"<loc>([^<]+)</loc>", sm))
    lines = [f"  <url><loc>{g.SITE_URL}/{g._encode_url(p)}</loc><changefreq>monthly</changefreq><priority>0.5</priority></url>"
             for p in new_paths if f"{g.SITE_URL}/{g._encode_url(p)}" not in have]
    if lines:
        sm_path.write_text(sm.replace("</urlset>", "\n".join(lines) + "\n</urlset>"), encoding="utf-8")
    print(f"  업체 상세 {total:,}개, 사이트맵 +{len(lines):,}")


def patch_to(path, block):
    """동네·시군구 페이지에서 다른 블록(area-links 등)과 겹치지 않게 앵커 앞에 넣는다."""
    if not path.exists():
        return
    s = path.read_text(encoding="utf-8")
    s = re.sub(re.escape(MARK_START) + ".*?" + re.escape(MARK_END) + "\n?", "", s, flags=re.S)
    s = s.replace('<div class="container" style="padding:0 16px 24px;"></div>\n', "")  # 이전 실행이 남긴 빈 래퍼
    i = s.find("<footer")
    # 연결 블록(crosslinks) 바로 앞, 없으면 푸터 앞
    j = s.find("<!-- crosslinks-2026-11 -->")
    pos = j if j != -1 else i
    if pos == -1:
        return
    s = s[:pos] + f'{MARK_START}<div class="container" style="padding:0 16px 24px;">{block}</div>{MARK_END}\n' + s[pos:]
    path.write_text(s, encoding="utf-8")


if __name__ == "__main__":
    run()
