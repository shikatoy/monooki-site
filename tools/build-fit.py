#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""タイヤ・自転車などが入る物置を、内寸と入口の寸法から探すツール（products/fit.html）。2026-12-29

知恵袋で「タイヤ8本と自転車が入る大きさは？」が繰り返し聞かれている（_output/research-demand-20261229.md）。
床に重ならずに並ぶか（内寸の間口×奥行）、入口を通るか（開口）、高さが足りるか（内高）を型番ごとに計算し、
入る型番を実売の最安が安い順に出す。「おすすめ」は出さない。

寸法の出どころ
  物置：index.html の INNER（メーカー公式の内寸・開口）。内寸が公開されていない型番は対象外
  タイヤ：側面の表示（断面幅・扁平率・リム径）から外径と幅を計算
  自転車：道路交通法施行規則の普通自転車の上限（長さ190cm・幅60cm）
並べ方の計算は tools/_fit.py と、このファイルの JS（pack）が同じ手順。直すときは両方を直す。
"""
import importlib.util, io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import _fit  # noqa: E402


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


C = _load("c", os.path.join(HERE, "_common_page.py"))
PS = _load("ps", os.path.join(HERE, "build-product-sizes.py"))
ID = _load("idt", os.path.join(HERE, "build-identify.py"))
OUT = os.path.join(ROOT, "products", "fit.html")
SKIP = ("ガレージ", "バイク車庫", "宅配ボックス")
LAW = "https://www.hrr.mlit.go.jp/kanazawa/douro/bicycle/img/pdf/pdf02.pdf"
TIRES = ["155/65R14", "165/70R14", "175/65R15", "185/65R15", "195/65R15", "205/55R16", "205/60R16", "215/60R17", "225/55R18", "225/60R18", "235/60R18", "265/65R17"]
BIKE = (1900, 600)


def tire(s):
    w, r = s.split("/"); a, rim = r.split("R")
    return int(rim) * 25.4 + 2 * int(w) * int(a) / 100, int(w)


def tire_items(n, size, flat=True):
    d, w = tire(size); out = []
    while n > 0:
        k = min(4, n); n -= k
        out.append((d, d, w * k) if flat else (d, w * k, d))
    return out, (d, w)


def fits(inner, items, thin):
    """items=[(a,b,h)]。thin=入口を通すときの (幅, 高さ) の一覧"""
    iw, idp, ih, ow, oh = inner
    top = ih or oh
    if any(h and top and h > top for _, _, h in items):
        return False
    if any((ow and w > ow) or (oh and h and h > oh) for w, h in thin):
        return False
    return bool(_fit.pack(iw, idp, [(a, b, h is None) for a, b, h in items], ow or 0))


CSS = """
<style>
  /* AUTO_FIT_CSS（build-fit.py） */
  .fit-p { display:flex; flex-wrap:wrap; gap:8px; margin-top:12px; }
  .fit-p button { min-height:44px; padding:8px 14px; border:1px solid var(--line); background:#fff; color:var(--ink); font:inherit; font-size:14px; cursor:pointer; border-radius:0; }
  .fit-p button:hover { background:#f4f4f4; }
  .fit-p button[aria-pressed=true] { background:var(--ink); color:var(--paper); border-color:var(--ink); }
  .fit-g { display:grid; grid-template-columns:1fr 1fr; gap:14px; margin-top:16px; align-items:end; }
  .fit-g h3, .idt-b h3.fit-h { grid-column:1/-1; margin:10px 0 0; font-size:15px; font-weight:700; }
  .fit-l { list-style:none; margin:14px 0 0 !important; padding:0 !important; border-top:1px solid var(--line); }
  .fit-l li { display:grid; grid-template-columns:84px 1fr; gap:14px; padding:14px 0; border-bottom:1px solid var(--linesoft); align-items:start; font-size:14px; line-height:1.8; }
  .fit-l svg { width:84px; height:auto; display:block; }
  .fit-l b.cd { font-family:'IBM Plex Mono',monospace; font-weight:500; font-size:16px; }
  .fit-l .pr { font-weight:700; }
  .fit-l small { display:block; font-size:12.5px; color:var(--mute); line-height:1.75; }
  .fit-k { display:flex; flex-wrap:wrap; gap:4px 16px; margin-top:12px; font-size:12.5px; color:var(--mute); }
  .fit-k i { display:inline-block; width:11px; height:11px; border:1px solid var(--ink); margin-right:6px; vertical-align:-1px; }
  .fit-t td { white-space:normal !important; } .fit-t td:first-child { white-space:nowrap !important; }
  @media (min-width:720px){ .fit-g { grid-template-columns:repeat(4,1fr); } .fit-l li { grid-template-columns:120px 1fr; } .fit-l svg { width:120px; } }
</style>
"""

PRE = [("タイヤ4本", 4, 0), ("タイヤ8本", 8, 0), ("タイヤ12本", 12, 0), ("自転車1台", 0, 1), ("自転車2台", 0, 2), ("自転車3台", 0, 3),
       ("タイヤ4本＋自転車1台", 4, 1), ("タイヤ8本＋自転車1台", 8, 1), ("タイヤ8本＋自転車2台", 8, 2), ("タイヤ8本＋自転車3台", 8, 3)]


def build():
    inn = C.load_inner(); prices, meta = PS.load_prices(); day = meta.get("fetched_at", "")
    slug = _load("cp", os.path.join(HERE, "build-code-pages.py")).slug
    have = set(os.listdir(os.path.join(ROOT, "code")))
    ser, rows, info = [], [], {}
    for p in C.load_products():
        if p["cat"] in SKIP:
            continue
        cs = [s for s in p["sizes"] if s[0] in inn]
        if not cs:
            continue
        ser.append([C.MAKER_JP[p["maker"]], p["name"], os.path.basename(p["page"]) if p["page"] else ""])
        for s in cs:
            e = prices.get(s[0]) or {}
            v = [e[k]["min"] for k in ("body", "body_lim") if e.get(k)]
            lo = min(v) if v else 0
            f = slug(s[0])
            rows.append([s[0], len(ser) - 1, s[1], s[2], s[3]] + [0 if x is None else x for x in inn[s[0]]] + [lo, f if f + ".html" in have else ""])
            info[s[0]] = (p, s, lo)
    # 表：よくある組み合わせ（195/65R15・4本ずつ平積み）。ツールと同じ計算
    trs = []
    PS._AFF_SEEN.clear()
    for lab, nt, nb in PRE:
        it, (d, w) = tire_items(nt, "195/65R15")
        items = it + [(BIKE[0], BIKE[1], None)] * nb
        thin = ([(w, d)] if nt else []) + ([(BIKE[1], None)] if nb else [])
        ok = [c for c in info if fits(inn[c], items, thin)]
        pr = [c for c in ok if info[c][2]]
        if not pr:
            trs.append('<tr><td class="l">%s</td><td>%d</td><td colspan="3">—</td></tr>' % (lab, len(ok))); continue
        c = min(pr, key=lambda x: info[x][2]); m = min(ok, key=lambda x: (inn[x][0] * inn[x][1], info[x][2] or 10 ** 9))
        fm = lambda x: "%s<br><small>%s %s・内寸%s×%s</small>" % (PS._code_link(x), C.MAKER_JP[info[x][0]["maker"]], C.esc(info[x][0]["name"]),
                                                               format(round(inn[x][0]), ","), format(round(inn[x][1]), ","))
        trs.append('<tr><td class="l">%s</td><td>%d</td><td class="l">%s</td>%s<td class="l">%s</td></tr>' % (lab, len(ok), fm(c), PS._price_cell(c, prices), fm(m)))
    data = json.dumps({"S": ser, "R": rows}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    h1 = "タイヤや自転車が入る物置を、内寸から探す"
    title = "タイヤ8本・自転車が入る物置のサイズは？ 内寸と入口の寸法で、入る型番を調べるツール"
    desc = ("タイヤの本数、自転車の台数、ほかに入れたい物の大きさから、床に並んで入口も通る物置の型番を調べます。イナバ・ヨドコウ・タクボの公式の内寸と開口%s型番分から計算し、"
            "実売の最安が安い順に、並べた図つきで出します。" % format(len(rows), ","))
    url = C.SITE + "products/fit.html"
    opt = "".join('<option%s>%s</option>' % (" selected" if t == "195/65R15" else "", t) for t in TIRES)
    body = """
    <div class="page-head">
      <p class="page-kicker">Fit — 入る物から探す</p>
      <h1 class="page-title"><span class="idt-ph">タイヤや自転車が</span><span class="idt-ph">入る物置を、</span><span class="idt-ph">内寸から探す</span></h1>
      <p class="page-lead">入れたい物を選ぶと、<b>床に重ならずに並び、入口も通る型番</b>を、実売の最安が安い順に出します。サイズ表の間口・奥行（外の寸法）ではなく、メーカー公式の内寸と開口で計算しています。</p>
    </div>

    <section class="idt" id="fit">
      <div class="idt-h"><h2>入れたい物</h2></div>
      <div class="idt-b">
        <p>よくある組み合わせ</p>
        <div class="fit-p" id="pre">%(pre)s</div>
        <form id="f" class="fit-g">
          <h3>数を変える</h3>
          <label>タイヤ（本）<input type="number" id="nt" inputmode="numeric" min="0" max="16" value="8"></label>
          <label>自転車（台）<input type="number" id="nb" inputmode="numeric" min="0" max="4" value="2"></label>
          <label>タイヤのサイズ<select id="ts">%(opt)s</select></label>
          <label>タイヤの置き方<select id="tm"><option value="f">4本ずつ重ねる</option><option value="s">立てて並べる</option></select></label>
          <h3>ほかに入れたい物（cm、分かれば）</h3>
          <label>幅<input type="number" class="bw" inputmode="decimal" min="0" max="400"></label>
          <label>奥行<input type="number" class="bd" inputmode="decimal" min="0" max="400"></label>
          <label>高さ<input type="number" class="bh" inputmode="decimal" min="0" max="250"></label>
          <label>数<input type="number" class="bn" inputmode="numeric" min="0" max="3" value="1"></label>
          <h3>置き場所と、すきま</h3>
          <label>置ける間口 cm<input type="number" id="pw" inputmode="decimal" min="0" max="1000"></label>
          <label>置ける奥行 cm<input type="number" id="pd" inputmode="decimal" min="0" max="1000"></label>
          <label>手前に空ける幅<select id="gap"><option value="0">空けない</option><option value="300">30cm</option><option value="500">50cm</option></select></label>
          <label>メーカー<select id="mk"><option value="">すべて</option><option>イナバ</option><option>ヨドコウ</option><option>タクボ</option></select></label>
        </form>
      </div>
    </section>

    <section class="idt">
      <div class="idt-h"><h2>入る型番</h2></div>
      <div class="idt-b"><div id="out" aria-live="polite"><p>この欄は JavaScript で動きます。動かないときは、下の表を見てください。</p></div></div>
    </section>

    <h2>タイヤの本数・自転車の台数と、入る型番</h2>
    <p>タイヤは195/65R15を4本ずつ重ねた場合、自転車は法令で決まっている普通自転車のいちばん大きい寸法で計算しました。すきまなく並べたときの結果です。</p>
    <table class="tbl fit-t"><thead><tr><th class="l">入れる物</th><th>入る型番</th><th class="l">その中で実売がいちばん安い型番</th><th>実売の最安</th><th class="l">床がいちばん小さい型番</th></tr></thead><tbody>%(trs)s</tbody></table>

    <h2>計算のしかた</h2>
    <ul>
      <li><b>床</b>：物置の内寸（間口×奥行）に、入れる物を90度の回転だけで重ならずに並べられるかを調べています。自転車を斜めに入れて浅い物置に横向きで収める、ハンドルを互い違いに重ねる、棚の下に入れる、といった工夫は数えていません。工夫すると、もう少し小さい型番に入ることがあります。</li>
      <li><b>入口</b>：扉を開けたときの幅と高さ（公式の開口）を、物が通るかを見ています。自転車は幅60cm、タイヤは立てて転がしたときの幅で見ます。入口の幅より長い物を横向きに置く並べ方は、中で向きを変えられる広さがあるとき（物の対角線が、内寸の間口と奥行の短いほうに収まるとき）だけ「入る」としています。</li>
      <li><b>高さ</b>：物の高さが、公式の内寸の高さより低いかを見ています。ヨドコウは内寸の高さを公開していないので、開口の高さで見ています。自転車の高さは法令に決まりがないので見ていません。</li>
      <li><b>タイヤ</b>：側面の表示から計算しています。195/65R15 なら、幅195mm、外径は 15インチ×25.4＋195×0.65×2＝約635mm です。実物の寸法は銘柄で少し違います。</li>
      <li><b>自転車</b>：<a href="%(law)s" target="_blank" rel="noopener">道路交通法施行規則が定める普通自転車の大きさ</a>の上限、長さ190cm・幅60cmです。手元の自転車がこれより小さければ、「ほかに入れたい物」に測った寸法を入れると、より正確に出ます。</li>
      <li><b>棚</b>：備え付けの棚は考えていません。棚のある面では、棚より背の高い物は棚の奥行の分だけ手前に置くことになります。</li>
    </ul>
    <p>対象は、公式に内寸が公開されている%(n)s型番です。フォルタ ウィズ、Mr.ストックマン プラスアルファ（どちらも開放スペース付き）、BELOS、フォルタ 屋根傾斜変更タイプ、ブラックエルモ・ブラックエスモ、バイク用、ガレージは入っていません。</p>
    <p>タイヤ専用の収納庫は<a href="inaba-tire-stocker.html">イナバのタイヤストッカー</a>（公式の表記で最大12本）があります。公式が本数を書いているかどうかは<a href="../articles/monooki-tire-bicycle-capacity.html">タイヤは何本入る？</a>、外の奥行と中の奥行の差は<a href="../articles/monooki-okuyuki-naisun.html">物置の奥行は、中で使えるのは何mm？</a>にまとめています。</p>
    <p class="fine">%(note)s</p>

    <script>
    (function(){
      var D = %(data)s, LIMIT = %(limit)d;
      var $ = function(i){ return document.getElementById(i); };
      function esc(t){ return String(t).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
      function f0(n){ return Math.round(n).toLocaleString('ja-JP'); }
      function num(e){ var v = parseFloat(e.value); return isFinite(v) && v > 0 ? v : 0; }
      function codeU(r){ return '../code/' + r[11] + '.html'; }
      /* tools/_fit.py の pack と同じ手順 */
      function turnOk(w, a, b, ow, W, D){ return !ow || w <= ow || Math.sqrt(a * a + b * b) <= Math.min(W, D); }
      function pack(W, H, items, ow, full){
        var its = items.map(function(t, i){ return { a: t.a, b: t.b, k: t.k, i: i }; })
          .sort(function(x, y){ return y.a * y.b - x.a * x.b || Math.max(y.a, y.b) - Math.max(x.a, x.b); });
        var s = 0; its.forEach(function(t){ s += t.a * t.b; }); if(s > W * H + 1) return null;
        var n = 0;
        function rec(i, placed, pts){
          if(i === its.length) return placed;
          if(++n > LIMIT) return null;
          var t = its[i], dirs = t.a !== t.b ? [[t.a, t.b], [t.b, t.a]] : [[t.a, t.b]];
          for(var p = 0; p < pts.length; p++) for(var q = 0; q < dirs.length; q++){
            var x = pts[p][0], y = pts[p][1], w = dirs[q][0], d = dirs[q][1];
            if((t.k === 'b' || t.k === 'o') && !turnOk(w, t.a, t.b, ow, W, full)) continue;
            if(x + w > W + .5 || y + d > H + .5) continue;
            if(placed.some(function(o){ return x < o.x + o.w - .5 && o.x < x + w - .5 && y < o.y + o.d - .5 && o.y < y + d - .5; })) continue;
            var np = pts.filter(function(z){ return z[0] !== x || z[1] !== y; });
            [[x + w, y], [x, y + d], [x + w, 0], [0, y + d]].forEach(function(z){ if(!np.some(function(o){ return o[0] === z[0] && o[1] === z[1]; })) np.push(z); });
            np.sort(function(a, b){ return a[1] - b[1] || a[0] - b[0]; });
            var r = rec(i + 1, placed.concat([{ x: x, y: y, w: w, d: d, k: t.k }]), np);
            if(r) return r;
          }
          return null;
        }
        return rec(0, [], [[0, 0]]);
      }
      function svg(iw, id, ps){
        var s = 120 / Math.max(iw, id), W = iw * s, H = id * s, h = '<svg viewBox="-2 -2 ' + (W + 4).toFixed(1) + ' ' + (H + 4).toFixed(1) + '" role="img" aria-label="上から見た並べ方">'
          + '<rect x="0" y="0" width="' + W.toFixed(1) + '" height="' + H.toFixed(1) + '" fill="#fff" stroke="#161616" stroke-width="1.6"/>';
        ps.forEach(function(p){
          var x = p.x * s, y = p.y * s, w = p.w * s, d = p.d * s;
          if(p.k === 't') h += '<circle cx="' + (x + w / 2).toFixed(1) + '" cy="' + (y + d / 2).toFixed(1) + '" r="' + (w / 2 - .8).toFixed(1) + '" fill="#cfcfcf" stroke="#161616" stroke-width=".8"/><circle cx="' + (x + w / 2).toFixed(1) + '" cy="' + (y + d / 2).toFixed(1) + '" r="' + (w * .28).toFixed(1) + '" fill="#fff" stroke="#161616" stroke-width=".6"/>';
          else h += '<rect x="' + (x + .8).toFixed(1) + '" y="' + (y + .8).toFixed(1) + '" width="' + Math.max(1, w - 1.6).toFixed(1) + '" height="' + Math.max(1, d - 1.6).toFixed(1) + '" fill="' + (p.k === 'b' ? '#e9d3c8' : '#cfcfcf') + '" stroke="#161616" stroke-width=".8"' + (p.k === 'o' ? ' stroke-dasharray="2 1.5"' : '') + '/>';
        });
        return h + '</svg>';
      }
      var tm = 0;
      function run(){
        var nt = Math.min(16, Math.round(num($('nt')))), nb = Math.min(4, Math.round(num($('nb')))), m = $('ts').value.match(/(\\d+)\\/(\\d+)R(\\d+)/);
        var tw = +m[1], td = +m[3] * 25.4 + 2 * tw * +m[2] / 100, flat = $('tm').value === 'f';
        var items = [], thin = [], tall = 0, i, k, n = nt;
        while(n > 0){ k = Math.min(4, n); n -= k; items.push(flat ? { a: td, b: td, k: 't' } : { a: td, b: tw * k, k: 'u' }); tall = Math.max(tall, flat ? tw * k : td); }
        if(nt) thin.push([tw, td]);
        for(i = 0; i < nb; i++) items.push({ a: %(ba)d, b: %(bb)d, k: 'b' });
        if(nb) thin.push([%(bb)d, 0]);
        var f = $('f'), bw = num(f.querySelector('.bw')) * 10, bd = num(f.querySelector('.bd')) * 10, bh = num(f.querySelector('.bh')) * 10, bn = Math.min(3, Math.round(num(f.querySelector('.bn'))));
        if(bw && bd){ for(i = 0; i < bn; i++) items.push({ a: bw, b: bd, k: 'o' }); if(bn){ thin.push([Math.min(bw, bd), bh]); tall = Math.max(tall, bh); } }
        document.querySelectorAll('#pre button').forEach(function(b){ b.setAttribute('aria-pressed', !(bw && bd) && +b.dataset.t === nt && +b.dataset.b === nb ? 'true' : 'false'); });
        var o = $('out');
        if(!items.length){ o.innerHTML = '<p>入れたい物の数を入れてください。</p>'; return; }
        var pw = num($('pw')) * 10, pd = num($('pd')) * 10, gap = +$('gap').value, mk = $('mk').value, memo = {}, ok = [], nop = 0;
        D.R.forEach(function(r){
          var s = D.S[r[1]], iw = r[5], id = r[6], ih = r[7] || r[9], ow = r[8], oh = r[9];
          if(mk && s[0] !== mk) return;
          if(pw && r[2] > pw || pd && r[3] > pd) return;
          if(ih && tall > ih) return;
          if(thin.some(function(t){ return ow && t[0] > ow || oh && t[1] > oh; })) return;
          var key = iw + 'x' + id + 'x' + ow; if(!(key in memo)) memo[key] = pack(iw, id - gap, items, ow, id);
          if(!memo[key]) return;
          if(r[10]) ok.push({ r: r, p: memo[key], s: s }); else nop++;
        });
        ok.sort(function(a, b){ return a.r[10] - b.r[10]; });
        var h;
        if(!ok.length && !nop) h = '<p><b>条件に合う型番はありません。</b>' + (pw || pd ? '置き場所の寸法を外すか、' : '') + 'タイヤの置き方や、手前に空ける幅を変えて試してください。</p>';
        else {
          h = '<p style="margin-top:0"><b>' + (ok.length + nop) + '型番に入ります。</b>' + (ok.length > 12 ? '実売の最安が安い順に12件です。' : '実売の最安が安い順です。') + (nop ? 'うち' + nop + '件は、通販の出品が見つかりませんでした。' : '') + '</p>'
            + '<div class="fit-k"><span>図は上から見たところ。下が手前（扉の側）</span>' + (nt ? '<span><i style="background:#cfcfcf"></i>タイヤ' + (flat ? '（4本ずつ重ねる）' : '（立てて並べる）') + '</span>' : '') + (nb ? '<span><i style="background:#e9d3c8"></i>自転車（190×60cm）</span>' : '') + (bw && bd && bn ? '<span><i style="background:#cfcfcf;border-style:dashed"></i>ほかの物</span>' : '') + '</div>'
            + '<ul class="fit-l">' + ok.slice(0, 12).map(function(x){ var r = x.r;
              return '<li>' + svg(r[5], r[6], x.p) + '<div><b class="cd">' + (r[11] ? '<a href="' + codeU(r) + '">' + esc(r[0]) + '</a>' : esc(r[0])) + '</b> <span>' + (x.s[2] ? '<a href="' + x.s[2] + '">' : '') + esc(x.s[0] + ' ' + x.s[1]) + (x.s[2] ? '</a>' : '') + '</span><br><span class="pr">実売の最安 ' + f0(r[10]) + '円</span>'
                + '<small>内寸 ' + f0(r[5]) + '×' + f0(r[6]) + (r[7] ? '×高さ' + f0(r[7]) : '') + 'mm</small><small>入口 ' + (r[8] ? '幅' + f0(r[8]) : '幅は公式に記載なし') + '×高さ' + f0(r[9]) + 'mm</small><small>外形（屋根を含む） ' + f0(r[2]) + '×' + f0(r[3]) + '×高さ' + f0(r[4]) + 'mm</small></div></li>'; }).join('') + '</ul>'
            + (gap ? '' : '<p>すきまなく並べたときの結果です。奥の物を取り出す場所は入っていません。「手前に空ける幅」を選ぶと、その分を空けて計算し直します。</p>');
        }
        o.innerHTML = h;
        clearTimeout(tm); tm = setTimeout(function(){ try { if(window.gtag) gtag('event', 'fit_result', { fit_tires: nt, fit_bikes: nb, fit_count: ok.length + nop }); } catch(e){} }, 1500);
      }
      $('pre').addEventListener('click', function(e){ var b = e.target.closest('button'); if(!b) return; $('nt').value = b.dataset.t; $('nb').value = b.dataset.b; $('f').querySelector('.bw').value = ''; $('f').querySelector('.bd').value = ''; run(); });
      $('f').addEventListener('input', run); $('f').addEventListener('change', run);
      $('f').addEventListener('submit', function(e){ e.preventDefault(); run(); });
      run();
    })();
    </script>
""" % dict(pre="".join('<button type="button" data-t="%d" data-b="%d">%s</button>' % (t, b, l) for l, t, b in PRE), opt=opt, trs="".join(trs), law=LAW,
           n=format(len(rows), ","), note=PS._price_note(meta, meta.get("sources") or ["yahoo"]), data=data, limit=_fit.LIMIT, ba=BIKE[0], bb=BIKE[1])
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "トップ", "item": C.SITE},
        {"@type": "ListItem", "position": 2, "name": "製品", "item": C.SITE + "products/"},
        {"@type": "ListItem", "position": 3, "name": h1}]}
    page = C.shell(title, desc, url, "../", '<a href="../">トップ</a><span>/</span><a href="./">製品</a><span>/</span>入る物から探す',
                   body, C.load_style() + ID.CSS + CSS, [json.dumps(crumb, ensure_ascii=False, indent=2)])
    old = io.open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    if old != page:
        io.open(OUT, "w", encoding="utf-8").write(page)
    print("[入る物から探す] products/fit.html（%d型番）" % len(rows))


if __name__ == "__main__":
    build()
