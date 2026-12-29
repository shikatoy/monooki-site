#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""型番ごとの実売価格を、楽天市場とYahoo!ショッピングの公式APIから取る。

2026-12-07 の方針転換で作った（価格の記載を解禁。出典と取得日を必ず添える）。
結果は data/prices.json に書く。製品ページの表は build-product-sizes.py が
このファイルから作る。このスクリプトはページを触らない。

**yuta さんの Mac のターミナルで実行する。** Claude の作業環境からは
両方のAPIにつながらない（2026-12-07 に確認。通信の許可リストに無い）。

    python3 tools/fetch-prices.py --sample 100   # まず100型番で試す（約4分）
    python3 tools/fetch-prices.py                # 全型番（約40分）
    python3 tools/fetch-prices.py --only FS-2214S --verbose   # 1型番の判定を全部見る
    python3 tools/fetch-prices.py --report       # いまの prices.json の取得率だけ出す

キーは tools/_secrets.json に置く（git に入れない。.gitignore 済み）。
書き方は tools/_secrets.example.json を参照。キーが無ければ何もせずに終わる。

壊さないための決め事
・最初の1件で認証が通らなければ、ファイルを書かずに中止する
・通信に失敗した型番は、前回の値を残す（空で上書きしない）
・「該当なし」と「エラー」を分けて記録する（エラーを該当なしに化けさせない）
・判定の規則は tools/_price_match.py。変えたら --test を通す
"""
import datetime, io, json, os, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from _common_page import load_products          # noqa: E402
import _price_match as PM                        # noqa: E402

SECRETS = os.path.join(HERE, "_secrets.json")
OUT = os.path.join(ROOT, "data", "prices.json")
# どの出品を採用し、どれをなぜ外したかの控え。照合の点検用で、公開しない（.gitignore 済み）
AUDIT = os.path.join(HERE, "_prices_audit.json")
BRAND = {"inaba": "イナバ", "yodoko": "ヨドコウ", "takubo": "タクボ"}
RAKUTEN = "https://openapi.rakuten.co.jp/ichibams/api/IchibaItem/Search/20260701"
YAHOO = "https://shopping.yahooapis.jp/ShoppingWebService/V3/itemSearch"
# 呼び出しの間隔（秒）。Yahoo!は「アプリIDごとに1分間で30リクエスト」（2022-06-21〜）。
# 2026-12-07 に1.1秒間隔で回して、37件目から429で止められた。2.1秒（毎分28回）にする。
GAP = {"rakuten": 1.1, "yahoo": 2.1}
_last = {}


class RateLimited(Exception):
    pass


def _throttle(src):
    wait = GAP.get(src, 2.1) - (time.time() - _last.get(src, 0))
    if wait > 0:
        time.sleep(wait)
    _last[src] = time.time()
UA = "monooki-erabi price fetch (https://monooki-erabi.com/)"


class AuthError(Exception):
    pass


def _get(url, headers):
    req = urllib.request.Request(url, headers=dict(headers, **{"User-Agent": UA}))
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            j = json.loads(body)
        except ValueError:
            j = {}
        # 楽天はドキュメントの形（error / error_description）と、実際の形
        # （errors.errorCode / errors.errorMessage）の両方で返す。両方見る。
        msg = ((j.get("errors") or {}).get("errorMessage") or j.get("error_description")
               or j.get("error") or (j.get("Error") or {}).get("Message") or body[:200])
        if e.code == 429:
            raise RateLimited("HTTP 429: %s" % msg)
        if e.code in (400, 401, 403):
            raise AuthError("HTTP %d: %s" % (e.code, msg))
        raise RuntimeError("HTTP %d: %s" % (e.code, msg))


def rakuten(cfg, q):
    p = {"applicationId": cfg["applicationId"], "keyword": q, "hits": 30,
         "sort": "+itemPrice", "availability": 1, "formatVersion": 2,
         "NGKeyword": "中古 多雪 豪雪 展示品"}
    if cfg.get("affiliateId"):
        p["affiliateId"] = cfg["affiliateId"]
    j = _get(RAKUTEN + "?" + urllib.parse.urlencode(p),
             {"accessKey": cfg["accessKey"],
              "Referer": cfg.get("referer") or "https://monooki-erabi.com/"})
    err = (j.get("errors") or {}).get("errorMessage") or j.get("error_description") or j.get("error")
    if err:
        raise AuthError(err)
    out = []
    for it in j.get("Items") or []:
        it = it.get("Item", it)                        # formatVersion=1 の形でも読めるように
        out.append({"src": "rakuten", "title": it.get("itemName", ""),
                    "price": int(it.get("itemPrice") or 0),
                    "url": it.get("affiliateUrl") or it.get("itemUrl", ""),
                    "shop": it.get("shopName", ""),
                    "postage": "込" if str(it.get("postageFlag")) == "0" else "別"})
    return out


def yahoo(cfg, q):
    p = {"appid": cfg["appid"], "query": q, "results": 50, "sort": "+price",
         "in_stock": "true"}
    if cfg.get("vc_affiliate_id"):
        p["affiliate_type"] = "vc"
        p["affiliate_id"] = cfg["vc_affiliate_id"]
    j = _get(YAHOO + "?" + urllib.parse.urlencode(p), {})
    if "Error" in j:
        raise AuthError((j["Error"] or {}).get("Message", "Yahoo のエラー"))
    out = []
    for it in j.get("hits") or []:
        out.append({"src": "yahoo", "title": it.get("name", ""),
                    "price": int(it.get("price") or 0), "url": it.get("url", ""),
                    "shop": (it.get("seller") or {}).get("name", ""),
                    "postage": (it.get("shipping") or {}).get("name", "")})
    return out


def search_urls(q):
    return {
        "rakuten": "https://search.rakuten.co.jp/search/mall/%s/?s=2"
                   % urllib.parse.quote(q),
        "yahoo": "https://shopping.yahoo.co.jp/search?p=%s&X=2"
                 % urllib.parse.quote(q),
    }


def summarize(code, items):
    """出品の一覧から、本体のみ・組立込みそれぞれの最安を作る"""
    drop, keep = {}, []
    for it in items:
        ok, why, inst, lim = PM.classify(code, it["title"])
        if not ok or it["price"] <= 0:
            drop[why or "価格なし"] = drop.get(why or "価格なし", 0) + 1
            continue
        it.update(install=inst, limited=lim)
        keep.append(it)
    # 楽天とYahoo!で同じ店が同じ値段で出していることがある。店と値段で重ねる
    seen, uniq = set(), []
    for it in sorted(keep, key=lambda x: x["price"]):
        k = (it["shop"], it["price"])
        if k in seen:
            continue
        seen.add(k); uniq.append(it)
    uniq, gone = PM.drop_outliers(uniq)
    if gone:
        drop["中央値の4割未満（部品と見なす）"] = len(gone)

    def pick(rows):
        if not rows:
            return None
        rows = sorted(rows, key=lambda x: x["price"])
        c = rows[0]
        return {"min": c["price"], "max": rows[-1]["price"], "n": len(rows),
                "url": c["url"], "shop": c["shop"], "src": c["src"],
                "limited": c["limited"], "postage": c["postage"],
                "n_limited": sum(1 for r in rows if r["limited"])}

    # 最安は全国に配送できる出品から出す。地域限定は別に持ち、安ければ表示で添える
    # （2026-12-07：FS-2214S の最安が東海限定・関東限定の出品だった）
    out = {"dropped": drop}
    for key, inst in (("body", False), ("install", True)):
        rows = [r for r in uniq if r["install"] == inst]
        out[key] = pick([r for r in rows if not r["limited"]])
        out[key + "_lim"] = pick([r for r in rows if r["limited"]])
    return out, uniq


def load_secrets():
    if not os.path.exists(SECRETS):
        return None
    j = json.load(io.open(SECRETS, encoding="utf-8"))
    rk = j.get("rakuten") or {}
    yh = j.get("yahoo") or {}
    use = {}
    if rk.get("applicationId") and rk.get("accessKey"):
        use["rakuten"] = rk
    if yh.get("appid"):
        use["yahoo"] = yh
    return use or None


def report(data):
    codes = data.get("codes", {})
    found = sum(1 for v in codes.values()
                if any(v.get(k) for k in ("body", "install", "body_lim", "install_lim")))
    err = sum(1 for v in codes.values() if v.get("status") == "error")
    print("[価格] %d 型番を記録／価格あり %d／該当なし %d／エラー %d（取得 %s）"
          % (len(codes), found, len(codes) - found - err, err,
             (data.get("_meta") or {}).get("fetched_at", "未取得")))


def main():
    args = sys.argv[1:]
    if "--help" in args or "-h" in args:   # 2026-12-29 まで --help で全型番の取得が始まっていた
        print(__doc__); return 0
    old = (json.load(io.open(OUT, encoding="utf-8"))
           if os.path.exists(OUT) else {"_meta": {}, "codes": {}})
    if "--report" in args:
        report(old); return 0

    if "--rebuild" in args:
        # APIを呼ばずに、控え（_prices_audit.json）から prices.json を作り直す。
        # 照合の規則を変えたときに使う。控えに url が入っている回（2026-12-07 以降）の分だけ
        if not os.path.exists(AUDIT):
            print("[中止] 控えがありません。先に取得してください。"); return 1
        audit = json.load(io.open(AUDIT, encoding="utf-8"))
        codes = dict(old.get("codes", {}))
        n = skip = 0
        for code, e in audit.items():
            its = e.get("items") or []
            if its and not all("url" in it for it in its):
                skip += 1; continue
            items = [{"src": it["src"], "title": it["title"], "price": it["price"],
                      "url": it["url"], "shop": it["shop"], "postage": it.get("postage", "")}
                     for it in its]
            summ, _ = summarize(code, items)
            has = any(summ.get(k) for k in ("body", "install", "body_lim", "install_lim"))
            summ.update(fetched=e.get("fetched"), query=e.get("query"),
                        search=search_urls(e.get("query") or code),
                        status="ok" if has else "none")
            codes[code] = summ; n += 1
        old["codes"] = codes
        tmp = OUT + ".tmp"
        with io.open(tmp, "w", encoding="utf-8") as f:
            json.dump(old, f, ensure_ascii=False, indent=1, sort_keys=True); f.write("\n")
        os.replace(tmp, OUT)
        print("[価格] 控えから %d 型番を作り直しました（url の無い古い控え %d 型番は飛ばした）" % (n, skip))
        report(old)
        return 0

    keys = load_secrets()
    if not keys:
        print("[価格] tools/_secrets.json にキーがありません。取得せずに終わります。\n"
              "       書き方は tools/_secrets.example.json を見てください。")
        return 0

    # 一部だけ取る指定（--only/--series/--missing/--sample）を、前回の取得と別の日に動かさない（2026-12-29）。
    # ページに出すのは「最後に取った日（_meta.fetched_at）に取れた型番」だけなので、別の日に一部だけ取ると
    # fetched_at がその日になり、ほかの全型番の価格がページから消える。新しい型番は次の週次の取得で入る
    partial = any(a in args for a in ("--only", "--series", "--missing", "--sample"))
    last = (old.get("_meta") or {}).get("fetched_at")
    if partial and last and last != datetime.date.today().isoformat() and "--allow-new-day" not in args:
        print("[中止] 前回の取得は %s です。一部だけの取得を別の日に動かすと、ほかの型番の価格がページから消えます。\n"
              "       新しい型番は次の週次の取得で入ります。全型番を取り直すなら、指定なしで動かしてください。" % last)
        return 1
    rows = [(p["maker"], c) for p in load_products() for c, *_ in p["sizes"]]
    if "--only" in args:
        want = args[args.index("--only") + 1].upper()
        rows = [r for r in rows if r[1].upper() == want]
        if not rows:
            print("[中止] その型番はサイトのデータにありません:", want); return 1
    if "--series" in args:                   # 例：--series y-lod,t-pe（PRODUCTS の id）
        want = set(args[args.index("--series") + 1].split(","))
        ids = {c for p in load_products() if p["id"] in want for c, *_ in p["sizes"]}
        rows = [r for r in rows if r[1] in ids]
    if "--missing" in args:                  # 前回「該当なし」だった型番だけ取り直す
        rows = [r for r in rows if (old.get("codes", {}).get(r[1]) or {}).get("status") != "ok"]
    if "--sample" in args:
        n = int(args[args.index("--sample") + 1])
        step = max(1, len(rows) // n)
        rows = rows[::step][:n]
    verbose = "--verbose" in args
    today = datetime.date.today().isoformat()

    codes = dict(old.get("codes", {}))
    audit = (json.load(io.open(AUDIT, encoding="utf-8")) if os.path.exists(AUDIT) else {})
    stats = {"ok": 0, "none": 0, "error": 0}
    t0 = time.time()
    stopped = False
    for i, (maker, code) in enumerate(rows):
        q = PM.query_for(BRAND.get(maker, ""), code)
        items, failed = [], []
        for src, fn in (("rakuten", rakuten), ("yahoo", yahoo)):
            if src not in keys:
                continue
            for attempt in (1, 2):
                _throttle(src)
                try:
                    items += fn(keys[src], q)
                    break
                except RateLimited as e:
                    # 回数の上限。1分待って1回だけやり直す。それでもだめなら打ち切る
                    if attempt == 1:
                        print("  [待機] %s の回数上限にかかりました。65秒待ってやり直します" % src)
                        time.sleep(65)
                        continue
                    failed.append("%s: %s" % (src, e)); stopped = True
                except AuthError as e:
                    if i == 0:
                        print("[中止] %s の認証が通りません。ファイルは書いていません。\n       %s" % (src, e))
                        return 1
                    failed.append("%s: %s" % (src, e)); break
                except Exception as e:                      # 通信の失敗。前回の値を残す
                    failed.append("%s: %s" % (src, e)); break
        if stopped:
            print("[打ち切り] 回数の上限が続いたので %d 型番目で止めます。取れた分は保存します。" % (i + 1))
            break
        # どちらか一方でも失敗したら、その型番は前回の値を残す。
        # 片方だけの結果で上書きすると、最安が高く出ることがある
        if failed:
            stats["error"] += 1
            prev = codes.get(code, {})
            prev.update(status="error", error="／".join(failed)[:200], tried=today)
            codes[code] = prev
            print("  [エラー] %s %s" % (code, failed[0][:80]))
            continue
        summ, kept = summarize(code, items)
        audit[code] = {"fetched": today, "query": q, "items": [
            {"ok": PM.classify(code, it["title"])[0], "why": PM.classify(code, it["title"])[1],
             "price": it["price"], "src": it["src"], "shop": it["shop"], "title": it["title"][:160],
             "url": it["url"], "postage": it["postage"],
             "used": any(k is it for k in kept)}
            for it in sorted(items, key=lambda x: x["price"])]}
        has = any(summ.get(k) for k in ("body", "install", "body_lim", "install_lim"))
        summ.update(fetched=today, query=q, search=search_urls(q),
                    status="ok" if has else "none")
        codes[code] = summ
        stats["ok" if summ["status"] == "ok" else "none"] += 1
        if verbose:
            for it in sorted(items, key=lambda x: x["price"]):
                ok, why, inst, lim = PM.classify(code, it["title"])
                print("   %s %7s円 %-7s %s%s %s" % (
                    "○" if ok else "×", format(it["price"], ","), it["src"],
                    "組込 " if inst else "", "限定 " if lim else "",
                    it["title"][:60] + ("" if ok else "  ← " + why)))
        if (i + 1) % 25 == 0:
            el = time.time() - t0
            print("  %d / %d 型番（%.0f秒）" % (i + 1, len(rows), el))

    data = {"_meta": {
        "fetched_at": today,
        "sources": sorted(keys),
        "rule": "型番が前後に英数字を伴わずに一致する出品のみ。一般型のみ（多雪・豪雪は除外）。"
                "中古・部品は除外。価格は税込。送料は出品ごとに異なる。",
        "credit": {"rakuten": "Supported by Rakuten Developers",
                   "yahoo": "Webサービス by Yahoo! JAPAN"},
    }, "codes": codes}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, OUT)
    with io.open(AUDIT, "w", encoding="utf-8") as f:
        json.dump(audit, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("[価格] 今回 %d 型番%s：価格あり %d／該当なし %d／エラー %d"
          % (sum(stats.values()), "（%d 型番中、途中で打ち切り）" % len(rows) if stopped else "",
             stats["ok"], stats["none"], stats["error"]))
    report(data)
    return 3 if stopped else 0          # 打ち切ったことを price-weekly.sh に伝える


if __name__ == "__main__":
    sys.exit(main())
