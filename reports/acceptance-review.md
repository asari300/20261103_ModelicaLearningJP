# 独立受入レビュー（保存前スナップショット）

- 2026-11-05 10:41 UTC 頃、`rebuild/terra`、HEAD `cf8fb15483c4c516fcb40af90c6142b6fd409aa4`、並行作業中の未コミット差分を含む。実行モデルは runtime metadata の **gpt-6.1-terra / openai-codex**、effort 実値未確認。検収対象はこの時点であり、後続変更・生成物には再検証が必要。
- 凡例：**実装済**＝指定の主体が存在し内容も確認（すべての実行成功を意味しない）、**不足**＝外部依存なしでも補える必要項目が未実装/不十分/誤記、**依存未検証**＝実装候補はあるが外部ツール等での実行は未確認。1行に複数を併記する。見出し数だけで判定しない。引用リンクは根拠への相対パス、行番号は保存時点。
- 一次情報は既存出典台帳と本文の対応を確認した限定レビューであり、外部URL全件の再取得や全引用の逐語照合は未実施。実行ログの過去成功は記録の確認であり本レビューの再実行ではない。UIの既知の隠れ図不具合は別担当のため新規指摘しない。

## 優先リスト

### P0 — 危険・重大誤情報

- この範囲で実証できたP0はなし。設備書込み禁止と、模擬を実設備・実CFDとしない境界は明記されている（`README.md:65-67`、`reports/controls-cfd-validation.md:19-21`）。未検証範囲が安全であるという意味ではない。

### P1 — 必須不足・修正必須

