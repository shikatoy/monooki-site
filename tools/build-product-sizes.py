#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
製品ページ（products/*.html）の「サイズ一覧」表を、index.html の PRODUCTS から作り直す。

これまで手で同期していたため、PRODUCTS を直しても製品ページが古いまま残った。
（2026-09-17：エスモを 5→90 型番に直したのに、製品ページは 5 行のままだった）

    python3 tools/build-product-sizes.py
"""
import importlib.util, os, re, io, json, html, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
_s = importlib.util.spec_from_file_location("c", os.path.join(HERE, "_common_page.py"))
C = importlib.util.module_from_spec(_s); _s.loader.exec_module(C)

# PRODUCTS の id → products/ のファイル名。
# 2026-10-27 まで、ここに同じ表を手で持っていた。index.html の PRODUCT_PAGES と
# 二重管理になっていて、製品を足すたびに片方だけ直して止まっていた。
# （同じ型の食い違いを build-shop-links.py でも起こしている。表は1か所に持つ）
def _pages():
    s = io.open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    i = s.find("const PRODUCT_PAGES")
    if i < 0:
        raise SystemExit("[中止] index.html の PRODUCT_PAGES を読めませんでした")
    j = s.find("};", i)
    return {pid: os.path.basename(path)[:-5]
            for pid, path in re.findall(r"'([a-z0-9-]+)':\s*'(products/[^']+)'", s[i:j])}


PAGES = _pages()

# 表がまだ無いページに差し込むときの目印。型番0件で作ったページは
# 「サイズ一覧」の下がこの注記1行だけになっている。
PLACEHOLDER = re.compile(
    r'<p class="note">現時点でサイズ表は公開されていません。[^<]*</p>')

# サイズ表のすぐ下の注記。段落ごと作り直す（床耐荷重の列を足すと文面も変わるため）
NOTE_RE = re.compile(
    r'<p class="note">(?:(?!</p>).)*?寸法は(?:本体の外寸（mm）|間口と奥行が屋根を含む外形（mm）)です。(?:(?!</p>).)*</p>', re.S)

# 2026-12-09 から間口・奥行は屋根を含む外形（各社の詳細寸法表・図面の屋根の寸法）
BASE_NOTE = ("寸法は間口と奥行が屋根を含む外形（mm）です。各メーカーの詳細寸法表・図面にある屋根の寸法で、"
             "本体（土台）より一回り大きくなります。高さは本体のいちばん高いところです。"
             "実際の設置高さは、基礎ブロック分（基本 高さ約10cm）を足した値になります。")
KG_NOTE = ("床耐荷重はタクボ公式の型番ページに載っている値です。"
           "物置1棟あたりの合計で、面積あたりの値ではありません。")

# ── 実売価格（2026-12-07 追加） ─────────────────────────────
# 価格は tools/fetch-prices.py が data/prices.json に書く。ここは読むだけ。
# 方針：価格を出すときは、どこの・いつの・どういう条件の値かを必ず添える。
PRICES_PATH = os.path.join(ROOT, "data", "prices.json")
PRICE_CSS_BEG, PRICE_CSS_END = "/* AUTO_PRICE_CSS_START */", "/* AUTO_PRICE_CSS_END */"
PRICE_CSS = PRICE_CSS_BEG + """
  /* ───── サイズ表の実売価格（tools/build-product-sizes.py が生成） ───── */
  .sizes td.pc { white-space: nowrap; }
  .sizes td.pc a { text-decoration: none; border-bottom: 1px solid var(--linesoft); }
  .sizes td.pc a:hover { color: var(--rust); border-bottom-color: currentColor; }
  .sizes td.pc small { display: block; font-size: 11px; color: var(--mute); line-height: 1.5; }
""" + PRICE_CSS_END + "\n"
YAHOO_CREDIT = ('<!-- Begin Yahoo! JAPAN Web Services Attribution Snippet -->\n'
                '<span style="margin:15px 15px 15px 15px"><a href="https://developer.yahoo.co.jp/sitemap/">'
                'Webサービス by Yahoo! JAPAN</a></span>\n'
                '<!-- End Yahoo! JAPAN Web Services Attribution Snippet -->')
RAKUTEN_CREDIT = ('<a href="https://webservice.rakuten.co.jp/" rel="nofollow">'
                  'Supported by Rakuten Developers</a>')


