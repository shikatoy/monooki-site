#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""廃盤・生産終了になった物置と、その後継の索引ページを作る。

・掲載するのは、すでにサイト内（更新履歴）で公表済みの事実だけ。ここで新しい事実は作らない
・更新履歴に「廃盤」「入替」が増えたのに下の表に無い場合は、警告として名前を出す
  （自動で本文に入れない。出典と後継の確認は人がやる）
・publish.sh から自動で呼ばれる
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://monooki-erabi.com/"
NAME = "物置どれがいい？"
OUTP = os.path.join(ROOT, "products", "discontinued.html")

# ── 掲載する記録。すべて更新履歴に載っている内容と同じ ──
ITEMS = [
    dict(name="ナイソー 旧SMK型", maker="イナバ", kubun="断熱物置",
         state="2026年8月31日をもって生産終了",
         after="ナイソー SMX／como lite SML型（どちらも2026年9月1日発売）",
         after_url="inaba-nyso-smx.html",
         src="イナバ（稲葉製作所）公式ニュース「新製品『ナイソー』SMX型・『como lite』SML型発売および"
             "『ナイソー』SMK型生産終了のお知らせ」（2026年7月6日付）", checked="2026-10-19",
         alts=("i-smx", "i-sml"), alts_note=""),
    dict(name="ヨド蔵MD／ヨド蔵SA（品番DZB）", maker="ヨドコウ", kubun="断熱物置",
         state="2024年3月末の受注をもって生産終了",
         after="未発表（現行ラインアップに後継の断熱物置の掲載なし）", after_url="",
         src="ヨドコウ公式の廃番案内（2024年1月付）", checked="2026-07-09",
         alts=("i-smx", "i-sml", "i-kmw", "i-fp"),
         alts_note="ヨドコウ・タクボの現行ラインアップには、断熱材の入ったシリーズが見当たりません。"
                   "3社の現行で断熱材が入っているのは、イナバの次の4シリーズです（ナイソーシスターは屋根裏と扉、"
                   "フォルタプラスは内壁と天井に断熱材）。",
         alts_html='ヨド蔵の世代（YMD・YMDX・DZA・DZB）と販売期間は、'
                   '<a href="yodoko-history.html">ヨド物置の機種の見分け方</a>にまとめています（2026-12-28）。'),
    dict(name="ネクスタ", maker="イナバ", kubun="中型・大型",
         state="フォルタへ全面切替済み",
         after="フォルタ", after_url="inaba-forta.html",
         src="イナバ（稲葉製作所）公式発表（2021年5月）。公式サイトの沿革にも「2006年10月 NEXTA を発売」「2021年5月 NEXTA をモデルチェンジし FORTA（フォルタ）を発売」とあります",
         checked="2026-12-29",
         alts=("i-fs",), alts_note=""),
    # ── 2026-12-29 追加。買い替えの人が、旧機種から今のシリーズへ進めるように。出典は各社の公式資料 ──
    dict(name="エスモ（旧型 ESA〜ESE）", maker="ヨドコウ", kubun="小型",
         state="ESE型の販売は2022年1月まで（ESA 2001年2月〜、ESB 2005年2月〜、ESC 2007年6月〜、ESD 2012年2月〜、ESE 2016年7月〜）",
         after="エスモ（ESF）", after_url="yodoko-esmo.html",
         src="ヨドコウ公式「ヨド物置 機種分類表」（2026年7月作成、よくある質問のページで配布）", checked="2026-12-29",
         alts=("y-ese", "y-eseb"),
         alts_note="旧型の寸法は公式の資料に見当たらないため、寸法が同じ型番は出していません。いま置いてある物置を測って、寸法から探すで当たってください。",
         alts_html='世代ごとの見分け方は<a href="yodoko-history.html">ヨド物置の機種の見分け方</a>にあります。'),
    dict(name="エルモ（旧型 LMA〜LMC）", maker="ヨドコウ", kubun="中型・大型",
         state="LMC型の販売は2014年6月まで（LMA 2002年7月〜、LMB 2005年6月〜、LMC 2007年2月〜）",
         after="エルモ（LMD、2014年7月〜）", after_url="yodoko-elmo.html",
         src="ヨドコウ公式「ヨド物置 機種分類表」（2026年7月作成、よくある質問のページで配布）", checked="2026-12-29",
         alts=("y-lmd", "y-lmdb"),
         alts_note="旧型の寸法は公式の資料に見当たらないため、寸法が同じ型番は出していません。いま置いてある物置を測って、寸法から探すで当たってください。",
         alts_html='世代ごとの見分け方は<a href="yodoko-history.html">ヨド物置の機種の見分け方</a>にあります。'),
    dict(name="ラヴィージュ（旧型 VGA・VGB）", maker="ヨドコウ", kubun="ガレージ",
         state="VGB・VXB・VSB型の販売は2018年9月まで（VGA 2002年8月〜2010年6月、VGB・VXB・VSB 2010年7月〜）",
         after="ラヴィージュⅢ（VGC、2018年10月〜）", after_url="yodoko-lavige.html",
         src="ヨドコウ公式「ヨドガレージ 機種一覧表」（2026年7月作成、よくある質問のページで配布）", checked="2026-12-29",
         alts=("y-vgc",),
         alts_note="旧型の寸法は公式の資料に見当たらないため、寸法が同じ型番は出していません。"),
    dict(name="ヨドガレージ エマージュⅡ・エマージュ・セラージュ・YGK など", maker="ヨドコウ", kubun="ガレージ",
         state="エマージュⅡ（EGB）は2022年11月まで。エマージュ（EG）、セラージュ（CG）、YGK（後期）は2008年3月まで。YGZ は2002年8月まで、YG は1997年2月まで",
         after="公式の資料に後継の記載なし", after_url="",
         src="ヨドコウ公式「ヨドガレージ 機種一覧表」（2026年7月作成、よくある質問のページで配布）", checked="2026-12-29",
         alts=("y-vgc",),
         alts_note="いまのヨドガレージで当サイトに載せているのは、ラヴィージュⅢです。"),
    dict(name="スタンダードガレージ", maker="イナバ", kubun="ガレージ",
         state="2009年10月にモデルチェンジし、ガレーディアを発売",
         after="ガレーディア", after_url="inaba-garudia.html",
         src="イナバ（稲葉製作所）公式サイトの沿革（2009年10月の項）", checked="2026-12-29",
         alts=("i-grn",), alts_note=""),
]


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def load_style():
    s = open(os.path.join(ROOT, "products", "index.html"), encoding="utf-8").read()
    i = s.find("<style"); j = s.find("</style>") + len("</style>")
    return s[i:j]


