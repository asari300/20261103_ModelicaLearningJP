# STATUS — 教材版保存・残課題あり

更新: 2026-11-19（再構築 S001〜S046 の後の現状を先頭の節にまとめた。それ以降の節は当時の記録）。過去成果物の復元ではなく新規再作成。2026-11-08 以前の実装モデルはユーザー許可のgpt-6.1-terra、Effort実値は未確認。

**2026-12-23 の追記（S171）**: 以下の表は 2026-11-19 の時点の記録で、その後に増えたものは表に入れていない。2026-12-23 に実物を数えた範囲は、章 36（スライド 489 枚）、章の外にソルバーの掘り下げ資料 35 ページ・最適化の掘り下げ資料 40 ページ・付録 A 4 ページ・入口 1 ページ、marimo のノート 69 本（章 36・掘り下げ 33）、CI 15 ジョブ。実行した範囲と未実行の範囲は [README](../../README.md) の「検証済みの範囲」と、日付つきの監査報告（`doc/audit/2026-12-17-*.md`）を見る。

**2026-12-26 の追記（S246）**: 上の S171 の数のあとに、掘り下げ資料の 3 つ目が書き上がった。実物を数えた範囲は、熱流体・設備の物理の掘り下げ資料 39 ページ（演習 16 本・117 問、監査 9 回・確認済みの指摘 191 件。段は L1 9・L2 18・L3 12）。監査は、書き手と別のワーカーが、失敗する試験か再計算で再現してから直したもの（未対応は 1 件）。実行した範囲は、標準ライブラリだけの Python の実験と、手元の omc 1.28.0-dev.beta.2 の記録 10 本で、教材と CI が固定する omc 1.27.2 では未実行（[README](../../README.md) の「検証済みの範囲」）。上の S171 の数は、その日の記録として書き換えない。

## 再構築後の現状（S001〜S046、2026-11-19）

構成は `src/<言語>/`・`book/`・`doc/`・`log/`（[ADR-0001](../adr/0001-directory-layout.md)）、道具は mise、検査は GitHub Actions の15ジョブ（S120 で `site` を足した）（[ADR-0003](../adr/0003-toolchain-and-ci.md)）。詳しい進捗は [計画](../plan/rebuild.md)、読み方の入口は [README](../../README.md)。区分は実行した（手元またはCI。実FMU・実CFD・実連成ライブラリを含む）/ 合成fixture / loopback / 未実行。