AFF_PATH = os.path.join(HERE, "_affiliate.json")


def _aff():
    if not os.path.exists(AFF_PATH):
        return {}
    return json.load(io.open(AFF_PATH, encoding="utf-8"))


AFF = _aff()


def _wrap(url, src):
    """提携の設定があれば提携リンクに包む。(url, 提携か) を返す"""
    if "valuecommerce.com" in url or "afl.rakuten.co.jp" in url:
        return url, True
    vc = (AFF.get("yahoo_vc") or {}) if src == "yahoo" else {}
    if vc.get("sid") and vc.get("pid"):
        return ("//ck.jp.ap.valuecommerce.com/servlet/referral?sid=%s&pid=%s&vc_url=%s"
                % (vc["sid"], vc["pid"], urllib.parse.quote(url, safe=""))), True
    return url, False


def load_prices():
    if not os.path.exists(PRICES_PATH):
        return {}, {}
    j = json.load(io.open(PRICES_PATH, encoding="utf-8"))
    meta = j.get("_meta") or {}
    # 注記に「○月○日時点」と書くので、その日に取れた型番だけ出す（2026-12-08）
    # 取得に失敗した型番は前回の値が残っているが、日付が違うので載せない
    day = meta.get("fetched_at")
    codes = {c: e for c, e in (j.get("codes") or {}).items()
             if not day or e.get("fetched") == day}
    return codes, meta


def _yen(v):
    return format(v, ",") + "円"


def _price_cell(code, P):
    e = P.get(code)
    if not e or e.get("status") == "error" and not _has_price(e):
        return '<td class="pc">—</td>'
    parts = []
    for key, label in (("body", "本体"), ("install", "組立込")):
        main, lim = e.get(key), e.get(key + "_lim")
        if not main and not lim:
            continue
        b = main or lim
        sub = "%s・%d件" % (label, (main or {}).get("n", 0) + (lim or {}).get("n", 0))
        if not main:
            sub += "・地域限定"
        elif lim and lim["min"] < main["min"]:
            sub += "・地域限定なら%s〜" % _yen(lim["min"])
        url, is_aff = _wrap(b["url"], b.get("src", ""))
        _AFF_SEEN.add(is_aff)
        parts.append('<a class="pc-link" href="%s" rel="%s" target="_blank" '
                     'data-code="%s" data-src="%s">%s</a><small>%s</small>'
                     % (html.escape(url, quote=True),
                        "nofollow sponsored" if is_aff else "nofollow",
                        code, b.get("src", ""), _yen(b["min"]), sub))
    if not parts:
        return '<td class="pc"><small>出品なし</small></td>'
    return '<td class="pc">%s</td>' % "".join(parts)


_AFF_SEEN = set()          # そのページで出したリンクが提携リンクだったか


def _has_price(e):
    return any((e or {}).get(k) for k in ("body", "install", "body_lim", "install_lim"))


def _price_note(meta, srcs):
    shops = "と".join({"rakuten": "楽天市場", "yahoo": "Yahoo!ショッピング"}[x] for x in srcs)
    note = ("実売の最安は、%sに出品されているもののうち、型番が一致するものの最安値です"
            "（同じ型番で多雪型・豪雪型が選べるものは一般型。%s 時点、税込）。"
            "全国に配送できる出品から出し、地域限定の出品のほうが安いときは添えています。"
            "送料は出品ごとに異なります。工事を一緒に頼むことが条件の値段は含みません。"
            % (shops, meta.get("fetched_at", "")))
    # 提携リンクかどうかで文を変える。提携していないのに「広告」と書かない（2026-12-07）
    if True in _AFF_SEEN:
        note += "価格のリンクは提携リンク（<b>広告</b>）です。"
        # バリューコマースの表示計測の画像。MyLink は1本ごとに付けるが、
        # 価格リンクは1ページに最大70本ほどあるので、ページに1つだけ置く（2026-12-08）
        vc = AFF.get("yahoo_vc") or {}
        if vc.get("sid") and vc.get("pid"):
            note += ('<img src="//ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid=%s&amp;pid=%s" '
                     'height="1" width="0" border="0" alt="">' % (vc["sid"], vc["pid"]))
    else:
        note += "価格のリンクは各販売店の商品ページです。"
    cr = []
    if "rakuten" in srcs:
        cr.append(RAKUTEN_CREDIT)
    if "yahoo" in srcs:
        cr.append(YAHOO_CREDIT)
    return note + '</p>\n<p class="note pc-credit">' + "　".join(cr)


