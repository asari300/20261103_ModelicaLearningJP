# 外部 Modelica ライブラリの例

外部ライブラリは同梱しない。以下は Buildings の公式 `Buildings.Examples.SimpleHouse` をロード・翻訳・1日積分する例で、**この環境では OpenModelica・Buildings とも未導入のため未実行**。公式開発ブランチのクラスと、空気・水の媒体、壁熱容量、放熱器、気象読込をソースで確認した。固定する配布版に同じクラスと互換 MSL があることを先に確認する。出典: [SimpleHouse.mo](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/Buildings/Examples/SimpleHouse.mo)、[Buildings README](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/README.md)（確認 2026-11-05）。

1. 再配布条件と依存を確認し、利用者が選んだ固定版を作業ディレクトリの `Buildings/` に展開する。`Buildings/Buildings/package.mo` が存在する配置にする。OpenModelica と互換 MSL を別途用意する。
2. その作業ディレクトリで `omc /このリポジトリ/examples/modelica-external/buildings-simplehouse.mos` を実行する（パスは置換）。気象データは該当版のライブラリ資源が必要。
3. `loadFile` が true、`checkModel` が成功、`simulate` の resultFile が空でないことを確認し、ログと版を保存する。`getErrorString()` の警告・エラーも読む。エラー時は MSL 版、気象ファイル、依存、パッケージ配置を順番に調べる。
4. 結果から室温と熱流を表示する。時刻は秒、温度は K、熱流は W。初期値、天候、運転条件により結果は変わるので数値を成功保証として固定しない。

実行用スクリプト: [buildings-simplehouse.mos](buildings-simplehouse.mos)。公式モデルの計算成功・数値妥当性・FMU出力の成功は主張しない。
