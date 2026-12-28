#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""出品の商品名が、その型番の物置かどうかを判定する。

fetch-prices.py から使う。ここに判定を集めておくのは、間違えると
「別の物置の値段」をその型番の最安値として出してしまうからである。
判定を変えたら、必ず自己テストを通すこと。

    python3 tools/_price_match.py --test

決め事（2026-12-07）
・型番は「前後に英数字が続かない形」で含まれているときだけ一致とする。
  FS-2214S の検索に FS-2214SF（フランネルグレー）が混ざる。別の型番なので外す。
  ND-2215 の検索に ND-S2215（多雪型）や ND-2215Y（長もの）が混ざる。これも外す。
  「FS-2214S PS」のように空白を挟んだ色名は同じ型番として扱う。
・イナバは一般型・多雪型・豪雪型が同じ型番になる。商品名に多雪・豪雪・積雪とあれば外す。
  サイトの寸法表は一般型なので、価格も一般型にそろえる。
・中古・展示品・部品・オプションは外す。名前で外しきれないものは、
  値段が同じ型番の出品の中央値の4割を下回るかどうかで外す（部品は桁が違う）。
・組立込みかどうかは商品名で見る。「追加金額で取付工事可能」は本体のみとする。
・地域限定（関東限定など）は外さずに印を付ける。表示するときに添える。
"""
import re, sys, unicodedata

_DASH = re.compile(r"[‐‑‒–—―−－ｰ]")          # 長音の「ー」は含めない（カタカナを壊す）
EXCLUDE_TYPE = re.compile(r"多雪|豪雪|積雪型|積雪地|積雪タイプ")
EXCLUDE_USED = re.compile(r"中古|展示品|展示処分|ジャンク|訳あり|わけあり|リサイクル")
# 工事を一緒に頼むことが条件の値段。本体だけをこの値段では買えない（2026-12-07、Yahoo!で141,900円の例）
EXCLUDE_COND = re.compile(r"(設置|施工|組み?立て?)?工事条件|施工条件|組み?立て?条件|工事とセット|工事必須|"
                          r"設置工事が必要|工事付きのみ|設置条件付|工事限定")
EXCLUDE_PART = re.compile(r"オプション品|オプションパーツ|部品|交換用|補修用|専用棚|棚板のみ|"
                          r"棚セットのみ|単品販売|用 ?棚|用 ?床|用 ?扉|用 ?鍵|用 ?キー|"
                          r"純正パーツ|パーツ単品|"
                          # 2026-12-07：「バイク保管庫 オプション FM-1422HD専用 別売棚Dセット」が
                          # 部品のほうが多く、中央値での除外が効かずに最安になった
                          r"別売棚|雨と[いゐ]|雨どい|シャッターケース|棚[A-Z]セット|"
                          r"オプション\s")
# 単体では買えない構成。ガレージの「追加棟」「2連棟」、別型番と連結した「VGC-3062H+1962H」など
EXCLUDE_SET = re.compile(r"追加棟|増設棟|単品購入不可|同時注文のみ|同時購入のみ|"
                         r"[2-9二三四]連棟|連棟|2棟目|二棟目")
# 個人が買えない出品
EXCLUDE_BUYER = re.compile(r"法人限定|法人様限定|法人様のみ|法人のみ|法人専用|個人宅不可|個人宅配送不可|個人宅への配送不可")
INSTALL = re.compile(r"組み?立て?込|組み?立て?付|組み?立て?設置込|組み?立て?工事込|施工込|"
                     r"工事込|工事費込|設置込|設置費込|標準組み?立て?費込|組み?立て?費込|取付込|据付込|"
                     r"工事付|施工付")
INSTALL_OPTION = re.compile(r"追加(金額|料金|費用)で|別途(組み?立て?|工事|施工)|組み?立て?別|"
                            r"組み?立て?なし|組み?立て?無し|本体のみ")
LIMITED = re.compile(r"(関東|東海|関西|近畿|中部|九州|東北|北海道|中国|四国|北陸|首都圏|"
                     r"[都道府県])[^】\]）)]{0,12}限定|限定(配送|販売|地域)|地域限定|配送エリア限定|"
                     # 「※東海地区(岐阜県・愛知県・三重県…」のように、限定の字が切れて地域だけ書かれる形
                     r"(関東|東海|関西|近畿|中部|九州|東北|北海道|中国|四国|北陸)(地区|地方|エリア)[(（]|"
                     r"[(（]一部地域を除く|のみの?(販売|配送|お届け)")
# 「限定」の字があっても地域の話ではないもの
_NOT_AREA = re.compile(r"数量限定|期間限定|台数限定|限定カラー|限定色|WEB限定|ネット限定|当店限定|"
                       r"特典限定|先着限定|ポイント[^ ]{0,8}限定|限定特典|限定価格|限定セール")


def norm(s):
    """全角→半角、ダッシュをハイフンに、空白を1つに"""
    s = unicodedata.normalize("NFKC", s or "")
    s = _DASH.sub("-", s)
    return re.sub(r"\s+", " ", s)


def aliases(code):
    """販売店がその型番を書くときの別の書き方。寸法が同じものに限る（2026-12-07）

    ・エルモシャッター：公式の型番は LOD-1811H（F・D）。店は床タイプ／土間タイプを付けて
      LOD-1811HF／LOD-1811HD と書く。外形寸法は同じ（サイトの codeNote 参照）
    ・ブラックエルモシャッター：公式は LOD-1811H（F・D）-BK。店は LOD-1811-BK-HD と書く
    ・ペインタ：サイトの型番は PY-155B。店は全面棚(F)／たて置き(T)を付けて PY-155BF／PY-155BT と書く
    """
    c = norm(code).upper()
    out = [c]
    m = re.fullmatch(r"LOD-(\d{4})H", c)
    if m:
        out += [c + "D", c + "F"]
    m = re.fullmatch(r"LOD-(\d{4})H-BK", c)
    if m:
        n = m.group(1)
        out += ["LOD-%sHD-BK" % n, "LOD-%sHF-BK" % n, "LOD-%s-BK-HD" % n,
                "LOD-%s-BK-HF" % n, "LOD-%s-BK-H" % n]
    if re.fullmatch(r"PY-\d{3}[AB]", c):
        out += [c + "F", c + "T"]
    return out


def query_for(brand, code):
    """APIに投げる検索語。「+」はそのまま投げると0件になる（2026-12-07、ラヴィージュの連結型）"""
    c = norm(code).upper()
    m = re.fullmatch(r"LOD-(\d{4})H(-BK)?", c)
    if m:                                   # 店の書き方が割れるので、末尾を落として広く取る
        c = "LOD-%s%s" % (m.group(1), m.group(2) or "")
    elif re.fullmatch(r"PY-\d{3}[AB]", c):
        c = c[:-1]
    return ("%s %s" % (brand, c.replace("+", " "))).strip()


def code_patterns(code):
    alts = set()
    for c in aliases(code):
        alts.add(c)
        if "-" in c:
            alts.add(c.replace("-", ""))
    # 前後に英数字が続かないこと。加えて「+」でつながっていないこと
    # （VGC-3062H+1962H は別の構成。サイトでも別の型番として持っている）
    return [re.compile(r"(?<![A-Z0-9+])(?<!\+ )" + re.escape(a) + r"(?![A-Z0-9+])(?! ?\+)")
            for a in alts]


def has_code(code, title):
    t = norm(title).upper()
    return any(p.search(t) for p in code_patterns(code))


def classify(code, title):
    """(一致するか, 理由, 組立込みか, 地域限定か) を返す"""
    t = norm(title)
    if not has_code(code, t):
        return False, "型番が一致しない", False, False
    # 豪雪型の型番（VGCU）はそれ自体が豪雪型なので外さない。
    # 「一般型・多雪型」のように両方に使える出品も外さない（como lite の小さい型番がこの形）
    if (EXCLUDE_TYPE.search(t) and not norm(code).upper().startswith("VGCU-")
            and "一般" not in t):
        return False, "多雪型・豪雪型", False, False
    if EXCLUDE_USED.search(t):
        return False, "中古・展示品", False, False
    if EXCLUDE_PART.search(t) or re.search(re.escape(norm(code).upper()) + r" ?専用", t.upper()):
        return False, "部品・オプション", False, False
    if EXCLUDE_SET.search(t):
        return False, "追加棟・連棟・連結（単体の構成ではない）", False, False
    if EXCLUDE_BUYER.search(t):
        return False, "法人限定など個人が買えない", False, False
    if EXCLUDE_COND.search(t):
        return False, "工事が条件の価格", False, False
    install = bool(INSTALL.search(t)) and not INSTALL_OPTION.search(t)
    limited = bool(LIMITED.search(t)) or ("限定" in _NOT_AREA.sub("", t))
    return True, "", install, limited


def drop_outliers(items, key="price", floor_ratio=0.4):
    """同じ型番の出品のうち、中央値の floor_ratio 倍を下回るものを外す（部品の取りこぼし対策）"""
    if len(items) < 3:
        return items, []
    ps = sorted(i[key] for i in items)
    med = ps[len(ps) // 2]
    keep = [i for i in items if i[key] >= med * floor_ratio]
    gone = [i for i in items if i[key] < med * floor_ratio]
    return keep, gone


# ── 自己テスト（2026-12-07 に楽天で実際に見た商品名から作った） ──
CASES = [
    ("FS-2214S", "《見積歓迎》【無料★特典付】フォルタ 中型物置 FS-2214S スタンダード 一般型 "
                 "幅2210×奥行1370×高さ2085 イナバ物置 稲葉製作所 FORTA 物置 屋外", True, False, False),
    ("FS-2214S", "【関東限定販売】物置・屋外 おしゃれ 物置き 大型 小型 小屋：イナバ物置フォルタ "
                 "FS-2214S：スタンダード（一般型）[G-1923]【smtb_s】", True, False, True),
    ("FS-2214S", "【関東限定販売】イナバ物置フォルタ FS-2214SF：スタンダード フランネルグレー[G-3708]",
     False, False, False),
    ("FS-2214S", "《見積歓迎》【無料★特典付】フォルタ 中型物置 FS-2214S スタンダード 豪雪型 "
                 "幅2210×奥行1370×高さ2085 イナバ物置", False, False, False),
    ("FS-2214S", "イナバ物置 FS／フォルタ FS-2214S PS スタンダード 一般型『物置 屋外 大型』"
                 "【関東・東海地方限定配送】【追加金額で取付工事可能】 PS（プラチナシルバー）",
     True, False, True),
    ("FS-2214S", "【無料★特典対象】 イナバ物置 フォルタ FS-2214S スタンダード 一般型 "
                 "間口2210×奥行1370×高さ2085mm 稲葉製作所", True, False, False),
    ("FS-2214S", "【組立設置工事込】イナバ物置 フォルタ ＦＳ－２２１４Ｓ 一般型", True, True, False),
    ("FS-2214S", "イナバ物置 FS2214S フォルタ 一般型 組立て込み", True, True, False),
    ("ND-2215", "タクボ物置 Mr.ストックマンダンディ ND-S2215 多雪型", False, False, False),
    ("ND-2215", "タクボ物置 ND-2215Y 長もの収納タイプ", False, False, False),
    ("ND-2215", "タクボ物置 Mr.ストックマン ダンディ ND-2215 一般型 標準屋根 送料無料", True, False, False),
    ("ND-2215", "【中古】タクボ物置 ND-2215", False, False, False),
    ("ND-2215", "タクボ ND-2215 用 棚板 2枚セット", False, False, False),
    # 2026-12-07 に Yahoo!で実際に返ってきた商品名
    ("FS-2214S", "【設置工事条件付き】イナバ物置 フォルタ FS-2214S スタンダード 一般型 ※東海地区限定",
     False, False, False),
    ("FS-2214S", "イナバ物置 フォルタ 中型物置 FS-2214S スタンダード 一般型※東海地区(岐阜県・愛知県・三重県(一部地域を除く",
     True, False, True),
    ("FS-2214S", "●u.イナバ物置/稲葉製作所【FS-2214S】CG チャコールグレー 中型物置 FS フォルタ 一般型 注2週",
     True, False, False),
    ("FS-2214S", "●u.イナバ物置/稲葉製作所【FS-2214S】EB エボニーブラウン FS フォルタ 中型物置 多雪型 基礎ブロック別",
     False, False, False),
    ("FS-2214S", "イナバ 物置 フォルタ FS-2214S CG FS-2214S-CG-GJA631", True, False, False),
    ("FS-2214S", "【関東エリア限定】イナバ物置フォルタ FS-2214S：スタンダード（一般型）[G-1923]", True, False, True),
    # 2026-12-07 の100型番の試しで見つかったもの
    ("FM-1422HD", "イナバ物置 バイク保管庫 オプション FM-1422HD専用 別売棚Dセット 『バイクガレージ』",
     False, False, False),
    ("FM-1422HD", "イナバ物置 バイク保管庫 オプション FM-1422HD専用 雨とい　標準基礎 『バイクガレージ』",
     False, False, False),
    ("FM-1422HD", "イナバ物置　バイク保管庫　FM-1422HD　土間タイプ　ハイルーフ　一般型　"
                  "(大型商品にて発送不可のため、近畿圏のみの販売商品です。）", True, False, True),
    ("FM-1422HD", "【無料★特典対象】 バイクガレージ バイク保管庫 FM-1422HD ハイルーフ 一般型 土間タイプ "
                  "間口1370×奥行2210×高さ2385mm イナバ物置", True, False, False),
    ("VGC-3062H", "車庫 ガレージ シャッター ヨドコウ ヨドガレージ ラヴィージュ3 VGC-3062H 追加棟(単品購入不可) "
                  "一般型 背高Hタイプ 【受注生産品】", False, False, False),
    ("VGC-3062H", "【配送ご相談下さい】 ヨドガレージ ラヴィージュ3 背高Hタイプ 一般型 VGC-3062H+1962H 3色",
     False, False, False),
    ("VGC-3062H", "ヨドコウ　ヨドガレージ　VGC-3062H+VKC-2862H　標準+オープンスペース型　背高Hタイプ【一般型】",
     False, False, False),
    ("VGC-3062H", "車庫 ガレージ シャッター ヨドコウ ヨドガレージ ラヴィージュ3 2連棟 VGC-3062H 一般型 背高Hタイプ",
     False, False, False),
    ("VGC-3062H", "エクシーズYahoo!店 ヨドガレージ　ラヴィージュ　VGC-3062H　（背高Hタイプ/一般型/基本棟）",
     True, False, False),
    ("VGC-3059H+1959H", "ヨドコウ　ヨドガレージ　VGC-3059H+1959H　標準+ユーティリティスペース　背高Hタイプ【一般型】",
     True, False, False),
    ("FM-2635HD", "【工事付】　イナバ　バイク保管庫　FM-2635HD　土間タイプ　ハイルーフ　一般型※東海地区"
                  "(岐阜県・愛知県・三重県(一部地域を除く))限定販売※", True, True, True),
    ("FM-2635HD", "※工事限定商品　イナバ　バイク保管庫　FM-2635HD　ハイルーフ　土間タイプ　一般型※東海地区",
     False, False, False),
    ("FM-2635HD", "イナバ物置　バイク保管庫　FM-2635HD　土間タイプ　ハイルーフ　一般型　岐阜県・愛知県・三重県　"
                  "（※一部地域を除く）限定　", True, False, True),
    ("FM-2635HD", "『法人限定』 イナバ物置 『※九州限定※ FM-2635HD』 一般型 バイク保管庫 土間タイプ ハイルーフ",
     False, False, False),
    ("FM-2635HD", "バイクガレージ イナバ FM-2635HD 土間タイプ 一般型 ハイルーフ 標準組立付 バイク保管庫 物置 後付け "
                  "人気 おしゃれ リフォーム 工事費込み", True, True, False),
    ("VGC-3062H", "ガレージ ヨドガレージ・ラヴィージュ3 VGC-3062H（背高・一般型）（受注生産品）(G-3524)シャッター 車庫 "
                  "（北海道・沖縄県・離島・一部地域発送不可）", True, False, False),
    ("FS-2214S", "【数量限定】イナバ物置 フォルタ FS-2214S 一般型", True, False, False),
    ("FS-1509S", "※法人専用品※イナバ 物置 フォルタ FS-1509S 一般.多雪.豪雪型 CG チャコールグレー GJA421 1台", False, False, False),
    ("WG-D3658MP", "●u. イナバ物置/稲葉製作所【WG-D3658MP】WG イナバガレージ タフレージ オーバースライド 1台収納タイプ 多雪型 注2週", False, False, False),
    ("ND-1808", "【製品保証5年】タクボ物置 Mr.ストックマン ダンディ ND-1808 一般型・多雪型兼用 標準屋根 棚なしタイプ", True, False, False),
    # 2026-12-07 全型番を取って、価格が0件だったシリーズから
    ("LOD-1811H", "ヨド物置　エルモシャッター　土間タイプ　バイク保管庫　LOD-1811HD　一般型　※東海地区　岐阜県・愛知県・三重県　限定販売(一部地域を除く)",
     True, False, True),
    ("LOD-1815H", "【無料★特典対象】 ヨド物置 エルモシャッター LOD-1815HD 一般型 土間タイプ", True, False, False),
    ("LOD-1811H-BK", "ノベルティプレゼント! ヨド BLACK エルモシャッター　土間タイプ　LOD-1811-BK-HD（基本棟/一般型）　"
                     "※東海地区（岐阜・愛知・三重　限定販売(一部地域を除く)", True, False, True),
    ("LOD-1811H-BK", "ヨド物置 BLACK エルモシャッター（ブラック） LOD-1811-BK-HD（追加棟/土間タイプ/一般型）[G-3907]",
     False, False, False),
    ("LOD-1811H", "ヨド BLACK エルモシャッター 土間タイプ LOD-1811-BK-HD（基本棟/一般型）", False, False, False),
    ("PY-155B", "【12月限定★特別価格】P-155BF グランプレステージ ジャンプ ペインタ 間口148.8cm 奥行53cm 高さ160cm 全面棚タイプ",
     False, False, False),
    ("PY-155A", "●u.タクボ物置 【PY-155AF】UVインクジェット塗装物置 ペインタ 小型物置(収納庫) 全面棚タイプ 本体色:アイボリーブラック 受注生産",
     True, False, False),
    ("SML-1313HGM", "《見積歓迎》アクティブスペース コモ・ライト SML-1313HGM ハイルーフ Type GM 一般型・多雪型 幅1320×奥行1320×高さ2100 イナバ物置",
     True, False, False),
    ("VGCU-2652", "《見積歓迎》ヨドガレージ ラヴィージュ3 VGCU-2652 シャッタータイプ 標準高タイプ 基本棟 豪雪型 間口2652×奥行5220×高さ2349 ヨドコウ",
     True, False, False),
    ("VGCU-2652", "《見積歓迎》ヨドガレージ ラヴィージュ3 VGCU-2652 シャッタータイプ 標準高タイプ 追加棟 豪雪型", False, False, False),
    ("VGC-2655+1955", "ヨドコウ　ヨドガレージ　VGC-2655+1955　標準+ユーティリティスペース　標準高タイプ【一般型】", True, False, False),
]

QUERY_CASES = [
    ("ヨドコウ", "VGC-2655+1955", "ヨドコウ VGC-2655 1955"),
    ("ヨドコウ", "LOD-1811H", "ヨドコウ LOD-1811"),
    ("ヨドコウ", "LOD-1811H-BK", "ヨドコウ LOD-1811-BK"),
    ("タクボ", "PY-155B", "タクボ PY-155"),
    ("イナバ", "FS-2214S", "イナバ FS-2214S"),
]


def _test():
    bad = 0
    for code, title, ok, inst, lim in CASES:
        got_ok, why, got_inst, got_lim = classify(code, title)
        if (got_ok, got_inst, got_lim) != (ok, inst, lim):
            bad += 1
            print("[ずれ] %s | 期待 一致=%s 組立=%s 限定=%s／結果 一致=%s 組立=%s 限定=%s（%s）\n       %s"
                  % (code, ok, inst, lim, got_ok, got_inst, got_lim, why, title[:70]))
    for b, c, want in QUERY_CASES:
        if query_for(b, c) != want:
            bad += 1
            print("[ずれ] 検索語 %s → %s（期待 %s）" % (c, query_for(b, c), want))
    items = [{"price": p} for p in (152500, 149160, 3980, 160820, 171490)]
    keep, gone = drop_outliers(items)
    if [g["price"] for g in gone] != [3980]:
        bad += 1
        print("[ずれ] 外れ値の除外:", gone)
    print("[型番の照合] %d 件中 %d 件ずれ" % (len(CASES) + len(QUERY_CASES) + 1, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    if "--test" in sys.argv:
        sys.exit(_test())
    print(__doc__)
