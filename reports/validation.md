# 統合検証 — 途中チェックポイント

実行日時: 2026-11-05 10:31〜10:34 UTC。親エージェントが実装worktreeで再実行。Linux x86_64 / Python3.12.3 / Rust・Cargo1.99.1 / FMPy0.3.26 / Playwright1.56.0 / Chromium141.0.7390.37。全体完了を示す報告ではない。後続編集時は再実行が必要。

|コマンド/対象|状態|結果と範囲|
|---|---|---|
|`python3 scripts/build_slides.py`|実行して合格|36章364枚を生成。この時点の本文対象|
|`python3 scripts/build_catalog.py`|実行して失敗|action不足。READMEの手順を `build` 付きに訂正する|
|`python3 scripts/build_catalog.py build`|実行して合格|比較表と互換表を再生成|
|`python3 scripts/validate_repository.py`|実行して合格|0 validation errors。ローカル参照/章/カタログの静的検査|
|`python3 -m unittest discover -s tests -v`|実行して合格（skip別）|24件中23合格、実FMU1件は環境変数未指定でskip。SSPキャッシュありの実行|
|`cargo test --manifest-path examples/rust/Cargo.toml`|実行して合格（ignored別）|4合格、実FMU1件ignored。数値2、エラー経路2|
|`REFERENCE_FMU=$PWD/data/cache/fmi-ssp/Feedthrough.fmu .venv-integration/bin/python -m unittest discover -s tests -p test_integration_fmu_runner.py -v`|実行して合格|公式実FMU1件、501行。5種類の未指定入力は警告が残る|
|`REFERENCE_FMU_DIR=$PWD/data/cache/fmi-ssp/feedthrough cargo test --manifest-path examples/rust/Cargo.toml --locked -- --ignored --nocapture`|実行して合格|公式実FMU1件。正常lifecycleを検証、全異常経路保証ではない|
|`.venv-integration/bin/python examples/ssp/build_ssp.py --validate --xsd data/cache/fmi-ssp/test-two-feedthrough.ssp`|実行して合格|参照とSSP2.0 XSD。SSP実行器による連成成功ではない|
|`PLAYWRIGHT_BROWSERS_PATH=$PWD/data/cache/playwright .venv-browser/bin/python tests/browser_ui.py -v`|実行して合格|4自動テスト。コピー成功はAPIスタブ、失敗は実選択フォールバック|
|スクリーンショット確認と追加再現|実行して失敗|ページ遷移後にMermaidが16×16の小さな四角になる不具合。既存ブラウザ4テストは見逃していた|

## UIの追加不具合（未修正）

`01-learning-path.html` をhashなしで開き、図の描画完了後に「次へ」を押すと `.mermaid svg` のviewBoxが `-8 -8 16 16`、実表示16×16になる。最初から `#slide-2` で開くとviewBox幅771で正常。非表示ページ上のMermaid描画が原因と考えられ、ページ表示時の描画・再描画と寸法テストが必要。SVGの存在だけを成功条件にしない。
スクリーンショット `reports/browser-artifacts/desktop.png` で小さな四角を目視確認し、`diagram-after-next.png` とDOM寸法で再現した。mobile一覧は開閉・スクロール可能であることを自動確認したが、明示的な閉じる表示は改善余地あり。

## 依存不足・未実施

- Modelicaモデル検査/シミュレーション/熱設備FMU生成: OpenModelica未導入。
- OpenFOAM実CFD連成: 未導入。2集中容量代用の保存則テストをCFD成功としない。
- Rumoca/外部Modelicaライブラリ実行、SSP実行器、実BACnet/KNX・実設備接続は未実施。
- 実プリンタ、スクリーンリーダー、全OS/CPU ABI、OSクリップボードへの実書込みは未検証。

## 詳細履歴

[基礎](core-validation.md)、[FMI/SSP](fmi-ssp-validation.md)、[UI](ui-validation.md)、[調査追補](research-followup.md)。各担当の過去記録はその時点の対象に限定し、この親再検証と混同しない。
