#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""メーカーごとの「カタログ」ページを作る（products/catalog-<maker>.html）。2026-12-28

「イナバ物置 カタログ」のように、メーカー名＋カタログで探す人が多い（「サイズ」の十数倍）。
その人に向けて、1メーカー1ページで
  ・公式のカタログ（デジタルカタログ・カタログ請求）への入口
  ・シリーズの一覧（区分・扉・型番数・屋根を含む外形の範囲・実売の最安の範囲）
  ・シリーズごとの寸法表（カタログと同じく、間口を横・奥行を縦に並べ、ます目に型番と実売の最安）
を並べる。メーカーの希望小売価格は載せない（価格は API で取った実売価格だけ。CLAUDE.md 方針1）。
データは index.html の PRODUCTS、data/body-dims.json、data/prices.json だけ。

publish.sh から呼ばれる。
"""
import importlib.util, io, json, os, re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


C = _load("c", os.path.join(HERE, "_common_page.py"))
PS = _load("ps", os.path.join(HERE, "build-product-sizes.py"))

# 公式のカタログ（2026-12-28 に各社のサイトで確認。版が変わったら書き換える）
OFFICIAL = {
    "inaba": {"slug": "inaba", "label": "イナバ物置", "catalog": "イナバ物置 2027 総合カタログ Vol.67",
              "view": ("デジタルカタログ", "https://www.inaba-ss.co.jp/monooki/support/ebook/"),
              "order": ("カタログ請求", "https://www.inaba-ss.co.jp/form/catalog/")},
    "takubo": {"slug": "takubo", "label": "タクボ物置", "catalog": "タクボ エクステリア総合カタログ 2026 vol.1",
               "view": ("デジタルカタログ", "https://www.e-ty.co.jp/catalog/exterior/"),
               "order": ("資料請求", "https://www.e-ty.co.jp/shiryo/")},
    "yodoko": {"slug": "yodoko", "label": "ヨド物置", "catalog": "ヨドコウ 2026 vol.2 エクステリア総合カタログ",
               "view": ("WEBカタログ", "https://www.yodomonooki.jp/catalog/"),
               "order": ("カタログ請求", "https://yodoko-official-form.spiral-site.com/catalog")},
}
CHECKED = "2026-12-28"
KUBUN_ORDER = ["小型（収納庫）", "中型・大型", "断熱物置", "バイク車庫", "ガレージ"]


def slug(code):
    return re.sub(r"[^A-Za-z0-9_-]", "_", code.replace("+", "_"))


def fm(v):
    return format(int(round(v)), ",")


def lowest(e):
    """(最安, 種類)。本体のみ（地域限定を含む）を優先し、無ければ組立込み"""
    e = e or {}
    for keys, kind in ((("body", "body_lim"), "本体"), (("install", "install_lim"), "組立込み")):
        vals = [e[k]["min"] for k in keys if e.get(k)]
        if vals:
            return min(vals), kind
    return None, None


def rng(vals):
    lo, hi = min(vals), max(vals)
    return fm(lo) if lo == hi else "%s〜%s" % (fm(lo), fm(hi))


def build():
    prods = [p for p in C.load_products() if p["sizes"]]
    prices, meta = PS.load_prices()
    day = meta.get("fetched_at", "")
    codepages = {os.path.basename(f)[:-5] for f in os.listdir(os.path.join(ROOT, "code")) if f.endswith(".html")}
    style = C.load_style()
    made = []
    for mk, off in OFFICIAL.items():
        ps = [p for p in prods if p["maker"] == mk]
        ps.sort(key=lambda p: (KUBUN_ORDER.index(C.KUBUN.get(p["cat"], "中型・大型"))
                               if C.KUBUN.get(p["cat"]) in KUBUN_ORDER else 9, p["id"]))
        maker = C.MAKER_JP[mk]
        n_codes = sum(len(p["sizes"]) for p in ps)
        n_price = sum(1 for p in ps for s in p["sizes"] if lowest(prices.get(s[0]))[0])
        other = " ／ ".join('<a href="catalog-%s.html">%sのカタログ</a>' % (o["slug"], o["label"])
                            for k, o in OFFICIAL.items() if k != mk)

        # シリーズの一覧
        rows = []
        for p in ps:
            ws = [s[1] for s in p["sizes"]]; ds = [s[2] for s in p["sizes"]]; hs = [s[3] for s in p["sizes"]]
            los = [lowest(prices.get(s[0]))[0] for s in p["sizes"]]
            los = [x for x in los if x]
            rows.append('<tr><td class="l"><a href="#%s">%s</a></td><td class="l">%s</td><td>%d</td>'
                        '<td class="m">%s × %s × %s</td><td>%s</td></tr>'
                        % (p["id"], C.esc(p["name"]), C.esc(C.KUBUN.get(p["cat"], p["cat"])), len(p["sizes"]),
                           rng(ws), rng(ds), rng(hs),
                           ("%s〜%s円" % (fm(min(los)), fm(max(los))) if len(los) > 1 else
                            ("%s円" % fm(los[0]) if los else "—"))))
        summary = ('<table class="tbl"><thead><tr><th class="l">シリーズ</th><th class="l">区分</th><th>型番数</th>'
                   '<th>間口 × 奥行 × 高さ（mm）</th><th>実売の最安</th></tr></thead><tbody>%s</tbody></table>'
                   % "".join(rows))

        # シリーズごとの寸法表（間口を横、奥行を縦）
        secs = []
        for p in ps:
            grid = defaultdict(list)
            for c, w, d, h in p["sizes"]:
                grid[(w, d)].append((h, c))
            ws = sorted({w for w, d in grid}); ds = sorted({d for w, d in grid})
            head = "".join("<th>%s</th>" % fm(w) for w in ws)
            body = []
            for d in ds:
                cells = []
                for w in ws:
                    items = sorted(grid.get((w, d), []))
                    if not items:
                        cells.append('<td class="cg-x"></td>'); continue
                    parts = []
                    for h, c in items:
                        lo, kind = lowest(prices.get(c))
                        name = ('<a href="../code/%s.html">%s</a>' % (slug(c), C.esc(c))
                                if slug(c) in codepages else C.esc(c))
                        parts.append('<span class="cg-c">%s<small>高さ%s%s</small></span>'
                                     % (name, fm(h), ("・%s円%s" % (fm(lo), "" if kind == "本体" else "（組立込み）")) if lo else ""))
                    cells.append("<td>%s</td>" % "".join(parts))
                body.append('<tr><th class="cg-d">%s</th>%s</tr>' % (fm(d), "".join(cells)))
            door = ('<p class="cg-door">扉：%s</p>' % C.esc(p["door"])) if p.get("door") else ""
            prod = ('<a href="../%s">%s %s の製品ページ</a>（仕様・サイズ一覧・寸法の近い他社）'
                    % (p["page"], maker, C.esc(p["name"]))) if p.get("page") else ""
            secs.append("""
    <section class="cg-sec" id="%(id)s">
      <h3>%(name)s <small>%(cat)s・%(n)d型番</small></h3>
      %(door)s
      <div class="cg-wrap"><table class="tbl cg"><thead><tr><th class="cg-corner">奥行＼間口</th>%(head)s</tr></thead>
      <tbody>%(body)s</tbody></table></div>
      <p class="note">%(prod)s</p>
    </section>""" % dict(id=p["id"], name=C.esc(p["name"]), cat=C.esc(p["cat"]), n=len(p["sizes"]),
                         door=door, head=head, body="".join(body), prod=prod))

        title = "%sのカタログ｜全%dシリーズ・%s型番の寸法と実売価格" % (off["label"], len(ps), format(n_codes, ","))
        desc = ("%sの物置・収納庫・バイク車庫・ガレージ 全%dシリーズ・%s型番を、カタログと同じ間口×奥行の表で並べました。"
                "ます目の型番から寸法・図面・実売価格のページへ進めます。公式のデジタルカタログとカタログ請求の入口も載せています。"
                % (off["label"], len(ps), format(n_codes, ",")))
        url = C.SITE + "products/catalog-%s.html" % off["slug"]
        body_html = """
    <div class="page-head">
      <p class="page-kicker">Catalog — メーカーで調べる</p>
      <h1 class="page-title">%(label)sのカタログ</h1>
      <p class="page-lead">%(maker)sの<b>%(ns)dシリーズ・%(nc)s型番</b>を、カタログと同じく間口を横・奥行を縦にした表で並べています。ます目の型番を押すと、その型番の寸法・公式の図面・実売価格のページに進みます。</p>
    </div>

    <h2>公式のカタログ</h2>
    <p>いま出ているのは「%(catalog)s」です（%(checked)s に%(maker)sのサイトで確認）。紙のカタログは郵送で取り寄せられます。</p>
    <ul class="cg-off">
      <li><a href="%(vurl)s" target="_blank" rel="noopener">%(vlabel)s（%(maker)s）</a></li>
      <li><a href="%(ourl)s" target="_blank" rel="noopener">%(olabel)s（%(maker)s）</a></li>
    </ul>
    <p class="note">このページの価格は、カタログに載っているメーカーの価格ではありません。Yahoo!ショッピングに出ている、型番が一致する出品の最安です（%(day)s 時点、税込、送料は出品ごとに異なります）。本体のみの出品が無い型番は、組立込みの値に「（組立込み）」と添えています。%(nprice)s型番に価格があります。</p>

    %(rev)s
    <h2>シリーズの一覧</h2>
    %(summary)s%(hist)s
    <p class="note">間口・奥行は屋根を含む外形、高さは本体のいちばん高いところです。設置するときは本体の下に基礎ブロック（基本 高さ約10cm）を敷くため、実際の高さは高さ＋約10cmになります。</p>

    <h2>シリーズごとの寸法表</h2>
    <p>縦が奥行、横が間口（どちらも屋根を含む外形、mm）です。同じ間口・奥行で高さ違いがある場合は、ます目に並べています。</p>
    %(secs)s

    <p>%(other)s ／ <a href="codes.html">型番から探す</a> ／ <a href="../size/">寸法から探す</a> ／ <a href="./">製品一覧</a></p>