1. **章23に矛盾**：`docs/chapters/23-rust.md:9-10` は「FMUをロードしない」「FFI未検証」と断言する一方、同章21-27行、`examples/rust/src/bin/fmi2-feedthrough.rs:21-53` は実FFIで、`reports/validation.md:13-14` に公式FMU成功記録がある。正常経路の実行記録とLinux x86_64の限定、未検証の異常経路を分けて更新。
2. **SSP検査の過大主張**：`docs/chapters/24-ssp.md:9-10` はコネクタの単位を検査すると書くが、`examples/ssp/build_ssp.py:37-71` は名前・因果性・Real型・接続・パラメータを検査しており単位検査は見当たらない。単位付与と整合検査＋不一致負例を追加するか、少なくとも実態を明記。XSD成功と実行器成功は現状区別されている（同章29行）。
3. **外部ツールなしでも実装可能な連成が欠ける**：OpenFOAMの実ケース候補と面積積分は存在するが、ファイルからの熱流抽出・境界書込み・同期adapter自体は未実装（`docs/chapters/26-openfoam.md:17-24`）。熱設備FMU＋PID閉ループも未実装で、実Feedthrough＋MockPlantは別物（`docs/chapters/32-integration.md:21-28`、`examples/controls/fmu_bridge.py:28-34`）。mockで開発できるadapter契約、形式入出力と負例を補う。OpenFOAM/OMがないことによる**実ツール検証不可**とは分ける。
4. **通信は一部未実装であり単に実機未検証ではない**：Modbus FC03自作loopbackはあるがFMU adapterは未確認/未実装、BACnetのdeviceはメモリ内priority模擬で通信実装なし、KNXのDPT変換・telegram・KNXnet/IP未実装（`docs/chapters/29-modbus.md:20-27`、`30-bacnet.md:17-24`、`31-knx.md:18-25`）。機器接続なしのloopback/mock範囲で必要なadapterとprotocol試験を追加するか、達成不能な点を未実装として残す。
5. **章22の要求不足**：FMPyの時系列・CSV/SVGとエラー検査はあるが、OMPythonの具体的使用とパラメータ掃引がない（`docs/chapters/22-python-fmu.md:6-10,21-30`、`examples/python/fmu_run.py:8-23`）。OMPython呼出例はコードで用意し、実行は依存未検証として分離できる。掃引も基礎的実装・失敗時記録を補う。
6. **章36の総合教材不足**：`docs/chapters/36-integrated-hvac.md:7-29,47-53` はBOPTEST/EnergyPlus、MPC/SIL/HILを区別するが、具体的なHVAC/ヒートポンプ構成・digital twinの状態更新と検証、QA/team役割、学習順および相対コードリンク付き実行例がない。実外部実行を装わず、既存 `examples/controls/` 等と結び付けた小さな具体例・期待結果・限界を追加。
7. **全章共通要件が部分不足**：11–19、27、34–36章の各本文に実質的な例はあるが、共通の「期待結果は境界条件と版を記した再現可能な記録」「矢印は情報・エネルギーまたは作業」等の定型文が残り、例えば `docs/chapters/18-fossee.md:26-30,46-52` は公開演習/flowsheet/書籍例の具体名・URL・再利用条件が未確認、`docs/chapters/19-ide-history.md:50-56` は提供形態の一部を説明するが製品間の歴史・比較は薄い。各章の題材固有の手順、具体的期待値、エラー対処、相対コードリンク/演習と根拠を本文で補う。必ずしも全36章が未完成という主張ではない。
8. **FILES未作成・引継ぎ記述が古い**：要求の `FILES.md` は実在しない（作業時 `nl -ba FILES.md` → No such file）。`HANDOFF.md:23-24,41-53` は大半が未追跡、FFI未検収など過去の状態で、現在の tracked教材・実FMU成功記録と不整合。現状のdirty/untracked、最新HEAD/remote SHA、完了・未実装・依存未検証を保存直前に更新し、実在ファイルのみをFILESに列挙。
9. **manifest/patchは現スナップショットの復元保証にならない**：`python3 scripts/handoff.py verify` は本レビュー時、多数の章・テスト等で mismatch、終了非ゼロ。並行編集で古くなる設計は `reports/handoff-validation.md:18-20` に記載済み。編集停止・最終HTML生成後に同スクリプトで再生成、直後にverifyし、基準checkout＋patch適用＋untracked実物コピーで復元照合を再実施。今回作る本報告もmanifest対象になる。`scripts/handoff.py:17-23,42-64` はhandoff全体・archive・秘密名・ignored等を除外しuntrackedをpatchに入れないため、必要データは明示して別途移送し、配布条件を確認する。
10. **生成HTMLが最新本文と不一致の可能性**：確認時、01–10、26、28–33章のMarkdown mtimeが対応HTMLより新しい。mtimeだけでは差異の証明ではないが再生成の必要性を示す。`reports/validation.md:7` の364枚は古い本文時点の記録。作業静止後に生成し、差分とブラウザ試験を再実施。
11. **静的リンク検査は現時点で失敗**：`.venv-integration/bin/python scripts/validate_repository.py` → `docs/chapters/26-openfoam.md: missing ../../examples/openfoam/solid-slab/`、1 error。ディレクトリ自体とREADMEは存在するが、検査器 `scripts/validate_repository.py:76-80` はdirectoryをindex.html扱いする。`docs/chapters/26-openfoam.md:20-21` のリンクを実在READMEへ変更する等で閲覧・検査双方を整合させる。外部リンクはこの検査の対象外（同74-75行）。
12. **第三者資産の一元通知が追いついていない**：`reports/controls-cfd-validation.md:15-17` はOpenFOAM Foundation 12由来3ファイル、GPL-3.0-or-later全文と変更を説明するが、`THIRD_PARTY_NOTICES.md:5-11` の同梱資産表はMermaidだけ。追記し、再配布時の条件を所有者が確認する。リポジトリ全体LICENSEは未決定のまま（同3行）。

### P2 — 改善・追加確認

- Rust FFIの比較 `examples/rust/src/bin/fmi2-feedthrough.rs:49-50` はNaNなら `abs()>1e-12` がfalseになり誤って成功する。有限性の明示判定と異常出力mockテストを推奨。信頼できないFMUはネイティブコードなので本質的に隔離が必要（`examples/rust/README.md:3`）。
- `docs/chapters/20-fmi.md:21-30` の `guid` と `binaries/linux64` は掲載のFMI 2例固有であり、同章の対象表記はFMI 3.0.2（45行）。FMI 3の識別子・platform tupleと対比し、一般仕様と例を明確に分ける。
- カタログ15件のcategory上は要求の建築/HVAC/地域熱/冷凍/物性/化学/電気/電力/蓄電池/水素/機械/車両/航空/制御/最適化の全分野に候補がある。未知・実行未検証を維持し、カテゴリ名だけで実用適合を主張しない（`catalog/libraries.json`、`docs/chapters/17-other-domains.md:50-52`）。比較軸に難易度・モデル粒度・媒体の具体値が欠ける項目は補う（`docs/chapters/16-library-comparison.md:5-9,50-52`）。全エントリの一次資料本文・個別ライセンスは今回再照合していない。
- 日本の特許一次公報とFOSSEE公開教材の具体例は未取得と明記され捏造は避けられている（`docs/chapters/34-ip-cases.md:46-60`、`18-fossee.md:46-52`）。公的原本・提供元に到達できれば主体/年/番号/許諾を追加、不可なら未確認のまま。
- セットアップはvenv不足の明確な失敗動作と既存venv成功の記録があるが、新規venv成功は未検証（`reports/handoff-validation.md:7-10,14-20`）。`docs/setup/hostinger.md:37-42` はvenv作成のみで依存導入はREADME参照。実VMで固定依存インストールとclone→serve→testを独立検証する。

