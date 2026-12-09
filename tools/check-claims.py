#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""記事に手で書いた「データから出した数」が、今のデータと合っているか確かめる。

記事は生成物ではないので、PRODUCTS が増えても本文の数字は古いまま残る。
2026-10-04 に「物置527型番／升目102」と書いた記事が実際は566／104に
なっていたのを見つけたため、この検査を入れた。

使い方：記事側で、データから出した数を span で包んで id を付ける。

    物置<span data-claim="total">566</span>型番が埋めている升目は
    <span data-claim="cells">104</span>ありました

付けられる id
    total          寸法の絞り込みの対象（CAT_OK の4区分）の型番の総数
    series_all     掲載しているシリーズの数（区分を問わない）
    codes_all      掲載している型番の総数（区分を問わない）
    shapes_all     外形寸法の種類（シリーズ内で同じ間口×奥行×高さは1つに数える／区分を問わない）
    shapes_ok      そのうち、寸法の絞り込みの対象（CAT_OK の4区分）のもの
    inner_all      公式の内部寸法・開口部寸法を載せている型番の数（INNER の件数）
    cells          間口×奥行を300mm刻みにした升目のうち、埋まっている数
    cells1/2/3     そのうち1社だけ／2社／3社がそろう升目の数
    d<数>          奥行がその値の型番数（例 d448）
    w<数>          間口がその値の型番数
    h<数>          高さがその値の型番数
    dmakers<数>    奥行がその値に入るメーカー数
    wmakers<数>    間口がその値に入るメーカー数
    steps_total    同じシリーズの中で1寸法だけが違う、隣り合わせの型番の組の総数
                   （tools/build-step-pairs.py が製品ページに出している数の合計）
    codes_<id>     そのシリーズの型番数（id は PRODUCTS の id。t-nd など）
                   このシリーズ単位の3つだけは、物置以外の区分も対象にする
    fp_<id>        そのシリーズの間口×奥行の種類
    fpmulti_<id>   そのうち高さが2通り以上ある数
                   id は + でつなぐと合算できる（fp_t-nd+t-jn）

