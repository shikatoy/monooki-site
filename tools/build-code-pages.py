#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""型番ごとのページを作る（code/<型番>.html）。2026-12-12

見積書や販売店の商品名にある型番で引く人に向けて、1型番1ページで
  ・屋根を含む外形と本体の寸法、床面積、公式の内寸・開口
  ・実売の最安（Yahoo!ショッピング。取得日・税込・本体のみか組立込みか・地域限定の有無を添える）
  ・メーカー公式の図面（PDF）とダウンロードページへのリンク（data/official-drawings.json。2026-12-24）
  ・同じシリーズで寸法が近い型番、寸法が近い他社の型番
を並べる。データは index.html の PRODUCTS／INNER、data/body-dims.json、data/prices.json、
data/official-drawings.json だけ。

作るのは「価格が取れた型番」だけ（価格の無い型番のページは薄くなるので作らない。計画どおり）。
一度作ったページは、価格が取れなくなっても消さない（外から来た人が404にならないように、
価格の欄を「いまは出品が見つからない」にして残す）。

publish.sh から呼ばれる。--dry を付けると書かずに件数だけ出す。
"""
import glob, html, importlib.util, io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUTD = os.path.join(ROOT, "code")


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


C = _load("c", os.path.join(HERE, "_common_page.py"))
PS = _load("ps", os.path.join(HERE, "build-product-sizes.py"))   # 価格の読み込み・提携リンク・注記を共用

TOL_WD, TOL_H = 60, 120        # 他社の近い型番（build-near-codes.py と同じ許容差）


def slug(code):
    return re.sub(r"[^A-Za-z0-9_-]", "_", code.replace("+", "_"))


def fm(v):
    return format(int(v), ",") if float(v).is_integer() else format(v, ",")


def yen(v):
    return format(v, ",") + "円"


def load_drawings():
    path = os.path.join(ROOT, "data", "official-drawings.json")
    if not os.path.exists(path):
        return {}, {}
    j = json.load(io.open(path, encoding="utf-8"))
    return j.get("codes", {}), j.get("_meta", {})


# メーカーの価格改定の案内（2026-12-28。告知は build-price-revision.py の出典のとおり）
REV = {"inaba": '<p class="note">イナバは<b>2027年1月1日から</b>物置製品全般の価格改定（約4〜5%、機種により異なる）を告知しています。実売価格の動きは<a href="../products/price-revision-2027.html">物置の価格改定（2027年）</a>に週1回まとめています。</p>',
       "takubo": '<p class="note">タクボは<b>2027年2月1日のご注文分から</b>一部製品の価格改定（約3%）と標準組立費の改定（約10%）を告知しています。実売価格の動きは<a href="../products/price-revision-2027.html">物置の価格改定（2027年）</a>に週1回まとめています。</p>'}


GAR = '<p class="note">3社のガレージを内寸・開口で絞って実売の安い順に並べたページもあります：<a href="../products/garage-price.html">ガレージを実売の安い順に</a></p>'


PAGE_LABEL = {"inaba": "イナバのダウンロードページ（図面・CADデータ・組立説明書）",
              "yodoko": "ヨドコウのダウンロードページ（図面・CADデータ・組立説明書）",
              "takubo": "タクボの製品ページ（図面・組立説明書のPDF）"}


def drawing_html(code, maker, mk, dr, meta):
    """公式の図面の欄。リンク先はメーカーのサイトだけ（当サイトでは図面を複製しない）"""
    items = []
    if dr.get("pdf"):
        items.append('<li><a href="%s" target="_blank" rel="noopener">%sの図面 %s（PDF）</a></li>'
                     % (C.esc(dr["pdf"]), maker, C.esc(code)))
    if dr.get("page"):
        items.append('<li><a href="%s" target="_blank" rel="noopener">%s</a></li>'
                     % (C.esc(dr["page"]), PAGE_LABEL[mk]))
    if not items:
        return "<p>この型番の図面は、メーカーのサイトで見つけられていません。</p>"
    lead = ("メーカーが公開している、この型番の図面です。"
            if dr.get("pdf") else
            "この型番の図面は、型番とファイル名が一つに対応しないため、メーカーのページから選んでください。")
    return ('<p>%s</p><ul class="cp-draw">%s</ul><p class="note">リンク先はメーカーのサイトです（%s に開けることを確認）。'
            '図面が改訂されると、ファイルの場所が変わることがあります。</p>'
            % (lead, "".join(items), meta.get("checked", "")))


def price_html(code, e, meta):
    """価格の段落。(html, 最安の数, 提携リンクを出したか)"""
    if not PS._has_price(e):
        return ('<p>いまは、型番が一致する出品が見つかっていません（%s 時点）。</p>'
                % meta.get("fetched_at", ""), None)
    out, lo = [], None
    for key, label in (("body", "本体のみ"), ("install", "組立込み")):
        main, lim = e.get(key), e.get(key + "_lim")
        if not main and not lim:
            continue
        b = main or lim
        url, is_aff = PS._wrap(b["url"], b.get("src", ""))
        PS._AFF_SEEN.add(is_aff)
        n = (main or {}).get("n", 0) + (lim or {}).get("n", 0)
        extra = ""
        if not main:
            extra = "（地域限定の出品のみ）"
        elif lim and lim["min"] < main["min"]:
            extra = "（地域限定の出品なら %s から）" % yen(lim["min"])
        rng = ""
        if main and main.get("max") and main["max"] != main["min"]:
            rng = "、いちばん高いもので %s" % yen(main["max"])
        out.append(
            '<div class="cp-price"><p class="cp-price-label">%s・%d件の出品</p>'
            '<p class="cp-price-main"><a class="pc-link" href="%s" rel="%s" target="_blank" data-code="%s" '
            'data-src="%s">%s</a></p><p class="cp-price-sub">%s%s%s</p></div>'
            % (label, n, html.escape(url, quote=True), "nofollow sponsored" if is_aff else "nofollow",
               C.esc(code), b.get("src", ""), yen(b["min"]),
               C.esc(b.get("shop", "")), rng, extra))
        if key == "body" or lo is None:
            lo = b["min"] if lo is None else min(lo, b["min"])
    return "\n".join(out), lo


def main():
    dry = "--dry" in sys.argv
    prods = C.load_products()
    body = C.load_body()
    inner = C.load_inner()
    prices, meta = PS.load_prices()
    drawings, draw_meta = load_drawings()
    # 重さ（メーカー公式の梱包明細の重量）。tools/build-weights.py が作る（2026-12-29）
    wpath = os.path.join(C.ROOT, "data", "weights.json")
    weights = json.load(io.open(wpath, encoding="utf-8")).get("codes", {}) if os.path.exists(wpath) else {}
    # シリーズのオプション（公式のオプションのページ）。tools/build-options.py が作る（2026-12-29）
    opath = os.path.join(C.ROOT, "data", "options.json")
    options = json.load(io.open(opath, encoding="utf-8")).get("series", {}) if os.path.exists(opath) else {}
    srcs = sorted(meta.get("sources") or [])
    style = C.load_style()
    rows = []
    for p in prods:
        for code, w, d, h in p["sizes"]:
            rows.append(dict(p=p, code=code, w=w, d=d, h=h))
    by_code = {r["code"]: r for r in rows}
    existing = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(OUTD, "*.html"))}
    targets = [r for r in rows if PS._has_price(prices.get(r["code"])) or slug(r["code"]) in existing]
    if not dry:
        os.makedirs(OUTD, exist_ok=True)
    made = changed = 0
    index_rows = []
    for r in targets:
        p, code, w, d, h = r["p"], r["code"], r["w"], r["d"], r["h"]
        PS._AFF_SEEN.clear()
        bw, bd = body.get(code, (w, d))
        maker = C.MAKER_JP[p["maker"]]
        e = prices.get(code) or {}
        ph, lo = price_html(code, e, meta)
        area = bw * bd / 1e6
        # 同じシリーズで寸法が近い型番（同じ型番を除き、差の小さい順に6件）
        sib = sorted((x for x in p["sizes"] if x[0] != code),
                     key=lambda x: abs(x[1] - w) + abs(x[2] - d) + abs(x[3] - h))[:6]
        # 他社の近い型番（同じ区分・別メーカー・許容差の中で差の小さい順に5件）
        kb = C.KUBUN.get(p["cat"])
        oth = []
        for q in prods:
            if q["maker"] == p["maker"] or C.KUBUN.get(q["cat"]) != kb:
                continue
            for qc, qw, qd, qh in q["sizes"]:
                if abs(qw - w) <= TOL_WD and abs(qd - d) <= TOL_WD and abs(qh - h) <= TOL_H:
                    oth.append((abs(qw - w) + abs(qd - d) + abs(qh - h), q, qc, qw, qd, qh))
        oth = sorted(oth, key=lambda x: x[0])[:5]

        def link_code(c):
            if PS._has_price(prices.get(c)) or slug(c) in existing:
                return '<a href="%s.html">%s</a>' % (slug(c), C.esc(c))
            return C.esc(c)

        def lo_of(c):
            x = prices.get(c) or {}
            b = x.get("body") or x.get("body_lim") or x.get("install") or x.get("install_lim")
            return yen(b["min"]) if b else "—"

        title = "%s の寸法と実売価格（%s %s）" % (code, maker, p["name"])
        desc = ("%s %s の型番 %s。屋根を含む外形は間口%s×奥行%s×高さ%smm、本体の床面積%.2f㎡。"
                % (maker, p["name"], code, fm(w), fm(d), fm(h), area))
        if lo:
            desc += "Yahoo!ショッピングの実売の最安は%s（%s時点、税込）。" % (yen(lo), meta.get("fetched_at", ""))
        inn = inner.get(code)
        dr = drawings.get(code) or {}
        draw_html = drawing_html(code, maker, p["maker"], dr, draw_meta)
        if dr.get("pdf"):
            title = "%s の寸法・図面・実売価格（%s %s）" % (code, maker, p["name"])
            desc += "メーカー公式の図面（PDF）へのリンクも載せています。"
        trs = [("屋根を含む外形<br><small>間口×奥行×高さ</small>", "%s×%s×%s mm" % (fm(w), fm(d), fm(h))),
               ("本体（土台回り）<br><small>間口×奥行</small>", "%s×%s mm" % (fm(bw), fm(bd))),
               ("床面積（本体）", "%.2f ㎡" % area)]
        if inn and all(v is not None for v in inn[:3]):
            trs.append(("内寸（公式）<br><small>間口×奥行×高さ</small>", "%s×%s×%s mm" % tuple(fm(v) for v in inn[:3])))
        if inn and inn[3] is not None and inn[4] is not None:
            trs.append(("開口（公式）<br><small>幅×高さ</small>", "%s×%s mm" % (fm(inn[3]), fm(inn[4]))))
        wt = weights.get(code)
        if wt:
            kg = wt["kg"]
            val = ("約%s〜%skg（棚の種類による）" % (format(kg[0], "g"), format(kg[1], "g")) if isinstance(kg, list)
                   else "約%skg" % format(kg, ",g"))
            trs.append(('重さ<br><small>梱包明細の重量</small>',
                        '%s<br><small>出典：<a href="%s" target="_blank" rel="noopener">%s</a>。届く梱包を合わせた重さです</small>'
                        % (val, C.esc(wt["src"]), C.esc(wt["doc"]))))
        table = ('<table class="tbl"><tbody>%s</tbody></table>'
                 % "".join('<tr><th class="l">%s</th><td class="l m">%s</td></tr>' % (a, b) for a, b in trs))
        sib_t = ('<table class="tbl"><thead><tr><th class="l">型番</th><th>間口×奥行×高さ（mm）</th>'
                 '<th>実売の最安</th></tr></thead><tbody>%s</tbody></table>'
                 % "".join('<tr><td class="l">%s</td><td class="m">%s×%s×%s</td><td>%s</td></tr>'
                           % (link_code(x[0]), fm(x[1]), fm(x[2]), fm(x[3]), lo_of(x[0])) for x in sib))
        if oth:
            oth_t = ('<p>同じ区分の他社で、間口と奥行が±%dmm・高さが±%dmm に収まる型番です。'
                     '扉の形や開口は違うので、そのまま置き換えられるという意味ではありません。</p>'
                     '<table class="tbl"><thead><tr><th class="l">型番</th><th class="l">シリーズ</th>'
                     '<th>間口×奥行×高さ（mm）</th><th>実売の最安</th></tr></thead><tbody>%s</tbody></table>'
                     % (TOL_WD, TOL_H,
                        "".join('<tr><td class="l">%s</td><td class="l">%s %s</td><td class="m">%s×%s×%s</td>'
                                '<td>%s</td></tr>'
                                % (link_code(qc), C.MAKER_JP[q["maker"]], C.esc(q["name"]),
                                   fm(qw), fm(qd), fm(qh), lo_of(qc)) for _, q, qc, qw, qd, qh in oth)))
        else:
            oth_t = ('<p>同じ区分の他社で、間口と奥行が±%dmm・高さが±%dmm に収まる型番は、'
                     '当サイトの掲載分には見当たりませんでした。</p>' % (TOL_WD, TOL_H))
        note = PS._price_note(meta, srcs) if PS._has_price(e) else ""
        opt_html = ""
        og = options.get(p["id"])
        if og and og.get("items"):
            lab = {"set": "本体と一緒に頼む",
                   "both": ("本体と一緒にも後からも（後からは別の品番で、価格が上がる）" if p["maker"] == "takubo"
                            else "本体と一緒にも後からも（後からは価格が上がる）"),
                   "": "—"}
            trs_o = "".join('<tr><td class="l">%s</td><td class="l">%s</td></tr>' % (C.esc(x["name"]), lab[x["timing"]])
                            for x in og["items"])
            opt_html = ('<h2>このシリーズのオプション（公式）</h2>'
                        '<table class="tbl"><thead><tr><th class="l">オプション</th><th class="l">頼む時期</th></tr></thead>'
                        '<tbody>%s</tbody></table>'
                        '<p class="note">%sに載っているオプションの一覧です。型番や壁パネルの位置、棚との組み合わせによって'
                        '付けられないものがあります。付けられる場所と条件は<a href="%s" target="_blank" rel="noopener">公式のページ</a>で確かめてください。'
                        '「—」はページに頼む時期の区分が書かれていないものです。何が最初から付いていて、何が別売かは'
                        '<a href="../articles/monooki-options-list.html">物置のオプションは何がある？</a>にまとめています。</p>'
                        % (trs_o, C.esc(og.get("maker_note", "公式のオプションのページ")), C.esc(og["src"])))
        prod_link = ('<a href="../%s">%s %s の製品ページ</a>' % (p["page"], maker, C.esc(p["name"]))
                     if p.get("page") else "%s %s" % (maker, C.esc(p["name"])))
        body_html = """
    <div class="page-head">
      <p class="page-kicker">Model — 型番で調べる</p>
      <h1 class="page-title">%(code)s</h1>
      <p class="page-lead">%(maker)s %(name)s（%(cat)s）の型番です。屋根を含む外形は <b>間口%(w)s×奥行%(d)s×高さ%(h)smm</b>。</p>
    </div>

    <h2>実売の最安</h2>
    %(price)s
    %(note_html)s
    %(rev)s
    %(gar)s

    <h2>寸法</h2>
    %(table)s
    <p class="note">間口・奥行は各メーカーの詳細寸法表・図面にある屋根の寸法で、本体より一回り大きくなります。床面積は本体の寸法で出しています。設置するときは本体の下に基礎ブロック（基本 高さ約10cm）を敷くため、実際の高さは高さ＋約10cmになります。壁との隙間は<a href="../articles/monooki-size-and-placement.html">壁との隙間の記事</a>、確認申請と固定資産税は<a href="../articles/monooki-kakunin-shinsei-koteishisanzei.html">こちらの記事</a>にまとめています。</p>

    <h2>公式の図面</h2>
    %(draw)s

    %(opt)s

    <h2>同じシリーズで寸法が近い型番</h2>
    %(sib)s

    <h2>寸法が近い他社の型番</h2>
    %(oth)s

    <p>シリーズの全型番と仕様は %(prod)s、ほかの型番は<a href="../products/codes.html">型番から探す</a>、置き場所の寸法からは<a href="../size/">寸法から探す</a>で探せます。</p>
