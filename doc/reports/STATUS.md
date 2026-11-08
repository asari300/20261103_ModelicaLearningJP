# STATUS — 教材版保存・残課題あり

更新: 2026-11-08 UTC（下表は2026-11-06時点＋本節の追加）。過去成果物の復元ではなく新規再作成。実装モデルはユーザー許可のgpt-6.1-terra、Effort実値は未確認。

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
4. SSP実行器、外部ライブラリ/Rumoca/Spawn/BOPTESTを版固定して追試する。
5. 特許原公報・IDE年表・個別ライブラリ版/配布条件を追加調査する。

[検証結果](validation.md) / [引き継ぎ](../../HANDOFF.md) / [学習目次](../../book/index.md) / [元要件](REQUIREMENTS.md)
