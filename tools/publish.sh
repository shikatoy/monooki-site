#!/bin/bash
# ============================================================
#  サイトへ反映（add → commit → push）
#  使い方: bash ~/Documents/monooki-site/tools/publish.sh
#          bash ~/Documents/monooki-site/tools/publish.sh "コミットメッセージ"
# ============================================================
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# 反映する対象。新しいフォルダやページを作ったら、ここに必ず足すこと。
# ここに無いものは、commit されてもサイトに上がらない（過去に products/ と about.html が漏れた）
TARGETS=(index.html about.html privacy.html contact.html \
         articles products images size data assets \
         sitemap.xml sitemap.txt llms.txt robots.txt CNAME tools .gitignore code)

cd "$REPO" 2>/dev/null || { echo "[中止] リポジトリが見つかりません: $REPO"; exit 1; }
MSG="${1:-site: 記事とデータを更新 $(date '+%Y-%m-%d')}"

# 型番索引・サイズ帯・寸法ページを製品データから作り直す（手で直さなくてよい）
# 取りこぼし検知で止まる作りなので、ここは警告で流さず公開を止める
python3 "$REPO/tools/build-product-index.py" || { echo "[中止] 製品一覧の生成に失敗しました。上の理由を直してから公開してください。"; exit 1; }
python3 "$REPO/tools/build-product-head.py" || { echo "[中止] 製品ページの見出し情報の生成に失敗しました。上の理由を直してから公開してください。"; exit 1; }
# 製品ページ下部のナビ（比較に追加のID・メーカー公式の飛び先）をそろえる
# ひな形を複製して作る作りなので、ここで上書きしないと前の製品の値が残る
python3 "$REPO/tools/build-product-nav.py" || { echo "[中止] 製品ページのナビの生成に失敗しました。上の理由を直してから公開してください。"; exit 1; }
# 型番ページ（2026-12-12）。製品ページのサイズ表と型番索引が、ここで作ったページへリンクするので先に作る
python3 "$REPO/tools/build-code-pages.py" || { echo "[中止] 型番ページの生成に失敗しました。"; exit 1; }
python3 "$REPO/tools/build-catalog.py" || { echo "[中止] カタログページの生成に失敗しました。"; exit 1; }
python3 "$REPO/tools/build-yodo-history.py" || { echo "[中止] ヨド物置の世代ページの生成に失敗しました。"; exit 1; }
python3 "$REPO/tools/build-fit.py" || { echo "[中止] 入る物から探すツールの生成に失敗しました。"; exit 1; }
python3 "$REPO/tools/build-identify.py" || { echo "[中止] いまの物置を調べるツールの生成に失敗しました。"; exit 1; }
python3 "$REPO/tools/build-price-revision.py" || { echo "[中止] 価格改定のページの生成に失敗しました。"; exit 1; }
python3 "$REPO/tools/build-garage.py" || { echo "[中止] ガレージのページの生成に失敗しました。"; exit 1; }
python3 "$REPO/tools/build-quiz-prices.py" || { echo "[中止] 診断の実売の最安の生成に失敗しました。"; exit 1; }
python3 "$REPO/tools/build-maker-compare.py" && python3 "$REPO/tools/publish-article.py" "$REPO/_output/inaba-yodo-takubo-monooki-compare.md" --tag 選び方 >/dev/null || { echo "[中止] 3社の比較の記事の生成に失敗しました。"; exit 1; }
python3 "$REPO/tools/build-article-picks.py" || { echo "[中止] 記事の価格の表の生成に失敗しました。"; exit 1; }
python3 "$REPO/tools/build-product-sizes.py" || { echo "[中止] 製品ページのサイズ表の生成に失敗しました。上の理由を直してから公開してください。"; exit 1; }
python3 "$REPO/tools/build-product-spec.py" || { echo "[中止] 製品ページの仕様・特徴の生成に失敗しました。上の理由を直してから公開してください。"; exit 1; }
python3 "$REPO/tools/build-product-inner.py" || echo "[警告] 内寸と開口部の表の生成に失敗しました（続行します）"
python3 "$REPO/tools/build-step-pairs.py" || echo "[警告] 寸法の段の生成に失敗しました（続行します）"
python3 "$REPO/tools/build-near-codes.py" || echo "[警告] 近い他社型番の生成に失敗しました（続行します）"
python3 "$REPO/tools/build-codes.py" || echo "[警告] 型番索引の生成に失敗しました（続行します）"
python3 "$REPO/tools/build-bands.py" || echo "[警告] サイズ帯ページの生成に失敗しました（続行します）"
python3 "$REPO/tools/build-size-pages.py" || echo "[警告] 寸法ページの生成に失敗しました（続行します）"

