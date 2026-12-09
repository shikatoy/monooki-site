#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""同じサイズ帯で3メーカーを並べるページ（size/band-*.html）を作る。

各社の実寸は少しずつ違うため、そのままでは並べて比べられない。
間口・奥行を300mm刻みの帯にまとめて、同じ帯に入る型番を横並びにする。
2メーカー以上・5型番以上の帯だけをページにする。

ページ間のリンクは「隣の帯」だけに絞る。全帯を全ページに並べると、
どのページも同じ文字列の塊を抱えることになり、帯ごとの中身が埋もれる。
すべての帯は size/ のハブから辿れる。
"""
import importlib.util, json, os, re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("c", os.path.join(HERE, "_common_page.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)

OUTD = os.path.join(C.ROOT, "size")
STEP = 300
MIN_MAKERS = 2
MIN_CODES = 5
ALL_MAKERS = ("takubo", "inaba", "yodoko")
NEAR_MIN = 3          # 隣が少ない帯は、近い帯で最低これだけ埋める


def m(v):
    return ("%.1f" % (v / 1000.0)).rstrip("0").rstrip(".")


def band_name(bw, bd):
    return "間口%s〜%sm × 奥行%s〜%sm" % (m(bw), m(bw + STEP), m(bd), m(bd + STEP))


def slug_of(bw, bd):
    return "band-w%d-d%d" % (bw // 10, bd // 10)


def collect():
    rows = []
    for p in C.load_products():
        if p["cat"] not in C.CAT_OK:
            continue
        for c, w, d, h in p["sizes"]:
            rows.append(dict(maker=p["maker"], name=p["name"], page=p["page"], cat=p["cat"],
                             sid=p["id"], code=c, w=w, d=d, h=h))
    band = defaultdict(list)
    for r in rows:
        band[(r["w"] // STEP * STEP, r["d"] // STEP * STEP)].append(r)
    out = []
    for k, v in band.items():
        mk = {x["maker"] for x in v}
        if len(mk) >= MIN_MAKERS and len(v) >= MIN_CODES:
            out.append((k, v, mk))
    out.sort(key=lambda x: (-len(x[2]), -len(x[1])))
    return out


def neighbours(key, keys):
    """隣接する帯（間口±1段・奥行±1段）。足りなければ近い帯で補う。"""
    bw, bd = key
    plan = [((bw + STEP, bd), "間口をひとつ広く"),
            ((bw - STEP, bd), "間口をひとつ狭く"),
            ((bw, bd + STEP), "奥行をひとつ深く"),
            ((bw, bd - STEP), "奥行をひとつ浅く")]
    out = [(k, lab) for k, lab in plan if k in keys]
    if len(out) < NEAR_MIN:
        have = {k for k, _ in out} | {key}
        rest = sorted((k for k in keys if k not in have),
                      key=lambda k: ((k[0] - bw) ** 2 + (k[1] - bd) ** 2, k))
        for k in rest[:NEAR_MIN - len(out)]:
            out.append((k, "近い帯"))
    return out


def height_line(rows):
    hs = sorted({r["h"] for r in rows})
    if len(hs) == 1:
        return "高さは <b>%s mm</b> の1通りだけです。" % "{:,}".format(hs[0])
    return ("高さは <b>%s〜%s mm</b> の範囲で、%d通りあります。"
            % ("{:,}".format(hs[0]), "{:,}".format(hs[-1]), len(hs)))


def area_line(rows):
    ar = sorted({r["w"] * r["d"] / 1e6 for r in rows})
    lo, hi = ar[0], ar[-1]
    if abs(hi - lo) < 0.005:
        return "屋根を含む外形から計算した設置面積は <b>約%.2f ㎡</b> です。" % lo
    return ("屋根を含む外形から計算した設置面積は <b>約%.2f〜%.2f ㎡</b> です。" % (lo, hi))


def missing_line(key, mks, by_maker):
    """この帯にいないメーカーを挙げ、そのメーカーが入る最も近い帯へ送る。"""
    miss = [x for x in ALL_MAKERS if x not in mks]
    if not miss:
        return ""
    bw, bd = key
    out = ["<b>%sには、この帯に入る寸法の物置が見当たりません。</b>"
           % "・".join(C.MAKER_JP[x] for x in miss)]
    for mk in miss:
        cand = sorted(by_maker.get(mk, ()),
                      key=lambda k: ((k[0] - bw) ** 2 + (k[1] - bd) ** 2, k))
        if not cand:
            continue
        k = cand[0]
        out.append('%sでこの大きさにいちばん近いのは<a href="%s.html">%s</a>の帯です。'
                   % (C.MAKER_JP[mk], slug_of(*k), band_name(*k)))
    return "".join(out)


def build():
    bands = collect()
    keyset = {k for k, _, _ in bands}
    by_maker = defaultdict(set)
    for k, rows, _ in bands:
        for r in rows:
            by_maker[r["maker"]].add(k)
    style = C.load_style()
    EX = C.load_exshop()          # 提携先リンクの出典は index.html の EXSHOP だけ
    IN = C.load_inner()           # 型番 → (内寸W, 内寸D, 内寸H, 開口W, 開口H)
    cards = []
    for (bw, bd), rows, mks in bands:
        slug = slug_of(bw, bd)
        title = band_name(bw, bd) + " の物置"
        h1 = title + "を%dメーカーで比べる" % len(mks)
        url = C.SITE + "size/" + slug + ".html"
        ws = sorted({r["w"] for r in rows}); ds = sorted({r["d"] for r in rows})
        hs = sorted({r["h"] for r in rows})
        desc = ("間口%s〜%sm・奥行%s〜%smに収まる物置を、タクボ・イナバ・ヨドコウ%dメーカー%d型番で並べました。"
                "高さは%s〜%smm。実寸は各社で違うため、間口・奥行・高さを横並びで比べられます。"
                % (m(bw), m(bw + STEP), m(bd), m(bd + STEP), len(mks), len(rows),
                   "{:,}".format(hs[0]), "{:,}".format(hs[-1])))

        def mm(v):
            return "{:,}".format(int(v)) if v is not None and float(v) == int(v) \
                else ("{:,}".format(v) if v is not None else "&mdash;")

        def inner_cells(code):
            """内寸と開口部。公式に見当たらない型番は、空欄にせず「記載なし」と書く"""
            v = IN.get(code)
            if not v:
                return '<td class="na" colspan="2">公式に記載なし</td>'
            return ('<td>%s×%s×%s</td><td>%s×%s</td>'
                    % (mm(v[0]), mm(v[1]), mm(v[2]), mm(v[3]), mm(v[4])))

        trs = "".join(
            '<tr><td class="l">%s</td><td class="l">%s</td><td class="l m">%s</td>'
            '<td>%s</td><td>%s</td><td>%s</td>%s</tr>'
            % (C.MAKER_JP[r["maker"]],
               ('<a href="../%s">%s</a>' % (r["page"], C.esc(r["name"]))) if r["page"] else C.esc(r["name"]),
               C.esc(r["code"]), "{:,}".format(r["w"]), "{:,}".format(r["d"]), "{:,}".format(r["h"]),
               inner_cells(r["code"]))
            for r in sorted(rows, key=lambda r: (C.MAKER_JP[r["maker"]], r["w"], r["d"], r["h"])))

        # この帯の内寸の広がり。帯ごとに数字が変わるので、ページの中身の差になる
        iv = [IN[r["code"]] for r in rows if r["code"] in IN]
        if iv:
            iw = sorted(x[0] for x in iv if x[0] is not None)
            idp = sorted(x[1] for x in iv if x[1] is not None)
            inner_line = ("この帯の%d型番のうち<b>%d型番は、メーカーが内寸を公表しています。</b>"
                          "内寸の間口は%s〜%smm、奥行は%s〜%smm。"
                          "外寸が同じでも、<b>鋼板の厚みや柱の位置で中の広さは変わります。</b>"
                          "入れたい物の寸法が決まっているときは、外寸ではなくこちらで当たってください。"
                          % (len(rows), len(iv), mm(iw[0]), mm(iw[-1]), mm(idp[0]), mm(idp[-1]))
                          if iw and idp else
                          "この帯の%d型番のうち%d型番は、メーカーが内寸を公表しています。" % (len(rows), len(iv)))
        else:
            inner_line = ("この帯の型番は、<b>メーカーが内寸を公表していません。</b>"
                          "入れたい物の寸法が決まっているときは、外寸だけでは決められません。")

        per = defaultdict(list)
        for r in rows:
            per[(r["maker"], r["name"], r["page"], r.get("sid") or r.get("id"))].append(r)

        def sum_line(k, v):
            """シリーズ1行。販売店の登録があるものは、行の終わりに広告の出口を置く。
               並べる順は型番の多い順で、紹介料では変えない"""
            ad = EX.get(k[3])
            # 2026-10-30 まで「販売店で見る」で、何が見えるかを言っていなかった。
            # 価格の出ない行き先では「価格」を名乗らない（C.cta_short）
            tail = ('<a class="band-ad" href="%s" rel="nofollow sponsored" target="_blank">'
                    '<b>広告</b><span>%s →</span></a>'
                    % (C.aff_url(ad), C.cta_short(ad))) if ad else ""
            return ('<p class="band-row"><span class="band-txt"><b>%s %s</b> — '
                    '%d型番／間口 %s mm・奥行 %s mm</span>%s</p>'
                    % (C.MAKER_JP[k[0]], C.esc(k[1]), len(v),
                       "・".join("{:,}".format(x) for x in sorted({r["w"] for r in v})),
                       "・".join("{:,}".format(x) for x in sorted({r["d"] for r in v})),
                       tail))

        sums = "".join(sum_line(k, v)
                       for k, v in sorted(per.items(), key=lambda x: -len(x[1])))

        nav = "".join(
            '<a href="%s.html">%s — %s</a>' % (slug_of(*k), lab, band_name(*k))
            for k, lab in neighbours((bw, bd), keyset))

        miss = missing_line((bw, bd), mks, by_maker)
        miss_p = ('<p style="margin:14px 0 0">%s</p>' % miss) if miss else ""

        body = """
    <div class="page-head">
      <p class="page-kicker">Size Class — サイズ帯で比べる</p>
      <h1 class="page-title">%(h1)s</h1>
      <p class="page-lead">この大きさで置きたい、と決まっている方へ。<b>%(nm)dメーカー%(nc)d型番</b>を横並びにしました。</p>
    </div>

    <div class="note">
      <p style="margin:0"><b>各社の実寸は同じではありません。</b>この帯に入る間口は %(ws)s mm、奥行は %(ds)s mm と幅があります。カタログの見出しが近くても、<b>数十mm単位で違います。</b>置き場所に余裕がないときは、この差が効いてきます。</p>
      <p style="margin:14px 0 0">%(hline)s%(aline)s</p>
      %(miss_p)s
      <p style="margin:14px 0 0">%(inner_line)s</p>
    </div>

    <div class="grp" style="background:#ffffff">%(sums)s</div>

    <table class="tbl">
      <thead><tr><th class="l">メーカー</th><th class="l">シリーズ</th><th class="l">型番</th><th>間口 mm</th><th>奥行 mm</th><th>高さ mm</th><th>内寸 W×D×H mm</th><th>開口 W×H mm</th></tr></thead>
      <tbody>%(trs)s</tbody>
    </table>

    <h2 class="sec-h">隣の寸法帯</h2>
    <p class="sec-p">この帯に収まらないときは、ひとつ隣の帯を見てください。すべての帯は<a href="./">寸法から探す</a>に並べています。</p>
    <div class="links">%(nav)s</div>

    <div class="cta">
      <p class="cta-label">Next — 次に</p>
      <p class="cta-title">大きさは同じでも、中身は違います。</p>
      <p class="cta-text">扉の開き方、鋼板、屋根の形はシリーズごとに違います。収納したい物や使い方から絞り込むこともできます。質問は3〜4問、1分ほどです。</p>
      <a class="cta-btn" href="../#shindan">診断をはじめる <span class="arrow">→</span></a>
    </div>

    <p class="fine">この一覧は<b>物置のみ</b>です。車庫・ガレージ・バイク保管庫は含めていません。寸法は各メーカーの公表値（間口・奥行は屋根を含む外形）をもとにしています。内寸は梁下などの一番低いところ、開口の高さは扉のところで測った値のため、開口の高さが内寸の高さを上回る型番があります（公式の表記どおりです）。本体の下には基礎用コンクリートブロック（基本 高さ約10cm）を敷くため、実際の高さは「本体高さ＋約10cm」になります。ご購入前に必ず公式サイト・最新カタログでご確認ください。</p>
    <p class="fine">シリーズ名の横の<b>「広告」</b>は販売店（エクスショップ）への提携リンクで、そこから購入・お見積もりがあった場合に紹介料が支払われることがあります。並べる順は<b>型番の多い順</b>で、紹介料では変えていません。販売店に取り扱いの無いシリーズには付きません。くわしくは<a href="../about.html">運営者情報</a>に記しています。</p>

    <div class="links">
      <a href="./">寸法から探す</a>
      <a href="../products/">製品一覧</a>
      <a href="../products/codes.html">型番から探す</a>
      <a href="../products/discontinued.html">廃盤・生産終了</a>
    </div>
