#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ヨド物置の機種の見分け方と、いまの後継（products/yodoko-history.html）。2026-12-28

「ヨド蔵 後継」がサイトでいちばんクリックされる語（Search Console 90日で20表示・5クリック）。
「ヨドコウ 物置 型番 調べ方」も表示が出ている。使っている物置がどの世代か分かれば、
後継の有無と、いま買える同じシリーズに進める。

出典はヨドコウ公式の「ヨド物置 機種分類表」（2026年7月作成、よくある質問のページから配布）だけ。
表の販売期間・型番の頭文字・扉の形はその資料のとおりに写す。資料に無いこと（寸法が同じか、
後継が何か）は書かない。後継は、資料で同じシリーズが今も続いているもの（エスモ・エルモ）だけ。
"""
import importlib.util, io, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


C = _load("c", os.path.join(HERE, "_common_page.py"))
PS = _load("ps", os.path.join(HERE, "build-product-sizes.py"))

SRC_PDF = "https://www.yodomonooki.jp/faq/pdf/miwake_monooki_2606.pdf"
SRC_FAQ = "https://www.yodomonooki.jp/faq/"
CHECKED = "2026-12-28"
OUT = os.path.join(ROOT, "products", "yodoko-history.html")

# (グループ, 説明, [(機種名, 頭文字, 販売期間, 扉・特徴)], 今のシリーズの id（無ければ空）)
GROUPS = [
    ("エスモ（小型）", "資料の目安：2001年以降に買った、奥行1m以下の小型物置。",
     [("エスモ", "ESA", "2001年2月〜2005年1月", "屋根：換気栓あり"),
      ("エスモ", "ESB", "2005年2月〜2007年5月", "屋根：換気栓なし"),
      ("エスモ", "ESC", "2007年6月〜2012年1月", "屋根：換気栓なし"),
      ("エスモ", "ESD", "2012年2月〜2016年6月", "屋根：半円のデザイン"),
      ("エスモ", "ESE", "2016年7月〜2022年1月", "屋根：半円のデザイン")],
     ("y-ese", "y-eseb")),
    ("エルモ（中型・大型）", "資料の目安：2002年以降に買った、取っ手が握り棒の物置。",
     [("エルモ", "LMA", "2002年7月〜2005年5月", "扉下レールあり・自動仮ロック（ラッチ）付き"),
      ("エルモ", "LMB", "2005年6月〜2007年1月", "扉下レールあり"),
      ("エルモ", "LMC", "2007年2月〜2014年6月", "扉下レールなし"),
      ("エルモ", "LMD", "2014年7月〜", "扉下レールなし。ブラックは2026年〜")],
     ("y-lmd", "y-lmdb")),
    ("断熱仕様（ヨド蔵など）", "資料の目安：内壁と外壁のあいだに断熱材が入っている物置。",
     [("ヨド蔵", "YMD", "1982年〜2004年", "片引き戸"),
      ("ヨド物置21D", "YMDH", "1987年〜2004年", "引き分け戸（1997年にヨド物置21から名称変更）"),
      ("ヨド物置21ミニ", "YMD", "1988年〜1998年", "引き違い戸"),
      ("ヨド物置21HG", "YMHG", "1991年〜2004年", "引き分け戸（ステンレス製の上・下レール）"),
      ("ヨド蔵H", "YMDX", "1998年〜2004年", "片引き戸"),
      ("エポミニ", "YMEM", "1998年〜2021年", "引き違い戸"),
      ("ヨド蔵MD", "DZA", "2004年〜2005年", "片引き戸"),
      ("ヨド蔵MD", "DZB", "2005年〜2024年", "片引き戸（ラッチ機構廃止、跳ね返り防止機能）")],
     ()),
    ("あぜくら", "資料の目安：壁と扉に、あぜくら模様の凹凸がある物置。",
     [("ヨド物置あぜくら", "YM", "1985年11月〜1995年2月", ""),
      ("ヨド物置あぜくらN", "YM", "1987年〜1996年", "開き戸または引き違い戸"),
      ("ヨド物置あぜくらZ", "YMZ", "1995年2月〜1999年2月", ""),
      ("ヨド物置あぜくらNZ", "YMZ", "1996年〜2001年", "開き戸または引き違い戸"),
      ("ヨド物置あぜくらZR", "YMZR", "1999年2月〜2002年7月", "")],
     ()),
]


def build():
    prods = {p["id"]: p for p in C.load_products()}
    prices, meta = PS.load_prices()
    day = meta.get("fetched_at", "")

    def series_line(pid):
        p = prods.get(pid)
        if not p:
            return ""
        los = []
        for c, *_ in p["sizes"]:
            e = prices.get(c) or {}
            v = [e[k]["min"] for k in ("body", "body_lim") if e.get(k)]
            if v:
                los.append(min(v))
        pr = ("・実売の最安 %s〜%s円" % (format(min(los), ","), format(max(los), ","))) if los else ""
        return ('<li><a href="%s">%s</a>（%d型番%s）</li>'
                % (os.path.basename(p["page"]), C.esc(p["name"]), len(p["sizes"]), pr))

    secs = []
    for title, hint, rows, now in GROUPS:
        trs = "".join('<tr><td class="l">%s</td><td class="l m">%s</td><td class="l">%s</td><td class="l">%s</td></tr>'
                      % (C.esc(n), C.esc(code), C.esc(per), C.esc(f) if f else "") for n, code, per, f in rows)
        if now:
            after = ('<p><b>いまも同じシリーズが続いています。</b>いま買えるのは次のシリーズです（%s 時点の Yahoo!ショッピングの価格、本体のみ・税込）。</p><ul class="yh-now">%s</ul>'
                     % (day, "".join(series_line(x) for x in now)))
        elif title.startswith("断熱"):
            after = ('<p><b>ヨドコウのいまのラインアップに、断熱仕様の物置は見当たりません。</b>ヨド蔵MD（DZB）は2024年3月末の受注で生産を終え、'
                     '後継は発表されていません。3社のいまの物置で断熱材が入っているシリーズは、'
                     '<a href="discontinued.html">廃盤・生産終了の記録</a>のヨド蔵の欄にまとめています。</p>')
        else:
            after = '<p>機種分類表には、このシリーズの後継は書かれていません。</p>'
        secs.append("""
    <h2>%(t)s</h2>
    <p class="note">%(h)s</p>
    <table class="tbl"><thead><tr><th class="l">機種名</th><th class="l">型番の頭文字</th><th class="l">販売期間</th><th class="l">扉・見分けるところ</th></tr></thead>
    <tbody>%(trs)s</tbody></table>
    %(after)s""" % dict(t=C.esc(title), h=C.esc(hint), trs=trs, after=after))

    # 2026-12-29 「ヨドコウ 物置 型番 調べ方」が3か月で15表示・平均5.7位・0クリック。見出しに語を入れる
    h1 = "ヨド物置の型番の調べ方と、いまの後継"
    title = "ヨド物置の型番の調べ方｜型番の頭文字と販売期間で機種を見分ける、エスモ・エルモ・ヨド蔵の後継"
    desc = ("ヨドコウ公式の機種分類表をもとに、ヨド物置の世代（エスモESA〜ESE、エルモLMA〜LMD、ヨド蔵YMD〜DZB、あぜくら）を、"
            "型番の頭文字と販売期間で並べました。いまも続くシリーズと、後継の無いシリーズも分かります。")
    url = C.SITE + "products/yodoko-history.html"
    body = """
    <div class="page-head">
      <p class="page-kicker">History — ヨド物置の世代</p>
      <h1 class="page-title">%(h1)s</h1>
      <p class="page-lead">使っているヨド物置の<b>型番の頭文字</b>（LMB、ESC、DZB など）が分かれば、どの世代で、いつごろ売られていたものかが分かります。ヨドコウが公開している「ヨド物置 機種分類表」をもとに、世代ごとに並べました。</p>
    </div>

    <p>出典：ヨドコウ「<a href="%(pdf)s" target="_blank" rel="noopener">ヨド物置 機種分類表</a>」（2026年7月作成。<a href="%(faq)s" target="_blank" rel="noopener">よくある質問</a>のページで配布。%(checked)s に確認）。資料には、シャッタータイプ、オープンスペース付タイプ、連棟タイプは載っていません。扉がドア（開き戸）のものは、ヨドコウに問い合わせるよう書かれています。</p>
    <p>ヨドコウのよくある質問では、部品の注文や問い合わせのときは「商品名・機種名・サイズ」を伝えるよう案内しています。廃番になった商品の部品は、<b>廃番後およそ10年を基本に保有</b>しているとのことです（交換部品は、機能は同じでも仕様が違う場合があります）。</p>
    <p>型番も機種名も分からないときは、<b>写真と商品情報を送れば調べる</b>とヨドコウは案内しています。送る項目として示されているのは、全体の写真、錠・取手・戸車の写真、必要な部材の写真、間口・奥行・高さの寸法です（よくある質問のページで配布している「商品情報（物置関係）」）。ヨドガレージ（ラヴィージュ VGA・VGB、エマージュ、セラージュ、YGK など）の型番の頭文字は、ヨドコウの「ヨドガレージ 機種一覧表」をもとに<a href="codes.html">型番から探す</a>で引けます。</p>
    %(secs)s

    <h2>ほかのメーカー・ほかの調べ方</h2>
    <p>型番が読めないとき、メーカーが分からないときは、質問に答えて絞り込む<a href="identify.html">いま置いてある物置のメーカーと型番を調べるツール</a>があります。</p>
    <p>型番がそのまま分かっている場合は<a href="codes.html">型番から探す</a>、置き場所の寸法から買い替え先を探す場合は<a href="../size/">寸法から探す</a>、ヨドコウのいまの全シリーズは<a href="catalog-yodoko.html">ヨド物置のカタログ</a>で見られます。廃盤になった物置の一覧は<a href="discontinued.html">廃盤・生産終了の記録</a>にあります。</p>
""" % dict(h1=h1, pdf=SRC_PDF, faq=SRC_FAQ, checked=CHECKED, secs="".join(secs))
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "トップ", "item": C.SITE},
        {"@type": "ListItem", "position": 2, "name": "製品", "item": C.SITE + "products/"},
        {"@type": "ListItem", "position": 3, "name": h1}]}
    page = C.shell(title, desc, url, "../",
                   '<a href="../">トップ</a><span>/</span><a href="./">製品</a><span>/</span>ヨド物置の機種の見分け方',
                   body, C.load_style() + CSS, [json.dumps(crumb, ensure_ascii=False, indent=2)])
    old = io.open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    if old != page:
        io.open(OUT, "w", encoding="utf-8").write(page)
    print("[ヨド物置の世代] products/yodoko-history.html（%d グループ・%d 機種）"
          % (len(GROUPS), sum(len(g[2]) for g in GROUPS)))


CSS = """
<style>
  /* AUTO_YODOHIST_CSS（build-yodo-history.py） */
  .yh-now { margin: 8px 0; padding-left: 1.2em; }
  .yh-now li { margin: 4px 0; }
</style>
"""

if __name__ == "__main__":
    build()
