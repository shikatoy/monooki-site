#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sitemap.xml / sitemap.txt を、実際に存在するファイルから作り直す。

これまで size/ と products/ の追加を手で足していたため、ページを増やしても
sitemap に載らないことがあった（2026-09-17：サイズ帯ページを8本増やしたが
1本も登録されず、size/index.html は最初から抜けていた）。

  lastmod はファイルの更新日。priority は下の RULES で決める。

    python3 tools/build-sitemap.py
"""
import os, io, glob, datetime, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = "https://monooki-erabi.com/"

# (対象, priority, changefreq)。上から順に当てはめる
RULES = [
    ("index.html",              "1.0", "weekly"),
    ("articles/index.html",     "0.8", "weekly"),
    ("articles/*.html",         "0.9", "monthly"),
    ("products/index.html",     "0.8", "weekly"),
    ("products/codes.html",     "0.8", "monthly"),
    ("products/fit.html",       "0.8", "weekly"),   # 入る物から探すツール（2026-12-29）
    ("products/identify.html",  "0.8", "weekly"),   # いまの物置を調べるツール（2026-12-29）
    ("products/catalog-*.html", "0.8", "weekly"),
    ("products/price-revision-2027.html", "0.8", "weekly"),
    ("products/garage-price.html", "0.8", "weekly"),   # ガレージを実売の安い順に（2026-12-28）   # 価格改定と実売の動き（2026-12-28。週1で作り直す）   # メーカーごとのカタログ（2026-12-28。価格を週1で取り直す）
    ("products/*.html",         "0.7", "monthly"),
    ("size/index.html",         "0.8", "weekly"),
    ("size/*.html",             "0.8", "monthly"),
    ("code/*.html",             "0.6", "weekly"),   # 型番ページ（2026-12-12。価格を週1で取り直す）
    ("about.html",              "0.3", "yearly"),
    ("contact.html",            "0.3", "yearly"),
    ("privacy.html",            "0.3", "yearly"),
]

SKIP = {"404.html"}

# サイトマップに載せないページ。ページもリンクも残したまま、申告からだけ外す。
#   size/band-*.html … 2026-10-19 時点で42ページ。Search Console の3か月で合計4表示、
#   50ページが「検出 - インデックス未登録」だった。出たときの順位は4〜12位と悪くないので、
#   ページの出来ではなく「間口2.1m×奥行1.5m」という形の検索がほとんど無いことが理由と見ている。
#   申告の半分近くをGoogleが見送っている状態だと、サイトマップのレポートが読めなくなるため外す。
#   寸法の面は size/index.html と、しきい値ページ（depth-600 など。順位8.5で表示あり）で申告する。
SKIP_PREFIX = ("size/band-",)

# noindex を書いたページ。サイトマップは「インデックスしてほしいURLの申告」なので、
# noindex と同時に出すと Search Console で矛盾として扱われる。
#   contact.html … 2026-10-27 時点で「noindex タグによって除外されました」1件がこれ。
#   どちらを取るかはページ側の noindex を正とし、申告からだけ自動で外す。
NOINDEX = re.compile(r'<meta\s+name=["\']robots["\'][^>]*noindex', re.I)


def is_noindex(path):
    try:
        with io.open(path, encoding="utf-8") as f:
            return bool(NOINDEX.search(f.read(4000)))
    except Exception:
        return False



def main():
    seen, rows = set(), []
    skipped_noindex = []
    for pat, pri, freq in RULES:
        for p in sorted(glob.glob(os.path.join(ROOT, pat))):
            rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
            if rel in seen or os.path.basename(rel) in SKIP:
                continue
            if rel.startswith(SKIP_PREFIX):
                continue
            if is_noindex(p):
                skipped_noindex.append(rel)
                continue
            seen.add(rel)
            mt = datetime.date.fromtimestamp(os.path.getmtime(p)).isoformat()
            loc = SITE + ("" if rel == "index.html" else rel)
            rows.append((loc, mt, freq, pri))

    xml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, mt, freq, pri in rows:
        xml += ["  <url>",
                "    <loc>%s</loc>" % loc,
                "    <lastmod>%s</lastmod>" % mt,
                "    <changefreq>%s</changefreq>" % freq,
                "    <priority>%s</priority>" % pri,
                "  </url>"]
    xml.append("</urlset>")
    io.open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(xml) + "\n")
    io.open(os.path.join(ROOT, "sitemap.txt"), "w", encoding="utf-8").write(
        "\n".join(r[0] for r in rows) + "\n")

    import collections
    c = collections.Counter(r[0].replace(SITE, "").split("/")[0] or "(直下)" for r in rows)
    print("[sitemap] %d URL  %s" % (len(rows), dict(c)))
    if skipped_noindex:
        print("[sitemap] noindex のため申告から外した: %s" % "、".join(skipped_noindex))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