""" % dict(h1=C.esc(h1), nm=len(mks), nc=len(rows), sums=sums, trs=trs, nav=nav, inner_line=inner_line,
           hline=height_line(rows), aline=area_line(rows), miss_p=miss_p,
           ws="・".join("{:,}".format(x) for x in ws),
           ds="・".join("{:,}".format(x) for x in ds))

        coll = {"@context": "https://schema.org", "@type": "CollectionPage", "name": h1,
                "description": desc, "url": url, "inLanguage": "ja",
                "isPartOf": {"@type": "WebSite", "name": C.NAME, "url": C.SITE},
                "publisher": {"@type": "Organization", "name": C.NAME}}
        crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "トップ", "item": C.SITE},
            {"@type": "ListItem", "position": 2, "name": "寸法から探す", "item": C.SITE + "size/"},
            {"@type": "ListItem", "position": 3, "name": title}]}

        html = C.shell(h1, desc, url, "../",
                       '<a href="../">トップ</a><span>/</span><a href="./">寸法から探す</a><span>/</span>'
                       + C.esc(title),
                       body, style,
                       [json.dumps(coll, ensure_ascii=False, indent=2),
                        json.dumps(crumb, ensure_ascii=False, indent=2)])
        path = os.path.join(OUTD, slug + ".html")
        old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if old != html:
            open(path, "w", encoding="utf-8").write(html)
        print("  %-18s %d社 / %3d型番  %s" % (slug, len(mks), len(rows), title))
        cards.append(dict(slug=slug, title=title, n=len(rows), nm=len(mks),
                          lead="タクボ・イナバ・ヨドコウ%dメーカー%d型番。実寸の違いを横並びで比べられます。"
                               % (len(mks), len(rows))))
    json.dump(cards, open(os.path.join(HERE, "_bands.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("[サイズ帯] %d ページ" % len(bands))

    # 条件（2メーカー・5型番以上）を満たさなくなった帯のページ（2026-12-09）。
    # 消すと外から来た人が404になるので、近い帯への案内に差し替え、noindex にする
    # （サイトマップは noindex のページを自動で外す）
    import glob, re as _re
    live = {c["slug"] for c in cards}
    gone = 0
    for path in sorted(glob.glob(os.path.join(OUTD, "band-w*-d*.html"))):
        slug = os.path.basename(path)[:-5]
        if slug in live:
            continue
        mw, md = (int(x) * 10 for x in _re.match(r"band-w(\d+)-d(\d+)", slug).groups())
        near = sorted(cards, key=lambda c: abs(int(c["slug"].split("-")[1][1:]) * 10 - mw)
                      + abs(int(c["slug"].split("-")[2][1:]) * 10 - md))[:3]
        title = band_name(mw, md) + " の物置"
        body = ('<p>この寸法帯の一覧は、掲載の条件（2メーカー・5型番以上）を満たさなくなったため、'
                '近い寸法帯にまとめました。</p><ul>%s</ul>'
                '<p><a href="./">寸法から探す</a>から、置き場所の間口・奥行で探し直せます。</p>'
                % "".join('<li><a href="%s.html">%s（%dメーカー %d型番）</a></li>'
                          % (c["slug"], C.esc(c["title"]), c["nm"], c["n"]) for c in near))
        url = C.SITE + "size/" + slug + ".html"
        html = C.shell(title, title + "の一覧は、近い寸法帯にまとめました。", url, "../",
                       '<a href="../">トップ</a><span>/</span><a href="./">寸法から探す</a><span>/</span>'
                       + C.esc(title), body, style, [])
        html = html.replace('<meta charset="UTF-8">',
                            '<meta charset="UTF-8">\n<meta name="robots" content="noindex,follow">', 1)
        old = open(path, encoding="utf-8").read()
        if old != html:
            open(path, "w", encoding="utf-8").write(html)
        gone += 1
    if gone:
        print("[サイズ帯] 条件を外れた帯 %d ページを、近い帯への案内にしました" % gone)
    return cards


if __name__ == "__main__":
    build()