def count_products():
    """いま掲載しているシリーズの数。手で書くと増えたときに古くなる"""
    s = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    blk = s[s.find("PRODUCTS_START"):s.find("PRODUCTS_END")]
    return len(re.findall(r"id:'[^']+'", blk))


def count_codes():
    """掲載している型番の総数。手で書いた「全1,117型番」が残っていた（2026-12-09）"""
    import importlib.util
    sp = importlib.util.spec_from_file_location(
        "c", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_common_page.py"))
    c = importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
    return format(sum(len(p["sizes"]) for p in c.load_products()), ",")


def check_log():
    """更新履歴に、この表に無い廃盤・入替が増えていないか見る。
       台帳は 2026-10-16 に index.html から data/update-log.json へ移した"""
    path = os.path.join(ROOT, "data", "update-log.json")
    if not os.path.exists(path):
        return ["[中止] data/update-log.json が見つかりません"]
    with open(path, encoding="utf-8") as f:
        log = json.load(f)
    known = "".join(x["name"] for x in ITEMS)
    miss = []
    for e in log:
        if e.get("type") not in ("廃盤", "入替"):
            continue
        core = re.findall(r"『([^』]+)』", e.get("title", ""))
        if core and not any(c in known for c in core):
            miss.append("%s [%s] %s" % (e.get("date", "?"), e["type"], e.get("title", "")))
    return miss


EXTRA = """
<style>
  .crumbs { margin:28px 0 0; font-family:'IBM Plex Mono',monospace; font-size:11px; letter-spacing:.18em; color:var(--mute); }
  .crumbs a { text-decoration:none; border-bottom:1px solid var(--linesoft); }
  .crumbs a:hover { color:var(--rust); border-bottom-color:currentColor; }
  .crumbs span { margin:0 8px; color:#bababa; }
  .note { margin:22px 0 0; padding:18px 20px; border:1px solid var(--linesoft); background:#f4f4f4; font-size:14px; line-height:2; }
  /* 見出しと説明（2026-10-19 に部品の保有期間と告知のされ方を足したときに追加） */
  .sec-h { margin:52px 0 0; font-family:'Shippori Mincho B1',serif; font-weight:700;
    font-size:clamp(1.25rem,4.4vw,1.7rem); line-height:1.5; }
  .sec-p { margin:16px 0 0; font-size:14px; line-height:2.1; }
  .sec-p + .tbl, .sec-h + .tbl { margin-top:20px; }
  /* メーカー名の列が「ヨド／コウ」と割れるのを防ぐ */
  .tbl td:first-child, .tbl th:first-child { white-space:nowrap; }
  .dc { margin:34px 0 0; border:1px solid var(--line); }
  .dc-head { padding:16px 18px; border-bottom:1px solid var(--line); background:#f4f4f4; }
  .dc-name { margin:0; font-family:'Shippori Mincho B1',serif; font-weight:700; font-size:18px; line-height:1.6; }
  .dc-meta { margin:6px 0 0; font-family:'IBM Plex Mono',monospace; font-size:11px; letter-spacing:.14em; color:var(--mute); }
  .dc-rows { }
  .dc-row { display:grid; grid-template-columns:6.5em 1fr; gap:10px; padding:13px 18px; border-bottom:1px solid var(--linesoft); font-size:14px; line-height:1.95; }
  .dc-row:last-child { border-bottom:0; }
  .dc-row dt { font-family:'IBM Plex Mono',monospace; font-size:11px; letter-spacing:.12em; color:var(--mute); margin:0; }
  .dc-row dd { margin:0; }
  .dc-row a { border-bottom:1px solid var(--linesoft); text-decoration:none; }
  .dc-row a:hover { color:var(--rust); border-bottom-color:currentColor; }
  .cta { margin:40px 0 0; padding:34px 26px; border:1px solid var(--line); background:#f4f4f4; }
  .cta-label { margin:0; font-family:'IBM Plex Mono',monospace; font-size:11px; letter-spacing:.2em; text-transform:uppercase; color:var(--rust); }
  .cta-title { margin:16px 0 0; font-family:'Shippori Mincho B1',serif; font-weight:800; font-size:clamp(1.25rem,4vw,1.6rem); line-height:1.7; }
  .cta-text { margin:16px 0 0; font-size:14px; line-height:2.1; color:var(--mute); }
  .cta-btn { display:inline-flex; align-items:center; gap:14px; margin:26px 0 0; font-family:'Shippori Mincho B1',serif; font-weight:700; font-size:18px; text-decoration:none; border-bottom:1px solid var(--ink); padding-bottom:4px; }
  .cta-btn .arrow { font-family:'IBM Plex Mono',monospace; transition:transform .3s cubic-bezier(.22,1,.36,1); }
  .cta-btn:hover { color:var(--rust); border-bottom-color:var(--rust); }
  .cta-btn:hover .arrow { transform:translateX(10px); }
  @media (min-width:768px){ .dc-row { font-size:14px; padding:15px 20px; } .dc-name { font-size:20px; } }
</style>"""


def alts_block(it):
    """いま選べる機種。寸法は屋根を含む外形、価格は data/prices.json（週1で取り直し）。2026-12-12"""
    ids = it.get("alts") or ()
    if not ids:
        return ""
    import importlib.util
    here = os.path.dirname(os.path.abspath(__file__))
    sp = importlib.util.spec_from_file_location("c", os.path.join(here, "_common_page.py"))
    c = importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
    pr, day = {}, ""
    pp = os.path.join(ROOT, "data", "prices.json")
    if os.path.exists(pp):
        j = json.load(open(pp, encoding="utf-8"))
        day = (j.get("_meta") or {}).get("fetched_at", "")
        pr = {k: v for k, v in (j.get("codes") or {}).items() if v.get("fetched") == day}
    rows = []
    for p in c.load_products():
        if p["id"] not in ids:
            continue
        ws = [x[1] for x in p["sizes"]]; ds = [x[2] for x in p["sizes"]]
        los = []
        for code, *_ in p["sizes"]:
            e = pr.get(code) or {}
            b = e.get("body") or e.get("body_lim")
            if b:
                los.append(b["min"])
        price = ("%s〜%s円" % (format(min(los), ","), format(max(los), ","))) if los else "—"
        name = ('<a href="%s">%s</a>' % (os.path.basename(p["page"]), esc(p["name"]))
                if p.get("page") else esc(p["name"]))
        rows.append('<tr><td class="l">%s</td><td>%s〜%s × %s〜%s</td><td>%d</td><td>%s</td></tr>'
                    % (name, format(min(ws), ","), format(max(ws), ","), format(min(ds), ","),
                       format(max(ds), ","), len(p["sizes"]), price))
    return ('<p class="sec-p"><b>いま選べる機種</b>　%s</p>'
            '<div class="table-wrap"><table class="tbl"><thead><tr><th class="l">シリーズ</th>'
            '<th>間口 × 奥行（mm、屋根を含む）</th><th>型番数</th><th>実売の最安の幅</th></tr></thead>'
            '<tbody>%s</tbody></table></div>'
            '<p class="sec-p" style="font-size:12px">実売の最安の幅は、型番ごとの最安（Yahoo!ショッピング、本体のみ、%s 時点、税込）の'
            'いちばん安い型番からいちばん高い型番までです。型番ごとの価格は各製品ページにあります。</p>'
            % (esc(it.get("alts_note", "")) + ((" " + it["alts_html"]) if it.get("alts_html") else ""), "".join(rows), day))


def build():
    style = load_style()
    url = SITE + "products/discontinued.html"
    h1 = "廃盤・生産終了になった物置と、その後継"
    desc = ("タクボ・イナバ・ヨドコウで廃盤・生産終了になった物置と、その後継の記録です。"
            "各メーカーの公式発表をもとに、確認できた日付とあわせて残しています。")

    coll = {"@context": "https://schema.org", "@type": "CollectionPage", "name": h1,
            "description": desc, "url": url, "inLanguage": "ja",
            "isPartOf": {"@type": "WebSite", "name": NAME, "url": SITE},
            "publisher": {"@type": "Organization", "name": NAME}}
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "トップ", "item": SITE},
        {"@type": "ListItem", "position": 2, "name": "製品", "item": SITE + "products/"},
        {"@type": "ListItem", "position": 3, "name": "廃盤・生産終了"}]}

    blocks = ""
    for it in ITEMS:
        after = (('<a href="%s">%s</a>' % (esc(it["after_url"]), esc(it["after"])))
                 if it["after_url"] else esc(it["after"]))
        blocks += ('<div class="dc">'
                   '<div class="dc-head"><p class="dc-name">%s</p>'
                   '<p class="dc-meta">%s — %s</p></div>'
                   '<dl class="dc-rows">'
                   '<div class="dc-row"><dt>状況</dt><dd>%s</dd></div>'
                   '<div class="dc-row"><dt>後継</dt><dd>%s</dd></div>'
                   '<div class="dc-row"><dt>出典</dt><dd>%s</dd></div>'
                   '<div class="dc-row"><dt>確認日</dt><dd>%s</dd></div>'
                   '</dl></div>'
                   % (esc(it["name"]), esc(it["maker"]), esc(it["kubun"]),
                      esc(it["state"]), after, esc(it["src"]), esc(it["checked"])))
        blocks += alts_block(it)

    html = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>%(h1)s｜%(site)s</title>
