#!/bin/bash
# ============================================================
#  物置どれがいい？ — 実売価格の週次更新（取得から公開まで）
#  launchd（jp.monooki.price-weekly）から毎日 20:07 に呼ばれ、その週（月〜日）の価格が
#  まだ取れていない日だけ動く（2026-12-28 に変更。月曜の朝は Mac が眠っていて、12/21 は52時間、
#  12/28 は13時間かかった）。取り終えた週は ~/.monooki-price-week に「2026-W53」の形で残し、
#  launchd 側はそれを見て、取得済みの週はターミナルを開かない。手動でも流せる。
#
#    bash tools/price-weekly.sh            取得して、問題がなければ公開する
#    bash tools/price-weekly.sh --dry-run  取得も公開もせず、動く準備ができているかだけ確かめる
#
#  2026-12-08 ボス決定：価格の更新に限り、公開まで自動にする。
#  それ以外の公開は、これまでどおり yuta さんが publish.sh を実行する。
#
#  止まる条件（止まったら公開しない。通知とログで知らせる）
#   ・追跡中のファイルに、コミットしていない変更がある（手作業の途中を巻き込まない）
#   ・取得に失敗した、または前回より価格の付いた型番が大きく減った（APIの不調を公開しない）
#   ・publish.sh の検査で止まった
#  ログ: tools/price-weekly.log（公開しない）
# ============================================================
set -u
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
export GIT_TERMINAL_PROMPT=0              # 認証で入力待ちになって止まらないように
export PYTHONUNBUFFERED=1                 # 取得の経過をその場でログに書く（12/28 まではまとめて最後に出ていた）

REPO="$HOME/Documents/monooki-site"
LOG="$REPO/tools/price-weekly.log"
LOCK="/tmp/monooki-price-weekly.lock"
WEEKF="$HOME/.monooki-price-week"         # 取り終えた週（launchd の入口が見る。書類フォルダの外に置く）
DRY=0; [ "${1:-}" = "--dry-run" ] && DRY=1

notify() {   # Mac の通知に出す（失敗しても続ける）
  /usr/bin/osascript -e "display notification \"$1\" with title \"物置どれがいい？ 価格の更新\"" >/dev/null 2>&1 || true
}
stop() {     # 理由をログと通知に出して終わる
  echo "[中止] $1"
  notify "止まりました：$1"
  rmdir "${LOCK}" 2>/dev/null
  exit 1
}

cd "$REPO" 2>/dev/null || { notify "リポジトリが見つかりません"; exit 1; }
exec >>"$LOG" 2>&1
echo ""
echo "===== $(date '+%Y-%m-%d %H:%M:%S') 開始$( [ $DRY = 1 ] && echo '（確認だけ）') ====="

# 二重に走らないように
mkdir "${LOCK}" 2>/dev/null || { echo "[中止] 前回の実行がまだ終わっていません（${LOCK}）"; exit 1; }
# 途中で落ちても鍵が残らないように（12/14 は鍵が残り、次の回が止まるところだった）
trap 'rmdir "${LOCK}" 2>/dev/null' EXIT

command -v python3 >/dev/null || stop "python3 が見つかりません"
command -v git >/dev/null || stop "git が見つかりません"
[ -f tools/_secrets.json ] || stop "tools/_secrets.json がありません"

DIRTY=$(git status --porcelain --untracked-files=no)
[ -z "$DIRTY" ] || stop "コミットしていない変更があります（手作業の途中かもしれないので公開しません）"

git pull --ff-only origin main || stop "git pull に失敗しました"
# 公開リポジトリは読むだけなら認証が要らないので、push できるかは --dry-run で確かめる
git push --dry-run origin main >/dev/null 2>&1 || stop "GitHub に push できません（認証を確認してください）"