""" % dict(label=off["label"], maker=maker, ns=len(ps), nc=format(n_codes, ","), catalog=off["catalog"],
           checked=CHECKED, vurl=off["view"][1], vlabel=off["view"][0], ourl=off["order"][1], olabel=off["order"][0],
           day=day, nprice=format(n_price, ","), summary=summary, secs="".join(secs), other=other,
           rev=({"inaba": '<p>イナバは2027年1月1日から価格を改定すると告知しています（約4〜5%、機種により異なる）。実売価格の動きは<a href="price-revision-2027.html">物置の価格改定（2027年）</a>にまとめています。</p>',
                 "takubo": '<p>タクボは2027年2月1日のご注文分から価格を改定すると告知しています（一部製品 約3%、標準組立費 約10%）。実売価格の動きは<a href="price-revision-2027.html">物置の価格改定（2027年）</a>にまとめています。</p>'}.get(mk, "")),
           hist=('\n    <p>使っている物置が昔の世代（エスモ ESA〜ESE、エルモ LMA〜LMC、ヨド蔵など）の場合は、'
                 '<a href="yodoko-history.html">ヨド物置の機種の見分け方</a>で販売期間と後継を確かめられます。</p>'
                 if mk == "yodoko" else ""))
        coll = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc,
                "url": url, "inLanguage": "ja",
                "isPartOf": {"@type": "WebSite", "name": C.NAME, "url": C.SITE}}
        crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "トップ", "item": C.SITE},
            {"@type": "ListItem", "position": 2, "name": "製品", "item": C.SITE + "products/"},
            {"@type": "ListItem", "position": 3, "name": "%sのカタログ" % off["label"]}]}
        page = C.shell(title, desc, url, "../",
                       '<a href="../">トップ</a><span>/</span><a href="./">製品</a><span>/</span>%sのカタログ' % off["label"],
                       body_html, style + CSS,
                       [json.dumps(coll, ensure_ascii=False, indent=2), json.dumps(crumb, ensure_ascii=False, indent=2)])
        path = os.path.join(ROOT, "products", "catalog-%s.html" % off["slug"])
        old = io.open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if old != page:
            io.open(path, "w", encoding="utf-8").write(page)
        made.append("%s %dシリーズ・%d型番" % (off["label"], len(ps), n_codes))
    print("[カタログ] " + "／".join(made))


CSS = """
<style>
  /* AUTO_CATALOG_CSS（build-catalog.py） */
  .cg-off { margin: 8px 0; padding-left: 1.2em; }
  .cg-off li { margin: 4px 0; }
  .cg-sec { margin: 28px 0 36px; }
  .cg-sec h3 small { font-weight: 400; font-size: 13px; color: var(--mute, #6b6b6b); margin-left: 6px; }
  .cg-door { margin: 4px 0 8px; font-size: 13px; color: var(--mute, #6b6b6b); }
  .cg-wrap { overflow-x: auto; }
  table.cg th, table.cg td { vertical-align: top; white-space: nowrap; font-size: 13px; text-align: left; }
  table.cg .cg-corner { font-size: 11px; font-weight: 400; color: var(--mute, #6b6b6b); }
  table.cg .cg-d { text-align: right; }
  table.cg .cg-x { background: var(--paper2, #f6f5f1); }
  .cg-c { display: block; margin: 2px 0 6px; }
  .cg-c small { display: block; font-size: 11px; color: var(--mute, #6b6b6b); }
</style>
"""

if __name__ == "__main__":
    build()
