#!/usr/bin/env python3
"""（2026-12-24）型番ごとに、メーカー公式の図面（仕様図PDF）とダウンロードページの URL をまとめる。
入力：_output/official-docs/（fetch-official-docs.py で保存した公式ページ）
出力：data/official-drawings.json（URL はすべて取得して 200 を確かめたものだけ）
公式の資料を取り直したとき（fetch-official-docs.py）に手で実行する。publish.sh からは呼ばない。
型番とファイル名がそのまま一致する図面だけを採る。合わないものはダウンロードページだけにする。"""
import json, os, re, sys, time, urllib.parse, urllib.request, datetime
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import _common_page as C
DOC = os.path.join(ROOT, "_output", "official-docs")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "official-drawings.json")

def rd(p):
    return open(os.path.join(DOC, p), encoding="utf-8", errors="replace").read()

INABA = {"i-mjx": "mjx", "i-fs": "fs", "i-fxn": "fm", "i-fk": "fk", "i-fb": "fb", "i-ft": "ft",
         "i-grn": "grn", "i-tbj": "tbj", "i-ff": "ff", "i-fw": "fw", "i-bjx": "bjx", "i-bjt": "bjx-t",
         "i-kmw": "kmw", "i-fp": "fp", "i-smx": "smx", "i-sml": "sml", "i-dm": "dm"}
YODO = {"y-ese": "lumberroom/esumo", "y-eseb": "lumberroom/esumo", "y-lmd": "lumberroom/erumo",
        "y-lmdb": "lumberroom/erumo", "y-lod": "lumberroom/erumo_sh", "y-lodb": "lumberroom/erumo_sh",
        "y-vgc": "garage/standard"}

def inaba_rows(slug):
    h = rd("inaba/download-%s.html" % slug)
    rows = {}
    for tr in re.findall(r"<tr>(.*?)</tr>", h, re.S):
        m = re.search(r'prd-name">([^<]+)<', tr)
        if not m:
            continue
        code = re.sub(r"\s*［.*$", "", m.group(1)).strip()
        pdf = re.search(r'href="(/data/download/PDF/[^"]+\.pdf)"', tr)
        if pdf and code not in rows:
            rows[code] = "https://www.inaba-ss.co.jp" + pdf.group(1)
    return rows

def yodo_rows(sub):
    h = rd("yodo/dlpage__%s.html" % sub.replace("/", "_"))
    base = "https://www.yodomonooki.jp/download/%s/index.html" % sub
    rows = {}
    for tr in re.findall(r"<tr>(.*?)</tr>", h, re.S):
        m = re.search(r'class="sub_ttl"[^>]*>([^<]+)<', tr)
        pdf = re.search(r'href="(pdf/[^"]+\.pdf)"[^>]*>\s*仕様図', tr)
        if not (m and pdf):
            continue
        name = m.group(1).strip()
        url = urllib.parse.urljoin(base, pdf.group(1))
        mm = re.fullmatch(r"(VGC-\d{4})\(H\) \(単棟\)", name)
        keys = [mm.group(1), mm.group(1) + "H"] if mm else [name]
        for k in keys:
            rows.setdefault(k, url)
    return rows, base

def takubo_page(code):
    p = os.path.join(DOC, "takubo", "model__%s.html" % code)
    if not os.path.exists(p):
        return None, []
    h = open(p, encoding="utf-8", errors="replace").read()
    m = re.search(r'<link rel="canonical" href="([^"]+)"', h) or re.search(r'property="og:url" content="([^"]+)"', h)
    page = m.group(1) if m else None
    links = {urllib.parse.urljoin(page or "https://www.e-ty.co.jp/", l) for l in re.findall(r'href="([^"]+\.pdf)"', h)}
    # 型番とファイル名がそのまま一致する図面だけを採る（GP の DF／DT のように分かれるものは採らない）
    names = {code + "-CD.pdf", re.sub(r"W?H$", "", code) + "-CD.pdf", code + ".pdf"}
    cds = sorted(l for l in links if os.path.basename(urllib.parse.unquote(l)) in names
                 and ("/CD/" in l or l.endswith("-CD.pdf")))
    return page, cds

def main():
    P = C.load_products()
    cache = {}
    res = {}
    for p in P:
        pid, mk = p["id"], p["maker"]
        if mk == "inaba":
            slug = INABA[pid]
            area = "active" if slug == "sml" else "monooki"
            page = "https://www.inaba-ss.co.jp/%s/download/%s/" % (area, slug)
            rows = cache.setdefault(pid, inaba_rows(slug))
            for s in p["sizes"]:
                res[s[0]] = {"pdf": rows.get(s[0]), "page": page}
        elif mk == "yodoko":
            rows, page = cache.setdefault(pid, yodo_rows(YODO[pid]))
            for s in p["sizes"]:
                c = s[0]
                res[c] = {"pdf": rows.get(c) or rows.get(c.replace("-BK", "")), "page": page}
        else:
            for s in p["sizes"]:
                url, cds = takubo_page(s[0])
                res[s[0]] = {"pdf": cds[0] if len(cds) == 1 else None, "page": url}
    # すべての URL を取得して確かめる
    urls = sorted({v for e in res.values() for v in e.values() if v})
    def q(u):
        sp = urllib.parse.urlsplit(u)
        return urllib.parse.urlunsplit(sp._replace(path=urllib.parse.quote(urllib.parse.unquote(sp.path))))
    def check(u):
        for _ in range(2):
            try:
                r = urllib.request.urlopen(urllib.request.Request(q(u), headers={"User-Agent": "Mozilla/5.0", "Range": "bytes=0-7"}), timeout=20)
                b = r.read(8)
                return u, (r.status in (200, 206)) and (not u.endswith(".pdf") or b.startswith(b"%PDF"))
            except Exception:
                time.sleep(1)
        return u, False
    with ThreadPoolExecutor(6) as ex:
        ok = dict(ex.map(check, urls))
    bad = [u for u in urls if not ok[u]]
    for e in res.values():
        for k in ("pdf", "page"):
            if e.get(k) and not ok[e[k]]:
                e[k] = None
            elif e.get(k):
                e[k] = q(e[k])
    data = {"_meta": {"checked": datetime.date.today().isoformat(), "urls": len(urls), "bad": bad},
            "codes": {c: {k: v for k, v in e.items() if v} for c, e in sorted(res.items())}}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1); f.write("\n")
    n = len(res)
    print("[図面] %d 型番：仕様図PDF %d／ダウンロードページ %d／どちらもなし %d（URL %d、取れなかった %d）" % (
        n, sum(1 for e in res.values() if e.get("pdf")), sum(1 for e in res.values() if e.get("page")),
        sum(1 for e in res.values() if not e.get("pdf") and not e.get("page")), len(urls), len(bad)))

if __name__ == "__main__":
    main()