# その週の価格がもう取れていれば、何もしないで終わる（毎日呼ばれるため）
DONE=$(python3 -c "
import json,datetime
f=json.load(open('data/prices.json'))['_meta'].get('fetched_at','')
print(int(bool(f) and datetime.date.fromisoformat(f).isocalendar()[:2]==datetime.date.today().isocalendar()[:2]))" 2>/dev/null || echo 0)
if [ $DRY = 0 ] && [ "${DONE}" = "1" ]; then
  echo "[飛ばす] 今週の価格は取得済みです"
  date '+%G-W%V' > "${WEEKF}"
  rmdir "${LOCK}"; exit 0
fi

if [ $DRY = 1 ]; then
  python3 tools/fetch-prices.py --report
  echo "[確認] 準備はできています。取得と公開は飛ばしました。"
  notify "確認だけ：準備はできています"
  rmdir "${LOCK}"; exit 0
fi

# 価格の載る型番の数（その日に取れて、価格があるもの。build-product-sizes.py と同じ数え方）
count() {
  python3 -c "
import json
j=json.load(open('data/prices.json')); day=j['_meta'].get('fetched_at')
print(sum(1 for e in j['codes'].values() if e.get('fetched')==day
          and any(e.get(k) for k in ('body','install','body_lim','install_lim'))))" 2>/dev/null || echo 0
}
BEFORE=$(count)
START=$(date '+%Y-%m-%d')

# 取得のあいだ Mac が眠らないようにする（2026-12-24）。
# 12/21 の回は途中で何度も眠り、1,141型番に52時間かかった。眠っているあいだの通信は
# 時間切れになり（14型番がエラー）、終わったのが2日後だったため日付の確認で止まった。
# caffeinate -i は「放っておかれて眠る」のを止める。蓋を閉じると眠るのは止められない
KEEP=""
command -v caffeinate >/dev/null && KEEP="caffeinate -i"

${KEEP} python3 tools/fetch-prices.py
RC=$?
if [ ${RC} -eq 0 ]; then
  # 通信の失敗で取れなかった型番だけ、1回だけ取り直す（--missing は前回「価格あり」でなかった型番）
  NERR=$(python3 -c "
import json
print(sum(1 for e in json.load(open('data/prices.json'))['codes'].values() if e.get('status')=='error'))" 2>/dev/null || echo 0)
  # 日をまたいでいたら取り直さない（取り直した型番だけ日付が変わり、ページに出る型番の日付がそろわなくなる）
  if [ "${NERR}" -gt 0 ] && [ "$(date '+%Y-%m-%d')" = "${START}" ]; then
    echo "[取り直し] 取れなかった ${NERR} 型番をもう一度取ります"
    ${KEEP} python3 tools/fetch-prices.py --missing
    RC=$?
  fi
fi
if [ ${RC} -ne 0 ]; then
  git checkout -- data/prices.json 2>/dev/null
  [ ${RC} -eq 3 ] && stop "回数の上限で途中で打ち切りました。今週は公開しません"
  stop "価格の取得に失敗しました"
fi

# 取得の結果を確かめる。前回の9割を下回ったら、APIの不調として公開しない。
# 日付は「今日」ではなく、この回を始めた日以降かで見る（日をまたいで終わることがある。12/21 の回で止まった）
AFTER=$(count)
read -r ERR TODAY <<<"$(python3 -c "
import json,datetime
j=json.load(open('data/prices.json'))
print(sum(1 for e in j['codes'].values() if e.get('status')=='error'),
      int(j['_meta'].get('fetched_at','')>='${START}'))")"
echo "[確認] 価格のある型番 ${BEFORE} → ${AFTER}／エラー ${ERR}"
if [ "${TODAY}" != "1" ] || [ "${AFTER}" -lt $(( BEFORE * 9 / 10 )) ] || [ "${ERR}" -gt 60 ]; then
  git checkout -- data/prices.json 2>/dev/null
  stop "取得の結果がおかしいので公開しません（価格のある型番 ${BEFORE} → ${AFTER}、エラー ${ERR}）"
fi

bash tools/publish.sh "site: 実売価格を更新 $(date '+%Y-%m-%d')" || stop "publish.sh で止まりました。ログを見てください"

date '+%G-W%V' > "${WEEKF}"
echo "===== $(date '+%Y-%m-%d %H:%M:%S') 完了 ====="
notify "公開しました（価格のある型番 ${AFTER}）"
rmdir "${LOCK}"
