#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""物置メーカーの価格改定（2027年）と、実売価格の動き（products/price-revision-2027.html）。2026-12-28

イナバは2027年1月1日から「イナバ物置製品全般 約4〜5%」、タクボは2027年2月1日ご注文分から
「一部製品 約3%・標準組立費 約10%」の価格改定を告知している。メーカーの改定が、通販の実売価格に
いつ・どれだけ表れるかは、どこにも並んでいない。当サイトは型番ごとの実売の最安を週1回取っているので、
それを取り始めた日（基準日）と比べて、メーカーとシリーズごとに並べる。

・告知の中身は各社の公式のお知らせだけから書く（改定率はメーカーの書いたとおり。当サイトで予想しない）
・実売の比べ方：型番ごとの本体のみの最安（地域限定の出品を含む、税込）を基準日と比べる。
  ±0.1%未満は「変わらない」として数える（端数の丸めの差を除くため）。中央値を出す
・あわせて、取得のたびに data/price-history/<取得日>.json に型番ごとの最安を残す（ここが履歴の置き場）

publish.sh から呼ばれる（価格の週次更新のたびに作り直される）。
"""
import glob, importlib.util, io, json, os, statistics
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HIST = os.path.join(ROOT, "data", "price-history")
OUT = os.path.join(ROOT, "products", "price-revision-2027.html")


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


C = _load("c", os.path.join(HERE, "_common_page.py"))
PS = _load("ps", os.path.join(HERE, "build-product-sizes.py"))

CHECKED = "2026-12-28"
NOTICES = [
    ("inaba", "2027年1月1日から", "イナバ物置製品全般", "約4〜5%（機種により異なる）",
     "新しい価格は「イナバ物置総合カタログ Vol.67」に載る。",
     [("エクステリア製品価格改定のお知らせ（2026年10月9日）", "https://www.inaba-ss.co.jp/monooki/news/5250/"),
      ("『イナバ物置総合カタログ Vol.67』を発刊・WEB公開しました（2026年12月7日）", "https://www.inaba-ss.co.jp/monooki/news/5527/")]),
    ("takubo", "2027年2月1日のご注文分から", "一部製品と標準組立費",
     "製品 約3%、標準組立費 約10%",
     "一部製品の仕様変更もあわせて行う。対象製品と新価格は、田窪工業所の営業窓口に問い合わせるよう書かれている。",
     [("製品仕様変更および価格改定に関するご案内（2026年10月21日）", "https://www.e-ty.co.jp/information/2026/10/26740/")]),
    ("yodoko", "—", "—", "—",
     "ヨド物置の公式サイトのお知らせには、価格改定の告知が見当たらない。", []),
]
THRESH = 0.1


def snapshot():
    """いまの data/prices.json を履歴に残す（同じ取得日のファイルがあれば何もしない）"""
    prices, meta = PS.load_prices()
    day = meta.get("fetched_at")
    if not day:
        return
    os.makedirs(HIST, exist_ok=True)
    path = os.path.join(HIST, day + ".json")
    if os.path.exists(path):
        return
    out = {}
    for c, e in prices.items():
        r = {}
        for k in ("body", "install"):
            v = [e[x]["min"] for x in (k, k + "_lim") if e.get(x)]
            if v:
                r[k] = min(v)
        if r:
            out[c] = r
    j = {"_meta": {"fetched_at": day, "source": "Yahoo!ショッピング",
                   "note": "型番ごとの最安（税込）。body=本体のみ、install=組立込み。地域限定の出品も含む"},
         "codes": out}
    io.open(path, "w", encoding="utf-8").write(json.dumps(j, ensure_ascii=False, separators=(",", ":"), sort_keys=True))
    print("[価格の履歴] %s を残しました（%d型番）" % (os.path.relpath(path, ROOT), len(out)))


def load_hist():
    h = {}
    for f in sorted(glob.glob(os.path.join(HIST, "*.json"))):
        j = json.load(io.open(f, encoding="utf-8"))
        h[j["_meta"]["fetched_at"]] = j["codes"]
    return h


def compare(base, cur, codes):
    ch = []
    for c in codes:
        a, b = (base.get(c) or {}).get("body"), (cur.get(c) or {}).get("body")
        if a and b:
            ch.append(((b / a - 1) * 100, c))
    if not ch:
        return None
    v = [x for x, _ in ch]
    top = max(ch)
    return dict(n=len(v), up=sum(1 for x in v if x >= THRESH), down=sum(1 for x in v if x <= -THRESH),
                med=statistics.median(v), maxup=top[0], maxcode=top[1])


def pct(v):
    return ("+%.1f%%" % v) if v > 0.05 else (("%.1f%%" % v) if v < -0.05 else "0.0%")


def build():
    snapshot()
    hist = load_hist()
    days = sorted(hist)
    if not days:
        print("[価格改定] 履歴がありません"); return
    d0, d1 = days[0], days[-1]
    prods = [p for p in C.load_products() if p["sizes"]]
    by_maker = defaultdict(list)
    for p in prods:
        by_maker[p["maker"]].append(p)

    # 告知の表
    ntr = []
    for mk, when, what, rate, more, srcs in NOTICES:
        links = "<br>".join('<a href="%s" target="_blank" rel="noopener">%s</a>' % (u, C.esc(t)) for t, u in srcs) or "—"
        ntr.append('<tr><td class="l">%s</td><td class="l">%s</td><td class="l"><b>%s</b></td><td class="l">%s</td>'
                   '<td class="l">%s</td><td class="l">%s</td></tr>'
                   % (C.MAKER_JP[mk], when, rate, what, C.esc(more), links))
    notice = ('<table class="tbl"><thead><tr><th class="l">メーカー</th><th class="l">いつから</th><th class="l">改定率（公式）</th>'
              '<th class="l">対象</th><th class="l">補足</th><th class="l">出典</th></tr></thead><tbody>%s</tbody></table>'
              % "".join(ntr))

    # 取得日ごとの動き（メーカー別）
    trs = []
    for d in days[1:]:
        cells = []
        for mk in ("inaba", "takubo", "yodoko"):
            codes = [s[0] for p in by_maker[mk] for s in p["sizes"]]
            r = compare(hist[d0], hist[d], codes)
            cells.append("<td>%s</td>" % ("%d / %d型番・中央値 %s" % (r["up"], r["n"], pct(r["med"])) if r else "—"))
        trs.append('<tr><td class="l m">%s</td>%s</tr>' % (d, "".join(cells)))
    timeline = ('<table class="tbl"><thead><tr><th class="l">取得日</th><th>イナバ</th><th>タクボ</th><th>ヨドコウ</th></tr></thead>'
                '<tbody>%s</tbody></table>' % "".join(trs)) if trs else "<p>まだ基準日の1回分しかありません。</p>"

    # シリーズごと（最新の取得日 vs 基準日）
    secs = []
    for mk in ("inaba", "takubo", "yodoko"):
        rows = []
        tot = compare(hist[d0], hist[d1], [s[0] for p in by_maker[mk] for s in p["sizes"]])
        for p in by_maker[mk]:
            r = compare(hist[d0], hist[d1], [s[0] for s in p["sizes"]])
            if not r:
                continue
            name = '<a href="%s">%s</a>' % (os.path.basename(p["page"]), C.esc(p["name"])) if p.get("page") else C.esc(p["name"])
            rows.append('<tr><td class="l">%s</td><td>%d</td><td>%d</td><td>%d</td><td>%s</td><td>%s</td></tr>'
                        % (name, r["n"], r["up"], r["down"], pct(r["med"]), ("%s（%s）" % (C.esc(r["maxcode"]), pct(r["maxup"]))) if r["maxup"] >= THRESH else "—"))
        if not tot:
            head = ""
        elif not tot["up"] and tot["down"]:
            head = ("%sは、比べられた%d型番で、最安が上がった型番はなく、%d型番で下がりました（中央値 %s）。"
                    % (C.MAKER_JP[mk], tot["n"], tot["down"], pct(tot["med"])))
        elif tot["up"] or tot["down"]:
            head = ("%sは、比べられた%d型番のうち<b>%d型番で最安が上がり</b>、%d型番で下がりました（中央値 %s）。"
                    % (C.MAKER_JP[mk], tot["n"], tot["up"], tot["down"], pct(tot["med"])))
        else:
            head = "%sは、比べられた%d型番で、最安が%s%%以上動いた型番はありません。" % (C.MAKER_JP[mk], tot["n"], THRESH)
        secs.append("""
    <h3>%(mk)s</h3>
    <p>%(head)s</p>
    <table class="tbl"><thead><tr><th class="l">シリーズ</th><th>比べた型番</th><th>上がった</th><th>下がった</th><th>中央値</th><th>いちばん上がった型番</th></tr></thead>
    <tbody>%(rows)s</tbody></table>""" % dict(mk=C.MAKER_JP[mk], head=head, rows="".join(rows)))

    # いまの答えを先に：メーカーごとに、上がった型番の数
    li = []
    for mk in ("inaba", "takubo", "yodoko"):
        r = compare(hist[d0], hist[d1], [s[0] for p in by_maker[mk] for s in p["sizes"]])
        if r:
            li.append("<li><b>%s</b>：%d型番のうち%s（%s → %s）</li>" % (C.MAKER_JP[mk], r["n"],
                      "%d型番で最安が上がりました。中央値は%s" % (r["up"], pct(r["med"])) if r["up"] else "最安が上がった型番はありません", d0, d1))
    now = "<ul>%s</ul>" % "".join(li)

    title = "物置の値上げはいつから？ 2027年のイナバ・タクボの価格改定と、実売価格の動き"
    desc = ("物置の値上げは、イナバが2027年1月1日から約4〜5%%、タクボが2027年2月1日ご注文分から製品約3%%・標準組立費約10%%。ヨドコウの告知は見当たりません。"
            "通販の実売価格がどれだけ上がったかも、型番ごとの最安で週1回並べています（最新 %s）。" % d1)
    url = C.SITE + "products/price-revision-2027.html"
    body = """
    <div class="page-head">
      <p class="page-kicker">Price — 価格改定の記録</p>
      <h1 class="page-title">物置の値上げはいつから？ 2027年の価格改定と、実売価格の動き</h1>
      <p class="page-lead">イナバは<b>2027年1月1日から約4〜5%%</b>、タクボは<b>2月1日のご注文分から製品 約3%%・標準組立費 約10%%</b>の値上げを告知しています。ヨドコウの告知は見当たりません。メーカーの改定が通販の実売価格にいつ・どれだけ表れるかを、<b>型番ごとの最安を週1回取って</b>並べています（最新の取得 %(d1)s）。</p>
    </div>

    <h2>いつから、どれだけ上がるか（各社の告知）</h2>
    <p>各社の公式のお知らせに書かれているとおりです（%(checked)s に確認）。</p>
    %(notice)s

    <h2>通販の値段は、もう上がっているか</h2>
    %(now)s
    <p>型番ごとの<b>本体のみの最安</b>（Yahoo!ショッピング、地域限定の出品を含む、税込）を、当サイトが価格を取り始めた <b>%(d0)s</b> の値と比べています。±%(th)s%%未満の動きは「変わらない」として数え、変化率は中央値です。メーカーの価格（希望小売価格）ではなく、各販売店が付けている価格なので、改定が反映される時期は出品ごとに違います。</p>
    <h3>取得日ごと（%(d0)s から最安が上がった型番の数）</h3>
    %(timeline)s
    <h3 style="margin-top:28px">シリーズごと（%(d0)s → %(d1)s）</h3>
    %(secs)s

    <p class="note">型番ごとのいまの最安と販売店へのリンクは、各シリーズの製品ページか、メーカーごとのカタログ（<a href="catalog-inaba.html">イナバ</a>・<a href="catalog-takubo.html">タクボ</a>・<a href="catalog-yodoko.html">ヨドコウ</a>）から型番を選ぶと見られます。このページは価格の週次更新のたびに作り直しています。</p>
""" % dict(now=now, d0=d0, d1=d1, checked=CHECKED, notice=notice, timeline=timeline, secs="".join(secs), th=THRESH)
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "トップ", "item": C.SITE},
        {"@type": "ListItem", "position": 2, "name": "製品", "item": C.SITE + "products/"},
        {"@type": "ListItem", "position": 3, "name": "物置の価格改定（2027年）"}]}
    page = C.shell(title, desc, url, "../",
                   '<a href="../">トップ</a><span>/</span><a href="./">製品</a><span>/</span>物置の価格改定（2027年）',
                   body, C.load_style(), [json.dumps(crumb, ensure_ascii=False, indent=2)])
    old = io.open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    if old != page:
        io.open(OUT, "w", encoding="utf-8").write(page)
    print("[価格改定] products/price-revision-2027.html（基準 %s → 最新 %s、履歴 %d 回）" % (d0, d1, len(days)))


if __name__ == "__main__":
    build()
