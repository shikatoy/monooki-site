#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""いま置いてある物置のメーカーと型番を調べるツール（products/identify.html）。2026-12-29

「ヨドコウ 物置 型番 調べ方」「タクボ 物置 型番 どこ」「イナバ物置 型番 調べ方」で表示が出ている（Search Console）。
調べ方は3つ。①型番を打つ ②見た目で絞る ③測った寸法を、いま売られている型番と照合する。

出典は公式の資料だけ。資料で言えないところは「絞れません」と書く。
  ヨドコウ：ヨド物置 機種分類表／ヨドガレージ 機種一覧表（2026年7月作成）、エルモの組立説明書
  タクボ　：鍵（錠）の見分表、組立説明書
  イナバ　：フォルタの組立説明書、取扱説明書、公式サイトの沿革
  メーカーの表示の位置：ベターリビング「物置、ガレージのメーカー名がわからない場合」（2016年2月2日付）
タクボの品番の位置（物置＝前面パネルの裏、収納庫＝側壁）は運営者 yuta の情報（2026-12-29）。公式資料には見当たらない。
旧機種の寸法は3社とも公開していないので、寸法での照合は「いま売られている型番」だけ。
"""
import importlib.util, io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import _old_models as OLDM  # noqa: E402


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


C = _load("c", os.path.join(HERE, "_common_page.py"))
PS = _load("ps", os.path.join(HERE, "build-product-sizes.py"))
OUT = os.path.join(ROOT, "products", "identify.html")

S_YM = {"n": "ヨドコウ「ヨド物置 機種分類表」（2026年7月作成）", "u": OLDM.YODO_M[1]}
S_YG = {"n": "ヨドコウ「ヨドガレージ 機種一覧表」（2026年7月作成）", "u": OLDM.YODO_G[1]}
S_TK = {"n": "タクボ「鍵（錠）の見分表」", "u": "https://www.e-ty.co.jp/assets/img/qa/key.pdf"}
S_IH = {"n": "イナバ（稲葉製作所）公式サイトの沿革", "u": "https://www.inaba-ss.co.jp/company/rekishi/"}
S_BL = {"n": "ベターリビング「物置、ガレージのメーカー名がわからない場合」（2016年2月2日付）",
        "u": "https://www.cbl.or.jp/cs/pdf/qa_unit.pdf"}
SRC = {"ym": S_YM, "yg": S_YG, "tk": S_TK, "ih": S_IH, "bl": S_BL}

# いまの型がいつからのものか（公式の資料で年が分かるものだけ）。買った年がこれより前なら照合から外す
START = {"i-fs": 2021, "i-smx": 2026, "i-sml": 2026, "i-mjx": 2005, "i-bjx": 2001, "i-fxn": 2006, "i-grn": 2009,
         "i-dr": 2020, "i-dm": 2023, "i-wgd": 2023, "i-wgs": 2023,
         "y-lmd": 2014, "y-lmdb": 2026, "y-ese": 2022, "y-eseb": 2022, "y-vgc": 2018}

YP = "ヨドコウは、部品を廃番後およそ10年を基本に保有していると書いています。注文は販売店へ、商品名・機種名・サイズを伝えます。"
# ---- 絞り込んだ先。m=メーカー n=機種名 p=型番の頭文字 t=販売期間 w=決め手 k=部品と鍵 now=いまのシリーズ s=出典 ----
RES = {
    "ESA": dict(m="ヨドコウ", n="エスモ", p="ESA", t="2001年2月〜2005年1月", w="屋根に換気栓がある", k=YP, now=["y-ese", "y-eseb"], s="ym"),
    "ESB": dict(m="ヨドコウ", n="エスモ", p="ESB", t="2005年2月〜2007年5月", w="屋根に換気栓がなく、取手の「YODOKO」の文字が鍵穴より上にあって、鍵穴の横に切欠きがある", k=YP, now=["y-ese", "y-eseb"], s="ym"),
    "ESC": dict(m="ヨドコウ", n="エスモ", p="ESC", t="2007年6月〜2012年1月", w="屋根に換気栓がなく、取手の形に左右の差がない", k=YP, now=["y-ese", "y-eseb"], s="ym"),
    "ESD": dict(m="ヨドコウ", n="エスモ", p="ESD", t="2012年2月〜2016年6月", w="屋根の角が半円のデザインで、取手・手掛けが大きく細長い", k=YP, now=["y-ese", "y-eseb"], s="ym"),
    "ESE": dict(m="ヨドコウ", n="エスモ", p="ESE", t="2016年7月〜2022年1月", w="屋根の角が半円のデザインで、取手が楕円形", k=YP + "2022年2月より後に買ったものなら、いまのエスモ（ESF）のことがあります。ESF の見分け方は資料に載っていません。", now=["y-ese", "y-eseb"], s="ym", cur="y-ese"),
    "LMA": dict(m="ヨドコウ", n="エルモ", p="LMA", t="2002年7月〜2005年5月", w="扉の下にレールがあり、扉を閉めると自動で仮ロックがかかる（ラッチ付き）", k=YP, now=["y-lmd", "y-lmdb"], s="ym"),
    "LMB": dict(m="ヨドコウ", n="エルモ", p="LMB", t="2005年6月〜2007年1月", w="扉の下にレールがあり、自動の仮ロックはない", k=YP, now=["y-lmd", "y-lmdb"], s="ym"),
    "LMC": dict(m="ヨドコウ", n="エルモ", p="LMC", t="2007年2月〜2014年6月", w="扉の下にレールがなく、2014年6月までに売られた型", k=YP, now=["y-lmd", "y-lmdb"], s="ym"),
    "LMD": dict(m="ヨドコウ", n="エルモ", p="LMD", t="2014年7月〜（いまも販売中）", w="扉の下にレールがなく、2014年7月からの型", k=YP, now=["y-lmd", "y-lmdb"], s="ym", cur="y-lmd"),
    "YM": dict(m="ヨドコウ", n="ヨド物置あぜくら／あぜくらN", p="YM", t="あぜくら 1985年11月〜1995年2月、あぜくらN 1987年〜1996年", w="あぜくら模様の凹凸があり、屋根まわりの色がローズ・モスグリーン・ブルーグレーのどれか", k=YP, now=[], s="ym"),
    "YMZ": dict(m="ヨドコウ", n="ヨド物置あぜくらZ／あぜくらNZ", p="YMZ", t="あぜくらZ 1995年2月〜1999年2月、あぜくらNZ 1996年〜2001年", w="あぜくら模様の凹凸があり、屋根まわりの色がディープグリーンかトラッドグレー（扉は壁の内側を動く）", k=YP, now=[], s="ym"),
    "YMZR": dict(m="ヨドコウ", n="ヨド物置あぜくらZR", p="YMZR", t="1999年2月〜2002年7月", w="あぜくら模様の凹凸があり、扉が壁の外側を動く（外扉式）", k=YP, now=[], s="ym"),
    "YMDm": dict(m="ヨドコウ", n="ヨド物置21ミニ（断熱仕様）", p="YMD", t="1988年〜1998年", w="断熱材入りの引き違い戸で、屋根まわりの色がココナッツブラウン", k=YP, now=[], alt="d", s="ym"),
    "YMEM": dict(m="ヨドコウ", n="エポミニ（断熱仕様）", p="YMEM", t="1998年〜2021年", w="断熱材入りの引き違い戸で、屋根まわりの色がダークブラウン", k=YP, now=[], alt="d", s="ym"),
    "YMD": dict(m="ヨドコウ", n="ヨド蔵（断熱仕様）", p="YMD", t="1982年〜2004年", w="断熱材入りの片引き戸で、屋根まわりの色がモスグリーン", k=YP, now=[], alt="d", s="ym"),
    "YMDX": dict(m="ヨドコウ", n="ヨド蔵H（断熱仕様）", p="YMDX", t="1998年〜2004年", w="断熱材入りの片引き戸で、屋根まわりの色がダークブラウン", k=YP, now=[], alt="d", s="ym"),
    "DZ": dict(m="ヨドコウ", n="ヨド蔵MD（断熱仕様）", p="DZA または DZB", t="DZA 2004年〜2005年、DZB 2005年〜2024年", w="断熱材入りの片引き戸で、屋根まわりの色がチタニウムシルバー。DZB では扉のラッチ機構が廃止され、跳ね返り防止機能が付いている", k=YP, now=[], alt="d", s="ym"),
    "YMDH": dict(m="ヨドコウ", n="ヨド物置21D（断熱仕様。1997年まではヨド物置21）", p="YMDH", t="1987年〜2004年", w="断熱材入りの引き分け戸で、屋根まわりが角ばっていて、色がココナッツブラウン", k=YP, now=[], alt="d", s="ym"),
    "YMHG": dict(m="ヨドコウ", n="ヨド物置21HG（断熱仕様）", p="YMHG", t="1991年〜2004年", w="断熱材入りの引き分け戸で、屋根まわりが丸みを帯びていて、色がメタリックブラウン（上下のレールはステンレス製）", k=YP, now=[], alt="d", s="ym"),
    "VGA": dict(m="ヨドコウ", n="ヨドガレージ ラヴィージュ", p="VGA", t="2002年8月〜2010年6月", w="錠が手掛けの上になく、ダブルロック錠", k=YP, now=["y-vgc"], s="yg"),
    "VGB": dict(m="ヨドコウ", n="ヨドガレージ ラヴィージュ", p="VGB・VXB・VSB", t="2010年7月〜2018年9月", w="錠が手掛けの上になく、ダブルロック錠でもない", k=YP, now=["y-vgc"], s="yg"),
    "VGC": dict(m="ヨドコウ", n="ヨドガレージ ラヴィージュⅢ", p="VGC・VXC・VSC", t="2018年10月〜（いまも販売中）", w="錠が手掛けの上にある", k=YP, now=["y-vgc"], s="yg", cur="y-vgc"),
    "H1": dict(m="タクボ", n="TY-D型（BL後）、TY-F型", p="TY", t="", w="丸い錠で、鍵の番号が数字3桁（001〜500）", k="錠・鍵は廃番のため対応できない、とタクボの見分表に書かれています。", now=[], s="tk"),
    "H2": dict(m="タクボ", n="TY・TJ（RDC）型、TYA型、TJA型、TJB型、TJ-G型、TR型、TSR型、JS型", p="TY・TJ・TYA・TJA・TJB・TR・TSR・JS", t="", w="物置の扉に丸い錠だけが付いていて、鍵の番号が X または Y と数字4桁（2・3・4の組合せ）", k="錠・鍵は廃番のため対応できない、とタクボの見分表に書かれています。", now=[], s="tk"),
    "H3": dict(m="タクボ", n="TYX型、TYB型、TY-V型・TJ-V型（グレードアップ前）、TYK型、TS型", p="TYX・TYB・TY-V・TJ-V・TYK・TS", t="", w="小判形の引手の中に鍵穴がある", k="錠・鍵は在庫限りの対応（色はアルドブルーに限る）、とタクボの見分表に書かれています。", now=[], s="tk"),
    "H4": dict(m="タクボ", n="TY-V型・TJ-V型（グレードアップ後）、TYD、TYE、LSN型", p="TY-V・TJ-V・TYD・TYE・LSN", t="", w="縦に長い引手の中央に錠が付いている", k="鍵の番号は X か Y と数字3桁（201〜260）、または数字3桁（101〜200）です。ND型・TD型・TYR型などのサイド扉にも同じ錠が付いています。", now=["t-lsn"], s="tk"),
    "H5": dict(m="タクボ", n="TYR型、TJR型、TD型、JD型、旧ND型、NJ型、旧JN型", p="TYR・TJR・TD・JD・ND・NJ・JN", t="新ND型が2014年2月からなので、ND型ならそれより前のもの", w="横長の楕円形の錠で、内カバーが銀色、表示が「OPEN・LOCK」", k="スペアキーは対応できますが、錠本体の交換は廃番のため対応できない、とタクボの見分表に書かれています。", now=["t-nd", "t-jn"], s="tk"),
    "H6": dict(m="タクボ", n="新ND型（2014年2月〜）、新JN型", p="ND・JN", t="ND型は2014年2月〜", w="横長の楕円形の錠で、内カバーがパールゴールド、表示が「しまる・ひらく」", k="鍵の番号は X か Y と数字3桁（201〜290）です。", now=["t-nd", "t-jn"], s="tk", cur="t-nd"),
    "H7": dict(m="タクボ", n="LS型（ガーデニング物置）", p="LS", t="", w="ガーデニング物置で、丸い錠だけが付いている", k="鍵の番号は X か Y と数字4桁（2・3・4の組合せ）。錠本体の番号の指定には対応できない、とタクボの見分表に書かれています。", now=["t-lsn"], s="tk"),
    "H8": dict(m="タクボ", n="B型", p="B", t="", w="縦に長い握り手の取っ手で、鍵の番号が F と数字3桁（001〜200）", k="鍵の番号は F と数字3桁です。", now=["t-belos"], s="tk", cur="t-belos"),
    "S1": dict(m="タクボ", n="旧MB型、MB-R型、MB-C型（引き戸の収納庫）", p="MB・MB-R・MB-C", t="", w="小型の収納庫で、四角い台に丸い錠、鍵の番号が数字3桁", k="錠・鍵は廃番のため対応できない、とタクボの見分表に書かれています。", now=[], s="tk"),
    "S2": dict(m="タクボ", n="MB-R型、MB-C型、MB-W型、MB型、MBK型、MAB型（引き戸の収納庫）。MB型の大型も同じ番号の形です", p="MB・MB-R・MB-C・MB-W・MBK・MAB", t="", w="小型の収納庫の引き戸で、丸い錠、鍵の番号が X か Y と数字4桁（2・3・4の組合せ）", k="錠・鍵は在庫限りの対応（MB型の大型は廃番のため対応できない）、とタクボの見分表に書かれています。", now=[], s="tk"),
    "S4": dict(m="タクボ", n="旧MB型、MB-R型、MB-C型、MB-W型、MB型、MB-V型（開き戸の収納庫）", p="MB・MB-R・MB-C・MB-W・MB-V", t="", w="小型の収納庫の開き戸で、丸い錠、鍵の番号が数字3桁", k="錠・鍵は廃番のため対応できない、とタクボの見分表に書かれています。", now=[], s="tk"),
    "S5": dict(m="タクボ", n="MB-V型、MB2型（引き戸の収納庫）", p="MB-V・MB2", t="", w="小型の収納庫で、楕円形の台に丸い錠が付いている", k="錠・鍵は在庫限りの対応で、3桁の番号の鍵は廃番のため対応できない、とタクボの見分表に書かれています。", now=[], s="tk"),
    "S6a": dict(m="タクボ", n="MBR型、GV型、JB型、旧M型（収納庫）", p="MBR・GV・JB・M", t="新M型が2013年12月からなので、M型ならそれより前のもの", w="小型の収納庫で、縦長の錠（2ロック錠）の内カバーが銀色", k="鍵の番号は X か Y と数字3桁（201〜260）です。", now=[], s="tk"),
    "S6b": dict(m="タクボ", n="TCM型（収納庫）", p="TCM", t="", w="小型の収納庫で、縦長の錠（2ロック錠）の内カバーがこげ茶の樹脂", k="鍵の番号は X か Y と数字3桁（201〜260）です。", now=[], s="tk"),
    "S6c": dict(m="タクボ", n="新M型（2013年12月〜）、GP型（2016年2月〜）", p="M・GP", t="M型は2013年12月〜、GP型は2016年2月〜", w="小型の収納庫で、縦長の錠（2ロック錠）の内カバーがパールゴールド", k="鍵の番号は X か Y と数字3桁（201〜260）です。", now=["t-gp"], s="tk", cur="t-gp"),
    "S7": dict(m="タクボ", n="HM型（開き戸の収納庫）", p="HM", t="", w="小型の収納庫の開き戸で、丸い錠、鍵の番号が X か Y と数字4桁（2・3・4の組合せ）", k="錠本体の番号の指定には対応できない、とタクボの見分表に書かれています。", now=[], s="tk"),
    "I-FS": dict(m="イナバ", n="フォルタ", p="FS など", t="2021年5月〜（いまも販売中）", w="引き戸の中型・大型で、2021年5月より後に買った", k="", now=["i-fs", "i-fb"], s="ih", cur="i-fs", guess=1),
    "I-NX": dict(m="イナバ", n="ネクスタ（NEXTA）", p="", t="2006年10月〜2021年5月（フォルタにモデルチェンジ）", w="引き戸の中型・大型で、2006年10月から2021年5月までに買った", k="", now=["i-fs", "i-fb"], s="ih", guess=1),
    "I-MJ": dict(m="イナバ", n="シンプリー", p="MJX など", t="2005年5月〜", w="引き戸の小型で、2005年5月より後に買った", k="", now=["i-mjx"], s="ih", cur="i-mjx", guess=1),
    "I-BJ": dict(m="イナバ", n="アイビーストッカー", p="BJX など", t="2001年7月〜", w="手前に開くドアの小型で、2001年7月より後に買った", k="", now=["i-bjx"], s="ih", cur="i-bjx", guess=1),
    "I-FF": dict(m="イナバ", n="ドマール", p="FF など", t="1985年2月〜", w="シャッター式の物置", k="", now=["i-ff"], s="ih", cur="i-ff", guess=1),
    "I-NY": dict(m="イナバ", n="ナイソー、ナイソーシスター、ネクスタプラス、フォルタプラスのどれか", p="SMK・SMX・KMW・FP など", t="ナイソー 1981年5月〜（SMK型は2026年8月まで、SMX型は2026年9月から）、ネクスタプラス 2013年5月〜", w="鋼板の内側に内装の板が張られている、または断熱材が入っている", k="", now=["i-smx", "i-kmw", "i-fp"], s="ih", guess=1),
}
IK = ("イナバは旧機種の見分け表を公開していないので、これは沿革の発売年からの候補です。機種シールか、壁の内側の説明書ケースで確かめてください。"
      "部品は、生産中止後10年まで供給すると取扱説明書に書かれています。")
for k_, v_ in RES.items():
    if v_["m"] == "イナバ":
        v_["k"] = IK

# ---- 質問。o=[見出し, 補足, 行き先（n:質問 / r:結果,結果 / x:行き止まり）, 絵] ----
Q = {
    "root": dict(q="メーカーのシールやロゴは見えますか？", h="正面の右上か左上、扉と屋根のあいだを見てください。鍵に刻まれている文字でも分かります。", o=[
        ["INABA", "正面右上のシール。ガレージは INB の表示もあります", "n:i0", ""],
        ["YODOKO／ヨド物置", "物置は正面の上、ガレージは正面右上のシール", "n:y0", ""],
        ["TAKUBO／TY／Mr.Stockman", "正面右上のシール、正面左上の浮き出し文字、鍵の頭の文字", "n:t0", ""],
        ["ほかの名前", "DAIKEN、ビニトップ物置 など", "x:other", ""],
        ["何も見えない・読めない", "", "n:n0", ""]]),
    "n0": dict(q="ほかに手がかりはありますか？", h="", o=[
        ["鍵の頭に「TY」か「TAKUBO」とある", "タクボの鍵です", "n:t0", ""],
        ["壁や扉に、丸太を積んだような横の凹凸がある", "ヨド物置の「あぜくら」に、この模様があります", "n:ya", ""],
        ["どれも当てはまらない", "", "x:dim", ""]]),
    # ヨドコウ
    "y0": dict(q="どんな形ですか？", h="ヨドコウの機種分類表の分け方です。", o=[
        ["壁と扉に横の凹凸がある", "丸太を積んだような、あぜくら模様", "n:ya", ""],
        ["内壁があり、断熱材が入っている", "外の壁と内側の壁の二重になっている", "n:yd", ""],
        ["奥行1m以下の小型の引き戸", "2001年以降に買った", "n:ys", ""],
        ["取っ手が縦の握り棒で、中型・大型", "2002年以降に買った", "n:yl", ""],
        ["車を入れるガレージ", "", "n:yg", ""],
        ["ドア（開き戸）・シャッター・屋根だけの場所付き・連棟", "", "x:yask", ""]]),
    "ys": dict(q="屋根の角はどんな形ですか？", h="", o=[
        ["角に換気栓（横すじの入った部品）がある", "", "r:ESA", ""],
        ["換気栓はなく、角ばっている", "", "n:ys2", ""],
        ["角が半円の丸いデザイン", "", "n:ys3", ""]]),
    "ys2": dict(q="扉の取手はどちらですか？", h="左右の扉の取手を見比べてください。", o=[
        ["「YODOKO」の文字が鍵穴の上にあり、鍵穴の横に切欠きがある", "", "r:ESB", ""],
        ["左右の取手が同じ形で、差がない", "", "r:ESC", ""],
        ["わからない", "", "r:ESB,ESC", ""]]),
    "ys3": dict(q="扉の取手はどちらですか？", h="", o=[
        ["取手・手掛けが大きく、細長い", "", "r:ESD", ""],
        ["楕円形の取手", "", "r:ESE", ""],
        ["わからない", "", "r:ESD,ESE", ""]]),
    "yl": dict(q="扉の下に、レールはありますか？", h="扉を開けて、床の手前側を見てください。", o=[
        ["レールがある", "", "n:yl2", ""],
        ["レールがない", "", "n:yl3", ""]]),
    "yl2": dict(q="扉を閉めると、自動で仮ロックがかかりますか？", h="", o=[
        ["かかる（ラッチ付き）", "", "r:LMA", ""],
        ["かからない", "", "r:LMB", ""],
        ["わからない・壊れている", "", "r:LMA,LMB", ""]]),
    "yl3": dict(q="買った時期か、扉の色は？", h="分かるほうで選んでください。", o=[
        ["2014年6月まで", "扉の色が青磁（セイジ）なら、こちら", "r:LMC", ""],
        ["2014年7月から", "扉の色がエバーグリーン、メタリックローズ、ダークウッド、ショコラウッドなら、こちら", "r:LMD", ""],
        ["わからない", "", "r:LMC,LMD", ""]]),
    "ya": dict(q="扉は、壁のどちら側を動きますか？", h="", o=[
        ["壁の外側を動く", "外扉式。引き分け戸か、2枚が連動する片引き戸", "r:YMZR", ""],
        ["壁の内側を動く・手前に開くドア", "", "n:ya2", ""],
        ["わからない", "", "r:YM,YMZ,YMZR", ""]]),
    "ya2": dict(q="屋根まわりの色は？", h="", o=[
        ["赤（ローズ）・黄緑がかった緑（モスグリーン）・青みのグレー（ブルーグレー）", "", "r:YM", ""],
        ["濃い緑（ディープグリーン）・グレー（トラッドグレー）", "", "r:YMZ", ""],
        ["木目・色あせて分からない", "", "r:YM,YMZ", ""]]),
    "yd": dict(q="扉の開き方は？", h="", o=[
        ["2枚の扉が左右に行き来する（引き違い戸）", "", "n:yd1", ""],
        ["1枚か、まとめて片側に動く（片引き戸）", "", "n:yd2", ""],
        ["まんなかから左右に開く（引き分け戸）", "", "n:yd3", ""]]),
    "yd1": dict(q="屋根まわりの色は？", h="", o=[
        ["明るい茶（ココナッツブラウン）", "", "r:YMDm", ""],
        ["濃い茶（ダークブラウン）", "", "r:YMEM", ""],
        ["わからない", "", "r:YMDm,YMEM", ""]]),
    "yd2": dict(q="屋根まわりの色は？", h="", o=[
        ["緑（モスグリーン）", "", "r:YMD", ""],
        ["濃い茶（ダークブラウン）", "", "r:YMDX", ""],
        ["銀・グレー（チタニウムシルバー）", "", "r:DZ", ""],
        ["わからない", "", "r:YMD,YMDX,DZ", ""]]),
    "yd3": dict(q="屋根まわりの形は？", h="", o=[
        ["角ばっている", "ココナッツブラウン", "r:YMDH", ""],
        ["丸みを帯びている", "メタリックブラウン", "r:YMHG", ""]]),
    "yg": dict(q="ラヴィージュですか？", h="ヨドコウの一覧表に見分け方が載っているのは、ラヴィージュの3世代です。", o=[
        ["ラヴィージュで、錠が手掛けの上にある", "", "r:VGC", ""],
        ["ラヴィージュで、錠は手掛けの上になく、ダブルロック錠", "", "r:VGA", ""],
        ["ラヴィージュで、錠は手掛けの上になく、ダブルロック錠でもない", "", "r:VGB", ""],
        ["ラヴィージュではない・わからない", "", "x:yg", ""]]),
    # タクボ
    "t0": dict(q="錠（鍵を差すところ）は、どんな形ですか？", h="タクボが公開している「鍵（錠）の見分表」の分け方です。絵は形のめやすです。", o=[
        ["横長の楕円に、丸いボタンが2つ", "中型・大型の物置", "n:t1", "h5"],
        ["縦に長い引手の中央に錠", "物置", "r:H4", "h4"],
        ["縦長の細い錠（2ロック錠）", "小型の収納庫", "n:t2", "s6"],
        ["小判形の引手の中に鍵穴", "物置", "r:H3", "h3"],
        ["縦に長い握り手の取っ手", "", "r:H8", "h8"],
        ["丸い錠だけ", "", "n:t3", "h2"],
        ["楕円形の台に丸い錠", "小型の収納庫", "r:S5", "s5"],
        ["シャッター・ガレージ", "", "x:tg", ""],
        ["わからない・見分けられない", "", "x:task", ""]]),
    "t1": dict(q="錠の内側のカバーは、何色ですか？", h="", o=[
        ["銀色で、「OPEN・LOCK」とある", "", "r:H5", ""],
        ["ゴールドで、「しまる・ひらく」とある", "", "r:H6", ""],
        ["わからない", "", "r:H5,H6", ""]]),
    "t2": dict(q="錠の内側のカバーは、何色ですか？", h="", o=[
        ["銀色", "", "r:S6a", ""],
        ["こげ茶の樹脂", "", "r:S6b", ""],
        ["ゴールド", "", "r:S6c", ""],
        ["わからない", "", "r:S6a,S6b,S6c", ""]]),
    "t3": dict(q="鍵の番号は？", h="鍵そのものか、錠の差込口の近くに刻まれています。", o=[
        ["数字だけの3桁", "", "n:t4", ""],
        ["X か Y と、数字4桁", "", "n:t5", ""],
        ["わからない", "", "x:task", ""]]),
    "t4": dict(q="扉の開き方と大きさは？", h="", o=[
        ["物置（人が入れる大きさ）", "", "r:H1", ""],
        ["小型の収納庫の引き戸", "", "r:S1", ""],
        ["小型の収納庫の開き戸", "", "r:S4", ""]]),
    "t5": dict(q="扉の開き方と大きさは？", h="", o=[
        ["物置（人が入れる大きさ）", "", "r:H2", ""],
        ["ガーデニング物置", "", "r:H7", ""],
        ["小型の収納庫の引き戸", "", "r:S2", ""],
        ["小型の収納庫の開き戸", "", "r:S7", ""]]),
    # イナバ
    "i0": dict(q="どんな形ですか？", h="イナバは旧機種の見分け表を公開していません。沿革に載っている発売年から、候補までを出します。", o=[
        ["引き戸の中型・大型", "人が中に入れる", "n:i1", ""],
        ["引き戸の小型", "", "n:i2", ""],
        ["手前に開くドアの小型", "", "n:i3", ""],
        ["シャッター式の物置", "", "r:I-FF", ""],
        ["内側にも板が張ってある・断熱材入り", "", "r:I-NY", ""],
        ["ガレージ・倉庫・バイク用", "", "x:ig", ""]]),
    "i1": dict(q="いつごろ買いましたか？", h="", o=[
        ["2021年6月より後", "", "r:I-FS", ""],
        ["2006年10月〜2021年5月ごろ", "", "r:I-NX", ""],
        ["2006年9月より前", "", "x:iold", ""],
        ["わからない", "", "r:I-NX,I-FS", ""]]),
    "i2": dict(q="いつごろ買いましたか？", h="", o=[
        ["2005年5月より後", "", "r:I-MJ", ""],
        ["それより前", "", "x:iold", ""],
        ["わからない", "", "r:I-MJ", ""]]),
    "i3": dict(q="いつごろ買いましたか？", h="", o=[
        ["2001年7月より後", "", "r:I-BJ", ""],
        ["それより前", "", "x:iold", ""],
        ["わからない", "", "r:I-BJ", ""]]),
}

# ---- 行き止まり。資料で言えないところは、言えないと書いて次の手を示す ----
X = {
    "other": ("3社以外のメーカーです", "「DAIKEN」は株式会社ダイケン、「ビニトップ物置」は KYテクノロジー株式会社の物置です（どちらも正面右上か、扉と屋根のあいだの表示）。型番は、それぞれのメーカーか、買った販売店に問い合わせることになります。当サイトの型番索引は、イナバ・ヨドコウ・タクボの3社だけです。", "bl"),
    "dim": ("見た目だけでは絞れません", "下の「寸法で照合する」で、いま売られている型番の中に同じ寸法のものがあるかを調べられます。買った販売店の控えや、物置の中に残っている説明書・保証書にも型番が書かれています。", ""),
    "yask": ("資料では絞れません。ヨドコウに写真で聞けます", "ヨドコウの機種分類表は、ドアタイプ・シャッタータイプ・オープンスペース付タイプ・連棟タイプを載せていません。写真を撮って問い合わせるよう案内しています。送るのは、全体の写真、錠・取手・戸車の写真、間口・奥行・高さの寸法です（公式のよくある質問）。", "ym"),
    "yg": ("一覧表の写真と見比べてください", "ヨドガレージは、エマージュ・セラージュ・YGK・YG・YGL・YGZ などの写真・色・販売期間が、ヨドコウの一覧表に載っています。型番の頭文字が読めるときは、上の入力欄に打つと機種名と販売期間を出します。", "yg"),
    "tg": ("ガレージは見分表の3・4枚目の後ろにあります", "タクボの見分表は、ガレージの型式も鍵穴の形と鍵の番号で分けています。鍵の番号が3桁か4桁か、鍵穴がくぼみのあるディンプル錠かを見て、見分表で確かめてください。シャッター式の物置（NDE・WS・WSB）は、この見分表に載っていません。", "tk"),
    "task": ("見分表の図と見比べてください", "タクボの「鍵（錠）の見分表」に、錠の図と鍵の番号の形が型式ごとに載っています。品番の表示は、物置なら前面パネルの裏側、小型の収納庫なら側壁にあります。それでも分からないときは、錠の写真と間口・奥行・高さを持って、販売店の物置担当者に聞くことになります。", "tk"),
    "ig": ("候補までは絞れません", "イナバのガレージは、2009年10月にスタンダードガレージからガレーディアへ、2020年2月にアルシア、2023年9月にタフレージが発売されています（公式サイトの沿革）。機種シールで確かめるか、下の「寸法で照合する」を使ってください。", "ih"),
    "iold": ("公式の資料では、機種まで絞れません", "その時期のイナバの物置について、見分け方の資料は公開されていません。物置の中に貼ってある説明書のケースか機種シールを探し、なければ鍵番号と間口・奥行・高さの寸法を控えて、買った販売店かイナバの営業所に問い合わせることになります。", "ih"),
}

# タクボの旧い型式（頭文字）→ 見分表の行。ガレージは G とだけ持つ
TKB = {}
for key, pres in (("H1", "TYF"), ("H2", "TYA TJA TJB TJG TR TSR JS"), ("H3", "TYX TYB TYK TS"), ("H4", "TYE"),
                  ("H5", "TYR TJR TD JD NJ"), ("H7", "LS"), ("S2", "MBK MAB"), ("S5", "MB2"), ("S6a", "MBR GV JB"),
                  ("S6b", "TCM"), ("S7", "HM")):
    for x in pres.split():
        TKB[x] = [key]
TKB.update({"TY": ["H1", "H2"], "TJ": ["H2"], "TYV": ["H3", "H4"], "TJV": ["H3", "H4"], "TYD": ["H1", "H4"],
            "MB": ["S1", "S2", "S4"], "MBR ": ["S1"], "MBC": ["S1", "S2", "S4"], "MBW": ["S2", "S4"], "MBV": ["S5", "S4"],
            "M": ["S6a", "S6c"]})
TKB.pop("MBR ", None)

ICON = {  # 形のめやす（自作の略図）
    "h5": '<rect x="6" y="20" width="52" height="24" rx="12"/><circle cx="20" cy="32" r="7"/><circle cx="44" cy="32" r="7"/>',
    "h4": '<rect x="24" y="4" width="16" height="56" rx="1"/><rect x="28" y="8" width="8" height="14"/><rect x="28" y="42" width="8" height="14"/><circle cx="32" cy="32" r="5"/>',
    "s6": '<rect x="25" y="6" width="14" height="52" rx="6"/><circle cx="32" cy="15" r="3.5"/><rect x="29" y="24" width="6" height="28" rx="3"/>',
    "h3": '<rect x="20" y="6" width="24" height="52" rx="12"/><path d="M32 10v18M32 36v18"/><circle cx="32" cy="32" r="4"/>',
    "h8": '<path d="M28 6h8l3 10v32l-3 10h-8l3-10V16z"/>',
    "h2": '<circle cx="32" cy="32" r="14"/><path d="M32 25v14"/>',
    "s5": '<rect x="19" y="10" width="26" height="44" rx="13"/><circle cx="32" cy="38" r="8"/><path d="M32 34v8"/>',
}

CSS = """
<style>
  /* AUTO_IDENTIFY_CSS（build-identify.py） */
  .idt { margin:34px 0 0; border:1px solid var(--line); }
  .idt-h { display:flex; align-items:baseline; gap:14px; padding:14px 18px; border-bottom:1px solid var(--line); background:#f4f4f4; }
  .idt-h h2 { margin:0; font-family:'Shippori Mincho B1',serif; font-weight:700; font-size:18px; line-height:1.6; }
  .idt-h span { font-family:'IBM Plex Mono',monospace; font-size:12px; color:var(--rust); }
  .idt-b { padding:18px; }
  .idt-b > p:first-child { margin-top:0; }
  .idt-b p { font-size:14px; line-height:2; margin:12px 0 0; }
  .idt input[type=text], .idt input[type=number], .idt select { width:100%; min-height:46px; padding:8px 10px; border:1px solid var(--line); background:#fff; color:var(--ink);
    font-family:'IBM Plex Mono',monospace; font-size:17px; border-radius:0; -webkit-appearance:none; appearance:none; }
  .idt select { font-family:inherit; font-size:15px; -webkit-appearance:auto; appearance:auto; }
  .idt input:focus-visible, .idt select:focus-visible, .idt button:focus-visible { outline:2px solid var(--rust); outline-offset:2px; }
  .idt label { display:block; font-size:13px; line-height:1.7; }
  .idt-f { display:grid; grid-template-columns:1fr 1fr; gap:14px; margin-top:14px; align-items:end; }
  .idt-f fieldset { grid-column:1/-1; border:0; margin:0; padding:0; display:flex; flex-wrap:wrap; gap:4px 20px; }
  .idt-f legend { font-size:13px; padding:0; }
  .idt-f fieldset label { display:inline-flex; align-items:center; gap:8px; min-height:32px; font-size:14px; }
  .idt-q { margin:0 !important; font-family:'Shippori Mincho B1',serif; font-weight:700; font-size:18px !important; line-height:1.7 !important; }
  .idt-o { display:grid; grid-template-columns:1fr; gap:8px; margin-top:14px; }
  .idt-o button { display:flex; align-items:center; gap:14px; width:100%; min-height:52px; padding:10px 14px; text-align:left; border:1px solid var(--line); background:#fff; color:var(--ink);
    font:inherit; font-size:15px; line-height:1.6; cursor:pointer; border-radius:0; }
  .idt-o button:hover { background:#f4f4f4; border-color:var(--ink); }
  .idt-o small { display:block; font-size:12px; color:var(--mute); line-height:1.6; }
  .idt-o svg { flex:none; width:44px; height:44px; fill:none; stroke:currentColor; stroke-width:2; }
  .idt-n { display:flex; gap:18px; margin-top:16px; }
  .idt-n button { border:0; background:none; padding:6px 0; min-height:32px; font:inherit; font-size:13px; color:var(--mute); text-decoration:underline; text-underline-offset:4px; cursor:pointer; }
  .idt-r { margin-top:16px; padding:16px 18px; border:1px solid var(--ink); background:#fff; }
  .idt-r + .idt-r { margin-top:10px; }
  .idt-r h3 { margin:2px 0 0; font-family:'Shippori Mincho B1',serif; font-weight:700; font-size:18px; line-height:1.6; }
  .idt-r .mk { margin:0; font-size:12px; line-height:1.6; color:var(--rust); }
  .idt-r dl { margin:12px 0 0; display:grid; grid-template-columns:7em 1fr; gap:6px 12px; font-size:14px; line-height:1.9; }
  .idt-r dt { color:var(--mute); font-size:13px; } .idt-r dd { margin:0; }
  .idt-r ul { margin:4px 0 0; padding-left:1.2em; font-size:14px; line-height:2; }
  .idt-r .src { font-size:12px; color:var(--mute); line-height:1.8; }
  .idt-lead { margin:16px 0 0 !important; font-size:14px; }
  .idt-go { display:inline-block; margin-top:12px; padding:9px 16px; min-height:44px; border:1px solid var(--ink); background:var(--ink); color:var(--paper); font:inherit; font-size:14px; cursor:pointer; border-radius:0; }
  .idt-go:hover { background:var(--paper); color:var(--ink); }
  .idt a { text-underline-offset:3px; }
  .idt ul.idt-l { list-style:none; margin:12px 0 0; padding:0; border-top:1px solid var(--line); }
  .idt-l li { display:grid; grid-template-columns:auto 1fr; gap:0 14px; padding:10px 2px; border-bottom:1px solid var(--linesoft); font-size:14px; line-height:1.8; }
  .idt-l b { font-family:'IBM Plex Mono',monospace; font-weight:500; font-size:15px; }
  .idt-l .dm, .idt-l .pr { grid-column:1/-1; font-size:13px; color:var(--mute); font-variant-numeric:tabular-nums; }
  .idt-ph { display:inline-block; }
  @media (min-width:720px){ .idt-o { grid-template-columns:1fr 1fr; } .idt-f { grid-template-columns:repeat(5,1fr); } .idt-b { padding:22px; } }
</style>
"""


def build():
    prods = [p for p in C.load_products() if p["sizes"]]
    prices, meta = PS.load_prices()
    body_dims = C.load_body()
    day = meta.get("fetched_at", "")
    slug = _load("cp", os.path.join(HERE, "build-code-pages.py")).slug
    have = set(os.listdir(os.path.join(ROOT, "code")))

    ser, rows = {}, []
    for p in prods:
        los = []
        for s in p["sizes"]:
            e = prices.get(s[0]) or {}
            v = [e[k]["min"] for k in ("body", "body_lim") if e.get(k)]
            lo = min(v) if v else 0
            if lo:
                los.append(lo)
            b = body_dims.get(s[0]) or (0, 0)
            f = slug(s[0]) + ".html"
            rows.append([s[0], p["id"], round(s[1]), round(s[2]), round(s[3]), round(b[0]), round(b[1]), lo, f[:-5] if f in have else ""])
        ser[p["id"]] = {"m": C.MAKER_JP[p["maker"]], "n": p["name"], "u": os.path.basename(p["page"]) if p["page"] else "",
                        "c": len(p["sizes"]), "lo": min(los) if los else 0, "y": START.get(p["id"], 0)}
    # 参照の書き間違いで行き止まりにならないよう、作る時点で確かめる
    for k, n in Q.items():
        for o in n["o"]:
            kind, to = o[2].split(":", 1)
            ok = {"n": lambda: to in Q, "x": lambda: to in X, "r": lambda: all(x in RES for x in to.split(","))}[kind]()
            assert ok, "行き先がありません: %s → %s" % (k, o[2])
            assert not o[3] or o[3] in ICON, o[3]
    for k, r in RES.items():
        assert all(x in ser for x in r["now"]) and r.get("cur", "") in ("",) + tuple(ser) and r["s"] in SRC, k
    assert all(x in RES for v in TKB.values() for x in v) and all(x in ser for x in START)

    old = [{"p": o[0], "m": C.MAKER_JP[o[1]], "n": o[2], "t": o[3], "now": o[4], "ids": list(o[5]), "s": o[6][0], "u": o[6][1]} for o in OLDM.OLD]
    data = json.dumps({"S": ser, "R": rows, "Q": Q, "E": RES, "X": X, "O": old, "T": TKB, "I": ICON, "C": SRC, "D": day,
                       "A": ["i-kmw", "i-fp", "i-smx", "i-sml"]}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    def tk_rows(keys):
        return "".join('<tr><td class="l">%s</td><td class="l">%s</td><td class="l">%s</td></tr>'
                       % (C.esc(RES[k]["w"]), C.esc(RES[k]["n"]), C.esc(RES[k]["k"].replace("、とタクボの見分表に書かれています", "")))
                       for k in keys)

    title = "物置のメーカー・型番の調べ方｜型番の場所、見た目、寸法から機種を調べるツール"
    h1 = "いま置いてある物置の、メーカーと型番を調べる"
    desc = ("家に置いてある物置のメーカーと型番を調べるツールです。イナバ・ヨドコウ・タクボの型番がどこに書いてあるか、"
            "錠や屋根の形での見分け方、測った寸法と%s型番の照合の3通りで調べられます。見分け方の出典は各社の公式資料です。" % format(len(rows), ","))
    url = C.SITE + "products/identify.html"
    body = """
    <div class="page-head">
      <p class="page-kicker">Identify — いまの物置を調べる</p>
      <h1 class="page-title"><span class="idt-ph">いま置いてある</span><span class="idt-ph">物置の、</span><span class="idt-ph">メーカーと型番を</span><span class="idt-ph">調べる</span></h1>
      <p class="page-lead">部品や鍵を頼むときも、買い替えのときも、まず必要なのがメーカーと型番です。<b>型番を探す、見た目で絞る、寸法で照合する</b>の順に試してください。</p>
    </div>

    <section class="idt" id="code">
      <div class="idt-h"><span>1</span><h2>型番の表示を探して、打ち込む</h2></div>
      <div class="idt-b">
        <table class="tbl"><thead><tr><th class="l">メーカー</th><th class="l">探すところ</th></tr></thead><tbody>
          <tr><td class="l">ヨドコウ</td><td class="l" style="white-space:normal">扉の裏側の「注意・警告ラベル」。組み立てた人が機種名を書き込む欄があります（エルモの組立説明書）</td></tr>
          <tr><td class="l">イナバ</td><td class="l" style="white-space:normal">本体に貼られた機種シール。壁の内側、高さ140cmくらいに貼る説明書のケース（フォルタの組立説明書）。取扱説明書に付いている保証書に、型式と鍵番号の欄があります</td></tr>
          <tr><td class="l">タクボ</td><td class="l" style="white-space:normal">物置は前面パネル（説明書では「前壁パネル」）の裏側、小型の収納庫は側壁。保証書にも「品番」の欄があります。見つからないときは、2 の錠の形で絞れます</td></tr>
        </tbody></table>
        <p style="margin-top:24px"><label for="id-q">型番（頭の英字だけでも調べられます）</label></p>
        <input id="id-q" type="text" inputmode="latin" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="例：LMC-2215／ESD／ND-2215">
        <div id="id-qr" aria-live="polite"></div>
      </div>
    </section>

    <section class="idt" id="look">
      <div class="idt-h"><span>2</span><h2>型番が見つからないとき：見た目で絞る</h2></div>
      <div class="idt-b"><div id="id-t" aria-live="polite"><p>この欄は JavaScript で動きます。動かないときは、下の表と<a href="yodoko-history.html">ヨド物置の型番の調べ方</a>を見てください。</p></div></div>
    </section>

    <section class="idt" id="size">
      <div class="idt-h"><span>3</span><h2>寸法で照合する</h2></div>
      <div class="idt-b">
        <p>測った寸法を、いま売られている3社の%(n)s型番と照合します。<b>旧機種の寸法は3社とも公開していない</b>ので、この照合で分かるのは、いまも売られている型番だけです。</p>
        <form id="id-f" class="idt-f">
          <fieldset><legend>どこを測りましたか</legend>
            <label><input type="radio" name="b" value="r" checked> 屋根の端から端まで</label>
            <label><input type="radio" name="b" value="b"> 本体（壁の外側）</label></fieldset>
          <label>間口 cm<input type="number" id="id-w" inputmode="decimal" step="0.1" min="30" max="1000"></label>
          <label>奥行 cm<input type="number" id="id-d" inputmode="decimal" step="0.1" min="30" max="1000"></label>
          <label>高さ cm<input type="number" id="id-h" inputmode="decimal" step="0.1" min="50" max="500"></label>
          <label>メーカー<select id="id-m"><option value="">わからない</option><option>イナバ</option><option>ヨドコウ</option><option>タクボ</option></select></label>
          <label>買った年<input type="number" id="id-y" inputmode="numeric" min="1970" max="2100" placeholder="例：2016"></label>
        </form>
        <p style="font-size:13px;color:var(--mute)">間口は扉のある面の幅、高さは下のブロックを除いた、いちばん高いところまでです。間口と奥行を入れると照合します。高さと買った年を入れると、さらに絞れます。買った年は、公式の資料で発売の時期が分かるシリーズにだけ効きます。</p>
        <div id="id-sr" aria-live="polite"></div>
      </div>
    </section>

    <h2>型番が分かったあとの使い道</h2>
    <ul>
      <li>鍵をなくした、扉が重い、保証を確かめたい：<a href="../articles/monooki-hosho-shuri.html">物置の保証と修理</a></li>
      <li>部品がまだ手に入るか：<a href="../articles/monooki-parts-after-discontinued.html">廃盤になったあと、部品は何年手に入るか</a></li>
      <li>買い替えたい：<a href="../articles/monooki-removal-and-replacement.html">物置の入れ替え</a>、<a href="../size/">寸法から探す</a></li>
      <li>生産が終わった機種と後継：<a href="discontinued.html">廃盤・生産終了の記録</a></li>
    </ul>

    <h2>タクボ：錠の形と型式</h2>
    <p>タクボが公開している<a href="%(tk)s" target="_blank" rel="noopener">鍵（錠）の見分表</a>を、物置と小型の収納庫について文字に起こしたものです。錠の図は見分表で確かめてください。ガレージの分も見分表に載っています。</p>
    <table class="tbl id-tk"><thead><tr><th class="l">錠の形・鍵の番号</th><th class="l">型式</th><th class="l">鍵・錠の対応</th></tr></thead><tbody>%(tkr)s</tbody></table>

    <h2>ヨドコウ：販売時期と型番の頭文字</h2>
    <p>エスモ（ESA〜ESE）、エルモ（LMA〜LMD）、ヨド蔵などの断熱仕様、あぜくらの販売期間と見分けるところは、<a href="yodoko-history.html">ヨド物置の型番の調べ方</a>に表でまとめています。機種名が分からないときは、写真と寸法を送れば調べる、とヨドコウは案内しています（<a href="https://www.yodomonooki.jp/faq/" target="_blank" rel="noopener">公式のよくある質問</a>）。</p>

    <h2>イナバ：発売の時期</h2>
    <p>イナバは、旧機種を見分ける資料を公開していません。公式サイトの<a href="%(ih)s" target="_blank" rel="noopener">沿革</a>に載っている発売の時期は次のとおりです。</p>
    <table class="tbl"><thead><tr><th class="l">発売</th><th class="l">機種</th></tr></thead><tbody>
      <tr><td class="l">1981年5月</td><td class="l">ナイソー（二重構造物置）</td></tr>
      <tr><td class="l">1985年2月</td><td class="l">ドマール（シャッター式）</td></tr>
      <tr><td class="l">2001年7月</td><td class="l">アイビーストッカー（ドアタイプの小型）</td></tr>
      <tr><td class="l">2005年5月</td><td class="l">シンプリー</td></tr>
      <tr><td class="l">2006年10月</td><td class="l">ネクスタ（NEXTA）</td></tr>
      <tr><td class="l">2013年5月</td><td class="l">ネクスタプラス（断熱材付）</td></tr>
      <tr><td class="l">2021年5月</td><td class="l">フォルタ（ネクスタのモデルチェンジ）</td></tr>
      <tr><td class="l">2026年9月</td><td class="l">ナイソー SMX型、como lite SML型</td></tr>
    </tbody></table>

    <h2>メーカーの表示がある場所</h2>
    <p>ベターリビングの資料（<a href="%(bl)s" target="_blank" rel="noopener">物置、ガレージのメーカー名がわからない場合</a>、2016年2月2日付）に載っている位置です。イナバは正面右上の「INABA」のシール、ヨドコウは正面上の「ヨド物置 YODOKO」のシール、タクボは正面右上の「TAKUBO」のシールか正面左上の「mr.Stockman」の浮き出し文字、ダイケンは正面右上の「DAIKEN」のシールです。</p>
    <p class="fine">いまのシリーズの価格は、%(day)s 時点の Yahoo!ショッピングの最安（本体のみ・税込、送料は出品ごとに異なります）です。%(credit)s</p>

    <script>
    (function(){
      var D = %(data)s;
      var $ = function(i){ return document.getElementById(i); };
      function esc(t){ return String(t).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
      function yen(n){ return n.toLocaleString('ja-JP') + '円'; }
      function ev(step, res){ try { if(window.gtag) gtag('event', 'identify_result', { identify_step: step, identify_result: res }); } catch(e){} }
      function serLine(id){
        var s = D.S[id]; if(!s || !s.u) return '';
        return '<li><a href="' + s.u + '">' + esc(s.m + ' ' + s.n) + '</a>（' + s.c + '型番' + (s.lo ? '・実売の最安 ' + yen(s.lo) + '〜' : '') + '）</li>';
      }
      function srcLine(s){ return s ? '<p class="src">出典：<a href="' + esc(s.u) + '" target="_blank" rel="noopener">' + esc(s.n) + '</a></p>' : ''; }
      function nowBox(ids, cur, alt){
        var h = '';
        if(ids.length) h += '<p style="margin-bottom:0">' + (cur ? 'いま売られている型番' : 'いまのシリーズ') + '</p><ul>' + ids.map(serLine).join('') + '</ul>';
        else if(alt) h += '<p style="margin-bottom:0">後継は公式の資料にありません。いま断熱材の入っている物置は、イナバの次のシリーズです。</p><ul>' + D.A.map(serLine).join('') + '</ul>';
        return h;
      }
      /* 絞り込んだ結果のカード */
      function card(k){
        var r = D.E[k], h = '<div class="idt-r"><p class="mk">' + esc(r.m) + (r.guess ? '（候補）' : '') + '</p><h3>' + esc(r.n) + (r.m === 'ヨドコウ' ? ' ' + esc(r.p) : '') + '</h3><dl>';
        if(r.p) h += '<dt>型番の頭文字</dt><dd>' + esc(r.p) + '</dd>';
        if(r.t) h += '<dt>販売の時期</dt><dd>' + esc(r.t) + '</dd>';
        h += '<dt>見分けるところ</dt><dd>' + esc(r.w) + '</dd>';
        if(r.k) h += '<dt>部品・鍵</dt><dd>' + esc(r.k) + '</dd>';
        h += '</dl>' + nowBox(r.now, r.cur, r.alt);
        if(r.cur) h += '<button type="button" class="idt-go" data-mk="' + esc(r.m) + '">寸法を測って、型番まで絞る</button>';
        return h + srcLine(D.C[r.s]) + '</div>';
      }
      document.addEventListener('click', function(e){
        var b = e.target.closest ? e.target.closest('.idt-go') : null; if(!b) return;
        $('id-m').value = b.getAttribute('data-mk'); size();
        $('size').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
        $('id-w').focus({ preventScroll: true });
      });

      /* 1. 型番 */
      function norm(t){
        return t.replace(/[Ａ-Ｚａ-ｚ０-９]/g, function(c){ return String.fromCharCode(c.charCodeAt(0) - 0xFEE0); })
                .toUpperCase().replace(/[^A-Z0-9]/g, '');
      }
      var CODES = D.R.map(function(r){ return norm(r[0]); });
      function codeU(r){ return '../code/' + r[8] + '.html'; }
      function codeA(r){ return r[8] ? '<a href="' + codeU(r) + '">' + esc(r[0]) + '</a>' : esc(r[0]); }
      function codeRows(list, dim){
        return '<ul class="idt-l">' + list.map(function(x){ var r = x.r, s = D.S[r[1]];
          return '<li><b>' + codeA(r) + '</b><span>' + (s.u ? '<a href="' + s.u + '">' : '') + esc(s.m + ' ' + s.n) + (s.u ? '</a>' : '') + '</span>'
            + '<span class="dm">' + (x.b ? '本体の間口' + r[5] + '×奥行' + r[6] : '間口' + r[2] + '×奥行' + r[3]) + '×高さ' + r[4] + 'mm</span>'
            + '<span class="pr">' + (dim ? 'いちばん大きい差 ' + (x.e / 10).toFixed(1) + 'cm' : '') + (dim && r[7] ? '／' : '') + (r[7] ? '実売の最安 ' + yen(r[7]) : '') + '</span></li>'; }).join('') + '</ul>';
      }
      var t0 = 0;
      function code(){
        var v = norm($('id-q').value), o = $('id-qr'), h = '';
        if(!v){ o.innerHTML = ''; return; }
        var idx = [], i;
        for(i = 0; i < CODES.length; i++) if(CODES[i] === v) idx.push(i);
        var note = '';
        if(!idx.length){   /* タクボ ND の S=多雪型 Z=結露減少型 Y=側面棚 を外して引く */
          var m = v.match(/^ND(S?Z?)(\\d{4}H?)(Y?)$/);
          if(m && (m[1] || m[3])){
            for(i = 0; i < CODES.length; i++) if(CODES[i] === 'ND' + m[2]) idx.push(i);
            if(idx.length) note = '型番の S は多雪型、Z は結露減少型、末尾の Y は側面棚タイプの印です。同じ大きさの一般型の型番を出しています。';
          }
        }
        var letters = (v.match(/^[A-Z]+/) || [''])[0], full = v.length > letters.length;
        if(idx.length){
          h = '<p class="idt-lead"><b>いまも売られている型番です。</b>' + note + '</p>' + codeRows(idx.map(function(i){ return { r: D.R[i] }; }));
          if(/^(ND|JN)$/.test(letters)) h += '<p>ND型・JN型には、いまの型の前に「旧ND型」「旧JN型」があります（新ND型は2014年2月から）。錠の内側のカバーが銀色で「OPEN・LOCK」なら旧型、ゴールドで「しまる・ひらく」なら新型です。旧型は、錠本体の交換に対応できません（タクボの<a href="' + D.C.tk.u + '" target="_blank" rel="noopener">鍵（錠）の見分表</a>）。</p>';
          ev('code', D.R[idx[0]][0]);
        } else {
          var old = D.O.filter(function(x){ return full ? x.p === letters : x.p.indexOf(letters) === 0; });
          var tk = D.T[letters] || [];
          for(i = 0; i < CODES.length; i++) if(CODES[i].indexOf(v) === 0) idx.push(i);
          h += old.map(function(x){
            return '<div class="idt-r"><p class="mk">' + esc(x.m) + '</p><h3>' + esc(x.n) + '（' + esc(x.p) + '）</h3><dl><dt>販売の時期</dt><dd>' + esc(x.t) + '</dd></dl>'
              + (x.ids.length ? nowBox(x.ids) : '<p>公式の資料に、いまの後継の記載はありません。</p>') + srcLine({ n: x.s.replace(/^.+公式/, x.m), u: x.u }) + '</div>'; }).join('');
          if(tk.length) h += '<p class="idt-lead">タクボの見分表に、頭文字が <b>' + esc(letters) + '</b> の型式があります。</p>' + tk.map(card).join('');
          if(idx.length && (!full || !old.length)) h += '<p class="idt-lead">いま売られている型番で、<b>' + esc(v) + '</b> から始まるもの：' + idx.length + '件' + (idx.length > 12 ? '（はじめの12件。数字まで打つと絞れます）' : '') + '</p>' + codeRows(idx.slice(0, 12).map(function(i){ return { r: D.R[i] }; }));
          if(!h){
            var same = {}; for(i = 0; i < D.R.length; i++) if((D.R[i][0].match(/^[A-Z]+/) || [''])[0] === letters) same[D.R[i][1]] = 1;
            var ids = Object.keys(same);
            h = ids.length ? '<p class="idt-lead">頭文字の <b>' + esc(letters) + '</b> は次のシリーズのものですが、この番号の型番は、いまの型番索引にありません。同じシリーズの前の型かもしれません。</p><ul>' + ids.map(serLine).join('') + '</ul>'
              : '<p class="idt-lead">3社のいまの型番にも、公式の資料にある旧機種の頭文字にも見当たりません。読み違えがないか確かめて、なければ 2 の見た目か 3 の寸法で調べてください。</p>';
          }
          ev('code', letters + (old.length || tk.length ? ' old' : idx.length ? ' list' : ' none'));
        }
        o.innerHTML = h;
      }
      $('id-q').addEventListener('input', function(){ clearTimeout(t0); t0 = setTimeout(code, 200); });

      /* 2. 見た目 */
      var path = ['root'];
      function icon(k){ return k ? '<svg viewBox="0 0 64 64" aria-hidden="true">' + D.I[k] + '</svg>' : ''; }
      function nav(){ return path.length > 1 ? '<div class="idt-n"><button type="button" data-b="1">ひとつ戻る</button><button type="button" data-b="0">最初から</button></div>' : ''; }
      function tree(focus){
        var cur = path[path.length - 1], h;
        if(cur.charAt(1) === ':'){
          var to = cur.slice(2);
          if(cur.charAt(0) === 'r'){
            var ks = to.split(',');
            h = '<p class="idt-q" tabindex="-1">' + (ks.length > 1 ? '候補は' + ks.length + 'つです' : D.E[ks[0]].guess ? '候補はこの機種です' : 'この機種です') + '</p>' + ks.map(card).join('');
          } else {
            var x = D.X[to];
            h = '<p class="idt-q" tabindex="-1">' + esc(x[0]) + '</p><p>' + esc(x[1]) + '</p>' + srcLine(D.C[x[2]]);
          }
          ev('look', to);
        } else {
          var q = D.Q[cur];
          h = '<p class="idt-q" tabindex="-1">' + esc(q.q) + '</p>' + (q.h ? '<p>' + esc(q.h) + '</p>' : '') + '<div class="idt-o">'
            + q.o.map(function(o, i){ return '<button type="button" data-i="' + i + '">' + icon(o[3]) + '<span>' + esc(o[0]) + (o[1] ? '<small>' + esc(o[1]) + '</small>' : '') + '</span></button>'; }).join('') + '</div>';
        }
        $('id-t').innerHTML = h + nav();
        if(focus){ var f = $('id-t').querySelector('.idt-q'); f.focus({ preventScroll: true });
          if($('look').getBoundingClientRect().top < 0) $('look').scrollIntoView(); }
      }
      $('id-t').addEventListener('click', function(e){
        var b = e.target.closest('button'); if(!b || b.classList.contains('idt-go')) return;
        if(b.hasAttribute('data-b')){ if(b.getAttribute('data-b') === '1') path.pop(); else path = ['root']; }
        else { var g = D.Q[path[path.length - 1]].o[+b.getAttribute('data-i')][2]; path.push(g.charAt(0) === 'n' ? g.slice(2) : g); }
        tree(true);
      });
      tree(false);

      /* 3. 寸法。3cm以内を「合う」とする */
      var t1 = 0, TOL = 30;
      function num(i){ var v = parseFloat($(i).value); return isFinite(v) && v > 0 ? v * 10 : 0; }
      function size(){
        var w = num('id-w'), d = num('id-d'), hh = num('id-h'), mk = $('id-m').value, y = parseInt($('id-y').value, 10) || 0, o = $('id-sr');
        var b = document.querySelector('input[name=b]:checked').value === 'b';
        if(!w || !d){ o.innerHTML = ''; return; }
        var cut = {}, L = [];
        D.R.forEach(function(r){
          var s = D.S[r[1]];
          if(mk && s.m !== mk) return;
          var e = Math.max(Math.abs((b ? r[5] : r[2]) - w), Math.abs((b ? r[6] : r[3]) - d), hh ? Math.abs(r[4] - hh) : 0);
          if(y >= 1970 && s.y && y < s.y){ if(e <= TOL) cut[r[1]] = 1; return; }
          L.push({ r: r, e: e, b: b });
        });
        L.sort(function(a, c){ return a.e - c.e; });
        var ok = L.filter(function(x){ return x.e <= TOL; }), h;
        if(ok.length){
          h = '<p class="idt-lead"><b>3cm以内で合う型番が' + ok.length + '件あります。</b>' + (ok.length > 15 ? '近い順に15件を出しています。高さかメーカーを入れると絞れます。' : '')
            + '同じ寸法の旧機種もありえるので、型番の表示か 2 の見た目でも確かめてください。</p>' + codeRows(ok.slice(0, 15), true);
        } else {
          h = '<p class="idt-lead"><b>3cm以内で合う型番はありません。</b>旧機種か、3社以外の物置かもしれません。測るところ（屋根か本体か）を変えると合うこともあります。買い替え先として、寸法の近いものを挙げます。</p>' + codeRows(L.slice(0, 5), true);
        }
        var cs = Object.keys(cut);
        if(cs.length) h += '<p style="font-size:13px">' + y + '年にはまだ売られていなかったため、外したシリーズ：' + cs.map(function(k){ return esc(D.S[k].m + ' ' + D.S[k].n) + '（' + D.S[k].y + '年から）'; }).join('、') + '。寸法は合っているので、買い替え先の候補にはなります。</p>';
        o.innerHTML = h;
        clearTimeout(t1); t1 = setTimeout(function(){ ev('size', ok.length ? 'match' : 'none'); }, 1500);
      }
      $('id-f').addEventListener('input', size); $('id-f').addEventListener('change', size);
      $('id-f').addEventListener('submit', function(e){ e.preventDefault(); size(); });

      try { var q0 = new URLSearchParams(location.search).get('q'); if(q0){ $('id-q').value = q0; code(); } } catch(e){}
    })();
    </script>
""" % dict(h1=h1, n=format(len(rows), ","), tk=S_TK["u"], ih=S_IH["u"], bl=S_BL["u"], day=day, credit=PS.YAHOO_CREDIT, data=data,
           tkr=tk_rows(["H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8", "S1", "S2", "S4", "S5", "S6a", "S6b", "S6c", "S7"]))
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "トップ", "item": C.SITE},
        {"@type": "ListItem", "position": 2, "name": "製品", "item": C.SITE + "products/"},
        {"@type": "ListItem", "position": 3, "name": h1}]}
    page = C.shell(title, desc, url, "../",
                   '<a href="../">トップ</a><span>/</span><a href="./">製品</a><span>/</span>いまの物置を調べる',
                   body, C.load_style() + CSS + "<style>.id-tk td{white-space:normal!important;min-width:11em;vertical-align:top}</style>",
                   [json.dumps(crumb, ensure_ascii=False, indent=2)])
    old_page = io.open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    if old_page != page:
        io.open(OUT, "w", encoding="utf-8").write(page)
    print("[いまの物置を調べる] products/identify.html（質問 %d・結果 %d・型番 %d）" % (len(Q), len(RES), len(rows)))


if __name__ == "__main__":
    build()
