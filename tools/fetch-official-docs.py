#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公式の寸法資料を手元に集める（2026-12-09）

寸法を「屋根を含む外形」にそろえるための元資料を、メーカー公式から落とす。
Claude の作業環境からは3社のサイトにつながらないので、yuta さんの Mac で動かす。

  python3 tools/fetch-official-docs.py

保存先：_output/official-docs/<メーカー>/（git には入れない）
  イナバ：各シリーズのダウンロードページに載る PDF のうち、寸法表（size）と仕様（shiyo）
  ヨドコウ：各シリーズの size.html と、そこに載る寸法図の画像
  タクボ：各シリーズのページと、型番ごとの組立説明書 PDF（<型番>-KS.pdf。機種別サイズ表に屋根間口・屋根奥行がある）
"""
import importlib.util, os, re, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "_output", "official-docs")
UA = {"User-Agent": "Mozilla/5.0 (Macintosh) monooki-erabi.com docs check"}

sp = importlib.util.spec_from_file_location("c", os.path.join(HERE, "_common_page.py"))
C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)

log = []


def get(url):
    time.sleep(1.0)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        log.append("%d %s" % (e.code, url)); return None
    except Exception as e:
        log.append("ERR %s %s" % (url, str(e)[:80])); return None


def save(maker, name, data):
    d = os.path.join(OUT, maker); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name), "wb") as f:
        f.write(data)


def inaba():
    slugs = ["mjx", "fs", "fm", "fk", "fb", "ft", "grn", "tbj", "ff", "fw", "bjx", "bjx-t",
             "kmw", "fp", "smx", "dm"]
    pages = [("monooki", s) for s in slugs] + [("active", "sml")]
    n = 0
    for area, s in pages:
        h = get("https://www.inaba-ss.co.jp/%s/download/%s/" % (area, s))
        if not h:
            continue
        h = h.decode("utf-8", "replace")
        save("inaba", "download-%s.html" % s, h.encode("utf-8"))
        links = set(re.findall(r'https://www\.inaba-ss\.co\.jp/wp/wp-content/uploads/[^"\'\s]+\.pdf', h))
        for u in sorted(links):
            base = os.path.basename(u).lower()
            if "size" in base or "shiyo" in base:
                b = get(u)
                if b:
                    save("inaba", "%s__%s" % (s, os.path.basename(u)), b); n += 1
    print("[イナバ] PDF %d 件" % n)


def yodo():
    series = ["lumberroom/esumo", "lumberroom/esumo_black", "lumberroom/erumo",
              "lumberroom/erumo_black", "lumberroom/erumo_sh", "lumberroom/erumo_sh_bk",
              "garage/ravige"]
    n = 0
    for s in series:
        base = "https://www.yodomonooki.jp/products/%s/" % s
        tag = s.split("/")[-1]
        h = get(base + "size.html")
        if not h:
            continue
        save("yodo", "%s__size.html" % tag, h)
        h = h.decode("utf-8", "replace")
        for src in sorted(set(re.findall(r'(?:src|href)="([^"]+\.(?:gif|png|jpg|jpeg|pdf))"', h))):
            if not re.search(r"size|sunpou|dim|zu", src, re.I):
                continue
            u = urllib.parse.urljoin(base + "size.html", src)
            b = get(u)
            if b:
                save("yodo", "%s__%s" % (tag, os.path.basename(u)), b); n += 1
    print("[ヨドコウ] 画像・PDF %d 件" % n)


def takubo():
    codes = [s[0] for p in C.load_products() if p["maker"] == "takubo" for s in p["sizes"]]
    for u in ["https://www.e-ty.co.jp/seihin/gp/", "https://www.e-ty.co.jp/seihin/nd/",
              "https://www.e-ty.co.jp/seihin/jn/", "https://www.e-ty.co.jp/seihin/tp/",
              "https://www.e-ty.co.jp/seihin/nde-jne/", "https://www.e-ty.co.jp/seihin/ls/",
              "https://www.e-ty.co.jp/seihin/p/", "https://www.e-ty.co.jp/belos/"]:
        h = get(u)
        if h:
            save("takubo", "page__%s.html" % u.rstrip("/").split("/")[-1], h)
    n = 0
    for code in codes:
        b = get("https://www.e-ty.co.jp/media/%s-KS.pdf" % code)
        if b and b[:4] == b"%PDF":
            save("takubo", "%s-KS.pdf" % code, b); n += 1
    print("[タクボ] 組立説明書 %d / %d 型番" % (n, len(codes)))


def phase2():
    """2回目（2026-12-09）：寸法表の無いシリーズの外形図と、資料の置き場所の一覧"""
    # イナバ：詳細寸法表が無い FK・FM・FW は、型番ごとの外形図（/data/download/PDF/<系列>/outside/）
    want = {s[0] for p in C.load_products() for s in p["sizes"] if s[0].startswith(("FK-", "FM-", "FW-"))}
    n = 0
    for slug in ("fk", "fm", "fw"):
        path = os.path.join(OUT, "inaba", "download-%s.html" % slug)
        if not os.path.exists(path):
            continue
        h = open(path, encoding="utf-8").read()
        for u in sorted(set(re.findall(r'/data/download/PDF/[A-Z]+/outside/[^"\']+\.pdf', h))):
            code = os.path.basename(u)[:-4]
            if code.endswith("_F"):          # 色違い（外形は同じ）
                continue
            if True:
                b = get("https://www.inaba-ss.co.jp" + u)
                if b:
                    save("inaba", "outside__%s.pdf" % code.replace("+", "_"), b); n += 1
    print("[イナバ] 外形図 %d 件（FK・FM・FW）" % n)
    # ヨドコウ・タクボ：ダウンロードの入口を保存して、外形図の置き場所を探す
    for maker, u in (("yodo", "https://www.yodomonooki.jp/download/"),
                     ("takubo", "https://www.e-ty.co.jp/download/"),
                     ("takubo", "https://www.e-ty.co.jp/seihin/nd-2208/"),
                     ("takubo", "https://www.e-ty.co.jp/seihin/gp/gp-115d/")):
        b = get(u)
        if b:
            save(maker, "entry__%s.html" % re.sub(r"[^a-z0-9]+", "_", u.split("//")[1]).strip("_"), b)
    # ヨドコウ：ダウンロード入口から辿れる図面（PDF）を1段だけ
    ent = os.path.join(OUT, "yodo", "entry__www_yodomonooki_jp_download.html")
    m = 0
    if os.path.exists(ent):
        h = open(ent, encoding="utf-8", errors="replace").read()
        for href in sorted(set(re.findall(r'href="([^"]+)"', h))):
            u = urllib.parse.urljoin("https://www.yodomonooki.jp/download/", href)
            if "yodomonooki.jp" in u and re.search(r"download/.+", u) and not u.endswith((".jpg", ".png", ".gif")):
                b = get(u)
                if b:
                    name = re.sub(r"[^A-Za-z0-9._-]+", "_", u.split("download/")[1]) or "index"
                    save("yodo", "dl__" + name[:80], b); m += 1
    print("[ヨドコウ] ダウンロード側のページ・図面 %d 件" % m)


def get_ref(url, ref):
    time.sleep(1.0)
    try:
        req = urllib.request.Request(url, headers=dict(UA, Referer=ref))
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        log.append("%d %s" % (e.code, url)); return None
    except Exception as e:
        log.append("ERR %s %s" % (url, str(e)[:80])); return None


def phase3():
    """3回目（2026-12-09）：寸法表と図面"""
    # イナバ：FM・FW の寸法表（ファイル名が「size」でないので2回目までに取れていない）
    for slug, title in (("fw", "FWシリーズ寸法表"), ("fm", "FMシリーズ寸法表")):
        path = os.path.join(OUT, "inaba", "download-%s.html" % slug)
        h = open(path, encoding="utf-8").read()
        m = re.search(r'href="([^"]+\.pdf)"[^>]*>\s*(?:<[^>]+>\s*)*' + title, h)
        if m:
            b = get(m.group(1))
            if b:
                save("inaba", "%s__size-table.pdf" % slug, b)
    print("[イナバ] FM・FW の寸法表")
    # ヨドコウ：シリーズごとのダウンロードページと、型番ごとの図面PDF
    codes = {s[0] for p in C.load_products() if p["maker"] == "yodoko" for s in p["sizes"]}
    bases = {c.replace("-BK", "") for c in codes} | codes
    n = 0
    for sub in ("lumberroom/esumo", "lumberroom/erumo", "lumberroom/erumo_sh", "garage/ravige"):
        page = "https://www.yodomonooki.jp/download/%s/index.html" % sub
        h = get(page)
        if not h:
            continue
        tag = sub.split("/")[-1]
        save("yodo", "dlpage__%s.html" % tag, h)
        h = h.decode("utf-8", "replace")
        for href in sorted(set(re.findall(r'href="(pdf/[^"]+\.pdf)"', h))):
            code = os.path.basename(href)[:-4]
            code = re.sub(r"_[0-9A-Z]{1,3}$", "", code)
            if code in bases:
                b = get_ref(urllib.parse.urljoin(page, href), page)
                if b and b[:4] == b"%PDF":
                    save("yodo", "%s__%s" % (tag, os.path.basename(href)), b); n += 1
    print("[ヨドコウ] 図面PDF %d 件" % n)
    # タクボ：型番ごとのページから、組立説明書（KS）と図面（CD）のPDF
    prods = [(p["id"], s[0]) for p in C.load_products() if p["maker"] == "takubo" for s in p["sizes"]]
    series = {"t-gp": "gp", "t-nd": "nd", "t-jn": "jn", "t-bs": "bs", "t-lsn": "ls", "t-nde": "nde-jne",
              "t-ws": "ws", "t-tp": "tp", "t-pe": "p"}
    got, pdfs = 0, set()
    for pid, code in prods:
        lc = code.lower()
        if pid == "t-belos":
            cands = ["https://www.e-ty.co.jp/belos/seihin/%s.html" % lc]
        else:
            cands = ["https://www.e-ty.co.jp/seihin/%s/" % lc,
                     "https://www.e-ty.co.jp/seihin/%s/%s/" % (series.get(pid, ""), lc)]
        for u in cands:
            h = get(u)
            if h:
                save("takubo", "model__%s.html" % code, h); got += 1
                for l in re.findall(r'href="([^"]+\.pdf)"', h.decode("utf-8", "replace")):
                    l = urllib.parse.urljoin(u, l)
                    if re.search(r"-(KS|CD)\.pdf$", l):
                        pdfs.add(l)
                break
    m = 0
    for l in sorted(pdfs):
        name = urllib.parse.unquote(os.path.basename(l))
        if os.path.exists(os.path.join(OUT, "takubo", name)):
            continue
        b = get(l)
        if b and b[:4] == b"%PDF":
            save("takubo", name, b); m += 1
    print("[タクボ] 型番ページ %d / %d、PDF %d 件" % (got, len(prods), m))


def phase4():
    """4回目（2026-12-09）：タクボの残り（GP の図面、BELOS、BS・NDE・WS・ペインタ）"""
    def q(u):
        sp = urllib.parse.urlsplit(u)
        return urllib.parse.urlunsplit(sp._replace(path=urllib.parse.quote(sp.path)))
    prods = [(p["id"], s[0]) for p in C.load_products() if p["maker"] == "takubo" for s in p["sizes"]]
    pages = {}
    for pid, code in prods:
        if pid == "t-bs":
            u = "https://www.e-ty.co.jp/seihin/%s/" % re.sub(r"WH$", "", code).lower()
        elif pid in ("t-nde", "t-ws"):
            u = "https://www.e-ty.co.jp/seihin/%s/" % re.sub(r"H$", "", code).lower()
        elif pid == "t-pe":
            u = "https://www.e-ty.co.jp/seihin/p%s/" % code.lower()
        elif pid in ("t-gp", "t-belos"):
            u = None                       # 3回目でページは取れている
        else:
            continue
        if u and u not in pages.values():
            h = get(u)
            if h:
                save("takubo", "model__%s.html" % code, h)
        pages[code] = u
    pdfs = set()
    for code in [c for _, c in prods]:
        path = os.path.join(OUT, "takubo", "model__%s.html" % code)
        if not os.path.exists(path):
            continue
        h = open(path, encoding="utf-8", errors="replace").read()
        base = pages.get(code) or "https://www.e-ty.co.jp/seihin/"
        if code.startswith("B-"):
            base = "https://www.e-ty.co.jp/belos/seihin/"
        for l in re.findall(r'href="([^"]+\.pdf)"', h):
            name = urllib.parse.unquote(os.path.basename(l))
            if re.search(r"-CD\.pdf$|-KS\.pdf$", name) or re.fullmatch(r"B-\d{4}[A-Z]?\.pdf", name):
                pdfs.add(urllib.parse.urljoin(base, l))
    m = 0
    for l in sorted(pdfs):
        name = urllib.parse.unquote(os.path.basename(l)).replace("・", "_").replace("ー", "-")
        if os.path.exists(os.path.join(OUT, "takubo", name)):
            continue
        b = get(q(l))
        if b and b[:4] == b"%PDF":
            save("takubo", name, b); m += 1
    print("[タクボ] 図面・説明書 %d 件" % m)


def phase5():
    """5回目（2026-12-09）：ヨドコウの CAD（DXF）。PDF図面は文字が読めないので DXF を使う"""
    codes = {s[0].replace("-BK", "") for p in C.load_products() if p["maker"] == "yodoko" for s in p["sizes"]}
    pages = ["lumberroom/esumo", "lumberroom/erumo", "lumberroom/erumo_sh",
             "garage/standard", "garage/vertical", "garage/open", "garage/modellista"]
    want = {}
    for sub in pages:
        page = "https://www.yodomonooki.jp/download/%s/index.html" % sub
        h = get(page)
        if not h:
            continue
        save("yodo", "dlpage__%s.html" % sub.replace("/", "_"), h)
        for href in re.findall(r'href="(dxf/[^"]+\.dxf)"', h.decode("utf-8", "replace")):
            base = os.path.basename(href)[:-4].replace("(S)", "").replace("(U)", "").split("_")[0]
            for c in codes:
                if base == c or (base.startswith(c) and base[len(c):] in ("D", "F")):
                    # 同じ型番が複数あるときは、名前の短いもの（基本形）を採る
                    if c not in want or len(href) < len(want[c][1]):
                        want[c] = (page, href)
    n = 0
    for c, (page, href) in sorted(want.items()):
        b = get_ref(urllib.parse.urljoin(page, href), page)
        if b:
            save("yodo", "dxf__%s.dxf" % c, b); n += 1
    print("[ヨドコウ] DXF %d / %d 型番" % (n, len(codes)))
    missing = sorted(codes - set(want))
    if missing:
        print("  DXF が見つからない型番 %d：%s" % (len(missing), " ".join(missing[:30])))


def phase6():
    """6〜7回目（2026-12-09）：ヨドコウの残り（ラヴィージュ、エルモの大型連結、エルモシャッター1825）"""
    want = []
    for page, pat in (("garage/standard", r'dxf/(VGC-\d{4}(?:\+\d{4})?)-1-A_\dY\.dxf'),
                      ("lumberroom/erumo", r'dxf/LMD\(S\)-(\d{4})(?:HA?L|H_L)_A_\dY\.dxf'),
                      ("lumberroom/erumo_sh", r'dxf/LOD\(U\)-(1825)HD_BK_1R_\dY\.dxf')):
        path = os.path.join(OUT, "yodo", "dlpage__%s.html" % page.replace("/", "_"))
        h = open(path, encoding="utf-8", errors="replace").read()
        url = "https://www.yodomonooki.jp/download/%s/index.html" % page
        seen = set()
        for m in re.finditer(r'href="(' + pat + r')"', h):
            key = m.group(2)
            if key in seen:
                continue
            seen.add(key)
            if "erumo_sh" in page:
                name = "LOD-%sH" % key
            elif "erumo" in page:
                name = "LMD-%sH" % key       # 連結・縦長の正面図（A）。基礎図（B）ではなく
            else:
                name = key
            want.append((url, m.group(1), name))
    n = 0
    for page, href, name in want:
        b = get_ref(urllib.parse.urljoin(page, urllib.parse.quote(href)), page)
        if b:
            save("yodo", "dxf__%s.dxf" % name, b); n += 1
    print("[ヨドコウ] DXF %d / %d 件" % (n, len(want)))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    print("保存先:", OUT)
    if "--phase6" in sys.argv:
        phase6(); raise SystemExit(0)
    if "--phase5" in sys.argv:
        phase5()
        with open(os.path.join(OUT, "_log5.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(log) + "\n")
        raise SystemExit(0)
    if "--phase4" in sys.argv:
        phase4()
        with open(os.path.join(OUT, "_log4.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(log) + "\n")
        print("取れなかったもの %d 件（_output/official-docs/_log4.txt）" % len(log))
        raise SystemExit(0)
    if "--phase3" in sys.argv:
        phase3()
        with open(os.path.join(OUT, "_log3.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(log) + "\n")
        print("取れなかったもの %d 件（_output/official-docs/_log3.txt）" % len(log))
        raise SystemExit(0)
    if "--phase2" in sys.argv:
        phase2()
        with open(os.path.join(OUT, "_log2.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(log) + "\n")
        print("取れなかったもの %d 件（_output/official-docs/_log2.txt）" % len(log))
        raise SystemExit(0)
    inaba(); yodo(); takubo()
    with open(os.path.join(OUT, "_log.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    print("取れなかったもの %d 件（_output/official-docs/_log.txt）" % len(log))
