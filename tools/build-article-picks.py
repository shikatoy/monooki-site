#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""記事の本文の終わりに「条件で並べた型番と実売の最安」の表を入れる。2026-12-28

GA4（11/30〜12/27）では、記事は表示があるのに提携リンクのクリックが0回だった
（床の耐荷重の記事18回、断熱物置の記事17回など）。記事の話題に合う条件で型番を並べ、
実売の最安と販売店へのリンクを付ける。「おすすめ」ではなく、条件と価格で並べるだけ（CLAUDE.md 方針3）。

対象の記事と並べ方は PICKS に書く。差し込む場所は、本文の最後（</article> の直前の </div> の前）。
<!-- AUTO_PICKS_START --> 〜 <!-- AUTO_PICKS_END --> の中だけを書き換える。publish.sh から呼ばれる。
"""
import importlib.util, io, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BEG, END = "<!-- AUTO_PICKS_START -->", "<!-- AUTO_PICKS_END -->"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


C = _load("c", os.path.join(HERE, "_common_page.py"))
PS = _load("ps", os.path.join(HERE, "build-product-sizes.py"))


def fm(v):
    return format(int(round(v)), ",")


def lowest(e):
    e = e or {}
    for keys in (("body", "body_lim"), ("install", "install_lim")):
        v = [e[k]["min"] for k in keys if e.get(k)]
        if v:
            return min(v)
    return None


def cheapest(codes, prices):
    c = [(lowest(prices.get(x)), x) for x in codes]
    c = [t for t in c if t[0]]
    return min(c) if c else (None, None)


def series_link(p):
    return ('<a href="../%s">%s %s</a>' % (p["page"], C.MAKER_JP[p["maker"]], C.esc(p["name"]))
            if p.get("page") else "%s %s" % (C.MAKER_JP[p["maker"]], C.esc(p["name"])))


def pick_floor(prods, prices, meta):
    kg = C.floor_load()
    dims = {s[0]: (p, s) for p in prods for s in p["sizes"]}
    rows = []
    for th in (500, 1000, 2000, 3000, 4000):
        codes = [c for c, v in kg.items() if v >= th and c in dims]
        lo, c = cheapest(codes, prices)
        if not c:
            continue
        p, s = dims[c]
        rows.append('<tr><td class="l">%skg 以上</td><td>%d</td><td class="l">%s<br><small>%s</small></td><td>%skg</td>'
                    '<td>%s×%s×%s</td>%s</tr>'
                    % (fm(th), len(codes), PS._code_link(c), series_link(p), fm(kg[c]), fm(s[1]), fm(s[2]), fm(s[3]),
                       PS._price_cell(c, prices)))
    head = "床の耐荷重が型番ごとに出ている型番の中で、実売がいちばん安いもの"
    lead = ("型番ごとの床の耐荷重（全体で何kgまで）を公式に出しているのはタクボだけなので、ここではタクボの%d型番から、"
            "耐荷重の条件ごとに実売の最安がいちばん安い型番を並べています。" % len([c for c in kg if c in dims]))
    tbl = ('<table class="tbl"><thead><tr><th class="l">床の耐荷重（型番ごと・公式）</th><th>当てはまる型番</th>'
           '<th class="l">実売がいちばん安い型番</th><th>その型番の耐荷重</th><th>屋根を含む外形<br><small>間口×奥行×高さ</small></th>'
           '<th>実売の最安</th></tr></thead><tbody>%s</tbody></table>' % "".join(rows))
    return head, lead, tbl


def pick_insulated(prods, prices, meta):
    rows = []
    ps = [p for p in prods if p["cat"] == "断熱物置"]
    for p in sorted(ps, key=lambda p: cheapest([s[0] for s in p["sizes"]], prices)[0] or 10 ** 9):
        lo, c = cheapest([s[0] for s in p["sizes"]], prices)
        ws = [s[1] for s in p["sizes"]]; ds = [s[2] for s in p["sizes"]]
        rows.append('<tr><td class="l">%s</td><td>%d</td><td>%s〜%s × %s〜%s</td><td class="l">%s</td>%s</tr>'
                    % (series_link(p), len(p["sizes"]), fm(min(ws)), fm(max(ws)), fm(min(ds)), fm(max(ds)),
                       PS._code_link(c) if c else "—", PS._price_cell(c, prices) if c else "<td>—</td>"))
    head = "いま選べる断熱物置と、実売の最安"
    lead = ("3社のいまのラインアップで断熱材の入っているシリーズを、いちばん安い型番の実売の最安が安い順に並べています"
            "（どれもイナバです）。")
    tbl = ('<table class="tbl"><thead><tr><th class="l">シリーズ</th><th>型番</th><th>屋根を含む外形の範囲<br><small>間口 × 奥行</small></th>'
           '<th class="l">実売がいちばん安い型番</th><th>実売の最安</th></tr></thead><tbody>%s</tbody></table>' % "".join(rows))
    return head, lead, tbl


PICKS = {
    "monooki-floor-load": pick_floor,
    "monooki-insulated-generation": pick_insulated,
}


def build():
    prods = [p for p in C.load_products() if p["sizes"]]
    prices, meta = PS.load_prices()
    n = 0
    for slug, fn in PICKS.items():
        path = os.path.join(ROOT, "articles", slug + ".html")
        s = io.open(path, encoding="utf-8").read()
        PS._AFF_SEEN.clear()
        head, lead, tbl = fn(prods, prices, meta)
        note = PS._price_note(meta, meta.get("sources") or ["yahoo"])
        box = ('%s\n        <section class="picks">\n          <style>.picks td.pc{white-space:nowrap}.picks td.pc small{display:block;font-size:11px;color:#6b6b6b;line-height:1.5}.picks .tbl{margin:14px 0}</style>\n          <h2>%s</h2>\n          <p>%s</p>\n          %s\n'
               '          <p class="note">%s</p>\n        </section>\n        %s'
               % (BEG, head, lead, tbl, note, END))
        if BEG in s:
            s2 = re.sub(re.escape(BEG) + r".*?" + re.escape(END), lambda m: box, s, flags=re.S)
        else:
            anchor = "\n      </div>\n    </article>"
            if s.count(anchor) != 1:
                print("  [飛ばす] 差し込む場所が見つからない:", slug); continue
            s2 = s.replace(anchor, "\n\n        " + box + anchor, 1)
        if s2 != s:
            io.open(path, "w", encoding="utf-8").write(s2); n += 1
    print("[記事の価格の表] %d 本（対象 %d 本）" % (n, len(PICKS)))


if __name__ == "__main__":
    build()
