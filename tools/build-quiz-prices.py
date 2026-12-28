#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""トップの診断の結果に出す実売の最安を、小さなJSON（data/quiz-prices.json）にまとめる。2026-12-28

GA4（11/30〜12/27）で提携リンクのクリックがいちばん多かったのはトップの診断の結果（8回）。
結果のカードに、条件に合うサイズの中で実売がいちばん安い型番と、その価格・型番ページへの入口を出す。
価格は data/prices.json のうち、最後に取った日（_meta.fetched_at）に取れた型番だけ（サイズ表と同じ決まり）。
提携リンクへの包み方も build-product-sizes.py の _wrap と同じ。index.html は結果を出すときにこのJSONを読む。
"""
import importlib.util, io, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "quiz-prices.json")
Y = "https://store.shopping.yahoo.co.jp/"

sp = importlib.util.spec_from_file_location("ps", os.path.join(HERE, "build-product-sizes.py"))
PS = importlib.util.module_from_spec(sp); sp.loader.exec_module(PS)


def main():
    prices, meta = PS.load_prices()
    out = {}
    for code, e in sorted(prices.items()):
        best = None
        for key, label in (("body", "本体"), ("install", "組立込")):
            main_, lim = e.get(key), e.get(key + "_lim")
            b = main_ or lim
            if not b:
                continue
            n = (main_ or {}).get("n", 0) + (lim or {}).get("n", 0)
            url = b["url"]
            if b.get("src") != "yahoo" or not url.startswith(Y):
                best = None; break  # 今の取得元は Yahoo!ショッピングだけ。ほかが来たら作り直す
            best = [b["min"], 0 if label == "本体" else 1, n, url[len(Y):], 0 if main_ else 1]
            break  # 本体の値段があればそれを出す（サイズ表の1つ目と同じ）
        if best:
            out[code] = best
    sl = lambda c: re.sub(r"[^A-Za-z0-9_-]", "_", c.replace("+", "_"))
    for c in out:
        out[c].append(1 if os.path.exists(os.path.join(ROOT, "code", sl(c) + ".html")) else 0)
    vc = PS.AFF.get("yahoo_vc") or {}
    doc = {"_説明": "診断の結果に出す実売の最安。tools/build-quiz-prices.py が data/prices.json から作る。"
                    "値は [最安の円, 本体0・組立込1, 出品数, Yahoo!ショッピングの店以下のパス, 地域限定の出品だけなら1, 型番ページがあれば1]。"
                    "vc があれば提携リンクに包む（build-product-sizes.py の _wrap と同じ形）",
           "fetched_at": meta.get("fetched_at", ""), "store": Y,
           "vc": {"sid": vc.get("sid", ""), "pid": vc.get("pid", "")}, "codes": out}
    s = json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n"
    old = io.open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    if s != old:
        io.open(OUT, "w", encoding="utf-8").write(s)
    print("[診断の実売の最安] %d 型番（%s 時点）／%d KB" % (len(out), doc["fetched_at"], len(s.encode()) // 1024))


if __name__ == "__main__":
    main()