<meta name="description" content="%(desc)s">
<meta name="theme-color" content="#161616">
<link rel="canonical" href="%(url)s">
<meta property="og:type" content="website">
<meta property="og:site_name" content="%(site)s">
<meta property="og:title" content="%(h1)s">
<meta property="og:description" content="%(desc)s">
<meta property="og:url" content="%(url)s">
<meta property="og:image" content="%(siteurl)simages/og-image.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="48x48">
  <link rel="icon" type="image/png" sizes="96x96" href="/images/favicon-96.png">
  <link rel="icon" type="image/png" sizes="192x192" href="/images/favicon-192.png">
  <link rel="apple-touch-icon" href="/images/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Shippori+Mincho+B1:wght@600;700;800&family=Noto+Sans+JP:wght@400;500;700&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
%(style)s
%(extra)s
<script type="application/ld+json">
%(coll)s
</script>
<script type="application/ld+json">
%(crumb)s
</script>
</head>
<body>

<header class="site-header">
  <div class="site-header-inner">
    <a href="../" class="brand"><span class="brand-mark"><svg viewBox="0 0 128 128" width="23" height="23" fill="currentColor" aria-hidden="true"><rect x="10" y="27" width="108" height="14" rx="1"/><rect x="22" y="47" width="38" height="54"/><rect x="68" y="47" width="38" height="54"/></svg></span><span class="brand-name">%(site)s</span></a>
    <a href="../" class="header-link">← トップへ戻る</a>
  </div>