# 廃盤・生産終了ページを作り直す（手で直さなくてよい）
python3 "$REPO/tools/build-door-figure.py" || echo "[警告] 扉の図の生成に失敗しました（続行します）"
python3 "$REPO/tools/build-peinte-patterns.py" || echo "[警告] ペインタの柄の生成に失敗しました（続行します）"
python3 "$REPO/tools/build-shop-links.py" || echo "[警告] 製品ページの出口の生成に失敗しました（続行します）"
python3 "$REPO/tools/build-size-links.py" || { echo "[中止] サイズ帯への導線の生成に失敗しました。"; exit 1; }
python3 "$REPO/tools/build-product-mentions.py" || echo "[警告] 本文から製品ページへのリンク生成に失敗しました（続行します）"
python3 "$REPO/tools/build-crosslinks.py" || echo "[警告] 記事どうしのリンク生成に失敗しました（続行します）"
python3 "$REPO/tools/build-retired.py" || echo "[警告] 取り下げページの生成に失敗しました（続行します）"
python3 "$REPO/tools/build-article-links.py" || echo "[警告] 記事導線の生成に失敗しました（続行します）"
python3 "$REPO/tools/build-article-related.py" || echo "[警告] あわせて読むの生成に失敗しました（続行します）"

# トップの記事一覧（ARTICLES）を記事一覧ページのカードから作り直す（2026-11-01）
# ARTICLES はトップの一覧と構造化データ（Blog / BlogPosting）の元になっている。
# publish-article.py の削除の正規表現が隣の記事まで巻き込んで消していて、
# 生きている記事22本のうち5本しか残っていなかった。手で足すのをやめ、
# カードから作り直す（カード文は check-meta.py が記事の description と突き合わせている）
python3 "$REPO/tools/build-top-articles.py" || { echo "[中止] トップの記事一覧の生成に失敗しました。"; exit 1; }
python3 "$REPO/tools/build-headline-breaks.py" || echo "[警告] 見出しの折り返しの生成に失敗しました（続行します）"

# 廃盤・生産終了ページを作り直す（手で直さなくてよい）
python3 "$REPO/tools/build-discontinued.py" || echo "[警告] 廃盤ページの生成に失敗しました（続行します）"

# サイトマップの lastmod をファイル更新日で自動更新（手で直さなくてよい）
python3 "$REPO/tools/build-sitemap.py" || echo "[警告] サイトマップの生成に失敗しました（続行します）"
python3 "$REPO/tools/build-llms.py" || echo "[警告] llms.txt の生成に失敗しました（続行します）"

# サイト内リンクが切れていないか（記事を取り下げたあとの取り残しを止める）
# 計測タグを全ページに入れる（1枚でも漏れると、そのページの数字が消える）
# git に入れていないもの（_ledger・_output）の控えを取る。外付けが無くても止まらない
python3 "$REPO/tools/backup-private.py" || echo "[警告] 控えを取れませんでした（続行します）"

# 画面のパンくずから BreadcrumbList の構造化データを作る（記事に入っていなかった）
python3 "$REPO/tools/build-breadcrumbs.py" || echo "[警告] パンくずの構造化データの生成に失敗しました（続行します）"

# 列の多い表が画面からはみ出さないようにする（手書きの製品ページにも届かせる）
python3 "$REPO/tools/build-table-scroll.py" || echo "[警告] 表の横流しの指定に失敗しました（続行します）"

# 自動生成のCSSブロックを決めた順に並べ直す（2026-10-31）
# 上の build-* はどれも </style> の直前に自分のブロックを入れ直すので、
# 最後に走ったものが一番下に来る。生成器を1本だけ手で走らせると並びが変わり、
# 中身が同じでも差分が出て、本物の変更と見分けられなくなる。
# ここで並べ直しておけば、どの順に走らせても同じ並びに落ち着く。
# 表に無いブロックが出てきたら止まる（黙って置き去りにしない）
python3 "$REPO/tools/tidy-css-order.py" || { echo "[中止] CSSブロックの並びを直してから公開してください。"; exit 1; }

python3 "$REPO/tools/build-analytics.py" || { echo "[中止] 計測タグの設置に失敗しました。"; exit 1; }

# TailwindのCSSを書き出す（ページの中身が固まったあと。ここで漏れると素のまま出る）
python3 "$REPO/tools/build-tailwind.py" || echo "[警告] TailwindのCSSを書き出せませんでした（続行します）"


