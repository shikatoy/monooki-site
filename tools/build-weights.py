#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""型番ごとの重さ（メーカー公式の梱包明細に書かれた重量）を data/weights.json にまとめる。2026-12-29

GSC（9/28〜12/27）で「物置 重さ」「物置 重量」など重さの語が合わせて44表示・平均約10位・0クリック。
重さを製品ページに書いているメーカーは無いが、イナバとタクボは型番ごとの「梱包明細」を公開していて、
そこに重量が書いてある（イナバ：機種ごとの「重量 : 約○kg」、タクボ：梱包の「合計 ○㎏」）。
梱包明細の重量は、届く梱包をすべて合わせた重さ。組み上がった物置の重さとして書かれたものではない。

入力は _output/official-docs/ に保存した梱包明細のPDF（公開しない）。publish.sh からは呼ばない（手で回す）。
  python3 tools/build-weights.py
イナバは一般型の重量（「共通」と書かれたものを含む）。タクボは、梱包明細の見出しに型番がある場合はその列、
合計が1つだけの場合はそれ。棚の種類で2つあるもの（グランプレステージ）は幅で持つ。読み方が決められないものは入れない。
"""
import glob, io, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import _common_page as C  # noqa: E402

DOCS = os.path.join(ROOT, "_output", "official-docs")
OUT = os.path.join(ROOT, "data", "weights.json")


def text(path):
    return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout.split("\n")


def inaba(ours):
    res = {}
    for f in sorted(glob.glob(os.path.join(DOCS, "inaba", "meisai", "*.pdf"))):
        url = "https://www.inaba-ss.co.jp/" + os.path.basename(f).replace("data_meisai_", "data/meisai/").replace("_pdf_", "/pdf/")
        t = text(f)
        for i, l in enumerate(t):
            ws = [(m.start(), float(m.group(1).replace(",", "")))
                  for m in re.finditer(r"重\s*量\s*[:：]\s*約?\s*([\d.,]+)\s*[kKｋ]", l)]
            if not ws:
                continue
            code_line = snow_line = None
            for j in range(i - 1, max(0, i - 6), -1):
                if snow_line is None and re.search(r"積\s*雪", t[j]):
                    snow_line = t[j]
                if re.search(r"\b[A-Z]{1,4}-[\dA-Z]", t[j]) and not re.search(r"梱包|重\s*量", t[j]):
                    code_line = t[j]; break
            if not code_line:
                continue
            codes = [(m.start(), m.group(0).split("/")[0]) for m in re.finditer(r"[A-Z]{1,4}-[0-9A-Z][0-9A-Z・･\-/+]*", code_line)]
            snows = [(m.start(), m.group(1)) for m in re.finditer(r"積\s*雪\s*[:：]\s*(\S+)", snow_line or "")]
            for pos, w in ws:
                c = min(codes, key=lambda x: abs(x[0] - pos))[1]
                s = min(snows, key=lambda x: abs(x[0] - pos))[1] if snows else ""
                if c in ours and ("一般" in s or "共通" in s) and c not in res:
                    res[c] = {"kg": w, "src": url, "doc": "イナバ公式 梱包明細（一般型）"}
    return res


def takubo(ours):
    res = {}
    for f in sorted(glob.glob(os.path.join(DOCS, "takubo", "km", "*-KM.pdf"))):
        code = os.path.basename(f)[:-7]
        key = code if code in ours else code.replace("GPY", "GP")
        if key not in ours or key in res:
            continue
        url = "https://www.e-ty.co.jp/media/" + os.path.basename(f)
        t = text(f)
        tots = [(i, m.start(), float(m.group(1))) for i, l in enumerate(t) for m in re.finditer(r"合計\s*([\d.]+)\s*㎏", l)]
        heads = [(i, m.start(), m.group(1)) for i, l in enumerate(t)
                 for m in re.finditer(r"◎\s*([A-Z]{1,4}-[0-9A-Z]+)（[^）]*）の場合", l)]
        kg = None
        if heads:
            hs = [h for h in heads if h[2] == code]
            if hs:
                cand = [x for x in tots if x[0] > hs[0][0]]
                if cand:
                    ln = min(x[0] for x in cand)
                    kg = min((x for x in cand if x[0] == ln), key=lambda x: abs(x[1] - hs[0][1]))[2]
        elif len(tots) == 1:
            kg = tots[0][2]
        elif key.startswith("GP-") and len(tots) == 2:
            kg = sorted([tots[0][2], tots[1][2]])   # 棚の種類（F・T など）で2つ
        if kg is not None:
            res[key] = {"kg": kg, "src": url, "doc": "タクボ公式 梱包明細"}
    return res


def main():
    prods = C.load_products()
    ours_i = {c for p in prods if p["maker"] == "inaba" for c, *_ in p["sizes"]}
    ours_t = {c for p in prods if p["maker"] == "takubo" for c, *_ in p["sizes"]}
    data = inaba(ours_i)
    data.update(takubo(ours_t))
    doc = {"_説明": "型番ごとの重さ。メーカー公式の梱包明細に書かれた重量（届く梱包を合わせた重さ）。tools/build-weights.py が作る。"
                    "kg が [a, b] のものは、棚の種類で梱包明細が2つあるもの",
           "_確認日": "2026-12-29", "codes": dict(sorted(data.items()))}
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    by = {}
    for p in prods:
        n = sum(1 for c, *_ in p["sizes"] if c in data)
        if n:
            by[p["name"]] = (n, len(p["sizes"]))
    print("[重さ] %d 型番" % len(data), by)


if __name__ == "__main__":
    main()