</header>

<main>
  <div class="wrap">
    <nav class="crumbs" aria-label="パンくずリスト">
      <a href="../">トップ</a><span>/</span><a href="./">製品</a><span>/</span>廃盤・生産終了
    </nav>

    <div class="page-head">
      <p class="page-kicker">Discontinued — 廃盤・生産終了</p>
      <h1 class="page-title">廃盤・生産終了になった物置と、その後継。</h1>
      <p class="page-lead">販売しているサイトは、終わった商品のページを消していきます。ここは<b>消さずに残します</b>。いま使っている物置の型番を調べたい方、同じシリーズの後継を探している方へ。各メーカーの公式発表をもとに、<b>確認できた日付とあわせて</b>記録しています。<b>廃盤後に部品が何年手に入るか</b>、<b>廃盤がどこで知らされるか</b>も、3社の公式記載を並べました。</p>
    </div>

    <div class="note">
      <p style="margin:0">※後継が発表されていないものもあります。</p>
      <p style="margin:14px 0 0">※部品の供給や修理の可否は、製品と時期によって変わります。<b>各メーカーへ直接お問い合わせください。</b>当サイトでは分かりかねます。</p>
      <p style="margin:14px 0 0">※記載は上記「確認日」時点のものです。ご購入・お手続きの前に、必ず各メーカーの公式サイトでご確認ください。</p>
    </div>

