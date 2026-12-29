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


def pick_bousai(prods, prices, meta):
    """防災倉庫の記事（2026-12-29）。メーカーが防災倉庫のページで挙げている型番・シリーズだけを並べる。"""
    byid = {p["id"]: p for p in prods}
    code2p = {s[0]: (p, s) for p in prods for s in p["sizes"]}
    rows = []

    def row(label, p, c):
        s = next(x for x in p["sizes"] if x[0] == c)
        return ('<tr><td class="l">%s</td><td class="l">%s<br><small>%s</small></td><td>%s×%s×%s</td>%s</tr>'
                % (label, PS._code_link(c), series_link(p), fm(s[1]), fm(s[2]), fm(s[3]), PS._price_cell(c, prices)))
    for c in ("FS-1809S", "FS-2218S"):
        if c in code2p:
            rows.append(row("イナバが防災倉庫の製品例に挙げている型番", code2p[c][0], c))
    for pid, label in (("i-fp", "イナバが防災倉庫向けに挙げているシリーズ（断熱材付）"),
                       ("i-mjx", "イナバが「自宅で防災用品をコンパクトに」として挙げているシリーズ"),
                       ("i-smx", "イナバが防災倉庫向けに挙げているシリーズ（断熱構造）"),
                       ("i-fb", "イナバが「地域単位での大規模備蓄」として挙げているシリーズ")):
        p = byid.get(pid)
        if not p:
            continue
        lo, c = cheapest([x[0] for x in p["sizes"]], prices)
        if c:
            rows.append(row(label + "の中で実売がいちばん安い型番", p, c))
    head = "メーカーが防災倉庫として挙げている型番と、実売の最安"
    lead = ("イナバの防災倉庫のページに名前が出ている型番・シリーズだけを並べています。"
            "シリーズで挙げられているものは、その中で実売の最安がいちばん安い型番です。"
            "ヨドコウのエルモ地震時自動解錠装置付き防災倉庫は、側面扉タイプなど装置を付けられない型があり、"
            "型番ごとに確かめられないため表に入れていません。防災向けオプションの価格は含みません。")
    tbl = ('<table class="tbl"><thead><tr><th class="l">メーカーの挙げ方</th><th class="l">型番</th>'
           '<th>屋根を含む外形<br><small>間口×奥行×高さ</small></th><th>実売の最安</th></tr></thead><tbody>%s</tbody></table>'
           % "".join(rows))
    return head, lead, tbl