## 章別照合（要求行9–44）

|章|状態|内容を読んだ根拠と残り|
|---|---|---|
|01|実装済|`docs/chapters/01-learning-path.md:18-34` 初級/実務/研究の経路。|
|02|実装済・依存未検証|`02-environment.md:20-39` Python/OM/HTML、OMは未導入。|
|03|実装済・依存未検証|`03-language.md:6-29,38-58` クラス/代入/単位のコード。Modelica実行未確認。|
|04|実装済・依存未検証|`04-acausal.md:6-27,36-37` potential/flow/streamと式。|
|05|実装済|`05-numerics.md:6-30,39-42` ODE/DAE・index・剛性・許容差。|
|06|実装済・依存未検証|`06-design.md:9-28,40-66` redeclare等の具体構文、コンパイル未確認。|
|07|実装済・依存未検証|`07-msl.md:6-15,38-39` 指定MSL分野と部品名、実ロード未確認。|
|08|実装済・依存未検証|`08-basic-models.md:6-29,38-43` 3系解析比較、Modelica側未実行。|
|09|実装済・依存未検証|`09-fluid-media.md:6-28,37-40` 圧損/流向反転/媒体。|
|10|実装済・依存未検証|`10-building-thermal.md:6-33,38-41` 熱収支/負荷/限界、Modelica未実行。|
|11|実装済・依存未検証|`11-buildings.md:23-27,45-51` 公式SimpleHouseと実行スクリプト、ツール・ライブラリ未導入。|
|12|実装済・依存未検証|`12-ibpsa.md:7-9,26-28,50-52` 共有とload依存を分離。|
|13|実装済・依存未検証|`13-aixlib.md:7-9,26-28,50-52` 建物/地区の境界、実動作未確認。|
|14|実装済・依存未検証|`14-clara.md:7-9,46-49` プラントと建物設備の区別、実行未確認。|
|15|実装済・依存未検証|`15-vclib.md:7-9,20-26,44-50` VCLib ModelicaとVCLibPyを区別。|
|16|実装済・不足|`16-library-comparison.md:5-9,26-28,50-52` 比較・選定例はあるが詳細な難度/粒度の横並び不足。|
|17|実装済・依存未検証|`17-other-domains.md:7-9,22-28,50-52` Chemical特定と他分野候補、実行未確認。|
|18|不足|`18-fossee.md:7-9,26-28,46-52` 活動/ライブラリ区別はあるが公開演習/書籍例の具体特定なし。|
|19|不足|`19-ide-history.md:7-9,50-56` 製品・公開形態に触れるが系譜・比較の具体性不足。|
|20|実装済・改善|`20-fmi.md:6-10,21-30` ME/CS/SEと構造、FMI 2例と3の属性対比改善。|
|21|実装済・依存未検証|`21-fmu-export.md:6-10,21-31` 熱式/生成と解析解、omc未導入。|
|22|不足・一部実装済|`22-python-fmu.md:6-10,21-30` FMPy例はあるがOMPythonと掃引なし。|
|23|実装済・不足|`23-rust.md:9-10,21-27` FFI実装と誤った旧記述が矛盾。|
|24|実装済・不足・依存未検証|`24-ssp.md:6-10,21-29` SSD/SSV/SSMとXSD。単位検査の記述過大、実行器未確認。|
|25|実装済・不足|`25-cosimulation.md:6-10,21-31` master/刻み/rollback説明、双方向master未実装と明記。|
|26|不足・依存未検証|`26-openfoam.md:6-27` 実ケース候補と人工面積分、adapter未実装、CFD未実行。|
|27|実装済・依存未検証|`27-rumoca.md:7-9,22-28,46-52` 最小モデルと手順、Rumoca未導入。|
|28|実装済|`28-controls.md:6-28` PID/state/MPCとmock比較、実設備ではない。|
|29|不足・一部実装済|`29-modbus.md:6-27` FC03実loopback、FMU adapter欠如。|
|30|不足・一部実装済|`30-bacnet.md:6-24` object/priority模擬あり、BACnet device通信なし。|
|31|不足・一部実装済|`31-knx.md:6-25` group/DPT説明、型変換・通信未実装。|
|32|不足・依存未検証|`32-integration.md:6-28` 安全境界、Feedthrough＋MockPlantのみ、設備FMU閉ループ未実装。|
|33|実装済・一部不足|`33-validation.md:6-29` 同定/感度/不確かさと熱保存例。最適化の実践例は薄い。|
|34|実装済・依存未検証|`34-ip-cases.md:46-60` 国内外実主体と番号、原公報・許諾未確認を明示。|
|35|実装済・改善|`35-fmu-distribution.md:22-28,46-52` 配布経路/hash/ABI/権利。CIでの実践手順は薄い。|
|36|不足・依存未検証|`36-integrated-hvac.md:7-29,47-53` P1参照。外部ツールの実行未実施とは別の本文・例の欠如。|