|区分|対象|結果（出典）|残り|
|---|---|---|---|
|実行した|core の試験|S013 の時点で48件合格・FAIL 0・SKIP 0（`mise run check`）。その後の S014〜S029 で増え、2026-11-19（S044・S045 の統合時）の `mise run check` は core 122件合格・FAIL 0・SKIP 0（S043 の統合時は118件、S041 の統合時は113件、S034 開始時は収集で90件。S032〜S043 が試験を足した。現在の件数は `mise run check` の出力を見る）。FMI 9・SSP 5・protocols 8・Rust・lang は main a7f5f05 のマージ後に親が手元で確認|ブラウザ試験（7件、S005）は S021 から CI の `browser` ジョブで回る（run 42462334376 で7/7）。実プリンタ・実モバイル・OS clipboard は未実行|
|実行した（CI）|12ジョブ|run 42466555449（feature/s025）で、2 回目の試行（`gh run rerun --failed`。1 回目は github.com の 504 で fmi と precice が落ちた）にすべて成功（core・lang・rust・fmi・protocols・precice・precice-openfoam・openfoam・buildings・rumoca・openmodelica・browser）。それまでの10ジョブは run 42465100400、9ジョブは run 42462334376、8ジョブは run 42459071712|—|
|実行した（CI）|2026-11-19 の S030〜S045 の push 後の run（6 回）|S030（main 2826227）の run 44449999172: 10ジョブ成功、`openfoam` と `precice` がインストールの step で18〜19分止まり、親が取り消した（cancelled。当時の ci.yml に timeout は無かった）。S031〜S037（main ca46385）の run 44451724135: 11ジョブ成功（`openfoam`・`precice-openfoam`・`openmodelica`・`buildings` を含む）、`precice` だけが「libprecice 3.4.1 を入れる」の `apt-get install`（Ubuntu のミラーからの依存の取得）で `timeout-minutes: 10` に達して cancelled、全体の結論は cancelled。S041 までを取り込んだ main 1e4561d の run 44454478529: 11ジョブ成功（`precice` を含む）、`openfoam` だけ failure（「OpenFOAM 12 を入れる」の取得が遅い Ubuntu のミラーで300秒の上限を3回とも超えた）。全体の結論は failure。S042・S043 を取り込んだ main e89f091 の run 44457222808 は 2 回の試行とも 11ジョブ成功（`openfoam` を含む）、`precice-openfoam` だけ failure（「OpenFOAM v2606 を入れる」で `dl.openfoam.com` のスクリプトが HTML で返り（`curl -f` は成功。HTTP の状態はログに出ない）、root の bash に流して exit 2。親が手元から取ると正しいスクリプトが返るので、runner からの取得にだけ HTML が返っている可能性がある。原因【未確認】。S044 が先頭 `#!` の確認と、違うときの状態・先頭 20 行のログ出力を足した）。S044 を取り込んだ main 222c1d4 の run 44458511976 は、1 回目の試行で **12ジョブすべて成功**（`openfoam` 176 秒・`precice-openfoam` 184 秒・`openmodelica` 98 秒・`precice` 96 秒・`browser` 94 秒・`lang` 62 秒ほか）。S044 の新しい step は 1 回目の取得で `HTTP 200 type=application/x-sh` を受け取りスクリプトを実行でき、`scripts/apt-install.sh` は 7 つの step で通った。S045 を取り込んだ main e3d7e9e の run 44459563568 も 1 回目の試行で **12ジョブすべて成功**し、`openfoam` と `precice` で 1 回目の取得が時間切れになって S043 のミラーの切り替えが実際に動き、2 回目で通った（`openfoam` 426 秒、`precice` 256 秒、`precice-openfoam` 333 秒）|確かめられていないこと: S044 の取り直しと HTML の診断の出力（run 44458511976・44459563568 とも HTML が返らなかった）。run 44457222808 で runner に HTML が返った原因は【未確認】|
|実行した（CI）|外部 Modelica ライブラリ Buildings v12.1.0 の `Buildings.Examples.SimpleHouse`（OpenModelica 1.27.2、S025）|run 42466555449: checkModel 成功。室温 19.84〜22.00 ℃、暖房は 20〜22 ℃のヒステリシスどおり、壁のエネルギー収支は C ΔT 1.403e7 J とポートの積分 1.405e7 J で一致、放熱器 5.10e7 J と加熱器 5.17e7 J。実行時間は run 42465933711（S025 の最初の run で、物理の検査は落ちたが omc の step は成功）で 12 秒（`time` の real 12.12 s、コンパイル 3.4 s、積分 0.12 s）。run 42466555449 の real は 16.3 s、6 つの run の real は 11.7〜21.6 s|1 日だけ。年間、他のクラス、付属の参照結果との比較は未実行|
|実行した（手元と CI）|外部 Modelica ライブラリ IBPSA（commit 7d578c0）の `Fluid.FixedResistances.Examples.PlugFlowPipe` と AixLib v3.0.1 の `ThermalZones.ReducedOrder.Examples.SimpleRoomOneElement`（OpenModelica 1.27.2、2026-12-03、S107）|手元: checkModel 成功（343 式・816 式）、PlugFlowPipe は 1000 s を全体 2.9 秒、出口が階段の中ほどを超える時刻が 100 + rho A L / m_flow = 360.64 s と一致。SimpleRoomOneElement は 1 年を 6.8 秒（全体 10.2 秒）で、部屋のエネルギー収支が流れた量の 0.01 % 以内。CI の `ibpsa-aixlib` ジョブは、IBPSA・AixLib が run 47007480352（main f9d8fc2、S107 のマージ、2026-12-03。14/14 成功）、同じジョブが足した Chemical v2.0.0 `HeatingOfWater`（264 式）・PowerSystems v2.0.0 `Introductory.Units`（208 式）が run 48304977822（main 4ef0ad1、14/14 成功）で成功した。S117 の OMChemSim `Heater`（347 式）・VirtualFCS v3.0.1 `CycleBatteryCell`（253 式）を含む 6 例は run 48416949005（main 69c378a）の同ジョブで成功し、この run 全体は `precice` が開始されず failure（ほかの 13 ジョブは成功）|OMChemSim・VirtualFCS は、run 全体が成功した記録が無い（ジョブ単位の成功のみ）。年間の実建物の性能ではない（冷房も遮光も無い例）。ClaRa（TILMedia ClaRa 1.9.0 を足した `StaticCycles.Check.TestStacy1`）は手元だけで、CI では未実行|
|実行した（CI）|Rumoca v0.10.4 の CLI で `Decay.mo`（S025）|run 42466555449: solve IR は状態 1・パラメータ 1、解析解との最大差 1.9e-7|ソースからのビルド、MSL などの大きなモデルは未実行|
|実行した|公式 Feedthrough FMU（FMI 2 CS）と C 製熱FMU|Rust の実FMU試験が `t=1 output=2`（S009）。熱FMUの閉ループ3600 sは 293.051902 K / 354647.194924 J（下の2026-11-08整理時点）|OpenModelica生成FMUではない。Linux x86_64のみ|
|実行した（CI）|preCICE の連成|run 42457940336: 362行、T_end 297.316666667 K、解析的な定常値との差 5.68e-14 K（S010）。Modelica 由来の FMU（既定のオイラー版と CVODE 版）を Room にしても同じく 5.68e-14 K（S018、run 42461793763。TEnv は設定で 293.15 K を明示）|手元には preCICE 未導入。preCICE と OpenFOAM の結合は下の S020 の行
|実行した（CI）|OpenFOAM Foundation 12 の `solid-slab`（実CFD）|run 42458286935: 100 s で解析解との差 0.1124 K、1次元モデルとの差 4.9e-4 K、定常で 0.001 K（S011）|—|
|実行した（CI）|preCICE の OpenFOAM adapter（v1.4.0、ESI の OpenFOAM v2606）で固体スラブと熱FMUを連成（S020）|run 42463173336: 2000窓を完走、室温 308.944657 K（定常値 309.197619 K の 0.25 K 手前）、独立モデルとの差は室温 9.9e-12 K・固体 5.1e-10 K、固体の収支のずれ 4.8e-11（相対）。Foundation 12 の apt には adapter のビルドに要るヘッダが無く止まる（run 42463390822、ADR-0004）|複数面のパッチでの面の並び順、Foundation 12 をソースから入れてのビルド|
|実行した（CI）|`solid-slab` の格子と刻みの収束|run 42460522590（S015、feature ブランチ）: 刻み 0.0125 s で 20/40/80 セルの解析解との差 0.098342/0.024771/0.0063351 K、比 3.970・3.910。40セルで刻み 1→0.125 s、解の差の比 2.002・2.001|メッシュのより細かい収束|
|実行した（CI）|CFD（OpenFOAM 12）と0Dの連成（`run_field.py` + `field_adapter.py`）|run 42460522590: 10 s ごと300区間、hot 壁からの 1.35799e7 J に対し蓄熱の合計 1.35798e7 J（累積のずれ 9.7e-6）、0D 302.793333 K まで単調上昇、独立モデルとの差は固体 7.5e-5 K・0D 1.9e-5 K|複数面の並び順は未確認|
|実行した|5言語（Julia・Zig・Go・Elixir・Gleam）|各251行、`basics.csv` との最大差 0.0（S007。CI の `lang`）。Julia・Go・Zig から C 製の熱 FMU の共有ライブラリを直接呼び（Julia は `ccall`、Go は cgo の `dlopen`、Zig は直接リンク）、60 刻みとも解析解と 1e-9 K 以内（S023、run 42463518569）。Elixir・Gleam からも C の NIF 経由で同じ（S024）|—|
|実行した|ESP32 の Modbus RTU 読み取り専用スレーブの中核（Rust、no_std）|ホストで単体試験 7件、ESP32-C3 の target でビルド（S008。CI の `rust`）|**実機（基板・RS-485）は未実行**|
|loopback|Modbus TCP FC03、BACnet ReadProperty（BACpypes3 0.0.110）、KNX tunnelling（XKNX 3.15.0）|127.0.0.1限定。protocols 8件合格。BACnet のポートはOSが選ぶ（S005）|BACnet WriteProperty のwire検証、完全XKNX client、実機|
|合成fixture|OpenFOAM の ASCII field adapter の単体試験（規約は S005 で1つに統一）|合成fieldで符号・保存則・不正入力を検査|実CFDの出力での連成は上の行|
|合成fixture|総合例（1R1C＋固定COP、3制御方式。PIDは `extended.PID` に統合、S028）、掃引、SSPの構造|合成入力。SSP実行器は未実行|実冷媒サイクル・実測建物の検証ではない|
|実行した（CI）|OpenModelica / MSL 4.1.0（8モデル、設備FMU生成）|OpenModelica 1.27.2 で `checkModel` 8件成功。RC・減衰ばね・熱容量と解析解の差は 2.7e-6 / 1.2e-5 / 3.6e-4、MSL部品版と方程式版の差は 0 / 6e-16 / 4e-4、RoomControl は 292.650〜293.650 K で切替127回、FluidCircuit は 14.6 kg/s。Modelica生成の CS FMU は通信刻みの陽的オイラー法で進み（漸化式と 5.68e-14 K で一致）、刻み 10 s で解析解と 0.96 K、1 s で 0.0924 K（run 42459071712）|CS FMU の積分法は既定が陽的オイラー。`--fmiFlags=s:cvode` で CVODE にすると刻み 10 s で解析解と 5.79e-4 K（S014、run 42459651986）。Modelica 由来の FMU でも同じ PID 閉ループを CI で回した（S016、run 42460560782）。既定（陽的オイラー）版は手元のオイラー法の閉ループと一致（差 0 K、C 製との差 0.0239 K）、CVODE 版は C 製と 0.0127 K（入力を切り替えた刻みで一度だけ −0.042 K の差が入り、その後は植物の応答（1 刻みで 0.903 倍）で減る。切り替える前は 3e-4 K 以下（S017、run 42460846215）。入力の変化で積分器を初期化し直していないためと推定【未確認】）|
|未実行|FlowDesigner・MuJoCo・Isaac Sim/Lab|保留または今は採らない（[ADR-0002](../adr/0002-external-integrations.md)）|使い道か資料が示されたら見直す|
|未実行|実設備・実機通信、BOPTEST、Spawn、HIL|実設備への書込みは禁止|版を固定した追試|

