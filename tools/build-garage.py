#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ガレージを実売の安い順に並べるページ（products/garage-price.html）。2026-12-28

GA4（11/30〜12/27）で、ガレーディアのページは表示8回に対して提携リンクのクリックが4回あった。
ガレージは1台の価格が大きく（実売の最安で30万〜90万円台）、車を入れるかどうかは内寸と開口で決まる。
3社のガレージを1つの表にして、実売の最安が安い順に並べ、内寸・開口で絞れるようにする。
「おすすめ」は書かない（条件と価格で並べるだけ。CLAUDE.md 方針3）。

データ：index.html の PRODUCTS（区分「ガレージ」）・INNER、data/prices.json。
内寸・開口は INNER にある型番だけ（ラヴィージュはまだ無い）。publish.sh から呼ばれる。
"""
import html, importlib.util, io, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "products", "garage-price.html")


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


C = _load("c", os.path.join(HERE, "_common_page.py"))
PS = _load("ps", os.path.join(HERE, "build-product-sizes.py"))


def fm(v):
    return format(int(round(v)), ",")


def lowest(e):
    e = e or {}
    for keys in (("body", "body_lim"), ("install", "install_lim")):
        v = [e[k]["min"] for k in keys if e.get(k)]
        if v:
            return min(v)
    return None


def build():
    prices, meta = PS.load_prices()
    inner = C.load_inner()
    prods = [p for p in C.load_products() if p["cat"] == "ガレージ" and p["sizes"]]
    rows = []
    for p in prods:
        for c, w, d, h in p["sizes"]:
            rows.append((lowest(prices.get(c)), p, c, w, d, h))
    rows.sort(key=lambda r: (r[0] is None, r[0] or 0, r[3], r[4]))
    PS._AFF_SEEN.clear()
    trs = []
    for lo, p, c, w, d, h in rows:
        inn = inner.get(c)
        ok = inn and all(v is not None for v in inn[:5])
        iw, idp, ih, ow, oh = (inn[:5] if ok else (0, 0, 0, 0, 0))
        name = ('<a href="%s">%s %s</a>' % (os.path.basename(p["page"]), C.MAKER_JP[p["maker"]], C.esc(p["name"]))
                if p.get("page") else "%s %s" % (C.MAKER_JP[p["maker"]], C.esc(p["name"])))
        trs.append('<tr data-iw="%d" data-id="%d" data-oh="%d" data-ow="%d" data-w="%d"><td>%s</td>%s<td>%s</td>'
                   '<td>%s×%s×%s</td><td>%s</td><td>%s</td><td class="l">%s</td></tr>'
                   % (iw, idp, oh, ow, w, PS._code_link(c), PS._price_cell(c, prices), name,
                      fm(w), fm(d), fm(h),
                      ("%s×%s×%s" % (fm(iw), fm(idp), fm(ih))) if ok else "—",
                      ("%s×%s" % (fm(ow), fm(oh))) if ok else "—",
                      C.esc(p.get("door", ""))))
    n = len(rows)
    n_inner = sum(1 for r in rows if inner.get(r[2]) and all(v is not None for v in inner[r[2]][:5]))
    no_inner = sorted({"%s %s" % (C.MAKER_JP[p["maker"]], p["name"]) for _, p, c, *_ in rows
                       if not (inner.get(c) and all(v is not None for v in inner[c][:5]))})
    note = PS._price_note(meta, meta.get("sources") or ["yahoo"])
    sel = lambda name, label, opts: ('<label class="gp-f">%s<select data-k="%s"><option value="0">指定なし</option>%s</select></label>'
                                     % (label, name, "".join('<option value="%d">%s mm 以上</option>' % (v, fm(v)) for v in opts)))
    selw = ('<label class="gp-f">屋根を含む外形の間口<select data-k="w"><option value="0">指定なし</option>%s</select></label>'
            % "".join('<option value="%d">%s mm 以下</option>' % (v, fm(v)) for v in (2800, 3200, 3500, 4000, 5000)))
    title = "ガレージを実売の安い順に｜イナバ・ヨドコウ・タクボ %d型番を内寸と開口で比べる" % n
    desc = ("イナバ・ヨドコウ・タクボのガレージ %d型番を、Yahoo!ショッピングの実売の最安が安い順に並べました（%s 時点）。"
            "内寸の間口・奥行と、開口の幅・高さで絞り込めます。" % (n, meta.get("fetched_at", "")))
    url = C.SITE + "products/garage-price.html"
    body = """
    <div class="page-head">
      <p class="page-kicker">Garage — ガレージを価格で比べる</p>
      <h1 class="page-title">ガレージを実売の安い順に</h1>
      <p class="page-lead">イナバ・ヨドコウ・タクボのガレージ <b>%(n)d型番</b>を、実売の最安が安い順に並べています（%(day)s 時点）。車が入るかは、<b>内寸</b>（中の間口・奥行）と<b>開口</b>（シャッターや扉を開けたときの幅・高さ）で決まるので、その2つで絞り込めます。</p>
    </div>

    <div class="gp-filter">
      %(f1)s %(f2)s %(f3)s %(f4)s %(f5)s
      <p class="gp-count" aria-live="polite"></p>
    </div>
    <p class="note">内寸・開口は、各メーカーの公式の寸法表・製品ページの値です（%(ni)d型番）。%(noin)sは内寸・開口をまだ載せていないため、内寸・開口で絞ると表に出ません。型番を押すと、その型番の寸法・公式の図面・実売価格のページに進みます。</p>

    <div class="gp-wrap"><table class="tbl gp">
      <thead><tr><th>型番</th><th>実売の最安</th><th>シリーズ</th><th>屋根を含む外形<br><small>間口×奥行×高さ</small></th><th>内寸<br><small>間口×奥行×高さ</small></th><th>開口<br><small>幅×高さ</small></th><th class="l">扉</th></tr></thead>
      <tbody>%(trs)s</tbody>
    </table></div>
    <p class="note">%(note)s</p>
    <p class="note">ガレージの基礎は、物置の基礎ブロックとは違い、各メーカーの基礎図に従った土間コンクリートなどになります。建築確認申請と固定資産税は<a href="../articles/monooki-kakunin-shinsei-koteishisanzei.html">こちらの記事</a>にまとめています。メーカーごとの全シリーズは<a href="catalog-inaba.html">イナバ</a>・<a href="catalog-takubo.html">タクボ</a>・<a href="catalog-yodoko.html">ヨドコウ</a>のカタログで見られます。</p>
    <script>
    (function(){
      var sels=[].slice.call(document.querySelectorAll('.gp-filter select'));
      var rows=[].slice.call(document.querySelectorAll('table.gp tbody tr'));
      var out=document.querySelector('.gp-count');
      function run(){
        var f={}; sels.forEach(function(s){ f[s.getAttribute('data-k')]=+s.value; });
        var n=0;
        rows.forEach(function(r){
          var ok=true;
          ['iw','id','ow','oh'].forEach(function(k){ if(f[k] && +r.getAttribute('data-'+k) < f[k]) ok=false; });
          if(f.w && +r.getAttribute('data-w') > f.w) ok=false;
          r.style.display = ok ? '' : 'none'; if(ok) n++;
        });
        out.textContent = n + ' / ' + rows.length + ' 型番を表示';
      }
      sels.forEach(function(s){ s.addEventListener('change', run); });
      run();
    })();
    </script>
