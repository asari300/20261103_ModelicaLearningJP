# 実装要件（ユーザー依頼の実行用要約）

唯一の作業先 `/opt/data/monorepo/Chaos/ModelicaLearningJP`。その `.git-worktree/rebuild-terra/` で実装する。旧 /root パスと /opt/data/ModelicaLearningJP は使わない。実装モデルTerra、Effort Medium希望（実値未確認なら未確認と記載）。実物を作り実行し、計画だけで終了しない。

## 成果物
README.md、HANDOFF.md、FILES.md、CONTRIBUTING.md、THIRD_PARTY_NOTICES.md、.gitignore、docs/index.md、docs/chapters/01〜36、docs/setup/、docs/references.md、docs/glossary.md、slides/index.html、slides/chapters/、共通slides/assets/、catalog/libraries.jsonと生成libraries.mdとcompatibility.md、examples/modelica/ModelicaLearningJP、examples/python,rust,fmi,ssp,openfoam,rumoca,controls、exercises/、data/、scripts/、tests/、reports/STATUS.mdとvalidation.md、handoff/manifest.jsonとworktree.patch。LICENSEは所有者が配布条件を決めていないので勝手に選ばない。

## 36章（最低36章、HTML最低8枚/章、内容優先・増加可）
01 全体像と学習経路: 初級・実務・研究
02 実行環境: Linux/Hostinger、OM、Python、Rust、任意依存
03 Modelica文法: class/model/package、parameter、equation/algorithm、単位
04 非因果: potential/flow/stream、接続方程式、方程式数
05 数値: ODE/DAE、初期化、インデックス、剛性、ソルバ、許容誤差
06 設計: 継承、replaceable/redeclare、修飾、partial、package
07 MSL: Blocks/Electrical/Mechanics/Thermal/Fluid/Media
08 MSL演習: RC、ばね質点、熱容量、解析解比較
09 Fluid/Media: 境界、圧損、流向反転、媒体/物性
10 建物熱: 外皮、内部負荷、気象、ゾーン、簡略化限界
11 Buildings: 入手・互換性、最小例、空調制御、公式例実行
12 IBPSA: 共通基盤、利用、派生関係と実依存を区別
13 AixLib: 建物設備地区、依存と適用判断
14 ClaRa: 蒸気水/プラント/地域熱、室内空調と同一視しない
15 VCLib等: 正式プロジェクトと実装言語を特定、VCLibPyと混同禁止、冷媒/圧縮機/ヒートポンプ
16 ライブラリ比較: 目的/粒度/媒体/ツール/難度/ライセンス/検証/選定例
17 他分野: Chemicalを特定、化学反応、電気電力、機械制御熱エネルギー
18 FOSSEE: 普及活動とライブラリ区別、公開演習/flowsheets/書籍例、再利用条件
19 IDE史: Dymola/OMEdit/JModelica/Impact/System Modeler、年は一次情報があるもののみ
20 FMI: FMI2/3、ME/CS/SE、FMU構造、OS/ABI
21 FMU生成検証: 元Modelica/コマンド、単位、初期化、参照比較
22 Python: OMPython/FMPy、入力時系列、CSVと図、掃引、失敗処理
23 Rust: 実在crateまたはFFI、ライセンス/FMI版確認、所有権/終了解放/エラー
24 SSP: SSD/SSV/SSM、正しいarchive構造/接続/parameter、構造検証と実行器成功区別
25 連成: master、刻み同期、代数loop、rollback、安定性
26 OpenFOAM: 系統/版固定、0D/1D–3D、温度熱流/面積符号単位刻み、保存則、adapter、模擬成功をCFD成功と呼ばない
27 Rumoca: 公式対象、導入、対応構文/出力、最小モデル、完全コンパイラ代替と断言しない
28 制御: PID/state machine/MPC、飽和/anti-windup、比較
29 Modbus: register、型/byte order/単位、模擬serverとFMU adapter
30 BACnet: object/property/単位/書込priority、模擬device
31 KNX: group address/DPT/KNXnet-IP/gateway
32 統合: FMU plant/control/adapter分離、timeout/reconnect/stale/range/manual-auto/safe output、sim-timeとwall-time
33 検証推定: 保存則、回帰、同定、感度、不確かさ、最適化
34 知財事例: 国内外の具体的主体/名称/年/用途/一次URL/Modelica-FMI関係、特許公開番号、許諾と公開を区別、未確認は明記
35 流通: 実在配布経路、再配布/物性依存/OS ABI、hash署名metadata/CI、完全IP保護とは言わない
36 総合: HVAC/ヒートポンプ、digital twin、HIL/SIL、BOPTEST、EnergyPlus、MPC、data assimilation、QA/team、学習順

