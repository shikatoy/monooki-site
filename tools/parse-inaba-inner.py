#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""イナバ公式の「シリーズ寸法表」PDFから、内寸・開口・内高を取り出す。2026-12-29（手で回す）

入力は _output/official-docs/inaba/*size*.pdf。出力は index.html の INNER に貼る行（標準出力）。
空のセルは「上と同じ」（結合セル）なので引き継ぐ。行の取り違えを防ぐため、同じ行の屋根回り・本体・高さが
当サイトの PRODUCTS と body-dims.json に一致した型番だけを通し、1つでも合わなければ捨てて理由を出す。
内高に「一・多・豪」の別があるときは一般型の値を使う（当サイトの型番索引が一般型のため）。
FW（物置＋開放スペース）は内寸が2か所に分かれるので入れない。FK は寸法表が無い。
KMW のPDFは文字が図形なので、表を目で読んで規則にした（下の kmw。2026-12-29 に全63型番の表と突き合わせ）。
FM のバイク床付は、表の型番が HYN、当サイトの索引は HY。外寸が同じことを確かめて HY に入れる。
  python3 tools/parse-inaba-inner.py > /tmp/inner.txt
"""
import glob, importlib.util, os, re, sys
import pdfplumber
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sp = importlib.util.spec_from_file_location("c", os.path.join(HERE, "_common_page.py"))
C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
DOC = os.path.join(ROOT, "_output", "official-docs", "inaba")
# 列の見出し文字 → 意味（内寸W, 内寸D, 内高, 開口W, 開口H）。シリーズごとに並びが違う
MAP = {"bjx-t": "FGJHI", "bjx": "FGJHI", "mjx": "FGJHI", "fb": "GHKJI", "ff": "GHKJI", "fm": "GHKJI",
       "fp": "GHKJI", "fs": "GHKJI", "ft": "GHKJI", "sml": "GHIKL", "smx": "GHIKL"}
Z = str.maketrans("ＡＢＣＤＥＦＧＨＩＪＫＬ", "ABCDEFGHIJKL")


def val(x):
    """一般型の値。「一多：1,890 豪：1,860」は最初（一般型を含むほう）を使う"""
    x = (x or "").replace(" ", "").replace("\n", "/")
    if re.fullmatch(r"[\d,]+", x):
        return int(x.replace(",", ""))
    m = re.match(r"一[多豪]*：([\d,]+)", x)
    return int(m.group(1).replace(",", "")) if m else None


def main():
    ours = {s[0]: (p, s) for p in C.load_products() if p["maker"] == "inaba" for s in p["sizes"]}
    body = C.load_body(); have = C.load_inner(); out, bad = {}, []
    for f in sorted(glob.glob(os.path.join(DOC, "*size*.pdf"))):
        key = os.path.basename(f).split("__")[0]
        if key not in MAP:
            continue
        with pdfplumber.open(f) as pdf:
            for pg in pdf.pages:
                for t in pg.extract_tables():
                    lab = next((i for i, r in enumerate(t[:6]) if "屋根回り" in " ".join(x or "" for x in r)), None)
                    if lab is None:
                        continue
                    lab += 1
                    col = {}
                    for i, x in enumerate(t[lab]):
                        x = (x or "").strip().translate(Z)[:1]
                        if x and x not in col:
                            col[x] = i
                    last, pre = {}, ""
                    for r in t[lab + 1:]:
                        raw = re.sub(r"\s", "", r[0] or "")
                        m = re.match(r"([A-Z]+-[A-Z]*)?([0-9][0-9A-Z+\-]*)", raw)
                        if not m:
                            continue
                        pre = m.group(1) or pre
                        code = pre + m.group(2)
                        v = {}
                        for L, i in col.items():
                            c = (r[i] or "").strip()
                            v[L] = last.get(L) if not c else val(c)
                        last = v
                        if code not in ours and re.match(r"FM-\d{4}HYN$", code):
                            code = code[:-1]
                        if code not in ours or code in out:
                            continue
                        s = ours[code][1]
                        if (v.get("A"), v.get("B")) != (s[1], s[2]) or (v.get("C"), v.get("D")) != tuple(body[code]) or v.get("E") != s[3]:
                            bad.append("%s 外寸が合わない %s / %s %s" % (code, [v.get(k) for k in "ABCDE"], s[1:4], body[code])); continue
                        iw, idp, ih, ow, oh = (v.get(k) for k in MAP[key])
                        if key == "ft":   # 縦長型は表の内寸が奥行・間口の順
                            iw, idp = idp, iw
                        C_, D_ = body[code]
                        ok = iw and idp and ih and 0 < C_ - iw < 330 and 0 < D_ - idp < 330 and 0 < s[3] - ih < 420 \
                            and (ow is None or 0 < ow <= iw) and (oh is None or 0 < oh < s[3])
                        if not ok:
                            bad.append("%s 範囲外 %s 本体%s 高さ%s" % (code, (iw, idp, ih, ow, oh), body[code], s[3])); continue
                        if code in have and have[code][:2] != (iw, idp):
                            bad.append("%s 既存と違う %s / %s" % (code, have[code], (iw, idp, ih, ow, oh)))
                        out[code] = (iw, idp, ih, ow, oh)
    # アルシアフィット：表の罫線が無く文字だけなので、型番の行（内寸W 内寸D 開口H）と間口ごとの開口Wで読む
    with pdfplumber.open(os.path.join(DOC, "dm__DM-size.pdf")) as pdf:
        tx = pdf.pages[0].extract_text()
    ls = tx.split("\n")
    for i, l in enumerate(ls):
        m = re.match(r"(DM-(\d\d)\d\dH[DY]) ([\d,]+) ([\d,]+) ([\d,]+)(?: ([\d,]+))?$", l.strip())
        if not m:
            continue
        iw, idp, oh = (int(m.group(k).replace(",", "")) for k in (3, 4, 5))
        ih = int(m.group(6).replace(",", "")) if m.group(6) else None
        if ih is None:
            q = re.match(r"一多?： ([\d,]+)", ls[i - 1].strip()); ih = int(q.group(1).replace(",", "")) if q else None
        ow = {"18": 1544, "22": 1964, "26": 2384}[m.group(2)]     # 開口部寸法の幅（間口ごとに1つ）
        for code in (m.group(1) + "A", m.group(1) + "B"):
            if code not in ours:
                continue
            C_, D_ = body[code]
            if 0 < C_ - iw < 330 and 0 < D_ - idp < 330 and ih:
                out[code] = (iw, idp, ih, ow, oh)
            else:
                bad.append("%s DM %s %s" % (code, (iw, idp, ih, oh), body[code]))
    # ナイソーシスター（KMW）：内寸の間口は奥行480・580の型が本体−63、720・920の型が本体−139。奥行は本体−121、内高は高さ−133、開口の高さは高さ−151
    kow = {900: 365, 1100: 465, 1320: 575, 1520: 675, 1740: 785, 1940: 842, 2160: 952}
    for code, (p, s) in ours.items():
        if p["id"] == "i-kmw":
            C_, D_ = body[code]
            out[code] = (C_ - (63 if D_ < 700 else 139), D_ - 121, s[3] - 133, kow[C_], s[3] - 151)
    import collections
    n = collections.Counter(ours[c][0]["id"] for c in out); tot = collections.Counter(p["id"] for p, _ in ours.values())
    for k in tot:
        print(k, n[k], "/", tot[k], next((str((c, out[c])) for c in out if ours[c][0]["id"] == k), ""), file=sys.stderr)
    for b in bad[:60]:
        print("  捨てた:", b, file=sys.stderr)
    for pid in tot:
        cs = [c for c in (s[0] for p in C.load_products() if p["id"] == pid for s in p["sizes"]) if c in out]
        if cs:
            print("  /* %s */" % ours[cs[0]][0]["name"])
            for c in cs:
                print("  '%s': [%s]," % (c, ", ".join("null" if x is None else str(x) for x in out[c])))


if __name__ == "__main__":
    main()