python3 "$REPO/tools/check-tailwind.py" || { echo "[中止] TailwindのCSSを書き出してから公開してください。"; exit 1; }
python3 "$REPO/tools/check-shop.py" || { echo "[中止] 提携先リンクを直してから公開してください。"; exit 1; }
python3 "$REPO/tools/check-log.py" || { echo "[中止] 更新履歴の台帳を直してから公開してください。"; exit 1; }
python3 "$REPO/tools/check-claims.py" || { echo "[中止] 本文の数字を直してから公開してください。"; exit 1; }
python3 "$REPO/tools/check-meta.py" || { echo "[中止] ページの見出し情報を直してから公開してください。"; exit 1; }
python3 "$REPO/tools/check-links.py" || { echo "[中止] リンク切れを直してから公開してください。"; exit 1; }
# 記事の雛形がまだ使える形か（2026-10-29）
# 上の build-* は雛形も書き換える。実際 build-breadcrumbs.py が雛形の ld+json を
# 2つに増やし、publish-article.py が10日のあいだ1本も記事を出せない状態だった。
# publish-article.py は publish.sh から呼ばれないので、ここで見ておかないと
# 次に記事を出そうとした人が落ちるまで誰も気づけない。
python3 "$REPO/tools/check-article-template.py" || { echo "[中止] 記事の雛形を直してから公開してください。このままだと記事を1本も出せません。"; exit 1; }

# .git/index.lock の取り残し対策（2026-09-29）
# エージェントが git を叩いたあとロックだけ残ることがあり、
# そのままだと次の publish が必ず "Unable to create index.lock" で落ちていた。
# 本当に git が動いている場合は消さずに止める。
if compgen -G "$REPO/.git/index.lock*" >/dev/null; then
  if pgrep -x git >/dev/null 2>&1; then
    echo "[中止] 別の git が動いています。終わるのを待ってから、もう一度実行してください。"
    exit 1
  fi
  echo "[注意] 取り残された .git/index.lock を片付けました（git は動いていません）。"
  rm -f "$REPO"/.git/index.lock* || {
    echo "[中止] .git/index.lock を消せませんでした。手で削除してください。"; exit 1; }
fi

# 実売価格が古くなっていないか（2026-12-08）
# 週次の自動更新（tools/price-weekly.sh）が止まっていても、ページは前の価格のまま出つづけ、
# 注記の「○月○日時点」だけが古くなる。14日を超えたら知らせる（公開は止めない）
python3 - "$REPO/data/prices.json" <<'PY' || true
import datetime, json, sys
try:
    d = json.load(open(sys.argv[1]))["_meta"]["fetched_at"]
except Exception:
    sys.exit(0)
age = (datetime.date.today() - datetime.date.fromisoformat(d)).days
if age > 14:
    print("[警告] 実売価格が %d 日前（%s）のままです。週次の自動更新が止まっていないか、"
          "tools/price-weekly.log を見てください。" % (age, d))
PY

CHANGED=$(git status --porcelain -- "${TARGETS[@]}")
# push していないコミットの数。push に失敗した回の取り残しを拾う
AHEAD=$(git rev-list --count '@{u}..HEAD' 2>/dev/null || echo 0)

if [ -z "$CHANGED" ] && [ "$AHEAD" = "0" ]; then
  echo "変更はありません。何もせず終了します。"
  exit 0
fi

if [ -z "$CHANGED" ]; then
  # 直すところは無いが、前回 push に失敗して commit だけ残っている状態。
  # ここで「変更はありません」と抜けてしまうと、直したつもりのものがサイトに
  # 出ないまま、次に何か変えるまで誰も気づけない（2026-10-26 に実際そうなった）
  echo "[注意] 新しい変更はありませんが、push していないコミットが ${AHEAD} 件あります。push だけ行います。"
else
  echo "--- 反映する変更 ---"
  echo "$CHANGED"
  echo "--------------------"

  git add -A -- "${TARGETS[@]}" || { echo "[中止] git add に失敗"; exit 1; }
  git commit -m "$MSG" || { echo "[中止] commit に失敗"; exit 1; }
fi

git push origin main || { echo "[中止] push に失敗しました（認証を確認してください）"; exit 1; }

echo ""
echo "[完了] push しました。1〜3分でサイトに反映されます。"
echo "       https://monooki-erabi.com/"

# --- 対象漏れの自己点検（.gitignore 済みのものは除く）---
LEFT=$(git ls-files --others --exclude-standard)
if [ -n "$LEFT" ]; then
  echo ""
  echo "[注意] 次のファイルはサイトに上がっていません。"
  echo "       意図的でなければ、tools/publish.sh の TARGETS に足してください。"
  echo "$LEFT" | sed 's/^/       /'
fi
