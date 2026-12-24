# 教材全体の「欠けている主題」の監査 2026-12-25（S213）

監査: Sonnet 5.5 のワーカー / 日付 2026-12-25 / 対象 `book/` の全体（36 章・掘り下げ 77 ページ・付録 4 ページ・入口・演習・用語集 295 項）。`main` f6c38db から切った `feature/s213-curriculum-gap-audit` で、**本文・演習・ノート・図は 1 字も変えていない**。成果物はこの報告・台帳・表・試験だけ。足すかどうか、どの形で足すかは所有者が決める。

2026-12-17 の通し監査は、ソルバー（`doc/audit/2026-12-17-solver-deep-dive.md`）と最適化（`doc/audit/2026-12-17-optimization-deep-dive.md`）の「欠けている主題」を挙げ、所有者が「ページにする」と決めて 22 ページが足された。この報告は、同じ見方を**教材の全体**へ広げたもの。区分は「実行した（手元）」「合成」「未実行」「未取得」を分けて書く。

## 先に結論

- 地図の 111 行（主題）のうち、説明と例がある（有）は 28、名前・1 行・文脈違いだけ（浅）は 42、本文のどこにも無い（無）は 41。有の多くは**数値計算・最適化・FMI・連成・通信・知財**で、教材の軸のうち**建築設備・熱流体・冷凍空調の物理と、Modelica 言語そのもの**が薄い。
- 薄さの原因は、章の型と字数の上限にある。10 章は「壁の層構造、窓、換気、湿度、日射、内部発熱を 1 つの C と G にまとめた簡略化」と明記し（`10-building-thermal.md:15`）、36 章は「この室は顕熱だけで、冷房・湿度・除霜・COP の変化は含まない」と書く（`36-integrated-hvac.md:13`）。簡略化の中身を扱う場所が、教材のどこにも無い。
- **既存の章には足せない**。36 章のうち 16 章が上限を超え、18 章が上限まで 99 字以内、余裕が 100 字以上あるのは 10 章（1494 字）と 34 章（467 字）だけ（下の「字数の上限」）。新しい主題は、掘り下げ資料の形（L0 は入口の地図、L1〜L3 はページ）か付録に置くしかない。
- 候補は **39 件**（高 13・中 17・低 9）、**5 つのまとまり**（系列の案 4 + 付録 1）、**86 ページ**の見積もり。第 3 の系列は「熱流体・設備の物理」（A、17 件・38 ページ）、第 4 は「Modelica 言語と道具」（B、10 件・23 ページ）を勧める。
- 上位は、湿り空気（A01）、ポンプ・ファンの特性曲線と運転点（A03）、熱交換器（A02）、冷凍サイクルと冷媒（A06）、壁体の熱伝導と熱伝達（A09）、言語の部品（B01）、Media の使い方（B04）、診断の実践（B06）、PID の調整（C01）、気象データ（A12）。
- 実行で確かめられるものが多い（手元の omc 1.28.0-dev.beta.2 で 12 件を実行した。F01〜F12）。ただし **CI の 1.27.2 では未実行**で、ページにするときは版を書き、CI の版で回し直す必要がある。冷媒の物性は、新しい依存（CoolProp）を入れず **MSL に同梱の R134a** で足りる（F07）。

## 読んだ範囲と方法

- 読んだ: 36 章の見出しと、主題ごとの本文（grep で当たった行の前後と、章の「原理」「制約と出典」）。掘り下げ資料 77 ページの題・冒頭の欄・節の見出し、入口 2 本、付録 4 ページ、`book/index.md`・`book/deep-dive/README.md`・`doc/plan/book.md`（章の型と字数、8 節の「やらないこと」）、2026-12-17 の 2 本の通し監査、用語集の題の一覧（295 項）。**全文を 1 字ずつ読んだわけではない**。
- 方法: 物差し（下）から主題を立て、`book/` 配下の Markdown 全部（`references.md` を除く）を、主題ごとに別の語（日本語・英語・略語・別名）で数えた。当たった行は読み、「その主題を教えているか、別の文脈の同じ語か」を分けた。結果は `data/curriculum-gaps-2026-12/coverage.csv`（111 行）。「無」は、探した語（3 語以上）がすべて 0 件のものだけ。
- 限界: grep は語の有無を見るので、**語を変えて書いた説明は見落としうる**（探す語は主題ごとに複数にして減らした）。`book/` の外（`src/`・`catalog/`・`data/`）にあるモデルや記録は地図に入れていない。「有」は、説明と例の有無で決めたもので、説明の正しさは見ていない（正しさは S197〜S212 の別の監査）。

## 物差し（出どころと取得状態）