def _code_link(c, up="../"):
    """型番ページ（code/<型番>.html）があれば、型番をそこへのリンクにする（2026-12-12）"""
    sl = re.sub(r"[^A-Za-z0-9_-]", "_", c.replace("+", "_"))
    if os.path.exists(os.path.join(ROOT, "code", sl + ".html")):
        return '<a href="%scode/%s.html">%s</a>' % (up, sl, c)
    return c


def _wt(v):
    kg = v["kg"]
    if isinstance(kg, list):
        return "約%s〜%skg" % (format(kg[0], ",g"), format(kg[1], ",g"))
    return "約%skg" % format(kg, ",g")


def _table(sizes, kg, prices=None, wt=None):
    """サイズ表のHTML。kg が渡ったときだけ床耐荷重の列、wt が渡ったときだけ重さ（梱包明細）の列、
       prices が渡ったときだけ価格の列を足す。"""
    cols = '<th>型番</th><th>間口 W</th><th>奥行 D</th><th>高さ H</th>'
    if kg:
        cols += '<th>床耐荷重</th>'
    if wt:
        cols += '<th>重さ<br><small>梱包明細</small></th>'
    if prices:
        cols += '<th>実売の最安</th>'
    rows = []
    for c, w, d, h in sorted(sizes, key=lambda x: (x[1], x[2], x[3])):
        tds = ("<td>%s</td><td>%s</td><td>%s</td><td>%s</td>"
               % (_code_link(c), format(w, ","), format(d, ","), format(h, ",")))
        if kg:
            tds += "<td>%skg</td>" % format(kg[c], ",")
        if wt:
            tds += "<td>%s</td>" % (_wt(wt[c]) if c in wt else "—")
        if prices:
            tds += _price_cell(c, prices)
        rows.append("          <tr>%s</tr>" % tds)
    return ('<table class="sizes">\n        <thead>\n          <tr>%s</tr>\n'
            '        </thead>\n        <tbody>\n%s\n        </tbody>\n      </table>'
            % (cols, "\n".join(rows)))


def _mm(v):
    """寸法は整数mmに揃える。ヨドは図面値を .5 で出すことがあるので四捨五入する。"""
    return int(float(v) + 0.5)


def products():
    s = io.open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    i = s.index("const PRODUCTS"); j = s.index("];", i)
    blk = s[i:j]
    ents, depth, st = [], 0, None
    for k, ch in enumerate(blk):
        if ch == "{":
            if depth == 0: st = k
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                ents.append(blk[st:k + 1]); st = None
    out = {}
    for e in ents:
        m = re.match(r"\{ id:'([^']+)'", e)
        if not m: continue
        # 桁揃えのため空白が余分に入っている行がある（例 d:950,  h:2085）。
        # 空白を固定で書くと取りこぼす（2026-09-17 にフォルタの6型番を落とした）。
        sizes = [(c, _mm(w), _mm(d), _mm(h)) for c, w, d, h
                 in re.findall(r"\{\s*code:'([^']+)'\s*,\s*w:\s*([\d.]+)\s*,\s*d:\s*([\d.]+)\s*,\s*h:\s*([\d.]+)\s*\}", e)]
        # 取りこぼしが無いか、単純な型番の数と突き合わせる
        loose = len(re.findall(r"code:'[^']+'", e))
        if loose != len(sizes):
            raise SystemExit("[中止] %s の型番を取りこぼしました（%d 件中 %d 件しか読めていません）。"
                             "書式を確認してください。" % (m.group(1), loose, len(sizes)))
        out[m.group(1)] = (sizes, "sizesComplete:true" in e)
    return out