%(blocks)s

    <h2 class="sec-h">廃盤になったあと、部品はいつまで手に入るか</h2>
    <p class="sec-p">廃盤になった物置を使っている方から見て、後継より先に知りたいのがここだと思います。<b>年数を公式に出しているのは、ヨドコウとイナバの2社</b>でした。</p>

    <table class="tbl">
      <thead><tr><th class="l">メーカー</th><th class="l">公式の記載</th><th class="l">出典</th></tr></thead>
      <tbody>
        <tr><td class="l">ヨドコウ</td><td class="l"><b>「商品廃番後、約10年間を基本に保有しております」</b></td><td class="l">公式サイトのよくある質問</td></tr>
        <tr><td class="l">イナバ</td><td class="l"><b>「取り替えパーツの供給は生産中止後10年まで」</b>。戸車などの部品は販売店とパーツショップで取り寄せ（「一部の部品を除く」）</td><td class="l">取扱説明書（物置系 MOF_2511h、2026年12月29日確認）、公式サイトのよくあるご質問</td></tr>
        <tr><td class="l">タクボ</td><td class="l"><b>年数の記載なし。</b>部品交換・修理は購入した販売店へ、と案内。保証はエクステリア製品5年、クリーンキーパー（CK型）2年</td><td class="l">公式サイトのQ&amp;A</td></tr>
      </tbody>
    </table>
    <p class="sec-p">保証期間と部品の保有期間は別のものです。タクボが出しているのは保証期間で、廃盤後に部品が何年手に入るかではありません。<b>いずれも2026年10月19日時点で各社の公式ページを確認した結果です。</b>実際に部品があるかは製品と時期によって変わるため、各メーカーへ直接お問い合わせください。</p>

    <h2 class="sec-h">廃盤は、どこで知らされるか</h2>
    <p class="sec-p">3社で扱いが違います。ヨドコウとタクボは2026年10月19日、イナバは10月26日に、各社の公式ページを見て確かめた範囲です。</p>
    <table class="tbl">
      <thead><tr><th class="l">メーカー</th><th class="l">告知のされ方</th></tr></thead>
      <tbody>
        <tr><td class="l">イナバ</td><td class="l">公式ニュースに「生産終了のお知らせ」を出す。ナイソー SMK型がその例で、後継と発売日もあわせて書かれている。廃番品をまとめた一覧ページは公式に見当たらない。そのかわり、終了が決まった機種はラインナップに残したまま<b>「※在庫限り※」</b>と添えられる（ナイソー［SMK］がその例）</td></tr>
        <tr><td class="l">ヨドコウ</td><td class="l">廃番案内を出す（ヨド蔵がその例）。廃番品だけをまとめた一覧ページは公式に見当たらないが、過去の機種を販売期間つきで並べた「ヨド物置 機種分類表」（2026年7月作成）を、よくある質問のページで配布している（2026年12月28日に確認。<a href="yodoko-history.html">当サイトのまとめ</a>）</td></tr>
        <tr><td class="l">タクボ</td><td class="l">公式インフォメーションに、生産終了・廃番の告知が見当たらない。新製品の発表はあるが、旧機種を置き換えるとは書かれていない</td></tr>
      </tbody>
    </table>
    <p class="sec-p">そのため、いま使っている物置が現行かどうかは、<b>メーカーの現行ラインアップに載っているかどうかで見るのが確実</b>です。イナバの場合は、載っていても「※在庫限り※」と添えられていれば、そこで終わります。型番から引くなら<a href="codes.html">型番から探す</a>に3社の全<span data-claim="codes_all">%(ncodes)s</span>型番を並べています。ここに無ければ、生産が終わっている可能性があります。</p>

    <div class="cta">
      <p class="cta-label">Next — 次に</p>
      <p class="cta-title">後継や、いま買える物置をさがす。</p>
      <p class="cta-text">現行の%(nprod)d製品は製品一覧に、置ける寸法から絞り込む一覧は「寸法から探す」にまとめています。いまの物置の型番が分からないときは、<a href="identify.html">メーカーと型番を調べるツール</a>があります。手元の型番から引くなら、<a href="codes.html">型番から探す</a>が早いです。</p>
      <a class="cta-btn" href="./">製品一覧を見る <span class="arrow">→</span></a>
    </div>

    <div class="nav-links">
      <a href="./">製品一覧へ</a>
      <a href="../size/">寸法から探す</a>
      <a href="../#journal">更新履歴</a>
      <a href="../contact.html">お問い合わせ</a>
    </div>
  </div>