## 横断要件（要求行5–6、46–67）

- **成果物**：README/HANDOFF/CONTRIBUTING/NOTICES、章、演習、slides、catalog、各examples、scripts/tests、reportsとhandoffは存在。**不足**：FILES.md。LICENSE未選定は要求どおり（`README.md:65-67`）。
- **各章**：目標・前提・時間、演習、版/出典などは章別に存在する一方、上記P1の固有内容・具体的手順不足。全章全文の全式の数理・全リンクの実際の接続先は未検証。
- **catalog**：必須キー定義と静的検査は `scripts/validate_repository.py:11,83-96`、生成整合 `python3 scripts/build_catalog.py build --check` は本レビュー実行で終了0。分野地図はP2参照。ライブラリとexporterの違い・開発版/配布版・IBPSAコード共有とload依存の区別は `docs/chapters/12-ibpsa.md:7-9,50-52` と `35-fmu-distribution.md:32-34` にある。個別の全公式本文再取得は未実施。
- **共通HTML**：本レビューはコードと過去報告の限定照合のみ。ローカル資産・file/HTTPの制約は `README.md:38-40`、履歴は `reports/validation.md:5-22`。実ブラウザの全機能再検証は実施せず、既知の別担当不具合を重複登録しない。
- **Modelica/数値/データ**：モデル候補とPython解析比較はある（`reports/STATUS.md:29-30`、`docs/chapters/08-basic-models.md:23-36`）。本レビューで `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_basics -v` は3件OK。omc未導入のためModelica実行・解析解比較は依存未検証。seed/全データの完全検査はしていない。
- **Rust/FMI/SSP**：RustのLinux限定FFI実装、所有権、C可変長loggerは `examples/rust/README.md:1-14`、前回の公式Feedthrough実FMU試験とXSD試験は `reports/validation.md:11-15`。本レビューでは再実行していない。SSP実行器、OMによる設備FMU生成は未検証。P1の誤記・検査不足あり。
- **制御/CFD/通信**：実装と欠落はP1、実行ログの範囲は `reports/controls-cfd-validation.md:5-13,19-21`。実設備への接続/書込みは対象外。protocol timeout等の実通信による網羅的負例は未確認。
- **検証/RED-GREEN**：日時・環境・成功/失敗/skipや対象限定を記した記録は `reports/validation.md:3-29` と `reports/handoff-validation.md:3-12` に存在。全機能のRED-GREENを独立再現していない。`omc`、`foamRun`、`rumoca` は本レビュー時PATH上で未検出。時点の違う成功記録を最終状態の成功に昇格しない。
- **引用/権利/リンク**：出典台帳は `reports/sources-research.json:1-35` 等、作品全体ライセンス未決定は `THIRD_PARTY_NOTICES.md:1-3`。OpenFOAM追加分のnotice不足はP1。共有チャット本文は `reports/REQUIREMENTS.md:64-67` と `HANDOFF.md:55-57` に未取得とあり、本レビューでは再取得していない。外部URL一括実到達は未確認。
- **Git/移行/復元**：branchとHEADは本レビューでread-only確認、remoteの最新SHAは本レビューでは確認していない。保存/commit/pushは親担当。`scripts/handoff.py:56-80` はbase・日時・path・size・SHA256とtracked差分を生成・比較し、実際の旧スナップショットverifyはmismatch。`reports/handoff-validation.md:18-20` の移送条件を守り最終作業後に再検証。削除/強制上書き/履歴変更は行っていない。