監査（[doc/audit/2026-11-08-ponytail-audit.md](../audit/2026-11-08-ponytail-audit.md)）は S004・S005 で主な指摘を直した。PID の統合（教材の数値が変わる）は S028 で済んだ（PID の電力量 46.63 → 46.57 kWh）。熱FMUの変数番号は S016 で名前で引く形にした。Git の状況は [HANDOFF](../../HANDOFF.md)（正本は `main`）。

以下の節は当時の記録で、「Git・再開」の `rebuild-terra` の記述や試験の件数は古い（置き換え済みの数字は上表を優先する）。

## 2026-11-08 整理時点

2026-11-06の追加3担当（Terra）が完了し、親が統合・全体再検証した（2026-11-08 04:3x UTC）。独立レビュー担当2件はHTTP 429で実行されず、**第三者レビューは未実施**。

|追加|実装・検証|残り|
|---|---|---|
|C製1R1C熱FMU（FMI2 CS）＋PID閉ループ|FMPy validate問題なし、FMI group 9件合格（新6件含む）。開ループ解析解一致、閉ループ3600 s: 293.051902 K / 354647.194924 J|OpenModelica生成FMUではない。Linux x86_64のみ|
|OpenFOAM ASCII field adapter / run driver|合成fixtureで符号・保存則・他patch保全・不正入力・刻み掃引をcore試験|foamRun/blockMesh不在で実CFD未実行|
|BACnet/KNX UDP loopback|BACpypes3 0.0.110 ReadProperty、XKNX 3.15.0 tunnelling frameで21.5 ℃読取、PROTOCOLS 7件合格|BACnet WriteProperty wire、完全XKNX client、実機は未検証|