id が無い数字は見ない。包んだものだけを見る。
"""
import glob, importlib.util, io, os, re, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location("c", os.path.join(HERE, "_common_page.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)

STEP = 300


def dataset():
    rows = []
    for p in C.load_products():
        if p["cat"] not in C.CAT_OK:
            continue
        for code, w, d, h in p["sizes"]:
            rows.append(dict(maker=p["maker"], sid=p["id"], w=w, d=d, h=h))
    return rows


def step_pairs():
    """1寸法だけが違う隣り合わせの組の総数。build-step-pairs.py と同じ数え方。"""
    n = 0
    for p in C.load_products():
        if p["cat"] not in C.CAT_OK:
            continue
        szs = [dict(w=w, d=d, h=h) for _, w, d, h in p["sizes"]]
        for ax, fixed in (("d", ("w", "h")), ("w", ("d", "h")), ("h", ("w", "d"))):
            g = defaultdict(set)
            for s0 in szs:
                g[tuple(s0[k] for k in fixed)].add(s0[ax])
            for vals in g.values():
                n += max(0, len(vals) - 1)
    return n


def dataset_all():
    """シリーズ単位の数（codes_/fp_/fpmulti_）は、物置以外のシリーズも対象にする。
    2026-10-08：タイヤストッカー（区分はタイヤ収納庫）の型番数を記事に書いたところ、
    CAT_OK で絞った行に sid が無く「知らない claim id」で止まった。"""
    rows = []
    for p in C.load_products():
        for code, w, d, h in p["sizes"]:
            rows.append(dict(maker=p["maker"], sid=p["id"], w=w, d=d, h=h))
    return rows


def series_stats(rows, ids):
    """シリーズ（複数可）をまとめたときの 型番数／床の種類／高さが2通り以上ある床の数。"""
    v = [r for r in rows if r["sid"] in ids]
    fp = defaultdict(set)
    for r in v:
        fp[(r["w"], r["d"])].add(r["h"])
    return len(v), len(fp), sum(1 for hs in fp.values() if len(hs) >= 2)


def expected(cid, rows):
    """id から今の正しい数を出す。分からない id は None。"""
    if cid == "total":
        return len(rows)
    if cid == "series_all":
        return len(C.load_products())
    if cid == "codes_all":
        return sum(len(p["sizes"]) for p in C.load_products())
    if cid == "inner_all":
        return len(C.load_inner())
    if cid in ("shapes_all", "shapes_ok"):
        # 外形寸法の種類。シリーズをまたぐ同寸は別に数える（別商品なので）
        sh = set()
        for p in C.load_products():
            if cid == "shapes_ok" and p["cat"] not in C.CAT_OK:
                continue
            for code, w, d, h in p["sizes"]:
                sh.add((p["id"], w, d, h))
        return len(sh)
    if cid == "steps_total":
        return step_pairs()
    if cid.startswith("cells"):
        cell = defaultdict(set)
        for r in rows:
            cell[(r["w"] // STEP, r["d"] // STEP)].add(r["maker"])
        if cid == "cells":
            return len(cell)
        m = re.fullmatch(r"cells([123])", cid)
        if m:
            return sum(1 for v in cell.values() if len(v) == int(m.group(1)))
        return None
    m = re.fullmatch(r"([dwh])(\d+)", cid)
    if m:
        return sum(1 for r in rows if r[m.group(1)] == int(m.group(2)))
    m = re.fullmatch(r"([dw])makers(\d+)", cid)
    if m:
        k, v = m.group(1), int(m.group(2))
        return len({r["maker"] for r in rows if r[k] == v})
    # 確認申請・固定資産税の記事（2026-12-07）。本体（土台回り）の寸法で当てはめる。
    # 床面積や「奥行1m」は建物の本体の話なので、屋根の出は含めない（2026-12-09）
    if cid in ("law_nagano", "law_kagawa", "area_over10"):
        n = 0
        body = C.load_body()
        for p in C.load_products():
            for code, w, d, h in p["sizes"]:
                w, d = body.get(code, (w, d))
                if cid == "law_nagano":
                    ok = (d <= 1000 and h <= 2300 and w * d <= 5000000) or h <= 1400
                elif cid == "law_kagawa":
                    ok = d <= 1000 and w <= 2000 and h <= 2300
                else:
                    ok = w * d > 10000000
                n += 1 if ok else 0
        return n
    # シリーズ単位: codes_<id> / fp_<id> / fpmulti_<id>
    # <id> は index.html の PRODUCTS の id（t-nd など）。+ でつないで合算できる
    m = re.fullmatch(r"(codes|fp|fpmulti)_([a-z0-9+-]+)", cid)
    if m:
        ids = set(m.group(2).split("+"))
        allrows = dataset_all()
        if not ids <= {r["sid"] for r in allrows}:
            return None
        n_codes, n_fp, n_multi = series_stats(allrows, ids)
        return {"codes": n_codes, "fp": n_fp, "fpmulti": n_multi}[m.group(1)]
    return None


def main():
    rows = dataset()
    pat = re.compile(r'data-claim="([a-z0-9_:+-]+)"[^>]*>\s*([0-9,]+)\s*<')
    # title や meta の中の数字は span で囲めないので、直後のコメントで印を付ける。
    #   <title>…全1,117型番…</title><!--claim:codes_all=1,117-->
    # 2026-10-20 にトップページの title と description へ型番数を入れたときに追加した。
    # 印だけ残って本文の数字が直っていない事故を防ぐため、
    # 印の数字がその行（タグ）の中にも出てくることまで確かめる。
    cpat = re.compile(r'(<(title|meta)\b[^>]*>[^<]*(?:</title>)?)\s*<!--claim:([a-z0-9_:+-]+)=([0-9,]+)-->')
    bad, unknown, n = [], [], 0
    files = sorted(set(glob.glob(os.path.join(ROOT, "*.html"))
                       + glob.glob(os.path.join(ROOT, "*", "*.html"))))
    for f in files:
        s = io.open(f, encoding="utf-8").read()
        for m in pat.finditer(s):
            cid, got = m.group(1), int(m.group(2).replace(",", ""))
            exp = expected(cid, rows)
            rel = os.path.relpath(f, ROOT)
            if exp is None:
                unknown.append((rel, cid)); continue
            n += 1
            if exp != got:
                bad.append((rel, cid, got, exp))
        for m in cpat.finditer(s):
            tag, cid, raw = m.group(1), m.group(3), m.group(4)
            got = int(raw.replace(",", ""))
            exp = expected(cid, rows)
            rel = os.path.relpath(f, ROOT)
            if exp is None:
                unknown.append((rel, cid)); continue
            n += 1
            if exp != got:
                bad.append((rel, cid, got, exp))
            elif raw not in tag:
                bad.append((rel, cid + "（印だけで、中に数字が無い）", got, exp))

    # llms.txt は span を置けないので、行の形を決め打ちで見る。
    # 2026-10-29 まで製品索引の行が手書きのままで、実数が34製品・1,141型番に
    # なっても「全18製品」と書いたままだった。build-llms.py が毎回書き直す形に
    # したが、その生成は publish.sh で警告どまりなので、ここでも数える。
    # 製品一覧ページの <title>。2026-12-07 に「全18製品」のまま（実数34）と分かった。
    # 検索結果にそのまま出る文字なので、ここでも数える。
    pp = os.path.join(ROOT, "products", "index.html")
    if os.path.exists(pp):
        s = io.open(pp, encoding="utf-8").read()
        m = re.search(r"<title>[^<]*?全([0-9,]+)製品", s)
        exp = expected("series_all", rows)
        if not m:
            bad.append(("products/index.html", "series_all（題名に製品数が無い）", 0, exp or 0))
        else:
            n += 1
            got = int(m.group(1).replace(",", ""))
            if got != exp:
                bad.append(("products/index.html", "series_all（題名）", got, exp))

    lp = os.path.join(ROOT, "llms.txt")
    if os.path.exists(lp):
        s = io.open(lp, encoding="utf-8").read()
        for cid, rx in (("series_all", r"^- 製品索引:.*?全([0-9,]+)製品"),
                        ("codes_all", r"^- 製品索引:.*?製品・([0-9,]+)型番"),
                        ("codes_all", r"^- 型番から探す（3社の全([0-9,]+)型番")):
            m = re.search(rx, s, re.M)
            if not m:
                bad.append(("llms.txt", cid + "（行が見当たりません）", 0,
                            expected(cid, rows) or 0))
                continue
            n += 1
            got, exp = int(m.group(1).replace(",", "")), expected(cid, rows)
            if exp != got:
                bad.append(("llms.txt", cid, got, exp))

    for rel, cid in unknown:
        print("[注意] %s: 知らない claim id 「%s」。check-claims.py に足すか、綴りを直してください。" % (rel, cid))
    if bad:
        print("[中止] 本文の数字が今のデータと合っていません。")
        for rel, cid, got, exp in bad:
            print("   %-44s %-10s 本文 %s → 正しくは %s" % (rel, cid, "{:,}".format(got), "{:,}".format(exp)))
        print("   数字を直すか、記述そのものを見直してから公開してください。")
        return 1
    print("[数字の検査] %d 件すべて現在のデータと一致" % n)
    return 1 if unknown else 0


if __name__ == "__main__":
    sys.exit(main())
