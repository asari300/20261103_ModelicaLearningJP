# ファイル案内

ZIPを使わず、以下の相対リンクから本文・スライド・コードを直接読める。最新の実行状態は [STATUS](doc/reports/STATUS.md) と [検証報告](doc/reports/validation.md)。開発worktreeと通常cloneの違いは [HANDOFF](HANDOFF.md) を参照。

## 入口と教材

|ファイル/ディレクトリ|内容|
|---|---|
|[README.md](README.md)|最小の実行、閲覧、生成、依存と安全条件|
|[book/index.md](book/index.md)|36章の本文への全リンクと学習経路|
|[book/chapters/](book/chapters/)|日本語Markdownの章別本文|
|[slides/index.html](slides/index.html)|生成済みスライドの入口|
|[slides/chapters/](slides/chapters/)|章ごとのHTML、ページURL直リンク|
|[slides/assets/](slides/assets/)|共通CSS/JS、固定版Mermaidとライセンス|
|[book/exercises/](book/exercises/)|章ごとの問題・ヒント・解答・評価基準|
|[book/glossary.md](book/glossary.md)|用語|
|[book/references.md](book/references.md)|一次情報の参照先|
|[doc/setup/hostinger.md](doc/setup/hostinger.md)|Hostinger VMへclone・環境確認・ローカル配信|

## 調査と選定

- [catalog/libraries.json](catalog/libraries.json): 機械可読ライブラリカタログ。未知値はnull等で区別。
- [catalog/libraries.md](catalog/libraries.md): JSONから生成した比較表。
- [catalog/compatibility.md](catalog/compatibility.md): MSL、ツール、FMIの互換性根拠と未確認。
- [scripts/build_catalog.py](scripts/build_catalog.py): `build` / `search` サブコマンド。
- [doc/research/sources-core.json](doc/research/sources-core.json)、[sources-research.json](doc/research/sources-research.json)、[sources-integration.json](doc/research/sources-integration.json): 担当別の出典台帳。番号の名前空間は担当ごとに独立。

## 実装例

|入口|内容・実行状態の区別|
|---|---|
|[Modelica package.mo](src/Modelica/ModelicaLearningJP/package.mo)|基礎方程式モデルとMSL部品例。Modelica実行は未検証|
|[package.order](src/Modelica/ModelicaLearningJP/package.order) / [check.mos](src/Modelica/ModelicaLearningJP/check.mos)|パッケージ順序とOpenModelica検査・実行手順|
|[basics.py](src/Python/examples/basics.py)|Python数値解・解析解・保存則比較|
|[data/basics/](data/basics/)|基礎例のCSVとSVG。合成計算結果|
|[外部ライブラリ例](src/Modelica/external/README.md)|Buildings最小ロード例。MSL基礎と分離|
|[ThermalPlant.mo](src/Modelica/ThermalPlant/ThermalPlant.mo) / [export.mos](src/Modelica/ThermalPlant/export.mos)|設備FMUの生成元とコマンド。OpenModelica未実行|
|[fmu_run.py](src/Python/examples/fmu_run.py)|FMPyで入力CSVから出力CSV/SVGを得る|
|[Rust README](src/Rust/fmi-feedthrough/README.md)|Linux x86_64のFMI2 CS raw FFI例、数値例、build/test|
|[SystemStructure.ssd](src/Python/ssp/SystemStructure.ssd)|2つのFMUの接続構成|
|[parameters.ssv](src/Python/ssp/resources/parameters.ssv) / [mapping.ssm](src/Python/ssp/resources/mapping.ssm)|SSPパラメータ値と名前割当|
|[SSP builder](src/Python/ssp/build_ssp.py)|アーカイブ構築/参照検査、任意XSD検証。SSP実行器ではない|
|[Rumoca例](src/Modelica/rumoca/README.md)|最小Modelica入力。対応と実行は未検証|
|[controls/extended.py](src/Python/controls/extended.py)|PID・状態機械・1step MPC・安全モック|
|[controls/modbus_loopback.py](src/Python/controls/modbus_loopback.py)|loopback限定Modbus TCP FC03読取。実設備不可|
|[controls/learning.py](src/Python/controls/learning.py)|模擬優先度・時刻同期・推定等|
|[controls/fmu_bridge.py](src/Python/controls/fmu_bridge.py)|実Feedthrough FMUをPIDとMockPlantへ接続。設備FMUではない|
|[OpenFOAMケース説明](src/OpenFOAM/solid-slab/README.md)|Foundation12向け実行候補と出所。実CFD未実行|
|[openfoam/coupling.py](src/Python/openfoam/coupling.py)|2集中容量の代用交換。OpenFOAM solverではない|
|[openfoam/boundary.py](src/Python/openfoam/boundary.py)|面流束積分と符号。CFD出力抽出・双方向連成ではない|
|[openfoam/field_adapter.py](src/Python/openfoam/field_adapter.py) / [run_field.py](src/Python/openfoam/run_field.py)|Foundation12形式ASCII fieldの指定patch熱流束読取・0D更新・T書戻しと交換driver。fixtureは[合成値](src/OpenFOAM/fixtures/synthetic-field/)。実CFD未実行|
|[独立C製熱FMU](src/C/thermal-fmu/README.md)|1R1C室のFMI2 CS検証用FMU（OpenModelica生成ではない）。build.pyで`data/cache`へ生成|
|[controls/thermal_closed_loop.py](src/Python/controls/thermal_closed_loop.py)|C製熱FMU＋PIDの閉ループ。結果は[data/thermal-native/](data/thermal-native/)|
|[controls/protocol_loopback.py](src/Python/controls/protocol_loopback.py)|BACpypes3 ReadPropertyとXKNX tunnelling frameの127.0.0.1限定UDP例。依存は[requirements-protocols.txt](src/Python/controls/requirements-protocols.txt)|