以下の表は2026-11-06保存時点。上記3項目の「未実装」表記は本節で置き換える。

## 前回保存時点の到達点

日本語36章、384枚の生成済HTML、章別演習、15件のライブラリカタログ、基礎/総合Python例、Modelicaソース、Rust FMI2例、SSP XML、制御/通信モックとloopback、移行スクリプトを保存。ZIPなしで直接閲覧できる。**要求全体の完全達成とは扱わない**。以下の未実装と依存未検証が残る。

|対象|実装・検証状況|残作業・制約|
|---|---|---|
|36章・演習|本文、図、手順、演習と解答を保存|IDE史の完全年表、個別互換性/ライセンス・特許一次原本の追加照合|
|共通HTML|36章384枚、ローカルMermaid、一覧/移動/hash/コピー代替/印刷|実端末、スクリーンリーダー、実プリンタ、OS clipboardは未検証|
|ブラウザ|6テスト合格。36図の画面/印刷寸法、4種図、遷移を検証|コピー成功経路はAPIスタブ。実コピー成功の保証ではない|
|コア|42テスト合格、skipなし。任意試験を明示分類|新規テストはvalidation_groups.jsonへ登録必須|
|Python基礎/総合|解析解/保存則、1R1C＋固定COP、3制御比較CSV/SVG、掃引を実行|実冷媒サイクル/実測建物の検証ではない|
|Modelica/MSL|方程式例とMSL部品例、package.order/check.mos、熱FMU生成元あり|OpenModelica未導入で構文検査・シミュレーション未実施|
|FMI/Rust|公式FeedthroughをPython/Rustで実行。Python FMI3テスト、Rust実FMU込み6テスト合格|FMI2 CSの限定例。ME/SE実装なし、他ABI未検証|
|SSP|SSD/SSV/SSM、接続・型・単位名比較、5テストと公式XSD合格|実行器未実行。次元換算・SSV単位検査は未実装|
|制御/通信|PID/状態機械/1step MPC、安全モック、Modbus FC03 loopback→FMU、KNX DPT9 codec|KNXnet/IP・BACnet通信、設備FMU閉ループは未実装|
|OpenFOAM|Foundation12ケース候補、独自JSON交換/面積積分/符号/保存則試験|実CFD未実行。OpenFOAM固有field抽出・書戻し接続は未実装|
|調査|公式情報台帳、FOSSEE公開教材具体例、国内外事例と番号の出典|共有チャット本文未取得。特許法的状態/許諾は未判断|
|引継ぎ|README/FILES/HANDOFF、setup/検証/manifest/patchスクリプト|編集後はmanifest再生成・verify必須|

