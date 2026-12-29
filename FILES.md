# ファイル案内

ZIPを使わず、以下の相対リンクから本文・スライド・コードを直接読める。最新の実行状態は [STATUS](doc/reports/STATUS.md) と [検証報告](doc/reports/validation.md)。開発worktreeと通常cloneの違いは [HANDOFF](HANDOFF.md) を参照。

## 入口と教材

|ファイル/ディレクトリ|内容|
|---|---|
|[README.md](README.md)|構成、始め方（mise）、CI、検証済みの範囲、未完了の作業、安全条件|
|[CLAUDE.md](CLAUDE.md)|作業ルール（worktree、検証の約束、文書の書き方）。手順は `.claude/skills/` の3スキル|
|[book/index.md](book/index.md)|36章の本文への全リンク、学習経路、章の外（掘り下げ資料・入口・付録）へ降りる段|
|[book/deep-dive/](book/deep-dive/README.md)|章の外の掘り下げ資料3つ。[ソルバー](book/deep-dive/solvers/index.md)（35ページ）と[最適化・スイープ・同定](book/deep-dive/optimization/index.md)（40ページ）、[熱流体・設備の物理](book/deep-dive/hvac/index.md)（39ページ。演習16本。omc の結果は手元の1.28.0-dev.beta.2で、1.27.2では未実行）。計画中の4つ目は[Modelica 言語と道具](book/deep-dive/language/index.md)（計画28ページ、書いたページ17）|
|[book/start/browser.md](book/start/browser.md)|インストール無しでブラウザで RC を動かす入口（章の外、ADR-0009）|
|[book/appendix/notebooks/](book/appendix/notebooks/index.md)|付録 A: Notebook で学ぶ（OMNotebook・Jupyter（Julia）・marimo、4ページ、ADR-0010）|
|[src/marimo/](src/marimo/README.md)|章ごとのノート36本と掘り下げ資料のノート48本（合わせて84本）|
|[book/chapters/](book/chapters/)|日本語Markdownの章別本文|
|[cards/](cards/)|章ごとの復習カード（`<章>.yaml`）と、その根拠（`evidence/<章>.json`、見出しと原文の抜き書き）。照合は [tests/test_cards.py](tests/test_cards.py)|
|[slides/index.html](slides/index.html)|生成済みスライドの入口|
|[slides/chapters/](slides/chapters/)|章ごとのHTML、ページURL直リンク|
|[slides/assets/](slides/assets/)|共通CSS/JS、固定版Mermaidとライセンス|
|[book/exercises/](book/exercises/)|章ごとの問題・ヒント・解答・評価基準|
|[book/glossary.md](book/glossary.md)|用語|
|[book/references.md](book/references.md)|一次情報の参照先|
|[doc/setup/hostinger.md](doc/setup/hostinger.md)|過去のHostinger VM移行手順（当時の記録）|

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
|[外部ライブラリ例](src/Modelica/external/README.md) / [verify-buildings.mos](src/Modelica/external/verify-buildings.mos) / [verify_buildings.py](src/Modelica/external/verify_buildings.py)|Buildings v12.1.0 の SimpleHouse を CI の OpenModelica で検査・1 日実行し、室温・暖房・エネルギー収支を確かめる（S025）。IBPSA の PlugFlowPipe と AixLib の SimpleRoomOneElement は verify-ibpsa.mos・verify_ibpsa.py・verify-aixlib.mos・verify_aixlib.py（S107）。MSL基礎と分離|
|[ThermalPlant.mo](src/Modelica/ThermalPlant/ThermalPlant.mo) / [export.mos](src/Modelica/ThermalPlant/export.mos)|設備FMUの生成元とコマンド。CI の `openmodelica` ジョブで FMU を生成・照合（S012、[verify.mos](src/Modelica/verify.mos) / [verify_results.py](src/Modelica/verify_results.py)）|
|[fmu_run.py](src/Python/examples/fmu_run.py)|FMPyで入力CSVから出力CSV/SVGを得る|
|[Rust README](src/Rust/fmi-feedthrough/README.md)|Linux x86_64のFMI2 CS raw FFI例、数値例、build/test|
|[SystemStructure.ssd](src/Python/ssp/SystemStructure.ssd)|2つのFMUの接続構成|
|[parameters.ssv](src/Python/ssp/resources/parameters.ssv) / [mapping.ssm](src/Python/ssp/resources/mapping.ssm)|SSPパラメータ値と名前割当|
|[SSP builder](src/Python/ssp/build_ssp.py)|アーカイブ構築/参照検査、任意XSD検証。SSP実行器ではない|
|[Rumoca例](src/Modelica/rumoca/README.md) / [verify_decay.py](src/Modelica/rumoca/verify_decay.py)|最小Modelica入力 Decay.mo を Rumoca v0.10.4 の CLI で解き、解析解と比べる（CI の `rumoca` ジョブ、S025）。大きなモデルは未検証|
|[controls/extended.py](src/Python/controls/extended.py)|PID・状態機械・1step MPC・安全モック|
|[controls/modbus_loopback.py](src/Python/controls/modbus_loopback.py)|loopback限定Modbus TCP FC03読取。実設備不可|
|[controls/learning.py](src/Python/controls/learning.py)|時刻同期・利得推定。模擬優先度は adapters.py に一本化|
|[controls/fmu_bridge.py](src/Python/controls/fmu_bridge.py)|実Feedthrough FMUをPIDとMockPlantへ接続。設備FMUではない|
|[OpenFOAMケース説明](src/OpenFOAM/solid-slab/README.md) / [check.py](src/OpenFOAM/solid-slab/check.py) / [convergence.py](src/OpenFOAM/solid-slab/convergence.py) / [check_coupling.py](src/OpenFOAM/solid-slab/check_coupling.py)|Foundation12のsolid slab。CIの `openfoam` ジョブで実行し、解析解と1次元モデルと比べ（S011）、格子・刻みの収束とCFD-0D連成の収支を確かめる（S015）|
|[openfoam/coupling.py](src/Python/openfoam/coupling.py)|2集中容量の代用交換。OpenFOAM solverではない|
|[openfoam/field_adapter.py](src/Python/openfoam/field_adapter.py) / [run_field.py](src/Python/openfoam/run_field.py)|Foundation12形式ASCII fieldの指定patch熱流束読取・0D更新・T書戻しと交換driver。規約はCFD内向き正・時刻は終了時刻。fixtureは[合成値](src/OpenFOAM/fixtures/synthetic-field/)。CIの `openfoam` ジョブで実CFDと連成して確認（S015）。複数面の並び順は未確認|
|[独立C製熱FMU](src/C/thermal-fmu/README.md)|1R1C室のFMI2 CS検証用FMU（OpenModelica生成ではない）。build.pyで`data/cache`へ生成|
|[preCICE と OpenFOAM adapter](src/OpenFOAM/precice-slab/README.md) / [run.py](src/OpenFOAM/precice-slab/run.py) / [check.py](src/OpenFOAM/precice-slab/check.py)|ESI の OpenFOAM v2606 の固体スラブ（`laplacianFoam`）と熱FMUを、preCICE の OpenFOAM adapter v1.4.0（ソースからビルド）で連成。CIの `precice-openfoam` ジョブで実行（S020、[ADR-0004](doc/adr/0004-precice-openfoam-esi.md)）|
|[preCICE連成](src/Python/precice/README.md) / [run.py](src/Python/precice/run.py)|熱FMU（fmiprecice）とヒーター（pyprecice）の連成。CIの `precice` ジョブで実行（S010）。手元には未導入|
|[ESP32 Modbus](src/Rust/esp32-modbus/README.md)|Modbus RTU読み取り専用スレーブの中核（no_std）。ホスト試験とESP32-C3のビルド。実機は未実行（S008）|
|[Julia](src/Julia/rc_euler.jl) / [Zig](src/Zig/rc_euler.zig) / [Go](src/Go/rc_euler/main.go) / [Elixir](src/Elixir/rc_euler.exs) / [Gleam](src/Gleam/rc_euler/gleam.toml)|`data/basics/basics.csv` のRCオイラーを再現する薄い例（S007）。照合は [tests/test_lang_examples.py](tests/test_lang_examples.py)|
|[controls/thermal_closed_loop.py](src/Python/controls/thermal_closed_loop.py)|C製熱FMU＋PIDの閉ループ。結果は[data/thermal-native/](data/thermal-native/)|
|[controls/protocol_loopback.py](src/Python/controls/protocol_loopback.py)|BACpypes3 ReadPropertyとXKNX tunnelling frameの127.0.0.1限定UDP例。依存は[requirements-protocols.txt](src/Python/controls/requirements-protocols.txt)|

