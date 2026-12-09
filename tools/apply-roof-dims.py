#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""寸法を「屋根を含む外形」にそろえる（2026-12-09、ボス決定）

イナバの公式「詳細寸法表」（各シリーズのダウンロードページの size PDF）には
「屋根回り寸法」と「土台回り（側板回り）寸法」の2つがある。サイトはシリーズによって
どちらを載せるかが揃っていなかった。置けるかを見るには屋根回りのほうが安全側なので、
屋根回りにそろえる。

元資料は _output/official-docs/（tools/fetch-official-docs.py で取得）。
  ・表が文字で読めるもの（FS・FB・FT・FF・FP・BJX・BJX-T・SMX・SML）は
    _output/official-docs/inaba_size_parsed.json（pdfplumber で読んだもの）
  ・表が画像のもの（KMW）と、列の名前が違うもの（GRN・DM）は、表を目で読んだ値をここに書いた
一度当てたら、同じ値で何度流しても変わらない。
"""
import io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INDEX = os.path.join(ROOT, "index.html")
PARSED = os.path.join(ROOT, "_output", "official-docs", "inaba_size_parsed.json")

TABLE_SERIES = ("FS-", "FB-", "FT-", "FF-", "FP-", "BJX-", "SMX-", "SML-")

# KMW 詳細寸法表（KMWシリーズ1・2）：屋根回り A は側板回り C で、B は D で決まる（表で結合されている）
KMW_W = {900: 920, 1100: 1120, 1320: 1340, 1520: 1540, 1740: 1760, 1940: 1960, 2160: 2180}
KMW_D = {480: 535, 580: 635, 720: 775, 920: 975}
# GRN 詳細寸法表（独立型）：屋根部 J が間口、I が奥行（図で J＝80＋A＋80、I＝140＋B＋140）
GRN_W = {2130: 2290, 2630: 2790, 3130: 3290, 3630: 3790}
GRN_D = {4275: 4555, 4775: 5055, 5275: 5555, 5775: 6055, 6275: 6555}
# DM 詳細寸法表：外寸法 A は屋根を含む全幅（正面図）。奥行は屋根部寸法 G
DM_D = {2735: 2815, 3155: 3235, 3575: 3655}
# FP 詳細寸法表に FP-2626 の行が無い。同じ表で屋根回り A は間口ごと、B は奥行ごとに決まっているので、
# 間口2,630の行の A（2,740）と、奥行2,630の行の B（2,810：FP-3626HD 等）を使う
# FK 外形図（型番ごと、/data/download/PDF/FK/outside/）を目で読んだ屋根の間口×奥行。
# 側面流れなので屋根は左右に出る（100＋本体＋80）。FK-1818SA は前面流れで、前後に出る
FK_ROOF = {"FK-1814S": (1970, 1480), "FK-1815S": (1970, 1640), "FK-1818SA": (1900, 1970),
           "FK-2214S": (2390, 1480), "FK-2215S": (2390, 1640), "FK-2218S": (2390, 1900), "FK-2222S": (2390, 2320),
           "FK-2614S": (2810, 1480), "FK-2615S": (2810, 1640), "FK-2618S": (2810, 1900), "FK-2622S": (2810, 2320),
           "FK-2626S": (2810, 2740), "FK-3014S": (3230, 1480), "FK-3015S": (3230, 1640), "FK-3018S": (3230, 1900),
           "FK-3022S": (3230, 2320), "FK-3026S": (3230, 2740)}
# FM 外形図（SD・HD・HY の全31型番）を目で読んだ値。FMシリーズ寸法表（PDF）の屋根回り寸法とも31件一致を確かめた。間口×奥行は型番の数字4桁で決まる（SD・HD・HY で同じ）
FM_ROOF = {"1422": (1480, 2390), "1426": (1480, 2810), "1526": (1640, 2810), "1530": (1640, 3230),
           "1826": (1900, 2810), "1830": (1900, 3230), "2226": (2320, 2810), "2230": (2320, 3230),
           "2235": (2320, 3650), "2626": (2740, 2810), "2630": (2740, 3230), "2635": (2740, 3650)}
FP_EXTRA = {"FP-2626HD": (2740, 2810, 2385), "FP-2626SD": (2740, 2810, 2085)}


def _load(name):
    path = os.path.join(ROOT, "_output", "official-docs", name)
    return json.load(io.open(path, encoding="utf-8")) if os.path.exists(path) else {}


# タクボ：型番ごとの CAD図面PDF（<型番>-CD.pdf ほか）と組立説明書の表から読んだ屋根の間口・奥行
#   （_output/official-docs/parse_takubo_cd.py → takubo_roof_final.json）
# ヨドコウ：型番ごとの CAD（DXF）の寸法文字から読んだ屋根の間口・奥行（.5 は四捨五入）
#   （ヨドコウの寸法の読み取りは _output/official-docs/yodo_roof_final.json）
TAKUBO = _load("takubo_roof_final.json")
YODO = _load("yodo_roof_final.json")
UNRESOLVED = []


def target(code, w, d, h, parsed):
    if code in TAKUBO:
        return TAKUBO[code][0], TAKUBO[code][1], h
    if code in YODO:
        return YODO[code][0], YODO[code][1], h
    if re.match(r"(ESF|LMD|LOD|VGC|VGCU)-", code) or code.split("-")[0] in (
            "GP", "ND", "JN", "JNA", "BS", "B", "LSN", "NDE", "WS", "TP", "PY"):
        UNRESOLVED.append(code)
        return None
    if code in FP_EXTRA:
        return FP_EXTRA[code]
    if code in FK_ROOF:
        return FK_ROOF[code] + (h,)
    if code.startswith("FM-"):
        return FM_ROOF[code[3:7]] + (h,)
    if code.startswith("FW-"):
        # FWシリーズ寸法表（2026-12-09 取得）。E 列は高さではなく内部寸法なので、高さはそのまま
        v = parsed[code][1]
        if (v["C"], v["D"]) != (w, d):
            raise SystemExit("[中止] FW の土台回りがサイトと合わない: %s" % code)
        return v["A"], v["B"], h
    if code.startswith("KMW-"):
        return KMW_W[w], KMW_D[d], h
    if code.startswith("GRN-"):
        return GRN_W[w], GRN_D[d], h
    if code.startswith("DM-"):
        return w, DM_D[d], h
    if code.startswith(TABLE_SERIES):
        key = code
        if key not in parsed and code.startswith("BJX-") and code.endswith("T"):
            key = code[:-1]                  # タイヤストッカーは BJX の表に (T) として載る
        v = parsed.get(key)
        if not v:
            raise SystemExit("[中止] 詳細寸法表に無い型番: " + code)
        v = v[1]
        # 表の土台回りがサイトの値と一致すること（取り違え防止）。MJX は既に屋根回り
        if (v["C"], v["D"]) != (w, d) and (v["A"], v["B"]) != (w, d):
            raise SystemExit("[中止] 表の土台回りがサイトと合わない: %s site=%s,%s table=%s" % (code, w, d, v))
        return v["A"], v["B"], v["E"]
    return None


def main():
    parsed = json.load(io.open(PARSED, encoding="utf-8"))
    s = io.open(INDEX, encoding="utf-8").read()
    pat = re.compile(r"\{\s*code:'([^']+)',\s*w:\s*(\d+),\s*d:\s*(\d+),\s*h:\s*(\d+)\s*\}")
    changes = []

    def rep(m):
        code, w, d, h = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))
        t = target(code, w, d, h, parsed)
        if not t or t == (w, d, h):
            return m.group(0)
        changes.append((code, (w, d, h), t))
        return "{ code:'%s', w:%d, d:%d, h:%d }" % (code, t[0], t[1], t[2])

    n_all = len(pat.findall(s))
    s2 = pat.sub(rep, s)
    print("[屋根回り] PRODUCTS の型番 %d 件を読んだ" % n_all)
    if UNRESOLVED:
        print("[屋根回り] まだ屋根の寸法が取れていない型番 %d：%s" % (len(UNRESOLVED), " ".join(UNRESOLVED[:12])))
        if "--check" not in sys.argv:
            raise SystemExit("[中止] 3社そろうまで当てない（一部だけ当てるとメーカー間で比較が偏る）")
    if "--check" not in sys.argv:
        io.open(INDEX, "w", encoding="utf-8").write(s2)
    print("[屋根回り] %d 型番を置き換え%s" % (len(changes), "（確認だけ）" if "--check" in sys.argv else ""))
    by = {}
    for c, a, b in changes:
        by.setdefault(c.split("-")[0], []).append((c, a, b))
    for k, v in by.items():
        print("  %-4s %3d  例 %s %s→%s" % (k, len(v), v[0][0], v[0][1], v[0][2]))
    json.dump([[c, a, b] for c, a, b in changes],
              io.open(os.path.join(ROOT, "_output", "official-docs", "roof_changes.json"), "w", encoding="utf-8"),
              ensure_ascii=False)


main()
