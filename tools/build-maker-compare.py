#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""3社の比較の記事（articles/inaba-yodo-takubo-monooki-compare.html）の原稿を作る。2026-12-29

GSC（9/28〜12/27）で「物置 メーカー 比較」が47表示・平均29位・0クリック。このURLは取り下げページだった。
「どのメーカーが良い」は書かない（サイトの方針）。並べるのは、掲載しているラインナップの数と実売の最安、
それに公式が何を公開しているかの違いだけ。公開情報の行は、それぞれの記事で確かめた内容と同じ（リンク先に出典）。
数は index.html の PRODUCTS と data/prices.json から毎回数え直す。publish.sh から呼ばれ、
続けて publish-article.py で記事にする。
"""
import importlib.util, io, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import _common_page as C  # noqa: E402
sp = importlib.util.spec_from_file_location("ps", os.path.join(HERE, "build-product-sizes.py"))
PS = importlib.util.module_from_spec(sp); sp.loader.exec_module(PS)
OUT = os.path.join(ROOT, "_output", "inaba-yodo-takubo-monooki-compare.md")

GROUPS = [("小型・収納庫", ("小型物置", "ドア型収納庫", "タイヤ収納庫")),
          ("中型・大型", ("中型物置", "中・大型物置", "大型物置")),
          ("駐輪スペース付き", ("駐輪スペース付き物置",)),
          ("断熱", ("断熱物置",)),
          ("バイク車庫", ("バイク車庫",)),
          ("ガレージ・倉庫", ("ガレージ",)),
          ("宅配ボックス", ("宅配ボックス",))]
MK = ["inaba", "yodoko", "takubo"]


def low(e):
    for keys in (("body", "body_lim"), ("install", "install_lim")):
        v = [e[k]["min"] for k in keys if e and e.get(k)]
        if v:
            return min(v)
    return None


def fm(v):
    return format(int(v), ",")


def main():
    prods = [p for p in C.load_products() if p["sizes"]]
    prices, meta = PS.load_prices()
    day = meta.get("fetched_at", "")
    cnt = defaultdict(lambda: [0, 0, []])   # (maker, group) -> [series, codes, prices]
    tot = defaultdict(lambda: [0, 0])
    dmin = {}
    for p in prods:
        g = next((n for n, cs in GROUPS if p["cat"] in cs), "そのほか")
        k = (p["maker"], g)
        cnt[k][0] += 1; cnt[k][1] += len(p["sizes"])
        tot[p["maker"]][0] += 1; tot[p["maker"]][1] += len(p["sizes"])
        for c, w, d, h in p["sizes"]:
            v = low(prices.get(c))
            if v:
                cnt[k][2].append(v)
            if g in ("小型・収納庫", "中型・大型"):
                dmin[p["maker"]] = min(dmin.get(p["maker"], 10 ** 9), d)

    def cell(m, g):
        s, n, ps = cnt.get((m, g), [0, 0, []])
        if not s:
            return "―"
        r = "%dシリーズ・%d型番" % (s, n)
        if ps:
            r += ("／実売の最安 %s円" % fm(min(ps)) if min(ps) == max(ps)
                  else "／実売の最安 %s〜%s円" % (fm(min(ps)), fm(max(ps))))
        return r

    rows = "\n".join("| %s | %s |" % (g, " | ".join(cell(m, g) for m in MK)) for g, _ in GROUPS)
    totrow = "| 合計 | %s |" % " | ".join("%dシリーズ・%d型番" % tuple(tot[m]) for m in MK)
    dep = " | ".join("%smm" % fm(dmin[m]) for m in MK)
    md = """---
slug: inaba-yodo-takubo-monooki-compare
title: イナバ・ヨドコウ・タクボの物置を比べる｜ラインナップの数と、公式が公開している情報の違い
description: 3社の物置を、当サイトに載せているラインナップの数と実売の最安、公式が公開している情報（床の耐荷重、風、内寸、重さ、部品の保有期間、保証、価格改定）で並べました。どのメーカーが良いかは書きません。
keywords: [物置 メーカー 比較, イナバ ヨドコウ タクボ, 物置 比較, イナバ物置, ヨド物置, タクボ物置]
date: 2026-12-29
---

イナバ・ヨドコウ・タクボの物置を並べます。当サイトの方針で、どのメーカーが良いかは書きません。並べるのは、**選べるものの数と値段**、それに**公式が何を公開しているか**の違いです。決めるときの材料にしてください。

## 選べるシリーズと型番の数

当サイトに載せている3社のラインナップです（色違いのシリーズも1シリーズとして数えています）。実売の最安は、型番ごとのYahoo!ショッピングの最安（%(day)s 時点、税込）の、いちばん安い型番からいちばん高い型番までです。