## 再現・検証・引き継ぎ

- [mise.toml](mise.toml) / [mise.lock](mise.lock): 道具の版とタスク（`setup`・`check`・`lang:test`・`rust:test`・`fmi:test`・`browser:test`・`docs:check`・`marimo:check`・`explainers:{build,check,excalidraw}`・`site:{build,check}`）。[ADR-0003](doc/adr/0003-toolchain-and-ci.md)。
- [.github/workflows/ci.yml](.github/workflows/ci.yml): GitHub Actions の15ジョブ（core・lang・rust・fmi・protocols・precice・precice-openfoam・openfoam・buildings・rumoca・openmodelica・browser・marimo・ibpsa-aixlib・site）。

- [site/](site/): `book/` の Markdown を直接読む Astro の静的サイト（S120、[ADR-0008](doc/adr/0008-astro-site.md)）。検査は [tests/test_site_build.py](tests/test_site_build.py)。
- [scripts/setup.sh](scripts/setup.sh): 固定依存のコアセットアップ。
- [scripts/build_slides.py](scripts/build_slides.py): 本文から章別HTMLを生成。
- [scripts/validate_repository.py](scripts/validate_repository.py): 章数・ローカル参照・カタログ等の静的検証。
- [scripts/validate_all.sh](scripts/validate_all.sh) / [validate_all.py](scripts/validate_all.py): コアと任意統合テスト。
- [scripts/fetch_reference_fmu.py](scripts/fetch_reference_fmu.py): 公式FMUとSSPスキーマを固定ハッシュで取得。
- [scripts/environment.py](scripts/environment.py) / [doc/reports/environment.json](doc/reports/environment.json): 実行環境検出。
- [scripts/handoff.py](scripts/handoff.py): manifest・patchの生成と整合性検証。
- [tests/](tests/): 単体・回帰・ブラウザ検証。群は [validation_groups.json](tests/validation_groups.json)。任意依存テストのskipは成功に含めない。
- [doc/reports/validation.md](doc/reports/validation.md): 親の統合検証。担当別報告へのリンクを含む。
- [HANDOFF.md](HANDOFF.md): ブランチ・worktree・CI・再開手順・manifestの作り方・残作業。
- [handoff/manifest.json](handoff/manifest.json) / [handoff/worktree.patch](handoff/worktree.patch): 移行用の生成物。編集後は必ず再生成する。
- [CONTRIBUTING.md](CONTRIBUTING.md) / [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md): 共同作業・安全・配布条件。
- [LICENSE](LICENSE): Apache License 2.0 の全文（リポジトリの所有者が書いたもの。第三者のものは元のライセンス）。[ADR-0005](doc/adr/0005-license-apache-2.md)。