""" % dict(code=C.esc(code), maker=maker, name=C.esc(p["name"]), cat=C.esc(p["cat"]),
           w=fm(w), d=fm(d), h=fm(h), price=ph,
           note_html=('<p class="note">%s</p>' % note) if note else "",
           table=table, draw=draw_html, sib=sib_t, rev=REV.get(p["maker"], ""), gar=(GAR if p["cat"] == "ガレージ" else ""), oth=oth_t, prod=prod_link, opt=opt_html)
        url = C.SITE + "code/" + slug(code) + ".html"
        crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "トップ", "item": C.SITE},
            {"@type": "ListItem", "position": 2, "name": "型番から探す", "item": C.SITE + "products/codes.html"},
            {"@type": "ListItem", "position": 3, "name": code}]}
        page = C.shell(title, desc, url, "../",
                       '<a href="../">トップ</a><span>/</span><a href="../products/codes.html">型番から探す</a>'
                       '<span>/</span>' + C.esc(code),
                       body_html, style + CSS, [json.dumps(crumb, ensure_ascii=False, indent=2)])
        path = os.path.join(OUTD, slug(code) + ".html")
        made += 1
        old = io.open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if old != page:
            changed += 1
            if not dry:
                io.open(path, "w", encoding="utf-8").write(page)
        index_rows.append(code)
    print("[型番ページ] %d ページ（書き換え %d）%s" % (made, changed, "（確認だけ）" if dry else ""))


CSS = """
<style>
  /* AUTO_CODEPAGE_CSS（build-code-pages.py） */
  .cp-draw { margin: 8px 0; padding-left: 1.2em; }
  .cp-draw li { margin: 4px 0; }
  .cp-price { border: 1px solid var(--linesoft, #ddd); padding: 14px 18px; margin: 12px 0; }
  .cp-price-label { margin: 0; font-size: 12px; color: var(--mute, #6b6b6b); }
  .cp-price-main { margin: 4px 0; font-size: 26px; font-weight: 700; }
  .cp-price-main a { text-decoration: none; border-bottom: 1px solid currentColor; }
  .cp-price-sub { margin: 0; font-size: 12px; color: var(--mute, #6b6b6b); }
</style>
"""

if __name__ == "__main__":
    main()