def main():
    data = products()
    LOAD = C.floor_load()
    # 重さ（メーカー公式の梱包明細の重量）。tools/build-weights.py が作る（2026-12-29）
    wpath = os.path.join(ROOT, "data", "weights.json")
    WEIGHTS = json.load(io.open(wpath, encoding="utf-8")).get("codes", {}) if os.path.exists(wpath) else {}
    PRICES, PMETA = load_prices()
    srcs = sorted(PMETA.get("sources") or [])
    missing = [pid for pid, (sizes, _) in data.items()
               if sizes and pid not in PAGES]
    if missing:
        raise SystemExit("[中止] 製品ページの割り当てが無い機種に型番が入っています: %s。"
                         "index.html の PRODUCT_PAGES に製品ページのファイル名を"
                         "足してください。" % "／".join(missing))
    n = 0
    for pid, slug in PAGES.items():
        if pid not in data: continue
        sizes, complete = data[pid]
        if not sizes: continue
        p = os.path.join(ROOT, "products", slug + ".html")
        if not os.path.exists(p): continue
        s = io.open(p, encoding="utf-8").read()

        # 床耐荷重は、その製品の型番が全部そろっているときだけ列にする。
        # 一部だけ公式に記載がある状態で列を作ると、空欄が0kgに見える。
        kg = ({c: LOAD[c] for c, *_ in sizes}
              if all(c in LOAD for c, *_ in sizes) else None)

        note = ("全 %d 型番を掲載しています。" % len(sizes) if complete
                else "公式で確認できた %d 型番を掲載しています。"
                     "<strong>これ以外の型番もあります。</strong>" % len(sizes))
        note += BASE_NOTE
        if kg:
            note += KG_NOTE
        wt = {c: WEIGHTS[c] for c, *_ in sizes if c in WEIGHTS} or None
        if wt:
            note += ("重さは、メーカー公式の梱包明細に書かれた重量（届く梱包を合わせた重さ）です。"
                     "幅のあるものは棚の種類で梱包明細が分かれている型番です。"
                     + ("<strong>—</strong> は梱包明細から読み取れていない型番です。" if len(wt) < len(sizes) else ""))
        # 価格は、その製品の型番に1件でも値があるときだけ列にする。
        # 値の無い型番は「出品なし」か「—」と書き分ける（空欄を0円に見せない）
        pr = (PRICES if PRICES and any(_has_price(PRICES.get(c)) for c, *_ in sizes)
              else None)
        _AFF_SEEN.clear()
        if pr:
            _table(sizes, kg, pr, wt)      # 先に1度作って、提携リンクを出すかどうかを確かめる
            note += _price_note(PMETA, srcs)

        body = re.search(r"(<table class=\"sizes\">.*?</table>)", s, re.S)
        if not body:
            # 型番0件のまま作ったページ。注記の位置に表と注記を新しく置く。
            body = PLACEHOLDER.search(s)
            if not body:
                print("  [飛ばす] 表も差し込み位置も見つかりません:", slug); continue
            block = _table(sizes, kg, pr, wt) + '\n<p class="note">%s</p>' % note
            io.open(p, "w", encoding="utf-8").write(s[:body.start()] + block + s[body.end():])
            print("  %-34s %3d型番%s ← 表を新しく作りました"
                  % (slug, len(sizes), "（全型番）" if complete else ""))
            n += 1
            continue
        s2 = s[:body.start(1)] + _table(sizes, kg, pr, wt) + s[body.end(1):]
        # 価格の注記は2段落目（クレジット）を持つので、前回分を先に外す
        s2 = re.sub(r'\n<p class="note pc-credit">.*?</p>', "", s2, flags=re.S)

        # 表のすぐ下の注記も作り直す。
        # 掲載が全型番かどうかと、床耐荷重の列を出すかどうかで文面が変わる。
        if not NOTE_RE.search(s2):
            raise SystemExit("[中止] %s にサイズ表の注記が見つかりません。"
                             "雛形を変えたなら、このスクリプトも直してください。" % slug)
        s2 = NOTE_RE.sub(lambda m: '<p class="note">%s</p>' % note, s2, count=1)

        # 価格の列のためのCSS。列があるときだけ置き、無いときは外す
        s2 = re.sub(re.escape(PRICE_CSS_BEG) + r".*?" + re.escape(PRICE_CSS_END) + r"\n?",
                    "", s2, flags=re.S)
        if pr and "</style>" in s2:
            s2 = s2.replace("</style>", PRICE_CSS + "</style>", 1)

        if s2 != s:
            io.open(p, "w", encoding="utf-8").write(s2)
            print("  %-34s %3d型番%s%s" % (slug, len(sizes), "（全型番）" if complete else "",
                                          "・価格あり" if pr else ""))
            n += 1
    print("[製品ページのサイズ表] %d ページを更新しました" % n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