| 物差し | 出どころ | 取得状態（2026-12-25） | 使い方 |
| --- | --- | --- | --- |
| Modelica 言語仕様 3.6 の章立て（20 章＋付録 4） | [仕様 3.6](https://specification.modelica.org/maint/3.6/)（台帳 G01） | 目次のみ。章の本文は読んでいない | 言語の主題（配列・関数・名前の解決・注釈・同期・状態機械・単位）の網羅 |
| Modelica by Example の章立て | [mbe.modelica.university](https://mbe.modelica.university/)（G02） | 目次のみ | 言語の入門の順序（基本式→離散→配列→関数→パッケージ→接続→部品→サブシステム） |
| OpenModelica User's Guide の章立て | [User's Guide](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/)（G03） | 目次のみ。表示は開発版（教材の 1.27.2 とは版が違いうる） | 道具・診断・性能・線形化・同定の網羅 |
| Buildings の構成と、手元の Buildings 12.1.2・AixLib 3.0.1・MSL 4.1.0+maint.om の `package.order` | [LBNL のページ](https://simulationresearch.lbl.gov/modelica/)（G04）と手元のライブラリ（G09） | トップページ本文と、手元の一覧（ネットワーク不使用） | 設備・熱流体の主題の網羅（`Fluid`・`ThermalZones`・`Controls`・`BoundaryConditions`・`Media`） |
| IBPSA Project 1 | [ibpsa.github.io/project1](https://ibpsa.github.io/project1/)（G06） | トップページ本文 | IFC・BIM と BOPTEST の位置づけ |
| 建築研究所「建築物のエネルギー消費性能に関する技術情報」 | [kenken.go.jp/becc](https://www.kenken.go.jp/becc/)（G05） | 目次と更新履歴のみ。算定方法の本文は未読 | 国内の規準の存在の確認 |
| ASHRAE の便覧のページ | G07 | **未取得（HTTP 403。回避しない）** | Guideline 14・Standard 140・Standard 55 は【未確認】 |
| 空気調和・衛生工学会のトップページ | G08 | **未取得（接続できなかった）** | 国内の便覧の章立ては【未確認】 |
| この教材自身の計画・既存の監査 | `doc/plan/book.md`、2026-12-17 の 2 本の監査 | 手元で読んだ | 読み手（初級・実務・研究）、「やらないこと」、既に出た候補 |

台帳は `doc/research/sources-curriculum-gaps-2026-12-25.json`（9 件。本文 1（手元の一覧）、一部 6、未取得 2）。目次とトップページだけを読んだものから、章の中身の主張は引いていない。教科書の目次は著作物なので、章の題の要約だけを書き、長く写していない。

## 教材の地図（要約）

分野ごとの行数と状態（`coverage.csv`）は次のとおり。

| 分野 | 行数 | 有 | 浅 | 無 |
| --- | --- | --- | --- | --- |
| Modelica 言語 | 33 | 6 | 16 | 11 |
| 設備・熱流体の物理 | 32 | 5 | 19 | 8 |
| 制御 | 13 | 5 | 1 | 7 |
| 検証・運用 | 13 | 4 | 1 | 8 |
| 連携 | 10 | 4 | 2 | 4 |
| モデル開発の実務 | 7 | 1 | 3 | 3 |
| 数値計算・最適化・付録 | 3 | 3 | 0 | 0 |
| 合計 | 111 | 28 | 42 | 41 |

**手厚い所（有）**: 数値積分と DAE・イベント・初期化（ソルバーの掘り下げ 35 ページと演習）、掃引・感度・同定・最適化・MPC・不確かさ（最適化の掘り下げ 40 ページと演習）、FMI・FMU の実行（Python・Rust）・SSP・協調 master・OpenFOAM 連成・Rumoca、Modbus・BACnet・KNX、知財と配布、RC と一室の熱、管の摩擦、蒸気サイクルの収支、ヒートポンプの COP の定義、PID と積分の溜まり、Notebook の付録。

**浅い所**（浅）は、次のどれか。(1) 名前だけで説明が無い（`record` は「この章では使わない」: `03-language.md:22`、`StateGraph` は表の 1 行: `07-msl.md:23`、`Storage` は部品名: `13-aixlib.md:24`）。(2) 1 例だけで一般化が無い（関数は `twice` 1 つ: `03-language.md:60`、Media は一定物性の水 1 種: `09-fluid-media.md:47`）。(3) 本文が「まだ扱っていません」と自分で書く（`smooth`・`noEvent` の使い分け: `solvers/l1-7-dae-events.md:116`、`-lv=LOG_INIT` ほかのログの読み方: `solvers/l1-9-initialization.md:115`）。(4) 方針で載せない（冷媒の物性値: `15-vclib.md:96`）。

**無い所**（無）は 41 行（`coverage.csv` の状態が「無」の行。探した語は `探した語` の列）:

| id | 主題 | 探した語（本文に 0 件） | 候補 |
| --- | --- | --- | --- |
| L01 | 配列と配列式（size・fill・sum・多次元） | 配列式・多次元配列・size(・Real x[・各要素 | B01 |
| L02 | for 方程式・for ループ（繰り返しの式） | for 方程式・for ループ・繰り返し方程式 | B01 |
| L05 | enumeration（列挙型）と型 type の定義 | enumeration・列挙型・型の別名の定義 | B01 |
| L12 | Documentation 注釈・UsersGuide の書き方（モデルを人に渡す文書） | Documentation(・Documentation 注釈・info=" | B03 |
| L14 | displayUnit・quantity・単位の検査 | displayUnit・quantity=・単位の検査 | B03 |
| L16 | 名前の解決・lookup の規則（スコープ） | 名前の解決・名前解決・lookup・スコープの規則 | B02 |
| L20 | CombiTimeTable・CSV と外部データの読み込み | CombiTimeTable・CombiTable・readRealMatrix・ExternData | B09 |
| L25 | Modelica モデルの回帰試験（ModelicaTest・参照結果との比較） | ModelicaTest・compareVars・回帰試験・BuildingsPy | B07 |
| L26 | linearize・状態空間・伝達関数（omc の線形化） | linearize・状態空間・TransferFunction・ModelicaLinearSystems | B08 |
| L30 | conversion・命名規則・Style Guide（ライブラリを書く側の規約。package.order は出典の行に出るだけ） | conversion(・命名規則・スタイルガイド・Style Guide | B10 |
| L33 | 結果ファイル .mat の読み方と作図 | .mat の・scipy.io・DyMat・_res.mat | B10 |
| P01 | 湿り空気（絶対湿度・相対湿度・露点・湿球・比エンタルピー） | 湿り空気・絶対湿度・相対湿度・露点・湿球・psychrometric・乾球 | A01 |
| P06 | 配管網の流量配分・分岐・バランス・差圧制御 | 管網・Hardy Cross・流量配分・バランシング・差圧 | A04 |
| P07 | 制御弁の特性（Kv・等比率・弁権限）とダンパ | 等比率・弁権限・制御弁・電動弁・イコールパーセント | A04 |
| P17 | 対流・放射の熱伝達（熱伝達率・Nusselt・長波放射・形態係数） | 対流熱伝達・放射熱伝達・ヌセルト・Nusselt・長波放射・形態係数 | A09 |
| P20 | 熱負荷計算（設計負荷・最大負荷・内部発熱・人体発熱・在室スケジュール） | 熱負荷・負荷計算・人体発熱・在室・設計負荷 | A13 |
| P23 | 熱的快適（PMV・PPD・作用温度） | PMV・PPD・作用温度・温冷感 | A14 |
| P27 | 圧力の基準・膨張タンク・閉鎖系の圧力の決まり方 | 膨張タンク・ExpansionVessel・開放系・閉鎖系・基準圧 | A04 |
| P29 | ダクト・風量・静圧（空気側の配管網） | ダクト・風量・静圧・全圧・送風機 | A03 |
| K02 | PID の調整則（Ziegler–Nichols・IMC・ステップ応答法・限界感度） | Ziegler・限界感度・IMC・調整則・チューニング法 | C01 |
| K04 | バンプレス切替・手動自動の切替 | バンプレス・bumpless・手動自動 | C04 |
| K05 | カスケード・フィードフォワード・外気補償・ゲインスケジュール | カスケード・フィードフォワード・外気補償・ゲインスケジュール・リセット制御 | C02 |
| K06 | 周波数応答・ボード線図・安定余裕・根軌跡 | 周波数応答・ボード線図・安定余裕・位相余裕・根軌跡・ナイキスト | C03 |
| K07 | むだ時間・Smith 予測 | むだ時間・無駄時間・Smith・スミス予測 | C03 |
| K09 | 運転シーケンス・最適起動・ASHRAE Guideline 36・CDL | 最適起動・Guideline 36・G36・CDL・Control Description Language | C02 |
| K10 | デマンド制御・ピークカット・需要応答 | デマンド・ピークカット・需要応答・契約電力 | C04 |
| V02 | 検証の体系（BESTEST・ASHRAE Standard 140・相互比較） | BESTEST・ASHRAE Standard 140・ASHRAE 140・相互比較 | D01 |
| V03 | 校正の指標（CV(RMSE)・NMBE・ASHRAE Guideline 14） | CV(RMSE)・CVRMSE・NMBE・Guideline 14 | D02 |
| V06 | センサ誤差・計器の精度・校正証明 | 校正証明・センサの精度・計器の精度 | D03 |
| V07 | 測定データの前処理（欠損・外れ値・時刻合わせ・平滑） | 欠損・外れ値・ローパス・移動平均・リサンプル | D03 |
| V08 | 故障検知・診断（FDD）・劣化・異常検知 | 故障検知・FDD・異常検知・劣化 | D04 |
| V09 | 試運転（コミッショニング）・M&V（IPMVP） | IPMVP・M&V・効果検証・コミッショニング | D05 |
| V11 | 国内の省エネ計算の規準（建築物省エネ法・BEST・HASP・SHASE・ZEB） | 省エネ法・建築物省エネ・HASP・SHASE・ZEB・モデル建物 | A17 |
| V12 | 費用・CO2 排出・ライフサイクル評価 | CO2排出・排出係数・ライフサイクルコスト・経済性 | D05 |
| I01 | FMU の検査と互換性（FMU Compliance Checker・cross-check） | fmuCheck・FMUChecker・FMU Compliance・cross-check・crosscheck | E01 |
| I05 | BIM・IFC・gbXML・モデルの自動生成（TEASER・modelica-json） | BIM・IFC・gbXML・TEASER・modelica-json | E03 |
| I06 | BACnet・Modbus・KNX 以外の通信（OPC UA・MQTT・Haystack・Brick） | OPC UA・MQTT・LonWorks・Haystack・Brick Schema | E03 |
| I07 | セキュリティ（OT のネットワーク分離・認証・書込み権限） | セキュリティ・認証・ファイアウォール・ネットワーク分離 | E03 |
| D02 | デバッグの手順（最小例への縮小・段階的に足す・エラーの読み方） | 最小例・エラーメッセージの読み方・警告の読み方・デバッグの手順 | B06 |
| D04 | 正則化（regularization）・滑らかな置換（流量のゼロ付近） | regularization・regularize・正則化の関数・m_flow_small | A05 |
| D06 | 性能の測り方（翻訳時間・プロファイル・大規模モデル） | コンパイル時間・翻訳時間・プロファイラ・profiling | B10 |

誤検出の注意: 「BESTEST」は大文字では 0 件だが、BOPTEST のテストケースのフォルダ名 `bestest_air` が小文字で 1 回出る（`optimization/l3-8-boptest-genopt.md:22`）。「試運転」は Siemens の文書名「仮想試運転」の 1 回だけ（`solvers/l3-12-more-tools.md:30`）。「デバッグ」は 1 回で、ソルバーの推奨の文脈（`solvers/l3-12-more-tools.md:21`）。「package.order」は MSL の出典の行に出る（`references.md`）ので、探す語に使わなかった。

## 字数の上限（候補を既存の章に足せるか）

上限は B 4000・A 5000・C 3500（`tests/test_chapter_bodies_a.py` ほか、`doc/plan/book.md` の重み）。字数は `doc/sessions/S047-book-plan/inventory.py` の「字」（`main` f6c38db）。

| 区分 | 章 |
| --- | --- |
| 上限を超えている（16 章。増やせない） | 01（4262/3500）、05（5932/4000）、08（6503/4000）、11（6083/5000）、12（6653/5000）、13（6392/5000）、14（5195/5000）、15（5017/5000）、16（4518/4000）、17（5130/3500）、28（5663/5000）、29（5448/4000）、30（5434/4000）、32（5651/5000）、33（5732/5000）、36（7740/5000） |
| 上限まで 99 字以内（18 章。実質増やせない） | 02（18）、03（2）、04（2）、06（0）、07（1）、09（51）、18（6）、19（7）、20（21）、21（0）、22（0）、23（5）、24（38）、25（0）、26（0）、27（81）、31（68）、35（66） |
| 100 字以上の余裕（2 章） | 10（1494）、34（467） |

結論: **どの候補も、章の拡張では収まらない**。10 章の 1494 字は A02 や A09 の 1 ページ分（2500〜4000 字）にも足りない。10 章に置けるのは、次の系列の入口への 1〜2 文の案内くらい。

## 候補（39 件）

優先度の基準: **高** = 教材の軸（建築設備・熱流体・冷凍空調）か、他の主題の前提で、読み手が実務の最初の段で詰まるもの。**中** = 高の次に詰まる、または高の応用。**低** = 周辺で、無くても軸は学べる。ページ数は、掘り下げ資料の型（1 ページ 2500〜4000 字、L1〜L3）での見積もりで、演習・ノートは含まない。「手元・CI で確かめられるか」の「F」は、下の「実行で確かめたこと」の番号。

### A. 熱流体・設備の物理（第 3 の系列の案。17 件・38 ページ）

| id | 主題 | 優先 | なぜ要るか | 根拠（物差しと教材の現状） | 置き場所・大きさ | 手元・CI で確かめられるか |
| --- | --- | --- | --- | --- | --- | --- |
| A01 | 湿り空気と空調の状態変化（湿り空気線図・顕熱と潜熱・除湿・加湿・結露） | 高 | 冷房は除湿を含む。顕熱だけの一室モデルのあとで、潜熱が出る所で詰まる | ruler: MSL 4.1.0 の `Media/Air/MoistAir.mo`（手元）。教材: 10 章は湿度を捨象し（10-building-thermal.md:15）、36 章も「顕熱だけで、冷房・湿度・除霜・COP の変化は含まない」と書く（36-integrated-hvac.md:13）。「湿り空気」「露点」「絶対湿度」は 0 件 | 新系列 L1×2・L2×1（3 ページ） | 標準ライブラリの Python で式は書ける見込み（未実行）。MSL の `Modelica.Media.Examples.MoistAir` は手元 omc 1.28.0-dev で実行済（F02） |
| A02 | 熱交換器の設計式と部分負荷（UA・LMTD・ε-NTU・向流と並流・コイル） | 高 | 冷温水コイル・熱源・熱回収のどれも熱交換器。14 章の抽気も 13 章の部品表も名前しか無い | ruler: `Buildings.Fluid.HeatExchangers`・`AixLib.Fluid.HeatExchangers`（手元の package.order）。教材: 「LMTD」「有効度」「対数平均温度差」は 0 件、「熱交換器」は 14 章に名前（14-clara.md:64）。13 章は「名前を読んだだけ」（13-aixlib.md:30） | 新系列 L1×1・L2×1（2 ページ） | Python は式の計算で確かめられる見込み（未実行）。Buildings の `DryCoilEffectivenessNTUMassFlow` は手元（Buildings 12.1.2、omc 1.28.0-dev）で実行済（F09） |
| A03 | ポンプ・ファンの特性曲線・運転点・相似則・動力（空気側のダクトを含む） | 高 | 09 章の運転点は配管の抵抗曲線と固定圧の境界だけで、ポンプの曲線が無い。回転数制御と動力が決まらない | ruler: MSL `Fluid.Machines`、`Buildings.Fluid.Movers`。教材: 「ポンプ曲線」「揚程」「相似則」「ダクト」「風量」「静圧」は 0 件。「ポンプ」は 8 章に 35 回出るが、蒸気サイクルの部品（14-clara.md:17）と SimpleHouse の回路の部品名で、特性曲線ではない。09 章の運転点は抵抗曲線と境界の圧力（09-fluid-media.md:7） | 新系列 L1×1・L2×1・L3×1（3 ページ） | 式は Python で書ける見込み。MSL `Fluid.Examples.PumpingSystem`（F03）と Buildings `Movers.Examples.PumpsParallel`（F10）は手元で実行済 |
| A04 | 配管網・制御弁・圧力の基準（流量配分・差圧・Kv・弁権限・膨張タンク） | 中 | 並列の分岐が 2 本になると流量が配分される。弁の選び方と閉鎖系の圧力の決め方は、A03 の次に詰まる | ruler: `Buildings.Fluid.Actuators`・`HydronicConfigurations`、MSL `Fluid.Examples.IncompressibleFluidNetwork`。教材: 「管網」「弁権限」「制御弁」「膨張タンク」「差圧」は 0 件 | 新系列 L2×2・L3×1（3 ページ） | MSL の `IncompressibleFluidNetwork`（F05）・`HeatingSystem`（F04）は手元で実行済。弁の特性の式は Python で書ける見込み |
| A05 | 流体モデルの数値の作法（nominal・逆流・ゼロ流量の正則化・警告の読み方） | 高 | Buildings・AixLib を動かして最初に出る警告と不連続の原因。読めないと「動いたが信用できない」 | ruler: Buildings の `UsersGuide/Conventions.mo`（`m_flow_nominal` の命名、手元）。教材: 「m_flow_nominal」「regularization」「m_flow_small」は 0 件。流向反転は 1 文（09-fluid-media.md:47）、公称は SimpleHouse の 1 例（11-buildings.md:48） | 新系列 L2×2（2 ページ） | Buildings の例を `m_flow_nominal` を変えて回し、警告と結果を比べる。手元で可能（未実行）。版で警告が変わるので版を併記 |
| A06 | 冷凍サイクルと冷媒の物性（p-h 線図・4 過程・過熱度・過冷却・圧縮機効率・理想 COP） | 高 | ヒートポンプの COP をカルノーと固定値で止めると、サイクルの中の損失が見えない。冷凍空調は教材の軸 | ruler: `Buildings.Fluid.HeatPumps`・`Chillers`、MSL `Media/R134a.mo`（手元）。教材: 15 章は構成図の部品名と COP の定義（15-vclib.md:79）で、物性値は載せない方針（15-vclib.md:96）。「過冷却」「R134a」「体積効率」は 0 件 | 新系列 L1×1・L2×1・L3×1（3 ページ） | MSL の R134a で理想サイクルを手元 omc で計算した（F07: 0 ℃/40 ℃ で暖房 COP 6.94、冷房 5.94、カルノー暖房 7.83 より小さい）。CoolProp は入れずに済む |
| A07 | 圧縮機・ヒートポンプの外気温依存・部分負荷・季節性能・霜取り | 中 | 年間の電力量は外気温と部分負荷で決まる。15 章の固定 COP=3 は定格点の目安にとどまる | ruler: `Buildings.Fluid.HeatPumps`・`DXSystems`。教材: 「APF」「SCOP」「霜取り」は 0 件、固定 COP=3 はカルノー COP の 16.32 %（15-vclib.md:50）で、36 章は固定 COP が絶対の電力の根拠にならないと書く（36-integrated-hvac.md:13）。 | 新系列 L2×2（2 ページ） | 性能曲線の実データは取っていない。Carnot の効率係数で外気温依存を合成して見せる範囲は Python で可（未実行）。実機データは使えない |
| A08 | 蓄熱槽（成層・氷蓄熱・PCM・潜熱蓄熱） | 中 | ピークカットと再エネの運用の要。熱容量の集中モデルでは成層が見えない | ruler: `Buildings.Fluid.Storage`・`AixLib.Fluid.Storage`。教材: 「成層」「氷蓄熱」「貯湯」「PCM」は 0 件、13 章の部品表に名前だけ（13-aixlib.md:24） | 新系列 L2×1・L3×1（2 ページ） | Buildings の `Storage.Examples.Stratified` は手元で実行済（F11）。成層の層分割は Python で簡単に書ける見込み |
| A09 | 壁体の熱伝導と熱伝達（多層壁・熱貫流・RC への分割・対流と放射） | 高 | 一室モデルの C と G は何から決まるか。壁の層と熱橋、対流・放射の係数が、10 章の G の中身 | ruler: `Buildings.HeatTransfer`、MSL `Thermal.HeatTransfer.Components`、VDI 6007 の RC（13 章が引用）。教材: 10 章は壁の層構造・窓・換気・湿度・日射・内部発熱を 1 つの C と G にまとめる（10-building-thermal.md:15）。「熱貫流」「多層壁」「対流熱伝達」「放射熱伝達」は 0 件 | 新系列 L1×1・L2×2（3 ページ） | 1 次元の差分と RC の分割数の収束は Python で確かめられる見込み（未実行）。MSL の `Thermal.HeatTransfer` の例は手元で未実行 |
| A10 | 日射・太陽位置・窓の日射取得（SHGC・透過・遮蔽） | 中 | 日射は一室モデルが捨てた項で、冷房側の負荷を左右する【一般論、出典未取得】。10 章は簡略化の例に 1 回挙げるだけ | ruler: `Buildings.BoundaryConditions.SolarGeometry`・`SolarIrradiation`・`HeatTransfer.Windows`。教材: 「太陽位置」「SHGC」「全天日射」は 0 件（10-building-thermal.md:15 に「日射」1 語） | 新系列 L1×1・L2×1（2 ページ） | 太陽位置の式は Python で書ける見込み。式の一次資料は未取得（【未確認】） |
| A11 | 換気・隙間風・多室（室間の熱と空気の移動、CO2） | 中 | 建物は 1 室ではない。換気と室間の移動を入れると、外気との熱のやり取りの形が変わる。10 章は 1 語で済ませている | ruler: `Buildings.Airflow`・`ThermalZones.Detailed`・`ThermalZones.ReducedOrder`。教材: 「換気回数」「隙間風」「多室」は 0 件、「多ゾーン」は 11 章の 1 語（11-buildings.md:13） | 新系列 L2×2（2 ページ） | 2 室の ODE を Python で解く程度は可（未実行）。Buildings の多ゾーンは手元で未実行 |
| A12 | 気象データ（TMY・EPW・拡張アメダス）と外気・日射の入力 | 高 | 年間の計算は気象データから始まる。教材の外気温は一定か合成の時刻関数で、実在のデータの読み方が無い | ruler: `Buildings.BoundaryConditions.WeatherData.ReaderTMY3`（手元）、国内は拡張アメダス【出典未取得】。教材: 「TMY」「EPW」「アメダス」「標準年」は 0 件、「気象データ」は 36 章に 1 回（36-integrated-hvac.md:153） | 新系列 L1×1・L3×1（B09 と共通）（2 ページ） | Buildings の `ReaderTMY3` は手元で実行済（F12）。国内の標準年データの形式は未取得のため、読むだけ（実行不可） |
| A13 | 熱負荷計算（設計負荷・最大負荷・内部発熱・人体発熱・在室スケジュール） | 高 | 設備の容量は最大負荷で決まる。教材は負荷を扱わず、設備を選ぶ段で詰まる | ruler: 建築研究所の公開資料（算定方法。本文は未読）、`Buildings.Occupants`。教材: 「熱負荷」「負荷計算」「人体発熱」「在室」は 0 件。内部発熱は 1 語（10-building-thermal.md:15） | 新系列 L1×1・L2×1（2 ページ） | Python の合成データで最大負荷を出す範囲は可（未実行）。国内の算定方法の再現は【未確認】 |
| A14 | 熱的快適（PMV・PPD・作用温度） | 低 | 室温の目標を温度でなく快適で決める場面で要る。36 章の目的関数は温度逸脱だけ | ruler: ISO 7730 / ASHRAE 55 の式（一次資料は未取得）。教材: 「PMV」「PPD」「作用温度」は 0 件 | 新系列 L2×1（1 ページ） | 式を取得できれば Python で可。規格は有料で、式の再現は範囲外の可能性（判断 9） |
| A15 | 空調システムの組立（AHU・VAV・全熱交換・外気冷房） | 中 | A01〜A04 の部品をつなぐ段。ここで初めて、建築設備の実務の図になる | ruler: `Buildings.Examples.VAVReheat`・`ChillerPlant`・`HydronicHeating`（手元の Examples）。教材: 「AHU」「VAV」「全熱交換」は 0 件、空調機は 11 章の 1 語（11-buildings.md:13） | 新系列 L3×2（2 ページ） | 大規模で、手元（RAM 8 GB）で動くかは未確認。A01〜A04 が先 |
| A16 | 熱源・端末・電気（チラー・冷却塔・地中熱・太陽熱・放熱器・ファンコイル・PV・蓄電池） | 低 | 個別の機器のカタログ。ライブラリの部品の読み方は A02〜A08 の応用 | ruler: `Buildings.Fluid.Chillers`・`Geothermal`・`SolarCollectors`・`Buildings.Electrical`。教材: 「チラー」「冷却塔」「地中熱」「太陽熱」は 0 件。電池は 16 章のカタログの欄の名前だけ（16-library-comparison.md:72） | 新系列 L3×3（3 ページ） | CI の buildings ジョブに依る。手元での確認は部品ごと（未実行） |
| A17 | 国内の省エネ計算の規準（建築物省エネ法・BEST・拡張アメダス）との対応 | 中 | 日本の読み手は、教材のモデルと国内の計算方法の対応が分からないと実務につながらない | ruler: 建築研究所「建築物のエネルギー消費性能に関する技術情報」（2026-12-25 に目次と更新履歴を取得。算定方法の本文は未読）。SHASE は接続できず未取得。教材: 「省エネ法」「HASP」「SHASE」「ZEB」は 0 件。34 章は企業・特許・人名を足さない決まり | 新系列 L3 または付録（1 ページ） | 実行ではなく、公的機関の資料の読み方の案内。算定プログラムの再現はしない（判断 6） |

### B. Modelica 言語と道具（第 4 の系列の案。10 件・23 ページ）

| id | 主題 | 優先 | なぜ要るか | 根拠（物差しと教材の現状） | 置き場所・大きさ | 手元・CI で確かめられるか |
| --- | --- | --- | --- | --- | --- | --- |
| B01 | 言語の部品（配列と for 方程式・record・enumeration・関数・条件付き宣言） | 高 | RC 数個を超えるモデル（多層壁・多室・配管の分割）は配列と for で書く。教材の `.mo` は 1 つずつ書く形だけ | ruler: 仕様 3.6 の 10 章 Arrays・12 章 Functions（章立てを取得）、『Modelica by Example』の Vectors and Arrays・Functions。教材: `record` は「この章では使わない」（03-language.md:22）、関数は 1 例（03-language.md:60）、「for 方程式」「enumeration」「配列式」は 0 件。ModelicaLearningJP の `package.mo` も for と配列の宣言を使わない | 新系列 L1×2・L2×1（3 ページ） | 自作のモデル（配列・for・record の配列・列挙・関数の呼び出し）を手元 omc 1.28.0-dev で実行済（F01、2 回目で関数の呼び出しも通した）。CI の 1.27.2 では未実行 |
| B02 | 名前の解決・package と import・inner/outer・redeclare の規則 | 中 | ライブラリを読むとき「この名前はどこから来たか」で止まる。11〜13 章の「依存を読む」の土台 | ruler: 仕様 3.6 の 5 章 Scoping, Name Lookup, and Flattening・7 章・13 章 Packages。教材: 「名前の解決」「lookup」は 0 件、`inner` は 09 章の 1 行（09-fluid-media.md:47）、置換は 06 章 | 新系列 L2×2（2 ページ） | omc の診断で確かめる形（壊した例を作る）。手元で可（未実行） |
| B03 | annotation・Documentation・単位（displayUnit）・Icon | 中 | 他人のモデルを読む・自分のモデルを渡すときの書き方。Buildings の UsersGuide はこの注釈で書かれる | ruler: 仕様 3.6 の 18 章 Annotations・19 章 Unit Expressions。教材: `annotation(...)` の説明は `experiment` と `uses` だけ（03-language.md:53）。「Documentation(」「displayUnit」は 0 件 | 新系列 L1×1・L2×1（2 ページ） | omc の `checkModel` で単位の警告を出す例が書ける。手元で可（未実行） |
| B04 | Modelica.Media の使い方（Medium・状態量の関数・MoistAir・R134a・不圧縮） | 高 | 媒体を替えると何が変わるか。09 章は一定物性の水 1 種で止まり、湿り空気や冷媒に進めない | ruler: MSL 4.1.0 の `Media`（Air・Water・R134a・IdealGases・Incompressible）、Buildings の `Media`。教材: `ConstantPropertyLiquidWater` だけ（09-fluid-media.md:47）。「ThermodynamicState」「setState_」「MoistAir」は 0 件 | 新系列 L1×1・L2×1（A01・A06 の前提）（2 ページ） | MoistAir と R134a は手元 omc で実行済（F02・F07）。CI の 1.27.2 では未実行 |
| B05 | 離散事象の書き方（when・pre・edge・sample・noEvent・smooth・StateGraph） | 中 | 制御・運転切替を Modelica で書く文法。ソルバー L1-7・L1-10 は挙動を扱い、書き方が薄い | ruler: 仕様 3.6 の 16 章・17 章、『Modelica by Example』の Discrete Behavior。教材: `when` は 03 章の RoomControl、`StateGraph` は表の 1 行（07-msl.md:23）、「edge(」「reinit(」は 0 件 | 新系列 L1×1・L2×1（2 ページ） | MSL `StateGraph.Examples.FirstExample` は手元で実行済（F06） |
| B06 | 診断の実践（式の過不足・構造的特異・初期化失敗・警告の読み方・フラグ・最小例への縮小） | 高 | 読み手が最も詰まるのは「エラーが出た」とき。数え方は 03 章にあるが、直し方の手順が無い | ruler: OpenModelica User's Guide の Debugging・Compiler Flags（章立てを取得）。教材: 数え方は 03 章（03-language.md:76）。診断の道具は散らばり、初期化のログは「まだ扱っていません」と明記（solvers/l1-9-initialization.md:115）、構造的特異は Rumoca の文脈（solvers/l3-4-rumoca-solvers.md:90）、旗は FMI の文脈（optimization/l3-2-fmi-flags.md:29） | 新系列 L2×1・L3×2（3 ページ） | 壊したモデルを omc で動かして出力を記録する。手元可。メッセージは版で違うため版を併記（手元は 1.28.0-dev） |
| B07 | モデルの回帰試験（参照結果・許容差・CI で回す） | 中 | ライブラリの更新でモデルの結果が変わったと気づく手段。35 章の再現性の続き | ruler: Buildings の試験の仕組み（BuildingsPy、手元に無く未取得）。教材: 「ModelicaTest」「回帰試験」「BuildingsPy」は 0 件。この教材自身の試験は Python 側 | 新系列 L3×1・演習（2 ページ） | omc の結果 CSV を参照 CSV と比べる Python は可（未実行） |
| B08 | 線形化と状態空間・伝達関数・固有値（制御系解析への橋） | 中 | PID を調整・評価するには、モデルを線形化して極と応答を見る必要がある | ruler: OpenModelica の `linearize`（User's Guide の Scripting API）、MSL `Modelica.Blocks.Continuous.StateSpace`。教材: 「linearize」「状態空間」「TransferFunction」は 0 件 | 新系列 L2×2（2 ページ） | `linearize(Modelica.Blocks.Examples.PID_Controller)` は手元 omc 1.28.0-dev で実行済（F08）。固有値は Python（numpy は core に無い）の自前計算か最適化ライブラリ群の環境 |
| B09 | 外部データと外部関数（CombiTimeTable・CSV・スケジュール・external C） | 中 | 気象・在室・料金を時系列で与える唯一の標準的な方法 | ruler: MSL `Blocks.Sources.CombiTimeTable`、仕様 3.6 の 12 章（external）。教材: 「CombiTimeTable」「ExternData」「readRealMatrix」は 0 件、`external` はソルバーの借用の文脈（solvers/l3-9-borrowing-solvers.md:63） | 新系列 L2×1・L3×1（A12 と共通）（2 ページ） | 手元 omc で可（未実行） |
| B10 | 道具と設計の実務（OMEdit・.mos・結果の .mat・ライブラリの規約・性能の測り方） | 低 | 手順の周辺。書かれていなくても学べるが、初学者の入口の摩擦 | ruler: OpenModelica User's Guide（OMEdit・Performance Analyzer・Scripting）、Buildings の Conventions。教材: OMEdit は入手先の 1 文だけ（02-environment.md:102）、「.mat の」「プロファイラ」「conversion(」は 0 件 | 新系列 L3×3 または付録（3 ページ） | OMEdit は GUI で手元では確かめない。.mos・.mat・性能は手元で可（未実行） |

### C. 制御（第 5 の系列の案。4 件・10 ページ）

| id | 主題 | 優先 | なぜ要るか | 根拠（物差しと教材の現状） | 置き場所・大きさ | 手元・CI で確かめられるか |
| --- | --- | --- | --- | --- | --- | --- |
| C01 | PID の調整（Ziegler–Nichols・IMC・ステップ応答法・限界感度） | 高 | ゲインを決める手順が無いと、28 章の PID は「動く例」止まり。実務の最初の質問 | ruler: 古典の制御の教科書（一次資料は未取得）、MSL `Blocks.Continuous.LimPID`。教材: 28 章は「実設備のチューニングには使えない」と書く（28-controls.md:167）。「Ziegler」「限界感度」「IMC」は 0 件 | 新系列 L1×1・L2×1（2 ページ） | 28 章の一次遅れのプラントで Python が回せる（未実行）。調整則の式の一次資料は取得が要る |
| C02 | 建築設備の制御シーケンス（カスケード・フィードフォワード・外気補償・最適起動・CDL） | 高 | 空調の制御は PID 1 本ではなく、設定値の補正と起動の順序で決まる。ここが実務の中心 | ruler: `Buildings.Controls.OBC`（CDL、ANSI/ASHRAE 231）と `Controls.SetPoints`、LBNL の Buildings ページが CDL を明記（2026-12-25 に取得）。教材: 「カスケード」「フィードフォワード」「外気補償」「最適起動」「CDL」は 0 件 | 新系列 L1×1・L2×2（3 ページ） | Python で 2 段制御を合成プラントに回せる（未実行）。CDL の部品の実行は Buildings で手元可（未実行） |
| C03 | 古典制御の解析（周波数応答・安定余裕・根軌跡・むだ時間・離散化 Tustin） | 中 | 調整の根拠と、むだ時間（輸送遅れ）が安定を壊す理由を説明するのに要る | ruler: 制御の教科書の目次（未取得）。教材: 28 章は 2 次の特性方程式の固有角周波数と減衰比だけ（28-controls.md:38）、「周波数応答」「安定余裕」「むだ時間」は 0 件。離散化の ZOH はソルバー L1-10 | 新系列 L2×3（3 ページ） | numpy が core に無いので、標準ライブラリの複素数で周波数応答は書ける（未実行） |
| C04 | 機器の保護と運用（ハンチング・最小オン時間・バンプレス・デマンド・需要応答） | 低 | 圧縮機の発停回数など、制御が機器を傷める場面。教材は「扱わない」と書いている | 教材: BACnet の最小オン・オフ時間は扱わない（30-bacnet.md:154）、「ハンチング」「バンプレス」「デマンド」は 0 件、ヒステリシスは 10 章の 1 例 | 新系列 L2×2（2 ページ） | Python の合成プラントで可（未実行） |

### D. 検証・運用（第 6 の系列の案。5 件・10 ページ）

| id | 主題 | 優先 | なぜ要るか | 根拠（物差しと教材の現状） | 置き場所・大きさ | 手元・CI で確かめられるか |
| --- | --- | --- | --- | --- | --- | --- |
| D01 | 検証の体系（V&V・BESTEST・ASHRAE Standard 140・BOPTEST） | 中 | 結果が合っているとはどういうことか。33 章は 1 室の解析解までで、体系が無い | 教材: 「BESTEST」（大文字）と「ASHRAE 140」は 0 件で、BOPTEST のテストケースのフォルダ名 `bestest_air` が 1 回出るだけ（optimization/l3-8-boptest-genopt.md:22）。BOPTEST と EnergyPlus は区別するが未実施（36-integrated-hvac.md:155）。一次資料の ASHRAE のページは 403 で未取得 | 新系列 L1×1・L2×1（2 ページ） | 実行ではなく読み方の整理。Buildings の Validation は手元で個別に（未実行） |
| D02 | 校正の指標と手順（CV(RMSE)・NMBE・Guideline 14・校正期間と検証期間） | 中 | 33 章の同定の続き。実測と合わせたとき、どの数字で「十分」とするか | 教材: 「CV(RMSE)」「NMBE」「Guideline 14」は 0 件、校正は 36 章に 1 文（36-integrated-hvac.md:161）。33 章の同定は合成データ（33-validation.md:174）。ASHRAE の一次資料は未取得 | 新系列 L2×2（2 ページ） | Python の合成データで指標の計算は可（未実行）。基準値は一次資料が要る【未確認】 |
| D03 | 測定の不確かさとデータの前処理（センサ誤差・欠損・外れ値・時刻合わせ） | 中 | 実測データは必ず汚れている。33 章の合成データはこれらを入れていない | 教材: センサの校正誤差と時刻のずれは「入っていない」（33-validation.md:174）。「欠損」「外れ値」「センサの精度」は 0 件 | 新系列 L2×2（2 ページ） | Python の合成データに欠損・外れ値を注入して確かめる（未実行） |
| D04 | 故障検知・診断（FDD）・劣化 | 低 | 運用の段。モデルを実機の監視に使う場合の入口 | 教材: 「故障検知」「FDD」「異常検知」「劣化」は 0 件 | 新系列 L2×2（2 ページ） | 合成の故障を Python で注入して可（未実行）。実機は無い |
| D05 | 試運転・M&V・費用と CO2（ライフサイクル評価） | 低 | 設計から運用までのつながり。教材の主軸の外に近い | 教材: 「IPMVP」「M&V」は 0 件、「試運転」は Siemens の文書名「仮想試運転」の 1 回だけ（solvers/l3-12-more-tools.md:30）、「CO2排出」「ライフサイクルコスト」は 0 件 | 新系列 L2×2（2 ページ） | 読み方の整理が中心。実行例は合成（未実行） |

### E. 連携の実務（付録または既存系列の L3。3 件・5 ページ）

| id | 主題 | 優先 | なぜ要るか | 根拠（物差しと教材の現状） | 置き場所・大きさ | 手元・CI で確かめられるか |
| --- | --- | --- | --- | --- | --- | --- |
| E01 | FMU の検査と互換性（FMU Compliance Checker・cross-check） | 低 | 配布する FMU が他のツールで読めるかの確認。35 章の配布の続き | 教材: 「fmuCheck」「FMUChecker」「cross-check」は 0 件 | 付録または 20 章の L3（1 ページ） | 検査ツールが手元に無く未実行。取得は外部のバイナリが要る |
| E02 | OMSimulator の実践（FMU の組立・Python API・SSP の実行） | 低 | SSP の章は自前の Python で組む。標準的な道具で同じことをどう書くか | 教材: OMSimulator は最適化の資料の表の 1 行（optimization/l3-5-om-tools.md:24）。SSP の章は自前 | 付録または 24・25 章の L3（2 ページ） | 手元の omc に同梱されるが、動かしていない（未実行） |
| E03 | 追加の通信・データモデル・セキュリティ・BIM（OPC UA・MQTT・Brick・IFC） | 低 | 実システムの接続の全体像。教材は Modbus・BACnet・KNX の 3 種に絞っている | 教材: 「OPC UA」「MQTT」「Brick」「IFC」「セキュリティ」は 0 件。IBPSA Project 1 のページは IFC・CityGML・Modelica の 3 標準を名指す（2026-12-25 に取得） | 付録（2 ページ） | 実機・実ネットワークは無く、loopback までに限られる（未実行） |

## 上位 10 件

| 順位 | 候補 | なぜ要るか | 無いことの根拠 | 置き場所の案 | 実行で確かめられるか |
| --- | --- | --- | --- | --- | --- |
| 1 | A01 湿り空気 | 冷房は除湿を含む。顕熱だけの一室の次に詰まる | 「湿り空気」「露点」「絶対湿度」0 件。36 章は湿度を含まないと明記（`36-integrated-hvac.md:13`） | 新系列 L1×2・L2×1 | 式は Python（未実行）。MSL の `MoistAir` の例は手元で実行（F02） |
| 2 | A03 ポンプ・ファンの運転点 | 09 章の運転点はポンプの曲線が無く、動力と回転数制御に進めない | 「ポンプ曲線」「揚程」「相似則」「ダクト」0 件。「ポンプ」35 回は蒸気サイクルと SimpleHouse の部品名 | 新系列 L1・L2・L3 | MSL `PumpingSystem`（F03）と Buildings `PumpsParallel`（F10）を手元で実行 |
| 3 | A02 熱交換器 | コイル・熱源・熱回収の共通の部品。14 章の抽気も名前だけ | 「LMTD」「有効度」0 件。13 章は「名前を読んだだけ」（`13-aixlib.md:30`） | 新系列 L1・L2 | Buildings の `DryCoilEffectivenessNTUMassFlow` を手元で実行（F09）。式は Python（未実行） |
| 4 | A06 冷凍サイクルと冷媒 | COP をカルノーと固定値で止めると、サイクルの損失が見えない | 「過冷却」「R134a」「体積効率」0 件。物性値は載せない方針（`15-vclib.md:96`） | 新系列 L1・L2・L3 | MSL の R134a で理想サイクルを手元の omc で計算（F07: 暖房 COP 6.94）。CoolProp は不要 |
| 5 | A09 壁体の熱伝導と熱伝達 | 10 章の G の中身。壁の層・熱橋・対流・放射 | 「熱貫流」「多層壁」「対流熱伝達」0 件。簡略化の 1 文だけ（`10-building-thermal.md:15`） | 新系列 L1・L2×2 | 1 次元の差分は Python（未実行） |
| 6 | B01 言語の部品 | 多層壁・多室・配管の分割は配列と for で書く | 「for 方程式」「enumeration」「配列式」0 件。`record` は使わない（`03-language.md:22`） | 新系列 L1×2・L2 | 自作モデルを手元の omc で実行（F01） |
| 7 | B04 Media の使い方 | 湿り空気・冷媒に進む前提 | 「ThermodynamicState」「setState_」「MoistAir」0 件。一定物性の水 1 種（`09-fluid-media.md:47`） | 新系列 L1・L2 | MoistAir と R134a を手元の omc で実行（F02・F07） |
| 8 | B06 診断の実践 | 読み手が最も詰まるのは「エラーが出た」とき | 数え方は 03 章にあるが、直し方の手順が無い。ログの読み方は「まだ扱っていません」（`solvers/l1-9-initialization.md:115`） | 新系列 L2・L3×2 | 壊したモデルを手元の omc で動かす。メッセージは版で違う（版を併記） |
| 9 | C01 PID の調整 | 28 章は「実設備のチューニングには使えない」と自分で書く | 「Ziegler」「限界感度」「IMC」0 件 | 新系列 L1・L2 | 28 章のプラントで Python（未実行） |
| 10 | A12 気象データ | 年間の計算の出発点。教材は合成の外気温だけ | 「TMY」「EPW」「アメダス」「標準年」0 件 | 新系列 L1・L3（B09 と共通） | Buildings の `ReaderTMY3` を手元で実行（F12）。国内の形式は未取得 |

次点は、A13 熱負荷計算（高）、A05 流体モデルの数値の作法（高）、C02 建築設備の制御シーケンス（高）。

## 系列の案

| 系列 | 件数 | ページ | 内容 | 前提・順序 |
| --- | --- | --- | --- | --- |
| A 熱流体・設備の物理（`deep-dive/hvac/`） | 17 | 38 | 空気（A01）→ 機器（A02〜A08）→ 建物（A09〜A14）→ システム（A15〜A17） | B04 の後。A01〜A03 と A05 を先に |
| B Modelica 言語と道具（`deep-dive/language/`） | 10 | 23 | 部品（B01・B02）→ 書き方（B03〜B05）→ 診断・試験・線形化（B06〜B08）→ 外部データ・道具（B09・B10） | A の前提（B04）と B06 が先 |
| C 制御（`deep-dive/controls/`） | 4 | 10 | 調整（C01）→ 設備の制御（C02）→ 解析（C03）→ 保護と運用（C04） | B08 の後に C03 |
| D 検証・運用（`deep-dive/validation/`） | 5 | 10 | 検証の体系（D01）→ 校正（D02）→ 不確かさとデータ（D03）→ FDD・運用（D04・D05） | A・B の後 |
| E 連携の実務（付録または既存系列の L3） | 3 | 5 | FMU の検査・OMSimulator・追加の通信 | 独立 |

既存の 2 系列（ソルバー 35・最適化 40）と同じ 4 段（L0〜L3）に乗せる場合、**L0 の置き場所が無い**。ソルバーの L0 は 05 章（字数超過）で、本文に足さず、入口に案内を 1 行だけ置いた（`book/deep-dive/README.md`）。新しい系列も、入口の `index.md` を L0 の地図にして、章には足さない形が合う。

最初の 1 バッチ（10 ページ）の案: B04（2）→ A01（3）→ A02（2）→ A03（3）。理由は、B04 が A01・A06 の前提で、A01〜A03 が教材の軸の「空気・熱交換・流れ」を 1 組で埋め、すべて手元か MSL で実行して確かめられる（F02・F03・F09）ため。次の 1 バッチは、B01（3）・B06（3）・A06（3）が自然。

## 実行で確かめたこと

手元の omc は **1.28.0-dev.beta.2**（開発版）。教材と CI が固定する 1.27.2 では回していない。Buildings は手元が 12.1.2 で、CI の `buildings` ジョブの版とは違う。次は「その主題が動かせる見込みがある」ことの確認で、ページの数値の根拠ではない（値の照合はしていない。F01 と F07 は数値を出した）。記録は `data/curriculum-gaps-2026-12/feasibility.csv`。

| id | 内容 | 対象 | 版 | 区分 | 結果と備考 |
| --- | --- | --- | --- | --- | --- |
| F01 | 配列・for 方程式・record の配列・enumeration・関数の呼び出しを 1 つにまとめた自作の 3 室モデル（Lang.Rooms） | B01 | Modelica 4.1.0（自作モデルのみ）・omc 1.28.0-dev.beta.2 | 実行した | y = twice(T) が 2×T と一致（T3 = 275.79 K、y3 = 551.58）。CI の 1.27.2 では未実行 |
| F02 | Modelica.Media.Examples.MoistAir（湿り空気の物性の例） | A01・B04 | Modelica 4.1.0+maint.om・omc 1.28.0-dev.beta.2 | 実行した | 初期化・積分とも成功。値は照合していない |
| F03 | Modelica.Fluid.Examples.PumpingSystem | A03 | Modelica 4.1.0+maint.om・omc 1.28.0-dev.beta.2 | 実行した | 成功（初期化で警告 1 件）。値は照合していない |
| F04 | Modelica.Fluid.Examples.HeatingSystem | A04 | Modelica 4.1.0+maint.om・omc 1.28.0-dev.beta.2 | 実行した | 初期化はホモトピー 3 歩で成功。値は照合していない |
| F05 | Modelica.Fluid.Examples.IncompressibleFluidNetwork | A04 | Modelica 4.1.0+maint.om・omc 1.28.0-dev.beta.2 | 実行した | 成功。値は照合していない |
| F06 | Modelica.StateGraph.Examples.FirstExample | B05 | Modelica 4.1.0+maint.om・omc 1.28.0-dev.beta.2 | 実行した | 成功。値は照合していない |
| F07 | MSL の R134a（R134a_ph）で理想サイクル。蒸発 0 ℃・凝縮 40 ℃、圧縮は等エントロピー（自作 Cyc） | A06・B04 | Modelica 4.1.0+maint.om・omc 1.28.0-dev.beta.2 | 実行した | h1 = 398.60 kJ/kg、h2s = 422.55、h3 = 256.41。暖房 COP 6.94、冷房 COP 5.94（カルノー暖房 313.15/40 = 7.83 より小さい）。表の値との照合はしていない |
| F08 | linearize(Modelica.Blocks.Examples.PID_Controller) | B08 | Modelica 4.1.0+maint.om・omc 1.28.0-dev.beta.2 | 実行した | 線形化モデルを書き出して成功（初期化はホモトピー 3 歩）。行列の値は照合していない |
| F09 | Buildings.Fluid.HeatExchangers.Examples.DryCoilEffectivenessNTUMassFlow | A02 | Buildings 12.1.2・omc 1.28.0-dev.beta.2 | 実行した | 成功。CI の buildings ジョブは別の版（v12.1.0）を使う。値は照合していない |
| F10 | Buildings.Fluid.Movers.Examples.PumpsParallel | A03 | Buildings 12.1.2・omc 1.28.0-dev.beta.2 | 実行した | 成功。値は照合していない |
| F11 | Buildings.Fluid.Storage.Examples.Stratified | A08 | Buildings 12.1.2・omc 1.28.0-dev.beta.2 | 実行した | 成功。値は照合していない |
| F12 | Buildings.BoundaryConditions.WeatherData.Examples.ReaderTMY3（1 日） | A12 | Buildings 12.1.2・omc 1.28.0-dev.beta.2 | 実行した | 成功（ライブラリ同梱の気象ファイル）。値は照合していない |
| F13 | Modelica.Fluid.Examples.HeatExchanger を simulate | A02 | Modelica 4.1.0+maint.om・omc 1.28.0-dev.beta.2 | 試し方の誤り | これはモデルでなくパッケージで、ビルドが失敗した（Cannot instantiate ... due to class specialization package）。中のモデル名で試し直していない |

標準ライブラリの Python で書ける、と書いた主題（湿り空気・熱交換器・ポンプの運転点・壁の差分・太陽位置・PID の調整・周波数応答ほか）は、**式を書けば動く見込みで、この監査では実行していない**。`numpy` は `requirements-*.txt` の core に無い（最適化ライブラリ群の環境にはある）ので、行列や固有値は標準ライブラリの複素数と自前の計算になる。

## 取れなかった資料

- ASHRAE の便覧のページ（G07）: HTTP 403。回避していない。Guideline 14（CV(RMSE)・NMBE の基準値）、Standard 140（BESTEST）、Standard 55 の式と数値は【未確認】で、D01・D02・A14 の一次資料は未取得。
- 空気調和・衛生工学会のトップページ（G08）: 接続できなかった。再試行も別の URL もしていない。国内の便覧の章立ては【未確認】。
- 建築研究所の資料（G05）は目次までで、算定方法・気象データの本文は読んでいない。
- 仕様 3.6・Modelica by Example・User's Guide は目次だけ。章の本文の主張は引いていない。教科書（制御・熱交換・空調の定番）の目次は、公開のページを取りにいっていない（候補の根拠は、ライブラリの構成と教材の現状に置いた）。【未確認】

## 所有者が決めること（既定つき）

1. 新しい系列を作るか — 既定: **作る**。A（熱流体・設備）を 3 本目、B（Modelica 言語）を 4 本目に。C・D は A・B の後で再判断。
2. 何から始めるか — 既定: B04 → A01 → A02 → A03 の 10 ページ（最初の 1 バッチ）。続けて B01・B06・A06。
3. L0（外観）の置き場所 — 既定: 新系列の入口 `index.md` の地図で担い、章には足さない（章は上限で増やせないため）。
4. 新しい章を足すか（`doc/plan/book.md` の 8 節は 36 章のまま） — 既定: **足さない**。
5. 冷媒の物性: MSL 同梱の `Modelica.Media.R134a` を使うのは、15 章の「物性ライブラリを依存に入れない」方針（`15-vclib.md:96`）に触れるか — 既定: **触れない**（新しい依存ではない）。CoolProp は入れない。
6. 国内の規準（省エネ法・BEST・拡張アメダス）を扱うか — 既定: 公的機関（建築研究所）の公開資料の**読み方の案内だけ**（A17）。算定プログラムの再現はしない。34 章の「企業・特許・人名を足さない」は変えない。
7. 新ページの数値の版 — 既定: ページに手元の omc の版（1.28.0-dev）を書き、CI の 1.27.2 での確認は、ページを足すセッションで回す（回せなければ「未実行」と書く）。
8. 一次資料が取れないもの（ASHRAE・SHASE・ISO）— 既定: 【未確認】で進める。式は実験で裏付け、規格の数値の基準は載せない。
9. 規格の式（PMV・Guideline 14 の基準値）の再現 — 既定: **再現しない**（有料の規格。公開の資料で確かめられる範囲だけ）。A14 と D02 を低〜中に置いた理由。
10. D 系列（検証・運用）と E（連携の実務）— 既定: **後回し**。教材の軸の外に近く、実機が無い（loopback のみ）ため。

## 再現と検査

- `data/curriculum-gaps-2026-12/coverage.csv`（111 行）、`candidates.csv`（39 行）、`feasibility.csv`（13 行）。
- `tests/test_curriculum_gaps.py`（core、標準ライブラリだけ、通信しない）: (1) この報告の候補の表の件数・優先度の内訳・系列の内訳が `candidates.csv` と合う、(2) 候補の ID と地図の `候補` の列が相互に引ける、(3) 状態が「無」「浅」の行の「本文に無い語」が、今も `book/`（`references.md` を除く）に 0 件、(4) 「有」「浅」の行の場所（ファイル）が在り、錨の語がそのファイルに在る、(5) 台帳の形（id の重複なし、URL と確認日、取得状態）、(6) 実行の記録（13 行）と報告の表の ID が合う。**あとで主題が足されたら、(3) が落ちて、この報告と CSV の更新を促す**。
- 地図の行を作った手順は、主題ごとに探した語を `coverage.csv` の `探した語` に残した（同じ語で `book/` を数え直せる）。