## Git・再開

- 基準ディレクトリ: `/opt/data/monorepo/Chaos/ModelicaLearningJP`
- 実装worktree: `.git-worktree/rebuild-terra`、branch `rebuild/terra`
- 既にremote SHAを照合したチェックポイント: `ab3564927f4ba63d4552d24037725692d137ce7d`
- この文書と最終UI/検証修正は次の保存コミットへ含める。最新の保存SHAはGit履歴、移行基準はmanifestの `git_base` を参照する。文書自身に最終コミットIDを埋め込む循環を避ける。
- ユーザーの進捗監視のため段階commit/pushを実施。force push・履歴リセット・公開設定変更なし。

## 優先する残作業

1. 隔離したOpenModelica/MSL環境で8モデルと設備FMUを実行し、解析解と照合する。
2. 熱設備FMU＋制御器の閉ループ、OpenFOAM固有field adapterを実装し実ツール連成を検証する。
3. 必要な場合にBACnet/KNX loopback模擬device通信を追加する。実設備は別途明示許可が必要。
4. SSP実行器、Spawn/BOPTESTや、CI で実行済みの 6 ライブラリ（IBPSA・AixLib・Chemical・PowerSystems・OMChemSim・VirtualFCS）以外の外部ライブラリを版固定して追試する（Buildings の SimpleHouse と Rumoca の Decay は S025 で CI 実行済み。`ibpsa-aixlib` ジョブの 6 ライブラリは run 48416949005 で成功。ClaRa は手元だけ）。
5. 特許原公報・IDE年表・個別ライブラリ版/配布条件を追加調査する。

[検証結果](validation.md) / [引き継ぎ](../../HANDOFF.md) / [学習目次](../../book/index.md) / [元要件](REQUIREMENTS.md)