## 各章必須
日本語の実質的な本文。学習目標/前提/時間、原理/用語/式の変数と単位、具体例と相対コードリンク、Mermaid図と文章説明、実行手順/期待結果/よくあるエラーと対処、演習/ヒント/解答または評価基準、制約/対応版/確認日/一次出典。リンク集・同一テンプレート埋めただけは禁止。

## カタログ
公式一覧を調査起点とし完全網羅と断言しない。建築/HVAC/地域熱/冷凍/物性/化学/電気/電力/蓄電池/水素/機械/車両/航空/制御/最適化を地図化。JSON必須キー: id,name,category,implementation_language,purpose,official_url,repository_url,documentation_url,license,version_checked,checked_at,maintenance_status,msl_version,supported_tools,dependencies,fmi_support_evidence,strengths,limitations,first_example,sources,verification_status。未知=null/未確認。FMIはライブラリとexporterとexternal function制約を分離。Buildings/IBPSA/AixLibのコード共有とload依存を分離。公式本文を読んで裏付ける（検索snippetだけで断言禁止）。URL/API/version/results捏造禁止。

## 共通HTML
Learn用途、日本語可読性・高contrast・focus・mobile・print。共通CSS/JSを先に作り数章見本検証後展開。全章+章内ページ一覧button/現在位置、code-only copy button/成功失敗通知/Clipboard不可時の代替、前後・keyboard・番号・URL hash直リンク、Mermaid flowchart/sequence/state/class、本文/コード/前後章リンク。ローカル資産優先、第三者版/license記録。CDNならoffline制約明記。生成済HTMLをcommit。依存固定、生成再現。file://とHTTPの違い、HTTP serverコマンド。

## 実装・検証
Modelica: RC、ばね質点、熱容量、室温制御、単純流体回路。単位/初期値、外部libはMSL例と分離。解析解と数値解比較。
Python venv/固定依存、Rust Cargo.toml/Cargo.lock。大規模ツール/商用品無断導入不可。合成小規模データseed/単位/生成法。秘密/個人情報なし。通信はloopback/mockのみ、実設備書込禁止。mockテストと実protocol通信別々に記録。
検証は日時timezone/版/command/result/reasonを保存し「実行して合格」「実行して失敗」「静的確認のみ」「依存不足で未実施」を区別。章数/link/asset/catalog、HTML実ブラウザ目視と自動を区別、Modelica、Python、Rust、FMI lifecycle/数値、SSP構造、protocol変換/timeout、CFD保存則。テスト先行RED-GREENで実装、基礎例は実行可能なものを実行。

## Git/引継ぎ
削除/強制上書き/履歴リセット/force push禁止。専用branch保存、親がcommit/pushを管理。STATUSを段階更新。HANDOFF:目的/現在地、構成版理由、実パスbranchSHAremote、コード/dirty/untracked/data、Hostinger clone/setup/serve/test、実行済失敗未検証、優先次作業、認証等制約、再開prompt。
manifest: relative path/bytes/SHA256/time/Git基準、selfとarchives除外。patch: 基準に対するstaged+unstaged tracked diff、selfと配布物を除外、untrackedは直接ファイル+manifest保全。空patch可。ZIP必須でない。README/FILESは存在するファイルだけ列挙。pushはremote/SSH確認後、remote SHA照合で成功判定。

## 調査対象リンク
ユーザー指定共有チャット: https://chatgpt.com/s/cx_6aec181828c08191b48c5d27edf2edd4 （既存web_extractは抽出非対応。本文未取得、再試行が必要）
参考: https://github.com/asari300/20261018_GlobeMode.git （worktree配置参考）
送信先: https://github.com/asari300/20261103_ModelicaLearningJP.git