## 再現・検証・引き継ぎ

- [scripts/setup.sh](scripts/setup.sh): 固定依存のコアセットアップ。
- [scripts/build_slides.py](scripts/build_slides.py): 本文から章別HTMLを生成。
- [scripts/validate_repository.py](scripts/validate_repository.py): 章数・ローカル参照・カタログ等の静的検証。
- [scripts/validate_all.sh](scripts/validate_all.sh) / [validate_all.py](scripts/validate_all.py): コアと任意統合テスト。
- [scripts/fetch_reference_fmu.py](scripts/fetch_reference_fmu.py): 公式FMUとSSPスキーマを固定ハッシュで取得。
- [scripts/environment.py](scripts/environment.py) / [doc/reports/environment.json](doc/reports/environment.json): 実行環境検出。
- [scripts/handoff.py](scripts/handoff.py): manifest・patchの生成と整合性検証。
- [tests/](tests/): 単体・回帰・ブラウザ検証。任意依存テストのskipは成功に含めない。
- [doc/reports/validation.md](doc/reports/validation.md): 親の統合検証。担当別報告へのリンクを含む。
- [HANDOFF.md](HANDOFF.md): 保存先・ブランチ・基準ID・再開手順。
- [handoff/manifest.json](handoff/manifest.json) / [handoff/worktree.patch](handoff/worktree.patch): 移行用の生成物。編集後は必ず再生成する。
- [CONTRIBUTING.md](CONTRIBUTING.md) / [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md): 共同作業・安全・配布条件。

## 総合例と追加アダプタ

- [hvac_capstone.py](src/Python/examples/hvac_capstone.py): 1R1C室と固定COP、3制御方式を同じ合成入力で比較。
- [parameter_sweep.py](src/Python/examples/parameter_sweep.py): 成功値と失敗理由をCSVに分離して保存。
- [ompython_example.py](src/Python/examples/ompython_example.py): OpenModelica API呼出例。omc未導入のため未実行。
- [data/hvac/](data/hvac/): 総合例の時系列・電力量/快適性・保存残差とSVG。
- [controls/adapters.py](src/Python/controls/adapters.py): KNX DPT9 codec、BACnet priority mock、Modbus値からFMU変数への単位写像。
- [openfoam/file_adapter.py](src/Python/openfoam/file_adapter.py): 独自JSONの熱流/面積から0D更新と境界温度JSON書出し。OpenFOAM固有fieldとの接続ではない。
- [受入指摘への対応](doc/reports/acceptance-fixes.md) / [総合演習検証](doc/reports/repro-capstone-validation.md) / [UI再検証](doc/reports/ui-final-validation.md): 検証と残課題。

## Gitに含めないもの

`.venv*`、`data/cache/`、`target/`、ブラウザ取得物とスクリーンショット、調査用全文取得キャッシュ、使い捨て編集スクリプト、秘密情報。キャッシュの存在を新環境の前提にせず、任意依存の取得コマンドを使う。テスト生成物は検証報告と区別する。
