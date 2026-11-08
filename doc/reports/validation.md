# 統合検証

## 最終確認対象と環境

2026-11-05 23:04 UTCに親が全体再実行。2026-11-06 04:23 UTCの再開でもコア42件・静的検査0 errorsを再確認。Linux x86_64、Python3.12.3、Rust/Cargo1.99.1、FMPy0.3.26、markdown-it-py3.0.0、Playwright1.56.0、Chromium141.0.7390.37、Mermaid10.9.3。作業場所はHANDOFFに記載。

|コマンド/対象|状態|実結果・検証範囲|
|---|---|---|
|`python3 scripts/build_slides.py`|実行して合格|36章379枚。生成済HTMLを保存|
|`python3 scripts/build_catalog.py build`|実行して合格|15件の比較/互換表を生成|
|`python3 scripts/validate_repository.py`|実行して合格|0 errors。章数/枚数、ローカルリンク・fragment・画像/script、catalog構造|
|`python3 scripts/validate_all.py`|実行して合格|CORE42、FAIL0、SKIP0。FMI/SSP/browserは任意で未実行と表示|
|`REFERENCE_FMU="$PWD/data/cache/fmi-ssp/Feedthrough.fmu" .venv-integration/bin/python scripts/validate_all.py --fmi --ssp`|実行して合格|CORE42、FMI3、SSP5、各skip0。FMPy未指定入力5種類に警告あり|
|`REFERENCE_FMU_DIR="$PWD/data/cache/fmi-ssp/feedthrough" cargo test --manifest-path examples/rust/Cargo.toml --locked -- --include-ignored`|実行して合格|6件。公式FMU正常経路、setup失敗の解放、NaN拒否等。全異常経路ではない|
|`.venv-integration/bin/python examples/ssp/build_ssp.py --validate --xsd data/cache/fmi-ssp/test-two-feedthrough.ssp`|実行して合格|公式SSP2.0 XSDと例専用参照検証。SSP実行器成功ではない|
|`PLAYWRIGHT_BROWSERS_PATH="$PWD/data/cache/playwright" .venv-browser/bin/python tests/browser_ui.py -v`|実行して合格|6件。36章36図の画面/印刷実寸と文字、4種Mermaid、移動/hash/一覧/focus/コピー代替|
|`python3 examples/python/hvac_capstone.py data/hvac`|実行して合格|288行、3方式のCSV/SVG。固定COPの合成計算|
|`python3 examples/python/parameter_sweep.py data/hvac/sweep.csv`|実行して合格|4ケース。正常3と不正パラメータ1の理由を別記|
|`python3 examples/controls/modbus_loopback.py`|実行して合格|loopback FC03 read: 21.5℃。他社機器や書込みは対象外|
|`python3 -m unittest tests.test_handoff -v`|実行して合格|小規模Git sandboxでstaged/unstaged/削除/untracked別移送・改変検出|

## 2026-11-08 統合再実行

親が全担当停止後に実行。ログは `data/cache/final-run/`（Git対象外）。

|コマンド|状態|結果|
|---|---|---|
|build_slides / build_catalog build / validate_repository|実行して合格|36章384枚・0 errors|
|`python3 scripts/validate_all.py`|実行して合格|CORE 46/46、skip0|
|`... .venv-integration/bin/python scripts/validate_all.py --fmi --ssp`|実行して合格|FMI 9、SSP 5（C製熱FMU 6件含む）|
|`.venv-protocols/bin/python scripts/validate_all.py --protocols`|実行して合格|PROTOCOLS 7。初回はvenvにmarkdown-it不足でcore4件失敗→slides依存を追加し再実行で合格|
|Rust `cargo test --locked -- --include-ignored`|実行して合格|6件|
|`tests/browser_ui.py`|実行して合格|6件|
|`examples/controls/protocol_loopback.py`|実行して合格|BACnet/KNXとも21.5 ℃|

OpenFOAM実CFD、OpenModelica、実設備通信はこの再実行でも未実施（依存不足/対象外）。

## ブラウザの目視と自動を区別

親が保存画像を目視し、desktopの5ノード図が読め、mobileは横スクロール案内付きで文字が読めることを確認。画像は `reports/ui-evidence/`。全ページの人間による目視ではない。
コピー成功はClipboard APIスタブ、不可時は選択フォールバック。OSクリップボードへの実書込は未検証。印刷メディアとPDF生成は検証したが実プリンタ・実スマートフォン・スクリーンリーダーは未検証。

## 実行して失敗し、修正した事項

- カタログ生成コマンドのaction不足: `build` を付けて文書修正。
- 中断時のSSP/総合例不存在、カタログ候補不足: 実装・データ追加後再実行。
- mobile一覧のbutton遮蔽/現在位置欠落: UI修正と回帰試験。
- hiddenページのMermaidが16×16になる: 描画時の表示状態を修正、寸法と文字矩形を回帰試験。
- 4種図テストの寸法0: hashchange前に旧ページを測る競合。期待ID可視化を待つよう修正。固定sleep/閾値緩和ではない。担当で連続3回、親で1回全6件合格。
- directoryリンクの誤検出: 実在ディレクトリを許容する回帰修正。
- optional FMU/SSPがcoreへ混入: validation_groups.jsonで全試験を明示分類し、未登録/欠落/重複を拒否。
- system venv作成: ensurepip不足で失敗。既存venvとuvで作った新環境の固定依存導入を検証。system venv不足自体は未解消。
- 編集中manifestはmismatchを正しく検出。最終保存時に再生成する。

## 数値例の解釈

RC最大誤差0.00370976 V、ばね0.007423386 m、熱3.6788e-5 KはPython独立式の比較。Modelica実行ではない。
総合例の電力量はPID46.6288、hysteresis48.0000、1step MPC47.8552 kWh、絶対温度逸脱積分67.9816/61.5573/62.1417 K h（当時の値。S028 でPIDを `extended.PID` に統合し、PIDは46.5742 kWh、68.3044 K hに変わった。他の2方式は同じ）。保存残差最大5.33e-15 kWh以下。特定の合成条件であり方式の一般的優劣ではない。
FMPy入力は前通信点で保持されるため、Feedthroughは対応する前通信点入力と1e-12で比較。同一行時刻の差を見て許容差を後から緩める検査は廃止した。

## 静的確認のみ・依存不足・未実装

- Modelicaソース/MSL8モデル/check.mos/設備FMU生成mos/OMPython: 静的確認のみ、omc未導入で実行なし。
- OpenFOAM Foundation12ケース: 静的候補。独自JSON交換と人工面積分は実行したが、固有field抽出・境界書戻し接続は未実装、実CFD未実施。
- KNX DPT9/BACnet priority/安全値はモックやcodec。KNXnet/IPとBACnet通信は未実装。
- 設備FMU閉ループは未実装。実Feedthrough＋PID＋MockPlant/Modbus写像は実行済みだが設備モデルではない。
- SSP実行器、次元換算とSSV単位検査、他OS/CPU ABI、Rumoca・外部Modelicaライブラリ・BOPTEST/Spawn/HILは未検証。
- 特許の官庁原本・法的状態・実施許諾は未判断。共有チャット本文は未取得。

## 詳細記録

[基礎追補](core-followup.md)、[FMI/SSP](fmi-ssp-validation.md)、[UI](ui-final-validation.md)、[調査](../research/research-followup.md)、[受入対応](acceptance-fixes.md)、[総合/新環境再現](repro-capstone-validation.md)、[引継ぎ試験](handoff-validation.md)。古い報告の件数や未実装表示はその時点の記録。本書とSTATUSが最新の統合状態。