""" % dict(n=n, day=meta.get("fetched_at", ""), ni=n_inner, noin=("・".join(no_inner) + " " if no_inner else ""),
           trs="".join(trs), note=note,
           f1=sel("iw", "内寸の間口", (2400, 2600, 2900, 3200)),
           f2=sel("id", "内寸の奥行", (4500, 5000, 5500, 6000)),
           f3=sel("ow", "開口の幅", (2300, 2700, 3000)),
           f4=sel("oh", "開口の高さ", (1800, 2000, 2200, 2400)),
           f5=selw)
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "トップ", "item": C.SITE},
        {"@type": "ListItem", "position": 2, "name": "製品", "item": C.SITE + "products/"},
        {"@type": "ListItem", "position": 3, "name": "ガレージを実売の安い順に"}]}
    page = C.shell(title, desc, url, "../",
                   '<a href="../">トップ</a><span>/</span><a href="./">製品</a><span>/</span>ガレージを実売の安い順に',
                   body, C.load_style() + CSS, [json.dumps(crumb, ensure_ascii=False, indent=2)])
    old = io.open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    if old != page:
        io.open(OUT, "w", encoding="utf-8").write(page)
    print("[ガレージ] products/garage-price.html（%d型番、内寸あり %d）" % (n, n_inner))


CSS = """
<style>
  /* AUTO_GARAGE_CSS（build-garage.py） */
  .gp-filter { display:flex; flex-wrap:wrap; gap:10px 18px; align-items:flex-end; margin:18px 0 6px; }
  .gp-f { display:flex; flex-direction:column; font-size:12px; color:var(--mute,#6b6b6b); gap:4px; }
  .gp-f select { font-size:14px; padding:6px 8px; border:1px solid var(--line,#161616); background:#fff; }
  .gp-count { width:100%; margin:4px 0 0; font-size:13px; }
  .gp-wrap { overflow-x:auto; }
  table.gp td { white-space:nowrap; font-size:13px; }
  table.gp td.pc small { display:block; font-size:11px; color:var(--mute,#6b6b6b); }
</style>
"""

if __name__ == "__main__":
    build()