## 総合例と追加アダプタ

- [hvac_capstone.py](src/Python/examples/hvac_capstone.py): 1R1C室と固定COP、3制御方式を同じ合成入力で比較。PIDは `controls/extended.py` の `PID`（出力上限 `out_max` を kW で渡す。S028で内蔵の写しを統合）。
- [parameter_sweep.py](src/Python/examples/parameter_sweep.py): 成功値と失敗理由をCSVに分離して保存。
- [ompython_example.py](src/Python/examples/ompython_example.py): OpenModelica API呼出例。omc未導入のため未実行。
- [data/hvac/](data/hvac/): 総合例の時系列・電力量/快適性・保存残差とSVG。
- [src/Python/hvac/](src/Python/hvac/): 熱流体・設備の物理の掘り下げ資料の実験16本（標準ライブラリだけ）。結果は `data/hvac-*/`（CSVとSVG）、omc で実行した記録10本は `data/hvac-*-omc/`（手元の1.28.0-dev.beta.2。1.27.2では未実行）。上の `data/hvac/` は総合例で別。
- [controls/adapters.py](src/Python/controls/adapters.py): KNX DPT9 codec、BACnet priority mock、Modbus値からFMU変数への単位写像。
- [受入指摘への対応](doc/reports/acceptance-fixes.md) / [総合演習検証](doc/reports/repro-capstone-validation.md) / [UI再検証](doc/reports/ui-final-validation.md): 検証と残課題。

## 開発文書と記録

- [doc/plan/rebuild.md](doc/plan/rebuild.md): 再構築の計画と進捗（正本）。[doc/adr/](doc/adr/): 設計判断（0001構成、0002外部ツール、0003道具とCI、0004preCICEとOpenFOAM（ESI系）、0005ライセンス、0006サブエージェントの既定・作者メール・Python の許可、0007 MSL 4.1.0、0008 Astro のサイト、0009 ブラウザの入口、0010 Notebook の付録）。
- [doc/sessions/](doc/sessions/README.md): セッションごとのスライド（`slides.html`）と解説書。[doc/assets/](doc/assets/): そのスライドの共通CSS/JS。
- [doc/audit/](doc/audit/2026-11-08-ponytail-audit.md): 全体監査と、2026-12-17 の掘り下げ資料・付録の監査（5本）。2026-12-25〜26 の熱流体・設備の物理の資料の独立の監査（9本）とページをまたぐ整合の点検（1本）。上流へ知らせる候補は [doc/reports/2026-12-17-upstream-candidates.md](doc/reports/2026-12-17-upstream-candidates.md)。[doc/research/](doc/research/integrations-2026-11-08.md): 調査と出典台帳。[doc/reports/](doc/reports/STATUS.md): 検証報告（日付つきは当時の記録）。
- [log/work/](log/work/_TEMPLATE.md): 作業記録（1セッション1枚）。[.claude/skills/](.claude/skills/start-session/SKILL.md): `/start-session`・`/finish-session`・`/session-docs`。

## Gitに含めないもの

`.venv*`、`data/cache/`、`target/`、ブラウザ取得物とスクリーンショット、調査用全文取得キャッシュ、使い捨て編集スクリプト、秘密情報。キャッシュの存在を新環境の前提にせず、任意依存の取得コマンドを使う。テスト生成物は検証報告と区別する。
