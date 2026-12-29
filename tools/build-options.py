#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""シリーズごとのオプション（公式のオプションのページ）を data/options.json にまとめる。2026-12-29

型番ページに「このシリーズのオプション（公式）」を出すため。後から頼めるかどうか（タクボの「セット納入／設置後納入」、
ヨドコウの「本体と同時発注／本体納品後追加」）も読む。イナバはオプションの説明がカタログ（電子ブック）にしかなく、
読み取れないので入れない。入力は _output/official-docs/options/ に保存した公式ページ（手で回す）。
  python3 tools/build-options.py
"""
import html as H, io, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOC = os.path.join(ROOT, "_output", "official-docs", "options")
OUT = os.path.join(ROOT, "data", "options.json")

TAKUBO = {"t-gp": "gp", "t-nd": "nd", "t-jn": "jn", "t-tp": "tp", "t-lsn": "ls"}
SUB = {"ND、NDE、TP、WSB用", "JN、JNA、WS、BS用", "正面用", "側面用", "全面棚タイプ用", "たて置きタイプ用",
       "1台収納用", "2台収納用追加部品", "オプション", "株式会社田窪工業所"}


def clean(x):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def timing(t):
    # 「側面の最前部には設置後納入はできません」のような、場所を限った書き方は除く
    if re.search(r"(?<!には)設置後納入\s*は、?\s*できません|本体と同時に(?:ご注文|発注)|同時にご注文", t):
        return "set"
    if ("セット納入" in t and "設置後納入" in t) or ("本体と同時発注" in t and re.search(r"本体納[品入]後追加", t)):
        return "both"
    return ""


def takubo(slug):
    h = io.open(os.path.join(DOC, "takubo_%s_option.html" % slug), encoding="utf-8").read()
    heads = [(m.start(), m.end(), clean(m.group(1))) for m in re.finditer(r"<h[2-4][^>]*>(.*?)</h[2-4]>", h, re.S)]
    i0 = next(i for i, x in enumerate(heads) if x[2] == "オプション")
    items = []
    parent = None
    for k in range(i0 + 1, len(heads)):
        s, e, name = heads[k]
        if not name or name in SUB or name.startswith(("物置/", "ガーデニング")):
            continue
        nxt = next((heads[j][0] for j in range(k + 1, len(heads)) if heads[j][2] not in SUB), len(h))
        body = clean(h[e:nxt])
        if name.startswith("壁パネル") and parent:
            items.append({"name": "%s %s" % (parent, name), "timing": timing(body)})
            continue
        if name.startswith("サッシ窓"):
            parent = name.replace("（ガラス付）", ""); continue
        if name == "付属棚・別売棚":
            name = "別売棚"
        items.append({"name": name, "timing": timing(body)})
    return items


def yodo():
    h = io.open(os.path.join(DOC, "yodo_erumo_option.html"), encoding="utf-8", errors="replace").read()
    t = re.sub(r"(\s*\|\s*)+", " | ", clean(re.sub(r"<[^>]+>", " | ", re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S))))
    names = ["別売棚（庫内設置用）", "別売棚（オープンスペース設置用）", "大型棚", "壁掛けフック", "結露低減材付屋根", "トイセット",
             "引き戸（側面専用）", "小窓", "換気扇用パネル（木枠付）", "換気ガラリ付パネル", "FIX窓付パネル", "床補強セット", "スロープ",
             "床マット", "車止めパイプ", "庫内LED照明", "シャッターカバー", "シャッター補強ワイヤー", "シャッターの延長（土間タイプのみ）",
             "間仕切りセット", "内アンカーセット", "アンカーボルト"]
    start = t.find("※ブラック色の設定があるオプションは")
    pos = []
    for n in names:
        k = t.find(" | " + n + " | ", start)
        if k >= 0:
            pos.append((k, n))
    pos.sort()
    out = {"y-lmd": [], "y-lod": []}
    for i, (k, n) in enumerate(pos):
        seg = t[k:pos[i + 1][0] if i + 1 < len(pos) else len(t)]
        m = re.search(r"対応シリーズ \|(.*?)\| (?!エルモ|コンビ|シャッター|連続型)", seg)
        ser = set(re.findall(r"エルモ|コンビ|シャッター|連続型", m.group(1))) if m else set()
        it = {"name": n, "timing": timing(seg)}
        if "エルモ" in ser:
            out["y-lmd"].append(it)
        if "シャッター" in ser:
            out["y-lod"].append(it)
    return out


def main():
    data = {}
    for pid, slug in TAKUBO.items():
        data[pid] = {"src": "https://www.e-ty.co.jp/seihin/%s/%s-option/" % (slug, slug), "items": takubo(slug),
                     "maker_note": "タクボ公式のオプションのページ"}
    for pid, items in yodo().items():
        data[pid] = {"src": "https://www.yodomonooki.jp/products/lumberroom/erumo_option/index.html", "items": items,
                     "maker_note": "ヨドコウ公式のオプションのページ"}
    doc = {"_説明": "シリーズごとのオプション（公式のオプションのページの見出し）。timing: both=本体と一緒にも後からも頼める（後からは別の品番・価格）、"
                    "set=本体と一緒に頼むことが条件、空=ページに区分の記載なし。tools/build-options.py が作る", "_確認日": "2026-12-29",
           "series": data}
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    for pid, v in data.items():
        print(pid, len(v["items"]), [(x["name"], x["timing"]) for x in v["items"]])


if __name__ == "__main__":
    main()