</main>

<footer class="site-footer">
  <div class="site-footer-inner">
    <div class="footer-meta">
      <a href="../">← %(site)s トップへ</a>
      <a href="../about.html">運営者情報</a>
      <a href="../privacy.html">プライバシーポリシー</a>
      <span>© 2026 %(site)s — 非公式情報比較メディア</span>
    </div>
  </div>
</footer>

</body>
</html>
""" % dict(h1=esc(h1), site=NAME, desc=esc(desc), url=url, siteurl=SITE, nprod=count_products(), ncodes=count_codes(),
           style=style, extra=EXTRA,
           coll=json.dumps(coll, ensure_ascii=False, indent=2),
           crumb=json.dumps(crumb, ensure_ascii=False, indent=2),
           blocks=blocks)

    old = open(OUTP, encoding="utf-8").read() if os.path.exists(OUTP) else None
    if old != html:
        open(OUTP, "w", encoding="utf-8").write(html)
        print("[廃盤] products/discontinued.html を更新しました（%d件）" % len(ITEMS))
    else:
        print("[廃盤] 変更はありません（%d件）" % len(ITEMS))

    miss = check_log()
    if miss:
        print("[廃盤][注意] 更新履歴にあるのに、このページに載っていない記録があります。")
        print("            出典と後継を確認して tools/build-discontinued.py の ITEMS に足してください。")
        for m in miss:
            print("            " + m)


if __name__ == "__main__":
    build()