def pick_kumitate(prods, prices, meta):
    """組立込みの記事（2026-12-29）。メーカー別に、組立込みの出品がある型番の数と、本体だけの出品との違いを並べる。"""
    rows = []
    tot = [0, 0, 0, 0]
    for mk in ("inaba", "yodoko", "takubo"):
        codes = [s[0] for p in prods if p["maker"] == mk for s in p["sizes"]]
        body = sum(1 for c in codes if (prices.get(c) or {}).get("body") or (prices.get(c) or {}).get("body_lim"))
        inst = sum(1 for c in codes if (prices.get(c) or {}).get("install"))
        lim = sum(1 for c in codes if (prices.get(c) or {}).get("install_lim") and not (prices.get(c) or {}).get("install"))
        for i, v in enumerate((len(codes), body, inst, lim)):
            tot[i] += v
        rows.append('<tr><td class="l">%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                    % (C.MAKER_JP[mk], fm(len(codes)), fm(body), fm(inst), fm(lim)))
    rows.append('<tr><td class="l"><b>合計</b></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % tuple(fm(v) for v in tot))
    head = "組立込みの出品がある型番の数（Yahoo!ショッピング）"
    lead = ("当サイトの型番索引にある型番のうち、本体だけの出品と組立込みの出品がそれぞれ見つかった型番の数です。"
            "組立込みは、出品名に「組立込」「組立設置込」「施工込」などと書かれたもので、「別途組立」「追加料金で組立」などは本体だけの出品に数えています。"
            "地域を限った出品だけの型番は、右の列に分けています。")
    tbl = ('<table class="tbl"><thead><tr><th class="l">メーカー</th><th>型番索引の型番</th><th>本体だけの出品がある<br><small>地域限定を含む</small></th>'
           '<th>組立込みの出品がある<br><small>出品名に地域の限定がないもの</small></th><th>組立込みは地域限定の出品だけ</th></tr></thead><tbody>%s</tbody></table>'
           % "".join(rows))
    note = ("Yahoo!ショッピングの出品を %s に調べた数です。同じ型番で多雪型・豪雪型が選べるものは一般型で数えています。"
            "出品は日々変わります。<br>"
            % C.esc(meta.get("fetched_at", ""))) + PS.YAHOO_CREDIT
    return head, lead, tbl, note


def pick_depth(prods, prices, meta):
    """奥行の記事（2026-12-29）。屋根を含む奥行の帯ごとに、型番数・中の奥行・外との差・実売の最安を並べる。"""
    inn = C.load_inner()
    rows = []
    bands = ((0, 600), (600, 900), (900, 1200), (1200, 1500), (1500, 2000), (2000, 3000), (3000, 10 ** 6))
    ps = [p for p in prods if p["cat"] not in ("ガレージ", "バイク車庫")]
    for lo, hi in bands:
        cs = [(p, s) for p in ps for s in p["sizes"] if lo <= s[2] < hi]
        if not cs:
            continue
        wi = [(s[2], inn[s[0]][1]) for p, s in cs if s[0] in inn]
        lab = ("%s mm 未満" % fm(hi)) if lo == 0 else ("%s mm 以上" % fm(lo) if hi >= 10 ** 6 else "%s〜%s mm" % (fm(lo), fm(hi - 1)))
        inner = ("%s〜%s mm" % (fm(min(x[1] for x in wi)), fm(max(x[1] for x in wi)))) if wi else "—"
        diff = ("%s〜%s mm" % (fm(min(x[0] - x[1] for x in wi)), fm(max(x[0] - x[1] for x in wi)))) if wi else "—"
        lo_p, c = cheapest([s[0] for p, s in cs], prices)
        if c:
            p, s = next((p, s) for p, s in cs if s[0] == c)
            cell = '<td class="l">%s<br><small>%s・奥行%s mm</small></td>%s' % (PS._code_link(c), series_link(p), fm(s[2]), PS._price_cell(c, prices))
        else:
            cell = "<td>—</td><td>—</td>"
        rows.append('<tr><td class="l">%s</td><td>%d</td><td>%d</td><td>%s</td><td>%s</td>%s</tr>'
                    % (lab, len(cs), len(wi), inner, diff, cell))
    head = "屋根を含む奥行ごとの、中の奥行と実売の最安"
    lead = ("当サイトの型番索引（ガレージとバイク車庫を除く）を、屋根を含む奥行で分けました。中の奥行は、メーカーが内寸を公開している型番だけの値です。"
            "「外との差」は、屋根を含む奥行から中の奥行を引いた値です。")
    tbl = ('<table class="tbl"><thead><tr><th class="l">屋根を含む奥行</th><th>型番</th><th>内寸が公開されている型番</th>'
           '<th>中の奥行</th><th>外との差</th><th class="l">実売がいちばん安い型番</th><th>実売の最安</th></tr></thead><tbody>%s</tbody></table>'
           % "".join(rows))
    return head, lead, tbl


BIKE_SER = (("i-fxn", "HD|SD", "土間"), ("i-fxn", "HY", "床付"), ("i-dm", "HD", "土間"), ("i-dm", "HY", "床付"), ("t-bs", "", "床付"),
            ("i-ff", "HD", "土間"), ("i-ff", "HY", "床付"), ("t-nde", "", "床付"), ("t-ws", "", "公式に床の耐荷重の記載なし"), ("y-lod", "", "床付・土間を選ぶ"))


def pick_bike(prods, prices, meta):
    """バイクの記事（2026-12-29）。シャッターの型だけ。シリーズと床の別に、内寸の奥行・開口・実売の最安。あわせてバイクの全長ごとの最安"""
    inn = C.load_inner(); by = {p["id"]: p for p in prods}
    rows, allc = [], []
    for pid, suf, floor in BIKE_SER:
        p = by.get(pid)
        cs = [x for x in (p["sizes"] if p else []) if not suf or re.search(r"(%s)[AB]?$" % suf, x[0])]
        wi = [inn[x[0]] for x in cs if x[0] in inn]
        lo, c = cheapest([x[0] for x in cs], prices)
        if not c or not wi:
            continue
        allc += [(x[0], p, floor) for x in cs if x[0] in inn]
        rng = lambda i: ("%s〜%s" % (fm(min(v[i] for v in wi if v[i])), fm(max(v[i] for v in wi if v[i])))) if min(v[i] for v in wi if v[i]) != max(v[i] for v in wi if v[i]) else fm(max(v[i] for v in wi if v[i]))
        rows.append('<tr><td class="l">%s</td><td class="l">%s</td><td>%s</td><td>%s</td><td>%s</td><td class="l">%s</td>%s</tr>'
                    % (series_link(p), floor, rng(1), rng(3), rng(4), PS._code_link(c), PS._price_cell(c, prices)))
    r2 = []
    for L in (1800, 2000, 2200, 2400, 2600):
        ok = [t for t in allc if inn[t[0]][1] >= L + 300]
        lo, c = cheapest([t[0] for t in ok], prices)
        if c:
            p, floor = next((t[1], t[2]) for t in ok if t[0] == c); v = inn[c]
            r2.append('<tr><td class="l">%smm まで</td><td>%d</td><td class="l">%s<br><small>%s・%s</small></td><td>%s×%s</td><td>%s×%s</td>%s</tr>'
                      % (fm(L), len(ok), PS._code_link(c), series_link(p), floor, fm(v[0]), fm(v[1]), fm(v[3]) if v[3] else "—", fm(v[4]), PS._price_cell(c, prices)))
    head = "バイクを入れられるシャッターの型と、実売の最安"
    lead = ("3社のシャッター付きの物置・バイク車庫を、床の別に並べました。寸法は公式の内寸と開口で、単位はmmです。"
            "土間の型は、本体の値段のほかに基礎とコンクリートの工事が要ります。")
    tbl = ('<table class="tbl"><thead><tr><th class="l">シリーズ</th><th class="l">床</th><th>中の奥行</th><th>入口の幅</th><th>入口の高さ</th>'
           '<th class="l">実売がいちばん安い型番</th><th>実売の最安</th></tr></thead><tbody>%s</tbody></table>'
           '<h3 style="margin-top:28px;font-weight:700">バイクの全長から見る</h3><p>バイクの全長に、シャッターとの間の30cm（イナバの取扱説明書が空けるよう書いている寸法）を足した長さが、中の奥行に収まる型番です。横幅は、入口の幅とハンドルの幅を比べてください。</p>'
           '<table class="tbl"><thead><tr><th class="l">バイクの全長</th><th>収まる型番</th><th class="l">その中で実売がいちばん安い型番</th><th>内寸<br><small>間口×奥行</small></th><th>入口<br><small>幅×高さ</small></th><th>実売の最安</th></tr></thead><tbody>%s</tbody></table>'
           % ("".join(rows), "".join(r2)))
    return head, lead, tbl


def pick_tatami(prods, prices, meta):
    """畳数の記事（2026-12-29）。本体の床面積÷1.62㎡ を畳数とし、近い型番を並べる"""
    bd = C.load_body(); rows = []
    ps = [p for p in prods if p["cat"] not in ("ガレージ", "バイク車庫", "宅配ボックス", "駐輪スペース付き物置")]
    al = [(p, s, bd[s[0]][0] * bd[s[0]][1] / 1e6 / 1.62) for p in ps for s in p["sizes"]]
    for n in (0.5, 1, 1.5, 2, 2.5, 3, 4, 4.5, 6, 8):
        cs = [t for t in al if abs(t[2] - n) <= 0.2]
        if not cs:
            continue
        lo, c = cheapest([t[1][0] for t in cs], prices)
        ws = sorted(set((bd[t[1][0]][0], bd[t[1][0]][1]) for t in cs), key=lambda q: q[0])
        a, b = ws[0], ws[-1]
        shape = "%s×%s 〜 %s×%s" % (fm(a[0] / 10), fm(a[1] / 10), fm(b[0] / 10), fm(b[1] / 10)) if a != b else "%s×%s" % (fm(a[0] / 10), fm(a[1] / 10))
        if c:
            p, s, v = next(t for t in cs if t[1][0] == c)
            cell = '<td class="l">%s<br><small>%s・本体%s×%scm（%.1f畳）</small></td>%s' % (PS._code_link(c), series_link(p), fm(bd[c][0] / 10), fm(bd[c][1] / 10), v, PS._price_cell(c, prices))
        else:
            cell = "<td>—</td><td>—</td>"
        nm = {0.5: "半畳", 1.5: "1畳半", 2.5: "2畳半", 4.5: "4畳半"}.get(n, "%d畳" % n)
        rows.append('<tr><td class="l">%s</td><td>%.2f㎡</td><td>%d</td><td>%s</td>%s</tr>' % (nm, n * 1.62, len(cs), shape, cell))
    head = "畳数ごとの、物置の大きさと実売の最安"
    lead = ("本体の間口×奥行を1畳＝1.62㎡で割って畳数にし、それぞれの畳数から±0.2畳に入る型番を数えました（ガレージ・バイク車庫・宅配ボックスと、開放スペースの付いた型は除く）。"
            "「本体の大きさ」は、いちばん間口の狭い型番と、いちばん広い型番です。")
    tbl = ('<table class="tbl"><thead><tr><th class="l">畳数</th><th>広さ</th><th>型番</th><th>本体の大きさ（間口×奥行 cm）</th><th class="l">実売がいちばん安い型番</th><th>実売の最安</th></tr></thead><tbody>%s</tbody></table>'
           % "".join(rows))
    return head, lead, tbl


PICKS = {
    "monooki-floor-load": pick_floor,
    "monooki-insulated-generation": pick_insulated,
    "monooki-bousai-souko": pick_bousai,
    "monooki-kumitate-irai": pick_kumitate,
    "monooki-okuyuki-naisun": pick_depth,
    "monooki-bike": pick_bike,
    "monooki-tatami": pick_tatami,
}


def build():
    prods = [p for p in C.load_products() if p["sizes"]]
    prices, meta = PS.load_prices()
    n = 0
    for slug, fn in PICKS.items():
        path = os.path.join(ROOT, "articles", slug + ".html")
        s = io.open(path, encoding="utf-8").read()
        PS._AFF_SEEN.clear()
        res = fn(prods, prices, meta)
        head, lead, tbl = res[:3]
        note = res[3] if len(res) > 3 else PS._price_note(meta, meta.get("sources") or ["yahoo"])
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
