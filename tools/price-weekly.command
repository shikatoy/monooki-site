#!/bin/bash
# ============================================================
#  価格の週次更新を「ターミナル」で動かすための入口（2026-12-14）
#
#  launchd（jp.monooki.price-weekly）は、このファイルをターミナルで開くだけにする。
#  launchd から直接 bash で ~/Documents の中のスクリプトを動かすと、macOS の
#  プライバシー保護で「Operation not permitted」になり、12/14 の初回が動かなかった。
#  ターミナルには「書類」フォルダを読む許可があるので、ここから動かせば通る。
#
#  置き場所：~/Library/Scripts/monooki-price-weekly.command（書類フォルダの外）
#  元ファイル：~/Documents/monooki-site/tools/price-weekly.command
# ============================================================
echo "物置どれがいい？ 価格の週次更新を実行しています（1時間ほどかかります）。"
echo "（毎日 20:07 に、その週の価格がまだ取れていないときだけ動きます）"
echo "終わるまで Mac の蓋は開けたままにしてください（閉じると眠って止まります）。"
echo "経過は ~/Documents/monooki-site/tools/price-weekly.log に出ます。"
bash "$HOME/Documents/monooki-site/tools/price-weekly.sh"
rc=$?
echo ""
tail -4 "$HOME/Documents/monooki-site/tools/price-weekly.log"
echo ""
if [ $rc -eq 0 ]; then
  echo "終わりました。このウィンドウは閉じてかまいません。"
else
  echo "途中で止まりました。上の [中止] の理由を見てください。"
fi