| 区分 | イナバ | ヨドコウ | タクボ |
|---|---|---|---|
%(rows)s
%(totrow)s

断熱材の入った物置を、いま出しているのはイナバだけです（ヨドコウのヨド蔵は2024年3月末で終了）。小型と中型・大型で、屋根を含む奥行がいちばん浅いものは次のとおりです。

| | イナバ | ヨドコウ | タクボ |
|---|---|---|---|
| 屋根を含む奥行のいちばん浅いもの（小型・中型・大型） | %(dep)s |

奥行の浅いところで選べる型番の話は、[奥行50cmを切ると、物置は1社しか選べない](monooki-narrow-space-maker.html)にあります。

## 公式が公開している情報の違い

各記事で3社の公式資料を当たった結果をまとめました。詳しい出典と確認日は、それぞれの記事にあります。

| 項目 | イナバ | ヨドコウ | タクボ |
|---|---|---|---|
| 床の耐荷重（[記事](monooki-floor-load.html)） | 面積あたり（取扱説明書に6,000N/㎡、床付タイプ） | 面積あたり（エルモ6,000N/m²、エスモ4,500N/m²） | **型番ごとの総重量**と、面積あたり（小型400kg/㎡、中・大型600kg/㎡） |
| 風の数値（[記事](monooki-wind-rating.html)） | **製品ページに基準風速34m/s**（フォルタのHSマーク付き機種） | よくある質問に「W830型（830N/m²）」（BL認定の説明の中） | 製品ページにもQ&Aにも見当たらない |
| 内寸と開口（[記事](monooki-naisun-koukai.html)） | シリーズ寸法表のPDF | 仕様図のDXF | 製品ページの表 |
| 重さ（[記事](monooki-weight.html)） | 機種別梱包明細に型番ごとの重量 | 見当たらない | 梱包明細書に型番ごとの重量 |
| 廃盤後の部品（[記事](monooki-parts-after-discontinued.html)） | **生産中止後10年まで**（取扱説明書） | **商品廃番後、約10年を基本に保有** | 年数の記載なし（販売店へ） |
| 保証（[記事](monooki-hosho-shuri.html)） | 5年（塗装の剥がれ・錆と電装部品は2年） | 5年（対象外の製品あり） | 5年（塗装の剥げ・錆は2年、電気部品は1年） |
| 多雪型の型番（[記事](monooki-snow-type-dimensions.html)） | 物置は一般型と同じ型番（ガレージには別の型番のシリーズあり） | エルモシャッターは製品ページに型番の掲載なし（ラヴィージュは豪雪型が VGCU の別型番） | 多雪型は型番に S が入る |
| 2027年の価格改定（[記事](../products/price-revision-2027.html)） | 2027年1月1日から「約4〜5％」 | 告知は見当たらない（2026年12月28日に確認） | 2027年2月1日の注文分から、一部製品 約3％・標準組立費 約10％ |
| 屋上・ベランダ（[記事](monooki-okenai-basho.html)） | 設置しないよう案内 | 設置しないよう案内 | 設置しないよう案内 |
| 古い物置の処分（[記事](monooki-removal-and-replacement.html)） | 「当社では廃棄等は行っておりません」 | 処分の項目なし（移設は販売店へ） | 処分の項目なし |

## 寸法から3社を横断して探す

3社の全{{codes_all=%(codes)s}}型番は、置ける寸法で横断して絞り込めます。[寸法から探す](../size/)、[型番から探す](../products/codes.html)、[3社のカタログ](../products/catalog-inaba.html)のほか、トップの診断ではメーカーを問わず条件の近いものから並べます。

## まとめ

- 当サイトに載せている数は、イナバ%(ti)s、ヨドコウ%(ty)s、タクボ%(tt)sです
- 断熱材の入った物置を、いま出しているのはイナバだけです
- 床の耐荷重を型番ごとに出しているのはタクボ、風の数値を製品ページに出しているのはイナバ、部品の保有年数を書いているのはヨドコウです
- 型番ごとの重さは、イナバとタクボの梱包明細にあります
- 2027年の価格改定を告知しているのはイナバ（1月1日〜）とタクボ（2月1日の注文分〜）です
""" % dict(day=day, rows=rows, totrow=totrow, dep=dep, codes=format(sum(tot[m][1] for m in MK), ","),
           ti="%dシリーズ・%d型番" % tuple(tot["inaba"]), ty="%dシリーズ・%d型番" % tuple(tot["yodoko"]),
           tt="%dシリーズ・%d型番" % tuple(tot["takubo"]))
    old = io.open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    if md != old:
        io.open(OUT, "w", encoding="utf-8").write(md)
    print("[3社の比較] 原稿を書きました", {m: tot[m] for m in MK})


if __name__ == "__main__":
    main()
