# S119 ソルバー調査 C: FMI・連成・他の CAE（2026-12-16）

担当 C の調査。章の本文は書かない。一次情報（仕様の本文、公式ドキュメント、公式リポジトリ、原論文の書誌）を集め、事実ごとに出典・確認日・取得状態を付けた。台帳は [sources-solvers-2026-12-16-C-fmi-coupling-cae.json](sources-solvers-2026-12-16-C-fmi-coupling-cae.json)。表の「出典」の `[C12]` は、この台帳の `id` 12 を指す。確認日はすべて 2026-12-16。

取得状態の言い方は次の 4 つ。「本文を読んだ」は取得して該当節を直接読んだもの、「一部」は文書の一部だけ読んだもの、「要旨だけ」は要約モデルを経由したもの（WebFetch）または書誌（Crossref のメタデータ）だけのもの、「取得できず」は読めなかったもの。記憶だけの事実は【未確認（記憶）】、推測は【筆者の整理】と書いた。

S119 の統合役の照合（2026-12-16）: 要の事実を原文で読み直した結果は [solvers-2026-12-16.md](solvers-2026-12-16.md) の 2 節の表。この文書を直した箇所は、そこに「直した」と書いた。

## 1. 要約

- FMI は、ソルバーの置き場所で 2 つに分かれる。Model Exchange（ME）は FMU が導関数を差し出し、積分は取り込む側。Co-Simulation（CS）は FMU が自分のソルバーを持ち、取り込む側は `doStep` で通信刻みを進めさせるだけ。FMI 3.0 は Scheduled Execution（SE、取り込む側のスケジューラが部分モデルを起動する）を足した [C1][C10]。
- CS の FMU が中で何を使うかは仕様が決めない。仕様が決めるのは、通信点の約束（`doStep` は必ず `tc+h` に着く）と、能力フラグ（可変通信刻み、状態の保存と復元、入力の補間など）だけ。マスターアルゴリズムも仕様の外 [C2][C3][C4]。
- ツールの既定は違う。OpenModelica 1.27 系の手引き（調査では v1.27.1。S119 の照合で、1.27.2 の手引き `/1.27/fmitlm.html` も同じ文面と確かめた）は CS の積分法を Forward Euler（既定）と CVODE から選ぶと書き、開発版（v2.0.0-dev）の手引きは CVODE を既定と書く。Simulink の `exportToFMU`（R2026b）は CS に固定刻みを求める。Dymola の公式の解説は読めなかった（二次情報のみ）[C24][C26][C35][C33]。
- ME では取り込む側が、時刻・状態・入力を渡し、導関数とイベント指示子を受け取り、積分とイベントの位置決めを行う。FMPy は `Euler`・`CVode`、PyFMI は Assimulo 経由で CVode ほか、OMSimulator は `euler`・`cvode`・`ida` を持つ [C5][C40][C42][C44]。SSP は積分法を決めない（開始・終了時刻だけ）[C46]。
- 連成のマスターは、Jacobi（並列）と Gauss-Seidel（直列）、陽的と陰的に分かれる。陰的（反復）はステップのやり直しが要り、FMI では `canGetAndSetFMUstate` が前提。この教材の C 製の熱 FMU は状態を保存できず、陰的連成にできない [C3][C17][C47][C76]。
- 「ソルバー」は分野で指すものが違う。1D システムは時間積分＋非線形＋線形、FEM 構造は Newmark・HHT・中心差分と線形ソルバー、CFD は時間スキーム＋圧力速度連成＋線形ソルバー、マルチボディは index-3 の DAE、回路は台形則・Gear＋Newton＋修正節点解析 [C66][C68][C69][C71][C72]。
- 外部のソルバーを借りる道は 4 つ: ライブラリ（SUNDIALS、PETSc TS、SciPy、DifferentialEquations.jl）、FMI（ME は相手のソルバー、CS はソルバーごと）、連成ソフト（preCICE、MpCCI、DACCOSIM、MUSCLE3、OMSimulator）、Modelica の `external "C"` と外部オブジェクト。ライセンスは SUNDIALS が BSD-3-Clause、preCICE・PyFMI・Assimulo・DACCOSIM が LGPL-3.0、OpenModelica が AGPL-3.0 または OSMC-PL [C29][C55][C43][C58][C28]。
- 読めなかったもの（公式ドキュメントのログイン壁、Cloudflare、書誌のみ）と、記憶だけの事実は 5 節に一覧した。

## 2. 担当の問いごとの節

### 2.1 FMU Co-Simulation に同梱できるソルバー

#### 外観（大学入学レベル）

CS の FMU は「箱」で、中にモデルとソルバーが入っている。外から見えるのは、入力を渡して「時刻 t から h だけ進めて」と頼み、出力を受け取ることだけ。箱の中は、電卓のように 1 回の計算で済ませる方法でも、刻みを自動で調整しながら進む方法でもよい。外が頼む刻み（通信刻み）と、箱が内側で使う刻み（内部刻み）は別のものである。外から見て「ちょうど h 先に着く」ことが約束で、中で何回に分けて進んだかは見えない。

#### もう少し詳しく

- 通信刻み H（`doStep` の第 3 引数）と内部刻み。FMI 2.0.5 は `fmi2DoStep` が通信点 `tc+h` に必ず着くと定める。どう着くかは FMU の自由。FMI 3.0.2 は、固定刻みの内部ソルバーが正確に着けないことを認め、`lastSuccessfulTime` が期待と違ってよいと書き、`fixedInternalStepSize` を足した（取り込む側はその整数倍を通信刻みにする）。
- 通信刻みの間、入力は定数（ゼロ次ホールド）と仮定されるのが最も単純な形。補間したい場合、FMI 2 は `canInterpolateInputs` と `fmi2SetRealInputDerivatives`（入力の時間微分を渡す）と `maxOutputDerivativeOrder`（出力の微分を返す）。FMI 3 はこれを Intermediate Update（FMU が刻みの途中で取り込む側を呼び返し、取り込む側が補間多項式の値を入れる）に替え、`fmi2SetRealInputDerivatives` を削除した。
- ロールバック。刻みを失敗扱いにしてやり直すには、刻みの始めで `fmi2GetFMUstate` により状態を保存し、`fmi2SetFMUstate` で戻して `doStep` を縮めた刻みで呼ぶ。FMU は `canGetAndSetFMUstate = true` を宣言している必要がある。陰的連成（反復）と可変刻みのマスターが使う。
- イベント。FMI 2 の CS では FMU の内部のイベントは外から見えない。FMI 3 の CS は Event Mode と early return で、取り込む側にイベントを知らせられる（`hasEventMode`）。
- ツールの選択。OpenModelica は `--fmiFlags=s:euler` または `s:cvode` で書き出し、FMU の `resources/<名>_flags.json` を書き換えると再コンパイルなしに変えられる。Simulink は CS に固定刻みを求める。Dymola は、二次情報によれば CVODE と、Dymola 自身のソルバーを選べ、固定刻みの inline integration も使える。

#### 実装・仕様まで

- 仕様の式。FMI 2.0.5 の 4.1.2 は、CS の FMU を「通信点でだけ外と値を交換するサンプル値系」とし、1 刻みの写像 Φ（状態の更新）と Γ（出力）で書く。ODE を内蔵するなら、刻みの間の ODE を解く。剛性の例として、状態の更新を `x + (I - h ∂φ/∂x)^{-1} h φ + O(h²)`（陰 Euler の 1 ステップ）と書いている。仕様はソルバーの選択を要求せず、例を示すだけである。
- 能力フラグの全体。FMI 2.0.5 の 4.3.1: `canHandleVariableCommunicationStepSize`、`canInterpolateInputs`、`maxOutputDerivativeOrder`、`canRunAsynchronuously`、`canBeInstantiatedOnlyOncePerProcess`、`canNotUseMemoryManagementFunctions`、`canGetAndSetFMUstate`、`canSerializeFMUstate`、`providesDirectionalDerivative`。既定は boolean が false、unsignedInt が 0。FMI 3.0.2 は `canGetAndSetFMUState` と綴りが変わり、`fixedInternalStepSize`・`recommendedIntermediateInputSmoothness`・`providesIntermediateUpdate`・`mightReturnEarlyFromDoStep`・`canReturnEarlyAfterIntermediateUpdate`・`hasEventMode` を足し、`canInterpolateInputs`・`canRunAsynchronuously` を無くした。
- 同梱ソルバーの配り方。バイナリ FMU は `binaries/<プラットフォーム>/` の共有ライブラリ。ソースコード FMU は `sources/` に C のソースを置き、FMI 2 は `<CoSimulation><SourceFiles>` に、FMI 3 は `buildDescription.xml` の `BuildConfiguration` に書く。仕様は、ランタイムライブラリがライセンスの都合で同梱できない場合の扱い（受け取る側が用意する）を述べている。OpenModelica は CMake で書き出し、`BUILD_SHARED_LIBS`（既定 ON）、`NEED_CVODE`（既定 OFF）、`RUNTIME_DEPENDENCIES_LEVEL`（既定 `modelica`）を持つ。プラットフォームを空にするとソースコードだけの FMU になる。
- ライセンス。SUNDIALS は BSD 3-Clause（v7.9.0、2026-09-03）で、CVODE は Adams（次数 1〜12）と BDF（次数 1〜5）を持ち、ルート探索（イベント検出）を備える。OpenModelica 本体は AGPL v3 または OSMC-PL（OSMC 会員向けの EPL 系の条件を含む）。FMU に同梱される OpenModelica のランタイムのソースにも OSMC のヘッダが付くが、FMU の再配布で AGPL がどう効くかはライセンス本文に書かれておらず【未確認】（法的判断は調べていない）。
- この教材の熱 FMU（`src/C/thermal-fmu/`）。`modelDescription.xml` は FMI 2.0 の CS で、能力の宣言は `canHandleVariableCommunicationStepSize="true"` の 1 つだけ。`fmi2DoStep` は保持入力で `T_next = T + (T_eq - T)(1 - exp(-G h/C))` と、線形 ODE の厳密解を 1 回で更新する（`expm1` で桁落ちを避ける）。積分器を持たず、内部刻みは通信刻みと同じ 1 回。`t` が直前の通信点と違うと `fmi2Error`。`fmi2GetFMUstate`・`fmi2SetFMUstate`・`fmi2CancelStep` は `fmi2Error` を返す。入力補間と出力微分も未対応。OpenModelica 由来の `ThermalPlant.fmu` は、既定の Forward Euler で `fmi2DoStep` に Euler 刻みを 1 回行う（21 章の記録）。

#### 根拠の事実

| ID | 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- | --- |
| 1-1 | FMU は自分のソルバーを持つ（CS）か、環境に数値積分を求める（ME）。CS は「ソルバーとともに書き出したランナブルコード」を結合する用途 | [C1] FMI 2.0.5 概要 | https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/1___overview.adoc | 2026-12-16 | 本文を読んだ（冒頭） |
| 1-2 | 通信点でマスターが全スレーブの出力を集め、入力を配り、次の刻みへ進める。各スレーブは「適切なソルバー」で刻みの間を積分する。最も単純な方式は未知の入力を `u(tc_i)` の定数で近似する。FMI はマスターアルゴリズムを定めない（§4.1.1） | [C2] FMI 2.0.5 CS の数式 | https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_1_co-simulation_math.adoc | 2026-12-16 | 本文を読んだ |
| 1-3 | 能力の例: 可変通信刻み、棄却した刻みを縮めてやり直す、補間のための出力の時間微分、ヤコビアン（§4.1.1） | [C2] | 同上 | 2026-12-16 | 本文を読んだ |
| 1-4 | CS は、刻みの間に内部イベントが起きてよいハイブリッド ODE を扱うが、イベントは FMU の外から見えない。1 刻みの写像は Φ_i・Γ_i。剛性の例は陰 Euler 形の更新式（§4.1.2） | [C2] | 同上 | 2026-12-16 | 本文を読んだ |
| 1-5 | `fmi2DoStep` は `tc+h` ちょうどまで積分しなければならず、方法は FMU に任される。`fmi2Discard`・`fmi2Error` の後は、刻みの始めに `fmi2GetFMUState` で状態を保存してあるときだけ、`fmi2SetFMUState` ののち縮めた刻みでやり直せる。`currentCommunicationPoint` は変えられない（§4.2.2） | [C3] FMI 2.0.5 CS の API | https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_2_co-simulation_api.adoc | 2026-12-16 | 本文を読んだ |
| 1-6 | `fmi2SetRealInputDerivatives` で入力の n 階微分を渡し、`canInterpolateInputs` が有効性を示す。`fmi2GetRealOutputDerivatives` は `maxOutputDerivativeOrder` まで。多項式の補間・外挿と、より高度な外挿を支える（§4.2.1） | [C3] | 同上 | 2026-12-16 | 本文を読んだ |
| 1-7 | CS の能力フラグ 9 個と既定値（boolean は false、unsignedInt は 0）。`needsExecutionTool = false` ならスレーブは FMU の中にソースまたはバイナリで完全に含まれる（§4.3.1） | [C4] FMI 2.0.5 CS のスキーマ | https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_3_co-simulation_schema.adoc | 2026-12-16 | 本文を読んだ |
| 1-8 | FMU はソース、バイナリ、またはその両方で配れる。ソース配布では C のソースを `<CoSimulation><SourceFiles>` に書く。ランタイムライブラリを同梱できないときは受け取る側が用意する。共有ライブラリは依存を静的リンクするのが望ましい（§2.3） | [C8] FMI 2.0.5 FMU の配布 | https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/2_3_fmu_distribution.adoc | 2026-12-16 | 一部 |
| 1-9 | FMI 3.0.2: CS は「FMU がふつう自分のソルバーまたはスケジューラを含む」。機能表（§1.2.4）で「Solver Included」は ME が不可、CS が Possibly、SE が Possibly | [C10] FMI 3.0.2 概要 | https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/1___overview.adoc | 2026-12-16 | 本文を読んだ |
| 1-10 | FMI 3.0 の CS に early return、Event Mode、Intermediate Update、Clocks を追加。非同期モードと `fmi2SetRealInputDerivatives` は削除（§1.1） | [C10] | 同上 | 2026-12-16 | 本文を読んだ |
| 1-11 | `fmi3DoStep` の戻り値 `eventHandlingNeeded`・`earlyReturn`・`lastSuccessfulTime`。固定刻みの内部ソルバーが `tc+h` に正確に着けない場合を例に、`lastSuccessfulTime` が期待とずれてよい（§4.2.1） | [C17] FMI 3.0.2 CS の状態機械 | https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_2_co-simulation_api.adoc | 2026-12-16 | 本文を読んだ |
| 1-12 | CS のスキーマ属性: `canHandleVariableCommunicationStepSize`、`fixedInternalStepSize`（取り込む側は整数倍を通信刻みにする）、`maxOutputDerivativeOrder`、`recommendedIntermediateInputSmoothness`、`providesIntermediateUpdate`、`mightReturnEarlyFromDoStep`、`canReturnEarlyAfterIntermediateUpdate`、`hasEventMode`（クロックを持つ FMU は true 必須）（§4.4） | [C18] FMI 3.0.2 CS のスキーマ | https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_4_co-simulation_schema.adoc | 2026-12-16 | 本文を読んだ |
| 1-13 | Intermediate Update Mode: FMU が刻みの途中でコールバックし、取り込む側が入力の近似値を入れ、仮の（tentative）出力と確定した出力を区別する。FMI 2 の入力微分と同じ近似を、補間多項式の評価を取り込む側に移して行える。高次の多段法は通信点でリセットしなくてよい（§4.2.2） | [C17] | 同上 | 2026-12-16 | 本文を読んだ |
| 1-14 | 通信点の間の連続入力は連続と仮定される。入力が不連続に変わるなら取り込む側がイベントを起こす。Event Mode なしの CS では、不連続の検出にヒューリスティックが要る（§4.1.1） | [C16] FMI 3.0.2 CS の概念 | https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_1_co-simulation_math.adoc | 2026-12-16 | 本文を読んだ |
| 1-15 | 刻みの繰り返しは `fmi3SetFMUState` で通信点の状態に戻して `fmi3DoStep` をやり直す。Step Mode の `fmi3Get`・`fmi3Set` の並びだけでは通信点の代数ループを扱えない（§4.2.1、§2.2.11） | [C17][C11] FMI 3.0.2 共通の仕組み | https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/2_2_common_mechanisms.adoc | 2026-12-16 | 本文を読んだ（該当節） |
| 1-16 | OpenModelica 1.27.1 の手引き: CS の積分法は Forward Euler（既定）と SUNDIALS CVODE。Forward Euler は `fmi2DoStep` で通信刻みの Euler 刻みを 1 回行う。CVODE のときは `--fmuRuntimeDepends=modelica` を勧める。FMI 2.0.4 の ME・CS を書き出す | [C24] OpenModelica 利用者の手引き v1.27.1 | https://openmodelica.org/doc/OpenModelicaUsersGuide/v1.27.1/fmitlm.html | 2026-12-16 | 本文を読んだ |
| 1-17 | v1.26.0・v1.25.0 の手引きも同じ記述（Forward Euler が既定） | [C25] | https://openmodelica.org/doc/OpenModelicaUsersGuide/v1.26.0/fmitlm.html | 2026-12-16 | 本文を読んだ（該当節。v1.27.1 と同文） |
| 1-18 | 開発版（v2.0.0-dev、URL は latest）の手引き: CVODE が既定。Forward Euler もイベントを二分法で見つける。FMU は `sources/3rdParty` に SUNDIALS のソースを持つ。FMI 3.0 は実験的。`resources/<名>_flags.json` の `{"s":"euler"}` を書き換えて再コンパイルなしに積分法を替えられる | [C26] | https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/fmitlm.html | 2026-12-16 | 本文を読んだ |
| 1-19 | v1.27.1 の CMake 設定: `NEED_CVODE`（既定 OFF）、`CVODE_DIRECTORY`（SUNDIALS 5.4.0 の `sundials_cvode`・`sundials_nvecserial`）、`RUNTIME_DEPENDENCIES_LEVEL`（none / modelica［既定］/ all）。プラットフォームを空にするとソースコードだけの FMU | [C24] | 同上 | 2026-12-16 | 本文を読んだ |
| 1-20 | `--fmiFlags`: FMU に `<fmiPrefix>_flags.json` を `resources` に作る。例 `--fmiFlags=s:cvode,nls:homotopy`。既定は無効。`--fmuCMakeBuild` 既定 true | [C27] v1.27.1 の omc フラグ | https://openmodelica.org/doc/OpenModelicaUsersGuide/v1.27.1/omchelptext.html | 2026-12-16 | 本文を読んだ（該当項目） |
| 1-21 | OSMC 公開ライセンス: AGPL v3 のほか、OSMC 会員向けの EPL 系 2 モード。バージョン 1.8。FMU の生成コードやランタイムの扱いは本文に記述なし | [C28] OSMC-License.txt | https://raw.githubusercontent.com/OpenModelica/OpenModelica/master/OSMC-License.txt | 2026-12-16 | 本文を読んだ（冒頭と grep） |
| 1-22 | SUNDIALS は BSD 3-Clause。最新 v7.9.0（2026-09-03） | [C29][C30] | https://raw.githubusercontent.com/LLNL/sundials/main/LICENSE | 2026-12-16 | 本文を読んだ |
| 1-23 | CVODE は非剛性に Adams-Moulton（次数 1〜12）、剛性に BDF（次数 1〜5）。ルート探索あり。SUNDIALS の全パッケージは BSD 3-Clause | [C31] SUNDIALS CVODE の手引き | https://sundials.readthedocs.io/en/latest/cvode/Mathematics_link.html | 2026-12-16 | 一部 |
| 1-24 | 【二次】Dymola の CS 書き出しは 4 種（ME、CVODE の CS、ME と CVODE の CS、Dymola ソルバーの CS）。固定刻みの inline integration の設定は CS の FMU にも効く。`modelDescription.xml` の `generationTool` で確かめられる。出版社の公式マニュアルは読めなかった | [C33] Claytex（Technia）ブログ | https://blog.technia.com/en/mbse/how-to-export-a-cosim-fmu-with-inline-integration-part-1/ | 2026-12-16 | 本文を読んだ（二次） |
| 1-25 | 【二次】Dassault の製品ページは、CS を「各 FMU が自分の数値ソルバーを使う」、ME を「共通の数値ソルバー」と説明するだけで、書き出すソルバーの種類の記述なし | [C34] | https://www.3ds.com/products/catia/dymola/export-capabilities-interfacing-other-software | 2026-12-16 | 本文を読んだ |
| 1-26 | Simulink: `exportToFMU` の説明は「CS の FMU にはモデルのソルバーが固定刻みであること」を求め、FMI 2.0 と 3.0 に対応（R2026b）。別の「単体の FMU を書き出す」ページは「可変刻みのソルバーを使うモデルから FMU を作る」例を挙げる。2 つの記述の食い違いの解消は未確認 | [C35][C36] | https://www.mathworks.com/help/fmuexport/ref/exporttofmu.html | 2026-12-16 | 要旨だけ（WebFetch。curl は拒否された） |
| 1-27 | Wolfram System Modeler: FMI 2.0 の ME と CS を import・export。CS では「FMU が自分のソルバーとともに出荷される」。書き出すソルバーの種類は記述なし | [C38][C39] | https://reference.wolfram.com/system-modeler/UserGuide/ModelCenterFMUExportAndImport.html | 2026-12-16 | 本文を読んだ（版は記載なしで【未確認】） |
| 1-28 | 熱 FMU の `fmi2DoStep`: 保持入力で指数形の厳密な更新を 1 回。`t` が直前の通信点と違う、`h<=0`、停止時刻超過、出力が 1〜1000 K を外れる、で `fmi2Error`。`fmi2GetFMUstate`・`fmi2SetFMUstate`・`fmi2CancelStep` は `fmi2Error`。能力の宣言は可変通信刻みだけ | [C76] リポジトリ内の `src/C/thermal-fmu/thermal.c`（23・30・37・38 行）、`modelDescription.xml`、`README.md` | repo:src/C/thermal-fmu/ | 2026-12-16 | 本文を読んだ |
| 1-29 | OpenModelica 1.27.2 の CI 記録: ThermalPlant FMU は既定で Euler（10 s 刻みで最大差 0.96 K）。`--fmiFlags=s:cvode` で 5.79e-4 K。CVODE の許容誤差は記録に無い | [C75] リポジトリ内の `book/chapters/21-fmu-export.md` | repo:book/chapters/21-fmu-export.md | 2026-12-16 | 本文を読んだ（リポジトリの記録） |

### 2.2 他の FMU 形式での使い方（ME・SE・クロック・取り込み側）

#### 外観（大学入学レベル）

ME の FMU は「微分方程式の右辺だけ」を渡す部品である。取り込む側が、いまの状態を渡して `dx/dt` をもらい、自分のソルバー（Euler 法でも、刻みを自動調整する方法でも）で時刻を進める。ソルバーを選べるのは取り込む側で、同じ FMU を別の積分法で解き直せる。条件の切り替わり（床に当たる、スイッチが入る）は「イベント指示子」の符号の変化で知らせ、取り込む側がその時刻を見つけて処理を頼む。

#### もう少し詳しく

- ME の 1 刻みの呼び出し順（FMI 2.0.5 の疑似コード）。`fmi2SetTime`、連続入力の `fmi2SetReal`、`fmi2SetContinuousStates`、`fmi2GetEventIndicators`、`fmi2CompletedIntegratorStep`、出力の `fmi2GetReal`。導関数は `fmi2GetDerivatives`。陽 Euler の例は `x = x + h*der` を取り込む側が計算する。
- イベント。時間イベント（`nextEventTime`）、状態イベント（イベント指示子 z が `z>0` と `z<=0` の間で変わる）、ステップイベント（`fmi2CompletedIntegratorStep` が `enterEventMode` を返す）。取り込む側は、イベントの時刻を絞り込み（反復）、`fmi2EnterEventMode`、`fmi2NewDiscreteStates` の反復、`fmi2EnterContinuousTimeMode` の順で進み、積分を再開する。
- 取り込み側のソルバー。FMPy の `simulate_fmu` は ME に `solver='CVode'`（既定、SUNDIALS）または `'Euler'`（固定刻み、`step_size`）。PyFMI は Assimulo を通して CVode（既定）・Radau5ODE・RungeKutta34・Dopri5・RodasODE・LSODAR・ExplicitEuler・ImplicitEuler。OMSimulator は ME に `--solver {euler,cvode,ida}`（既定 cvode）。Rust の `fmi` クレートは FMU を読み込み ME のインスタンスを作る部分までで、`fmi-sim` は Euler だけを持つ作業中の例。
- SSP は積分法を決めない。SSP 2.0.1 の `DefaultExperiment` は開始・終了時刻だけで、刻みや許容誤差は「ソルバーまたはマスターアルゴリズムに依る」とし、注釈か将来の layered standard に任せる。コンポーネントの `implementation` 属性は、ME と CS の両方を持つ FMU のどちらを使うかを選べる。

#### 実装・仕様まで

- FMI 3.0.2 の ME（§3.1.1、§3.2.1）。「ハイブリッド ODE のソルバーはイベントを正確に見つけ、Event Mode で処理し、出るときに積分を再開しなければならない」。イベント指示子は公称値で正規化して 1 程度。Event Mode から出るとき `z_j ≠ 0` を FMU が保証し、関係式は Continuous-Time Mode で凍結される。`fmi3SetTime` は、直前から 2 つ前の `fmi3CompletedIntegratorStep` の時刻以上でなければならず、限られた後戻りだけ許す。FMU の絶対許容誤差の目安として、2.0.5 は公称値からの `0.01*tolerance*x_nominal` を例示している。
- FMI 3.0.2 の時刻の進め方（§2.2.6）。ME は取り込む側が時刻を握り、ソルバーはイベント位置決めのために時刻を行き来してよい。CS は通信刻みを FMU と取り込み側が交渉し、SE は取り込み側のスケジューラが `fmi3ActivateModelPartition` で時刻を渡す。
- Scheduled Execution（§5.1、§5.2）。FMU は部分モデル（model partition）を公開し、各クロックが優先度（priority）を持つ。スケジューラは同時刻に複数のクロックが鳴るとき優先度で順序を決め、低優先度を中断して高優先度を実行するプリエンプションを支える。実時間シミュレータでは壁時計が次の実行時刻を決める。SE のスキーマに SE 固有の属性は無い。機能表（§1.2.4）では、SE は「スケジューラが ME の ODE ソルバーに当たるものを外へ出す」と位置づけられる。
- クロック（§2.2.8）。クロックは `fmi3Clock` 型の離散変数で、イベントを「連続時間と独立の厳密な時刻」で同期する。ME と CS では Event Mode で `fmi3SetClock`、SE では `fmi3ActivateModelPartition`。CS でクロックを持つ FMU は `hasEventMode = true` が必須。FMI 3 の CS のハイブリッド運用（Event Mode、early return、`fmi3EnterEventMode` を呼ぶ条件: 時刻が `nextEventTime` に達した、`eventHandlingNeeded` が返った、不連続な入力変更の予定、入力クロックの設定）は 3.0.2 の §4.2.1。
- 取り込み側の実装の読み方。FMPy 0.3.26 の `simulateME` は、`ForwardEuler` クラスと `CVodeSolver`（`ctypes` で SUNDIALS の C ライブラリを呼び、メジャー版 5 を要求）から選び、状態イベントとステップの完了を扱う。`simulateCS` は `canHandleVariableCommunicationStepSize` が false なら出力間隔を通信刻みとして使い、`set_input_derivatives` を true にするなら `canInterpolateInputs` を確かめる。PyFMI の `AssimuloFMIAlg` は `ncp`（通信点の数、既定 500）で出力を決め、`FMICSAlg` が CS を受け持つ。OMSimulator の `--master`（既定 ma）はマスターアルゴリズムの選択で、マクロステップの刻みはマスターが決め、最小・最大刻みで制限される。
- Model Exchange の DAE。OMSimulator の `--solver ida` は「fmi-ls-dae の DAE モード」と手引きにある。FMI-LS-DAE は FMI 3.0 を土台に、DAE を ME で書き出す方法を定める layered standard の早期のドラフト（v1.0.0-alpha.1、2026-09-11）。本文は読んでいない【未確認】。
- この教材の範囲。リポジトリには ME の FMU が無く（20 章の記録）、Rust の例（23 章）は `dlopen` による CS の呼び出しで、`fmi` クレートは使っていない。

#### 根拠の事実

| ID | 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- | --- |
| 2-1 | ME の疑似コード: 初期化 → `fmi2GetContinuousStates` → ループ内でイベント処理、`fmi2GetDerivatives`、`fmi2SetTime`、入力の `fmi2SetReal`、`x = x + h*der_x`（Euler）、`fmi2SetContinuousStates`、`fmi2GetEventIndicators`、`fmi2CompletedIntegratorStep`（§3.2.4） | [C5] FMI 2.0.5 ME の API | https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/3_2_model_exchange_api.adoc | 2026-12-16 | 本文を読んだ（§3.2.2 と疑似コード） |
| 2-2 | `fmi2CompletedIntegratorStep` は積分器の各完了ステップ後に呼ぶ（`completedIntegratorStepNotNeeded = false` のとき）。BDF のように積分器が後から状態を直したら、その前に `fmi2SetContinuousStates`。状態イベントの検出には使わず、検出は取り込み側（§3.2.2） | [C5] | 同上 | 2026-12-16 | 本文を読んだ |
| 2-3 | 状態イベント: `z_j>0` と `z_j<=0` の間の変化。イベント指示子は公称値で正規化して 1 程度。`fmi2NewDiscreteStates` の `nextEventTime` まで積分し、そこで `fmi2EnterEventMode`。公称値から `absoluteTolerance[i] = 0.01*tolerance*x_nominal[i]` の例（§3.2.2） | [C5][C6] FMI 2.0.5 ME の数式 | https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/3_1_model_exchange_math.adoc | 2026-12-16 | 本文を読んだ（該当節） |
| 2-4 | 連結した FMU の代数ループは、`fmi2SetXXX`・`fmi2GetXXX` の並びで残差を作り、取り込み側が Newton 法で解く（ME・初期化・Event Mode）（§3.1） | [C6] | 同上 | 2026-12-16 | 本文を読んだ（該当節） |
| 2-5 | ME のスキーマ: `completedIntegratorStepNotNeeded`、`canGetAndSetFMUstate`、`canSerializeFMUstate`、`providesDirectionalDerivative` ほか（§3.3） | [C7] | https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/3_3_model_exchange_schema.adoc | 2026-12-16 | 一部（属性名の一覧） |
| 2-6 | FMI 3.0.2 ME: ハイブリッド ODE のソルバーはイベントの位置決め・Event Mode の処理・積分の再開をしなければならない。状態イベントの定義（`z>0` と `z<=0` の間の変化）。関係式は Continuous-Time Mode で凍結。FMU は指示子にヒステリシスを足すとよい（§3.1.1） | [C14] FMI 3.0.2 ME の概念 | https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/3_1_model_exchange_math.adoc | 2026-12-16 | 本文を読んだ |
| 2-7 | Continuous-Time Mode は「積分器のステップを取り込み側が行う」状態。`fmi3SetTime` は時刻が `startTime`、2 つ前の `fmi3CompletedIntegratorStep` の時刻、最後の `fmi3EnterEventMode` の時刻のいずれより小さくてはならない（§3.2.1） | [C15] FMI 3.0.2 ME の状態機械 | https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/3_2_model_exchange_api.adoc | 2026-12-16 | 本文を読んだ（該当節） |
| 2-8 | 時刻の進め方: ME は取り込み側とその積分アルゴリズムが握り、ソルバーはイベント位置決めに時刻を行き来してよい。CS は通信刻みを FMU と取り込み側が交渉。SE はスケジューラが握る（§2.2.6） | [C11] | https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/2_2_common_mechanisms.adoc | 2026-12-16 | 本文を読んだ |
| 2-9 | SE: スケジューラが優先度（priority）で部分モデルの起動順を決める。優先度はクロックごとに必須。周期クロックは rate monotonic を推奨。低優先度の実行中に高優先度が来たらプリエンプション。実時間シミュレータでは壁時計が次の実行を決める（§5.1.1、§5.1.2） | [C19] FMI 3.0.2 SE の概念 | https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/5_1_scheduled_execution_math.adoc | 2026-12-16 | 本文を読んだ |
| 2-10 | SE の状態機械: Clock Activation Mode で `fmi3ActivateModelPartition` を呼ぶ。時刻 `t_i` は `activationTime` として渡る。`fmi3Discard` は `fmi3Error` と同じに扱う（§5.2） | [C20] | https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/5_2_scheduled_execution_api.adoc | 2026-12-16 | 一部（冒頭 40 行） |
| 2-11 | SE のスキーマに共通の能力フラグ以外の属性は無い（§5.4） | [C21] | https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/5_4_scheduled_execution_schema.adoc | 2026-12-16 | 本文を読んだ |
| 2-12 | クロックの動機: イベントを「連続時間と独立の厳密な時刻」で FMU 間・取り込み側と同期する。ME・CS は Event Mode で `fmi3SetClock`、SE は `fmi3ActivateModelPartition`。仕様はクロックの使い方（意味）を定めない（§2.2.8） | [C11] | 同上 | 2026-12-16 | 本文を読んだ（該当節） |
| 2-13 | 機能表: 直結（direct feedthrough）は ME が可、CS が Event Mode のときだけ可、SE が不可。イベント指示子は ME だけ（§1.2.4） | [C10] | https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/1___overview.adoc | 2026-12-16 | 本文を読んだ |
| 2-14 | FMPy 0.3.26: `simulate_fmu(solver='CVode')`、ME は `'Euler'` か `'CVode'`。`step_size` は Euler 用、`relative_tolerance` は CVode と FMI 2.0 の CS 用。`set_input_derivatives` は `canInterpolateInputs` が要る。CVode は SUNDIALS を `ctypes` で呼びメジャー版 5 を要求（相対許容誤差の既定は 1e-5）。BSD 2-Clause | [C40][C41] FMPy v0.3.26 | https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.26/src/fmpy/simulation.py | 2026-12-16 | 本文を読んだ（該当節） |
| 2-15 | FMPy の最新は v0.3.32。この教材は 0.3.26 に固定（`requirements-fmi.txt`） | [C79]（タグ一覧）、[C78] | https://api.github.com/repos/CATIA-Systems/FMPy/tags | 2026-12-16 | 本文を読んだ |
| 2-16 | PyFMI 2.24.0: `AssimuloFMIAlg` の既定は solver `CVode`、`ncp=500`。選べるのは CVode・Radau5ODE・RungeKutta34・Dopri5・RodasODE・LSODAR・ExplicitEuler・ImplicitEuler。CS は `FMICSAlg` | [C42] PyFMI の `fmi_algorithm_drivers.py` | https://raw.githubusercontent.com/modelon-community/PyFMI/PyFMI-2.24.0/src/pyfmi/fmi_algorithm_drivers.py | 2026-12-16 | 本文を読んだ（該当節） |
| 2-17 | PyFMI・Assimulo は GNU LGPL v3。Assimulo は ODE・DAE を扱い、SUNDIALS の CVode・IDA と、Hairer の Radau5・Rodas・Dopri5 を包む。SUNDIALS v2.7.0 準拠を目指す | [C43] | https://raw.githubusercontent.com/modelon-community/Assimulo/master/README.md | 2026-12-16 | 本文を読んだ |
| 2-18 | OMSimulator（開発版の手引き）: `--solver {euler,cvode,ida}` は ME の FMU 用で既定 cvode。`--mode {cs,me}`、`--master`（既定 ma）。マクロステップの刻みはマスターが決め、最小・最大刻みで制限 | [C44] | https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/omsimulator.html | 2026-12-16 | 本文を読んだ（CLI の節） |
| 2-19 | rust-fmi v0.8.0: `fmi` は FMI 2.0・3.0 を読み込み ME のインスタンスを作る。`fmi-sim` は「作業中の FMU シミュレーションのマスター」で、`solver/` に Euler だけ。MIT または Apache-2.0 | [C45] | https://raw.githubusercontent.com/jondo2010/rust-fmi/main/README.md | 2026-12-16 | 本文を読んだ（README とソースの一覧） |
| 2-20 | SSP 2.0.1: `DefaultExperiment` は開始・終了時刻だけ。「刻みや許容誤差は特定のソルバーやマスターアルゴリズムに依るので、この大域の要素には置かない」。ソルバーやマスターの情報は注釈か将来の layered standard。コア SSP は実行固有の設定を含まない（§5.1.1、§1.3） | [C46] | https://raw.githubusercontent.com/modelica/ssp-standard/v2.0.1/docs/5___ssd.adoc | 2026-12-16 | 本文を読んだ（該当節。節番号は見出しの並びからの推定） |
| 2-21 | SSP のコンポーネントの `implementation` 属性は、ME と CS の両方を持つ FMU でどれを使うかを選ぶ。既定の `any` は取り込む側が選ぶ | [C46] | 同上 | 2026-12-16 | 本文を読んだ |
| 2-22 | FMI-LS-DAE は、FMI 3.0 を土台に DAE を ME で書き出す方法を定める layered standard の早期のドラフト。v1.0.0-alpha.1（2026-09-11） | [C74] | https://raw.githubusercontent.com/modelica/fmi-ls-dae/main/README.md | 2026-12-16 | 一部（README のみ） |
| 2-23 | FMI の最新版: 3.0.2 と 2.0.5（ともに 2024-11-27）。2.0.4（2022-12-01）、3.0.1（2023-07-10）もあるが、本調査は 3.0.2 と 2.0.5 の本文を読んだ | [C22] | https://api.github.com/repos/modelica/fmi-standard/releases | 2026-12-16 | 本文を読んだ |
| 2-24 | 3.0.2 の節番号は HTML 版の見出しの並びで確かめた（§1.2.4、§2.2.6、§3.1.1、§4.2.1、§4.2.2、§5.1.1 など） | [C23] | https://fmi-standard.org/docs/3.0.2/ | 2026-12-16 | 一部（見出しの並びだけ） |
| 2-25 | この教材の Rust の例は `dlopen` で CS の FMU を呼ぶ。ME の FMU はリポジトリに無い | [C75] `book/chapters/20-fmi.md`・`23-rust.md` | repo:book/chapters/ | 2026-12-16 | 本文を読んだ（リポジトリの記録） |

### 2.3 Co-Simulation のマスターアルゴリズム

#### 外観（大学入学レベル）

2 つの部品が互いに値を受け渡しながら進むとき、「何秒おきに」「どちらを先に」進めるかを決める係がマスターである。同時に進めて値を交換するのが Jacobi 型、片方を先に進めてその結果をもう片方が使うのが Gauss-Seidel 型。どちらも、刻みの間は相手の値を固定（または外挿）するので、その古さが誤差の源になる。刻みを半分にすれば誤差はほぼ半分、というのが基本の感覚である（教材の 25 章）。

#### もう少し詳しく

- 陽的（1 刻みに 1 回）と陰的（同じ刻みを収束するまで繰り返す）。陰的は、刻みをやり直す必要があり、各部品の状態を保存・復元できなければならない。代数ループ（出力が同時刻の相手の入力に直接依存する）は、交換だけでは解けず、反復が要る。
- 誤差と安定。外挿の次数（ゼロ次、1 次、2 次）、刻み H、各部品のソルバー（部品が陽 Euler なら H は安定限界以下）、結合の強さで決まる。Gauss-Seidel 型は順序によって結果が変わる。
- 通信刻みの選び方。固定、またはリチャードソン外挿などで誤差を見積もって刻みを制御する。誤差見積もりにもロールバックが要る。
- 実装の道具。FMI 2.0.5 は入力・出力の微分の受け渡し（補間・外挿）と、FMU 状態の保存・復元、方向微分を、マスターに必要な部品として用意する。FMI 3.0.2 は Intermediate Update と early return を足した。

#### 実装・仕様まで

- 総説（Gomes ほか）の整理。Jacobi 型は全部品が `t` の値から並行に進む。Gauss-Seidel 型（逐次、zig-zag）は順序を決め、後の部品が先の部品の `t+H` の値を使うため入力の補間ができて精度は上がるが、並列性は下がる。順序を決めて `u_i((n+1)H)` が計算できないとき（間接依存）、代数ループがある。固定点反復を使う方式は一般に安定性が良く、Gauss-Seidel 型は計算順序が適切なら少し良い（例: 質量の大きい部品を先に）。部品がブラックボックスなら反復を使うのが無難、との趣旨の記述がある。リチャードソン外挿による誤差見積もりは、部品がロールバックと状態の保存・復元を持つときだけ使える。
- 原論文・総説。Kübler & Schiehlen（2000、*Math. Comput. Model. Dyn. Syst.* 6(2):93-113）は FMI 2.0.5 が CS の定義の拠り所に挙げる（本文は読めず、書誌だけ）。Gomes ほか（ACM Computing Surveys 51(3)、2018、DOI 10.1145/3179993）は arXiv の長い版（1702.00686）の本文を読んだ。Arnold & Günther（2001、BIT 41(1):1-25）は前処理付き動的反復、Schweizer & Lu（2014、*Multibody Syst. Dyn.* 34(2):129-161）は代数拘束つきの安定化 index-2 法、Schierz・Arnold・Clauss（2012、Modelica Conference）は FMI 対応マスターの通信刻み制御。この 3 件は Crossref の書誌だけを確かめた。
- preCICE の用語での対応。`serial-explicit` と `parallel-explicit`、`serial-implicit` と `parallel-implicit`。時間窓（time window）で値を交換し、窓より小さい刻みの参加者はサブサイクリングする。陰的連成では、参加者が反復のチェックポイントを書き読みでき（`requiresWritingCheckpoint`・`requiresReadingCheckpoint`）、データを加速する（一定の緩和、Aitken、IQN-ILS、IQN-IMVJ）。加速は書いた値と読む値の間で、直近の反復の線形結合として効く。時間補間（waveform）は `waveform-degree`、`relativeReadTime`、`substeps="true"`。serial-explicit では第 2 参加者だけが時間補間を使える。
- DACCOSIM-NG（EDF）は、FMU を共連成グラフに並べ、固定刻みと可変刻みのマスター、誤差制御、代数ループの Newton-Raphson を備える。LGPL-3.0。
- この教材の C 製の熱 FMU は状態を戻せず、陰的連成にできない（25 章の記録）。preCICE の例は serial-explicit で、定常値との差を見るだけ。

#### 根拠の事実

| ID | 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- | --- |
| 3-1 | FMI 2.0.5 の CS の定義は Kübler & Schiehlen（2000）と整合する。マスターのデータ交換は通信点で、スレーブ間の直接通信は無い。入れ子の CS にも適用できる（§4.1.1、§4.1.2） | [C2][C9] | https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_1_co-simulation_math.adoc | 2026-12-16 | 本文を読んだ |
| 3-2 | FMI 2.0.5 の CS の文献に Kübler & Schiehlen（2000）の *Two methods of simulator coupling*。*Math. Comput. Model. Dyn. Syst.* 6 pp. 93-113 | [C9] | https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/5___literature.adoc | 2026-12-16 | 本文を読んだ |
| 3-3 | Crossref の書誌: Kübler & Schiehlen, *Two Methods of Simulator Coupling*, 6(2):93-113、2000-06、DOI 10.1076/1387-3954(200006)6:2;1-m;ft093。本文は読んでいない | [C48] | https://api.crossref.org/works?query.bibliographic=Two+methods+of+simulator+coupling | 2026-12-16 | 要旨だけ（書誌） |
| 3-4 | Jacobi 型は並行、Gauss-Seidel 型（逐次・zig-zag）は順序を強制して入力の補間ができ、精度は上がるが並列性は下がる。間接依存があれば代数ループ | [C47] Gomes ほか（arXiv:1702.00686） | https://arxiv.org/abs/1702.00686 | 2026-12-16 | 本文を読んだ（該当節、PDF を mutool で抽出） |
| 3-5 | 固定点反復の方式は一般に安定性が良い。Gauss-Seidel 型は順序が適切（質量の大きい部品を先）なら少し良い。部品がブラックボックスなら反復を使うのが無難 | [C47] | 同上 | 2026-12-16 | 本文を読んだ（該当節） |
| 3-6 | リチャードソン外挿による局所誤差の見積もりは、部品がロールバックと状態の保存・復元を持つときだけ使える。部品ごとに独立した刻み制御の利点（回路の例） | [C47] | 同上 | 2026-12-16 | 本文を読んだ（該当節） |
| 3-7 | Gomes ほかの掲載: ACM Computing Surveys 51(3)、2018、DOI 10.1145/3179993（Crossref の書誌）。arXiv 版は 1702.00686（初版 2017-02-01、本調査で読んだ PDF は 157 ページ） | [C48][C47] | https://api.crossref.org/works?query.bibliographic=Co-simulation+State+of+the+Art | 2026-12-16 | 要旨だけ（書誌）・本文を読んだ（arXiv） |
| 3-8 | Crossref の書誌: Arnold & Günther, *Preconditioned Dynamic Iteration for Coupled Differential-Algebraic Systems*, BIT 41(1):1-25（2001、DOI 10.1023/a:1021909032551）。Schweizer & Lu, *Stabilized index-2 co-simulation approach for solver coupling with algebraic constraints*, *Multibody Syst. Dyn.* 34(2):129-161（2014、DOI 10.1007/s11044-014-9422-y）。Schierz, Arnold, Clauss, *Co-simulation with communication step size control in an FMI compatible master algorithm*（2012、DOI 10.3384/ecp12076205）。本文は読んでいない | [C49] | https://api.crossref.org/works | 2026-12-16 | 要旨だけ（書誌） |
| 3-9 | FMI 3.0.2: 通信点の代数ループは Step Mode の get・set の並びで解けず、`fmi3SetFMUState` で戻して `fmi3DoStep` をやり直す。Intermediate Update は補間・外挿、TLM、アンチエイリアス、入力の平滑化を可能にする（§4.2.1、§4.2.2、§2.2.11） | [C17][C11] | https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_2_co-simulation_api.adoc | 2026-12-16 | 本文を読んだ |
| 3-10 | preCICE の連成方式: serial-explicit、parallel-explicit、serial-implicit、parallel-implicit。時間窓の大きさ `time-window-size`。陰的は `max-iterations` と収束判定が要る | [C53] preCICE の連成の設定 | https://precice.org/docs/configuration/basics/coupling/ | 2026-12-16 | 本文を読んだ |
| 3-11 | preCICE の時間窓: `method="fixed"` は窓の中で各参加者が好きな刻みで進み（サブサイクリング）、窓の終わりにだけ交換。`first-participant` は直列だけ。`precice.advance(dt)` で preCICE が時間を数える。preCICE が参加者の積分をするとは書かれておらず、各ソルバーが自分で刻み、preCICE は窓の残りを返す【筆者の整理】 | [C52] | https://precice.org/docs/couple-your-code/step-by-step/time-step-sizes/ | 2026-12-16 | 本文を読んだ |
| 3-12 | 陰的連成には、ソルバーが反復のチェックポイントを書き・読める必要がある（`requiresWritingCheckpoint`・`requiresReadingCheckpoint`）。呼ばずに陰的連成を設定するとエラー | [C54] | https://precice.org/docs/couple-your-code/step-by-step/implicit-coupling/ | 2026-12-16 | 本文を読んだ |
| 3-13 | 加速: 一定の緩和、Aitken（適応的な緩和）、IQN-ILS（Anderson 加速）、IQN-IMVJ（一般化 Broyden）。直列連成では第 2 から第 1 への交換だけが加速される。Aitken は並列連成では推奨しない。多くの場合は準 Newton 法が有利 | [C50] | https://precice.org/docs/configuration/basics/acceleration/ | 2026-12-16 | 本文を読んだ |
| 3-14 | waveform: 既定では窓の終わりの値だけを交換し、窓の間は定数。`waveform-degree` で補間次数、`relativeReadTime` で窓内の標本。高次補間には、書く側の複数サブステップと `substeps="true"` が要る。時間補間は serial-explicit では第 2 参加者だけ | [C51] | https://precice.org/docs/couple-your-code/advanced/waveform/ | 2026-12-16 | 本文を読んだ |
| 3-15 | DACCOSIM-NG: FMU を共連成グラフに並べるマスター。固定刻み・可変刻み、誤差制御、代数ループ（Newton-Raphson）、Matryoshka FMU（グラフを 1 つの FMU に包む）。LGPL-3.0 | [C58] | https://raw.githubusercontent.com/EDF-Lab/daccosim-ng/master/README.md | 2026-12-16 | 本文を読んだ |
| 3-16 | この教材の 25 章: 玩具の master は陽的で 1 次の誤差。Jacobi 型は Gauss-Seidel 型と別の係数。陽 Euler の部品は `H < 2/λ`。代数ループは緩和 `0 < ω < 2/(1+G Rs)`。熱 FMU は状態を戻せず implicit にできない。preCICE の例の合否は定常値だけ | [C75] `book/chapters/25-cosimulation.md` | repo:book/chapters/25-cosimulation.md | 2026-12-16 | 本文を読んだ（リポジトリの記録） |

### 2.4 他の CAE でのソルバーの役割

#### 外観（大学入学レベル）

「ソルバー」は、分野で別のものを指す。1D のシステムシミュレーションなら、常微分方程式（ODE）や微分代数方程式（DAE）を時間方向に解く「時間積分器」のことが多い。構造の有限要素法（FEM）では、静的な釣り合いなら連立一次方程式を解くものを指し、動的なら時間積分（Newmark 法など）が加わる。流体の CFD では、圧力と速度を結びつけるアルゴリズム（SIMPLE や PISO）と、各ステップで出る大きな連立一次方程式を解く線形ソルバー（共役勾配法やマルチグリッド）を別々に指す。同じ語でも、どの層の話かを確かめるのがよい。

#### もう少し詳しく

- 層に分ける見方【筆者の整理】。(1) 時間の離散化（Euler、BDF、Newmark、中心差分）。(2) 非線形の反復（Newton 法、PISO・SIMPLE の外側の反復）。(3) 線形ソルバー（直接法の LU、反復法の Krylov とマルチグリッド）。各分野の「ソルバー」は、この 3 層のどこを主に指すかが違う。
- 1D・システム: ODE ソルバー（CVODE、DASSL の BDF）が(1)、各ステップの Newton が(2)、疎行列の LU か Krylov が(3)。OpenModelica 1.27.2 の既定は DASSL（Modelica 言語が決めた既定ではなく、ツールの既定。「latest」の手引きでは DASSL は非推奨）。
- FEM 構造: 静解析は(3)が主役（直接法か前処理付き反復法）。動解析は Newmark・HHT・一般化 α の陰解法と、中心差分の陽解法。陽解法は質量行列が対角なら連立一次方程式を解かず、刻みは最小の固有周期で決まる（`Δt/T_n < 1/π`）。陰解法は無条件安定だが各ステップで線形・非線形を解く。
- CFD: OpenFOAM は時間スキーム（`ddtSchemes`: Euler、backward、CrankNicolson、steadyState、localEuler）、圧力速度連成（SIMPLE: 定常、PISO と PIMPLE: 過渡）、線形ソルバー（PCG、PBiCGStab、smoothSolver、GAMG）、クーラン数（`maxCo`）の 4 つを別々に設定する。
- マルチボディ: 拘束つきの運動方程式は index-3 の DAE。拘束を微分して index を下げる、Baumgarte 安定化、一般化 α 法などがある。
- 回路: SPICE 系は台形則（既定）と Gear（次数 2〜6）、Newton-Raphson、修正節点解析（MNA）。
- 制御・リアルタイム: コード生成には固定刻みしか使えず（Simulink）、HIL は壁時計が次の実行時刻を決める。FMI 3 の SE のスケジューラとプリエンプションが同じ問題の表現。

#### 実装・仕様まで

- OpenFOAM（Foundation v12、ユーザーガイド）。§4.5.1 の時間スキーム: `steadyState` は時間微分をゼロに、`Euler` は 1 次の陰的で bounded、`backward` は 2 次の陰的で非 bounded の可能性、`CrankNicolson` は 2 次の陰的で bounded（`ψ` で Euler との混合、通常 0.9）、`localEuler` は局所時間刻みの疑似過渡。§4.6 は、`fvSolution` の `solvers` が各方程式の線形ソルバーを決め、PCG・PBiCGStab（対称・非対称）、smoothSolver、GAMG、diagonal から選ぶ。許容誤差は `tolerance`・`relTol`・`maxIter`（既定 1000）。非対称行列に対称ソルバーを指定するとエラー。過渡では `relTol` を 0 にすることが多い。SIMPLE と PIMPLE（PISO と SIMPLE の組み合わせ）は、圧力方程式で質量保存を課し、速度に陽的な修正をする。§4.4 の `controlDict` は `adjustTimeStep` と `maxCo`（最大クーラン数）。クーラン数の定義式自体は文書から引いていない。26 章の solid-slab は、`ddtSchemes` Euler・GAMG・`tolerance 1e-6`（教材の記録）。
- FEM 構造（OpenSees の公式ドキュメント、MOOSE のドキュメントのソース）。Newmark は `β`・`γ`。`2β ≥ γ ≥ 1/2` で無条件安定、`γ=1/2` のときだけ 2 次精度、`γ>1/2` は数値減衰。`γ=1/2`・`β=1/4` が平均加速度法（数値減衰なし）、`β=1/6` が線形加速度法。加速度を未知数にして `β=0` なら陽的な中心差分で条件つき安定。HHT は α の導入で高周波を減衰し、一般化 α は 2 つのパラメータ（`α_M`・`α_F`）で、HHT と Newmark を含む。中心差分は `Δt/T_n < 1/π`（`T_n` は最小周期）、質量が対角なら連立方程式を解かない。原論文: Newmark（1959、ASCE）、Hilber・Hughes・Taylor（1977、*Earthq. Eng. Struct. Dyn.* 5(3):283-292、DOI 10.1002/eqe.4290050306）、Chung・Hulbert（1993、*J. Appl. Mech.* 60(2):371-375、DOI 10.1115/1.2900803）、Courant・Friedrichs・Lewy（1928）。
- 線形ソルバー（PETSc の公式マニュアル 3.26.2）。KSP は直接法と反復法に同じ呼び出しを与え、Krylov 法と前処理の組み合わせが現代の反復法の中心。直接法は `-ksp_type preonly -pc_type lu`。FEM の静解析・CFD の圧力方程式・システムシミュレーションの Newton の線形化、のどれでも同じ道具が出てくる。
- マルチボディ（Arnold、2016、Halle 大学の報告 01/2016）。運動方程式は、拘束つきなら index-3 の DAE（Hessenberg 形）。直接の離散化は数値的に難しく、Baumgarte（1972）の安定化は係数の選び方が難しく小規模なモデルに限られる、との趣旨の記述。位置と速度の拘束を併用する Baumgarte 類似の方法のほうが有利と書く。一般化 α 法を拘束つき系へ直接適用する形（`M(q)q'' = f - G^T λ`、`0 = g(q)`）が示される。書誌は Arnold・Brüls（2007、*Multibody Syst. Dyn.* 18(2):185-202）。
- 回路（ngspice のユーザーマニュアル、v47+ の開発版、2026-11-15）。`.options method=gear|trap`（既定は台形則）、`maxord`（Gear は 2〜6、既定 2。台形則で 1 なら後退 Euler）。非線形は Newton-Raphson。時間刻み制御（`TRUNCNR` などのフラグ）。SPICE3f5 の派生。MNA は用語集に載る。書誌: Ho・Ruehli・Brennan（1975、*IEEE Trans. Circuits Syst.* 22(6):504-509）。
- 制御・リアルタイム。Simulink: 「コード生成して配るときは固定刻みのソルバーだけが使える」。剛性モデルは `ode15s`（可変刻み）。FMI 3.0.2 の SE は、壁時計が次の実行を決める実時間シミュレータを想定し、優先度とプリエンプションを仕様に持つ。HIL のベンダー（dSPACE、OPAL-RT など）のドキュメントは読んでいない【未確認】。

#### 1D の ODE・DAE ソルバーとの対応（表の材料、【筆者の整理】）

| 分野 | 1D のどの層に当たるか | 代表的な方法 | 刻みを決める者 | 出典 |
| --- | --- | --- | --- | --- |
| 1D システム（Modelica） | 時間積分＋非線形＋線形 | DASSL・IDA・CVODE（BDF）、Euler、RK | ソルバー（可変）または利用者（固定） | [C31][C32][C75] |
| FEM 構造・動解析（陰解法） | 時間積分（二階の方程式）＋非線形＋線形 | Newmark、HHT、一般化 α | 利用者（多くは固定）。精度は α 系の減衰で制御 | [C66][C67] |
| FEM 構造・動解析（陽解法） | 時間積分（線形ソルバー不要の場合あり） | 中心差分 | 安定限界（最小周期）で上限が決まる | [C66][C67] |
| FEM 構造・静解析 | 線形ソルバー（と Newton） | 直接法、前処理付き Krylov 法 | 荷重増分 | [C62] |
| CFD | 時間スキーム＋圧力速度連成＋線形ソルバー | Euler、backward、CrankNicolson。SIMPLE・PISO・PIMPLE。PCG・PBiCGStab・GAMG | 利用者（`deltaT`）、または `maxCo` で調整 | [C68][C69][C70] |
| マルチボディ | index-3 DAE の時間積分 | 拘束の微分による index 低減、Baumgarte、一般化 α、BDF | ソルバーまたは利用者 | [C72] |
| 回路（SPICE 系） | 時間積分＋Newton＋MNA | 台形則、Gear（2〜6 次）、後退 Euler | ソルバー（誤差見積もり） | [C71] |
| 制御・HIL | 固定刻みの積分とスケジューラ | 固定刻みの陽的・単純な陰的、SE のクロック | 壁時計と優先度 | [C37][C19] |
| 連成（CS・preCICE） | 部品の外側の時間窓と反復 | Jacobi・Gauss-Seidel、陽的・陰的 | マスター（時間窓） | [C2][C52] |

#### 根拠の事実

| ID | 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- | --- |
| 4-1 | OpenFOAM v12 の `ddtSchemes`: `steadyState`、`Euler`（1 次・陰的・bounded）、`backward`（2 次・陰的・非 bounded の可能性）、`CrankNicolson`（2 次・陰的・bounded、ψ の係数、通常 0.9）、`localEuler`（局所時間刻みの疑似過渡）。`d2dt2Schemes` は Euler のみ（§4.5.1） | [C68] OpenFOAM v12 ユーザーガイド 4.5 | https://doc.cfd.direct/openfoam/user-guide-v12/fvschemes | 2026-12-16 | 本文を読んだ（該当節） |
| 4-2 | `fvSolution` の線形ソルバー: PCG / PBiCGStab、PCG / PBiCG、smoothSolver、GAMG、diagonal。対称・非対称で使い分け。`tolerance`・`relTol`・`maxIter`（既定 1000）。過渡では `relTol` を 0 にするのが普通（§4.6.1、§4.6.2） | [C69] 同 4.6 | https://doc.cfd.direct/openfoam/user-guide-v12/fvsolution | 2026-12-16 | 本文を読んだ（該当節） |
| 4-3 | SIMPLE（定常）と PIMPLE（PISO と SIMPLE の組み合わせ、過渡・疑似過渡）。圧力方程式で質量保存を課し、速度を陽的に修正。ループの仕方が違う。モジュール型の solver（`incompressibleFluid` など）が使う（§4.6） | [C69] | 同上 | 2026-12-16 | 本文を読んだ |
| 4-4 | `controlDict`: `adjustTimeStep` と `maxCo`（最大クーラン数）。モジュール型の `solver` を選ぶ（§4.4） | [C70] 同 4.4 | https://doc.cfd.direct/openfoam/user-guide-v12/controldict | 2026-12-16 | 本文を読んだ（該当節） |
| 4-5 | OpenSees の Newmark: `2β ≥ γ ≥ 1/2` で無条件安定。`γ=1/2` のときだけ 2 次。`γ>1/2` で数値減衰。加速度を未知数にして `β=0` なら陽的な中心差分で条件つき安定。原典は Newmark（1959、ASCE） | [C66] OpenSees のドキュメント | https://opensees.github.io/OpenSeesDocumentation/user/manual/analysis/integrator/Newmark.html | 2026-12-16 | 本文を読んだ |
| 4-6 | OpenSees の CentralDifference: 陽的。安定には `Δt/T_n < 1/π`（`T_n` は最小周期）。減衰なしで質量が対角なら対角のシステムを使える。全自由度に質量が要る | [C66] | https://opensees.github.io/OpenSeesDocumentation/user/manual/analysis/integrator/CentralDifference.html | 2026-12-16 | 本文を読んだ |
| 4-7 | OpenSees の HHT: `α` は論文と定義が違う（`α = 1 + α_HHT`）。`2/3 ≤ α ≤ 1` で 2 次かつ無条件安定。小さい α ほど数値減衰が大きい。一般化 α は `α_M ≥ α_F ≥ 1/2` で無条件安定 | [C66] | https://opensees.github.io/OpenSeesDocumentation/user/manual/analysis/integrator/HHT.html | 2026-12-16 | 本文を読んだ（Note の節） |
| 4-8 | MOOSE のドキュメント（ソース）: Newmark は構造動力学の定番。`β=1/4`・`γ=1/2` は平均加速度法で数値減衰なし。HHT は高周波ノイズを減衰。中心差分は陽的で、非線形ソルバーを迂回し、`consistent`・`lumped` の質量の選択がある | [C67] | https://raw.githubusercontent.com/idaholab/moose/next/framework/doc/content/source/timeintegrators/NewmarkBeta.md | 2026-12-16 | 本文を読んだ（Cloudflare でレンダ版は取得できず、リポジトリの md を読んだ） |
| 4-9 | PETSc 3.26.2 の KSP: 直接法と反復法に同じ呼び出し。Krylov と前処理の組が中心。直接法は `-ksp_type preonly -pc_type lu`。BSD 2-Clause | [C62][C63] | https://petsc.org/release/manual/ksp/ | 2026-12-16 | 本文を読んだ（該当節） |
| 4-10 | Arnold（2016）: 拘束つき機械系は index-3 DAE（M が正定値対称のとき）。Baumgarte 安定化は係数の選択が難しく小規模に限られる。拘束 2 つの線形結合に替える類似法のほうが有利。一般化 α は線形系 `Mq''+Dq'+Kq=r` のために導入され、拘束つき系に直接適用できる | [C72] Halle 大学の報告 01/2016 | https://www2.mathematik.uni-halle.de/reports/sources/2016/01-2016.pdf | 2026-12-16 | 本文を読んだ（該当節、PDF を mutool で抽出） |
| 4-11 | ngspice マニュアル（v47+ 開発版、2026-11-15）: `METHOD`（Gear または trapezoidal、既定は台形則）、`MAXORD`（Gear は 2〜6、既定 2。台形則に 1 を与えると後退 Euler）。Newton-Raphson。SPICE3f5 の派生。用語集に MNA（Modified Nodal Analysis）。CC-BY-SA | [C71] | https://ngspice.sourceforge.io/docs/ngspice-manual.pdf | 2026-12-16 | 本文を読んだ（該当節） |
| 4-12 | Simulink（R2026b）: 固定刻みはステップ幅が一定、可変刻みは変わる。コード生成して配るときは固定刻みだけ。剛性のモデルは `ode15s`。可変刻みはゼロ交差などで刻みを縮める | [C37] | https://www.mathworks.com/help/simulink/ug/choose-a-solver.html | 2026-12-16 | 要旨だけ（WebFetch） |
| 4-13 | Crossref の書誌: Baumgarte（1972、*Comput. Methods Appl. Mech. Eng.* 1(1):1-16、DOI 10.1016/0045-7825(72)90018-7）、Hilber ほか（1977）、Chung & Hulbert（1993）、Arnold & Brüls（2007）、Ho ほか（1975、DOI 10.1109/tcs.1975.1084079）、Issa（1986、*J. Comput. Phys.* 62(1):40-65、DOI 10.1016/0021-9991(86)90099-9）、Gear（1971、*IEEE Trans. Circuit Theory* 18(1):89-95）、Ascher & Petzold（1998、SIAM、DOI 10.1137/1.9781611971392）、SUNDIALS（2005、*ACM TOMS* 31(3):363-396、DOI 10.1145/1089014.1089020） | [C73] | https://api.crossref.org/works | 2026-12-16 | 要旨だけ（書誌） |
| 4-14 | 【未確認（記憶）】CFL 条件の原典は Courant, Friedrichs, Lewy（*Math. Ann.* 100:32-74、1928）。Crossref で見つかったのは 1986 年の再録（DOI 10.1007/978-1-4612-5385-3_7）。Petzold（1982）*Differential/algebraic equations are not ODE's*（SIAM J. Sci. Stat. Comput. 3(3)）は Crossref で見つからなかった | [C73] | https://api.crossref.org/works | 2026-12-16 | 要旨だけ（書誌）・記憶 |
| 4-15 | OpenModelica 1.27.2 の既定の積分法は dassl、許容誤差 1e-6。`-s` の選択肢は dassl・ida・cvode・gbode・euler・rungekutta・symSolver・symSolverSsc・qss・optimization | [C75] `doc/research/omc-behaviour-2026-12-10.md` | repo:doc/research/omc-behaviour-2026-12-10.md | 2026-12-16 | 本文を読んだ（リポジトリの記録） |
| 4-16 | この教材の 26 章: solid-slab の `ddtSchemes` は Euler、線形ソルバーは GAMG（`tolerance 1e-6`）。時間は 1 次、空間は 2 次の記録 | [C75] `book/chapters/26-openfoam.md` | repo:book/chapters/26-openfoam.md | 2026-12-16 | 本文を読んだ（リポジトリの記録） |

### 2.5 外部ソフト・カップリングソフトからソルバーを流用する方法

#### 外観（大学入学レベル）

自分で作ったモデルを解くのに、既製のソルバー部品を借りる方法が 4 つある。(a) 計算ライブラリとして呼ぶ（SUNDIALS、SciPy など）。(b) FMI という共通の形式で包み、別のツールのソルバーで解く（ME）か、ソルバーごと運ぶ（CS）。(c) 連成ソフト（preCICE など）に任せ、別々のプログラムの間で値を受け渡す。(d) Modelica の外部関数として C のコードを呼ぶ。どれを選ぶかは、「誰が時間を握るか」「状態を戻せるか」「ライセンスが再配布を許すか」で決まる。

#### もう少し詳しく

- (a) ライブラリとして: 右辺関数（と必要ならヤコビアンやイベント関数）を渡すと、時間刻みの制御と非線形・線形の反復をライブラリが行う。SUNDIALS の CVODE（ODE）・IDA（DAE）・ARKODE・KINSOL。PETSc の TS は ODE・DAE の枠組みで、型に Euler・RK・後退 Euler・Crank-Nicolson・θ 法を持ち、SUNDIALS を呼ぶ型もある。SciPy の `solve_ivp` は `RK45`（既定）・`RK23`・`DOP853`・`Radau`・`BDF`・`LSODA` とイベント関数。Julia の DifferentialEquations.jl は多数のソルバーを統一的な API で束ねる。自作の ME の FMU を取り込む側で解くとき、右辺関数が FMU の `getDerivatives` になる。
- (b) FMI 経由: ME の FMU を書き出し、別ツール（FMPy・PyFMI・OMSimulator）のソルバーで解く。CS の FMU にして、ソルバーごと運ぶ。後者は取り込み側が環境を用意しなくてよいが、ソルバーの版・ライセンス・実行環境が FMU に載る。
- (c) 連成ソフト: preCICE は、別々のソルバーを置き換えず、実行時に値を交換する（最小侵襲の方針）。陰的連成の加速法（Aitken、IQN-ILS）、waveform、サブサイクリングを持つ。preCICE 自体は各参加者の時間積分をしない（時間窓の残りを返すだけ。公式ページの記述からの読み取り）。MpCCI は商用の連成環境。DACCOSIM は FMU 向けのマスター。MUSCLE3 は多重スケールのモデルの連成。OMSimulator は FMU・SSP の実行環境。
- (d) Modelica の外部関数: `external "C"` で C89 の関数を呼べる。状態を持つものは外部オブジェクト（`constructor` を 1 回、`destructor` を 1 回）。外部ソルバーを呼ぶ形（例: 部品の中で SUNDIALS の KINSOL を呼ぶ）はこの仕組みの上に書ける。FMU に書き出すと外部ライブラリの依存が増える（`documentation/externalDependencies`）。

#### 実装・仕様まで

- 前提と制約の見方。(a) は自分の右辺関数をライブラリの形式に直す必要がある（スタイルが異なる）。(b) は FMU が ME か CS かで、相手のソルバーが使えるか決まる。ME は状態の再設定とイベント処理を取り込む側が行うので、取り込み側がイベント処理に対応しているか確かめる。CS は FMU の中の積分法・許容誤差が固定のこともある。(c) は参加者が、反復のためのチェックポイントを持つか、時間窓の間を自分で刻めるかが前提。熱 FMU のように状態を戻せない FMU は、陰的な連成にできない。(d) は純関数（`pure`）か `impure` かの宣言が要り、外部関数が状態を隠すとイベントの繰り返しで再評価の結果が変わる。
- ライセンス。SUNDIALS BSD-3-Clause（v7.9.0）、PETSc BSD-2-Clause（3.26.2）、SciPy BSD、DifferentialEquations.jl・OrdinaryDiffEq.jl MIT、FMPy BSD-2-Clause、rust-fmi MIT または Apache-2.0、MUSCLE3 Apache-2.0。preCICE LGPL-3.0（閉じたソルバーからも使えると明記）、PyFMI・Assimulo LGPL-3.0、DACCOSIM-NG LGPL-3.0、`fmiprecice` 0.2.1 は LGPL-3.0（リポジトリの記録。pip で入れて別プロセスで使い、取り込まない）。OpenModelica は AGPL-3.0 または OSMC-PL。MpCCI は商用。
- 版。preCICE の最新は v3.5.0（2026-11-11）で、この教材の CI は libprecice 3.4.1（`pyprecice==3.4.0`）。MUSCLE3 は 0.11.0（2026-10-18）。PETSc は 3.26.2。SciPy は 1.18.0。
- Julia の `Sundials.jl` のライセンスは URL の取得に失敗し【未確認】（`DifferentialEquations.jl` のページから、依存に `Sundials_jll` があることは読めた）。

#### 根拠の事実

| ID | 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- | --- |
| 5-1 | PETSc 3.26.2 の TS: ODE・DAE のスケーラブルな枠組み。型は `TSEULER`・`TSRK`・`TSBEULER`・`TSCN`・`TSTHETA`・`TSGLLE`・`TSPSEUDO` ほか。`TSSUNDIALS` で CVODE（Adams か BDF、BDF が既定）を呼べるが、SUNDIALS は PETSc の SNES を使わない。`F` と `G` を与えれば陽的・IMEX・陰的を実行時に切り替えられる | [C61] | https://petsc.org/release/manual/ts/ | 2026-12-16 | 本文を読んだ（該当節） |
| 5-2 | PETSc は BSD 2-Clause（Copyright 1991-2025 UChicago Argonne ほか） | [C63] | https://gitlab.com/petsc/petsc/-/raw/main/LICENSE | 2026-12-16 | 本文を読んだ |
| 5-3 | SciPy 1.18.0 の `solve_ivp`: 既定 `RK45`、`RK23`、`DOP853`、`Radau`（5 次の陰的 RK）、`BDF`（1〜5 次）、`LSODA`（ODEPACK、剛性の自動検出）。非剛性には陽的 RK、剛性には `Radau`・`BDF`。イベント関数 `events`。BSD 3-Clause。この教材の依存に SciPy は無い | [C64][C78] | https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html | 2026-12-16 | 本文を読んだ（該当節） |
| 5-4 | DifferentialEquations.jl は MIT。OrdinaryDiffEq.jl も MIT。`Sundials.jl` のライセンスは URL が 404 | [C65] | https://raw.githubusercontent.com/SciML/DifferentialEquations.jl/master/LICENSE.md | 2026-12-16 | 一部（ライセンスの冒頭のみ） |
| 5-5 | SUNDIALS は CVODE・ARKODE・KINSOL・IDA と、感度解析つきの CVODES・IDAS から成る。IDA は DAE（DASPK をベースに ANSI C で書き直し）。CVODE は Krylov 法（GMRES、Bi-CGStab、PCG ほか）を Newton 反復と組み合わせられる | [C31][C32] | https://sundials.readthedocs.io/en/latest/cvode/Introduction_link.html | 2026-12-16 | 本文を読んだ（該当節） |
| 5-6 | preCICE: 「最小侵襲」で、少数の呼び出しを足せば実行時に別のコードと連成できる。ソルバーの公式 adapter（OpenFOAM、deal.II、FEniCS、Nutils、CalculiX、SU2）。LGPL-3.0。閉じたソルバーからも使える。ドキュメントは数値手法の詳細を載せず文献を案内する | [C55] | https://precice.org/docs/fundamentals/overview/ | 2026-12-16 | 本文を読んだ |
| 5-7 | preCICE の最新リリースは v3.5.0（2026-11-11）。LICENSE は LGPL v3。この教材の CI は libprecice 3.4.1 | [C56][C77] | https://api.github.com/repos/precice/precice/releases | 2026-12-16 | 本文を読んだ |
| 5-8 | MpCCI（Fraunhofer SCAI）: 商用のライセンス製品。製造元に依らない連成の環境（流体・構造・熱・放射の連成など）。ページは時間刻みを誰が決めるかを書かない | [C57] | https://www.scai.fraunhofer.de/en/business-research-areas/multiphysics.html | 2026-12-16 | 要旨だけ（WebFetch） |
| 5-9 | MUSCLE3 0.11.0（2026-10-18）: 多重スケールの連成のライブラリと環境。モデルは yMMSL（YAML）で記述し、libmuscle・ymmsl-python・muscle_manager から成る。Apache-2.0 | [C59] | https://muscle3.readthedocs.io/en/latest/introduction.html | 2026-12-16 | 本文を読んだ（冒頭）。FMI との関係は【未確認】 |
| 5-10 | Modelica 言語仕様 3.6 §12.9: 外部関数は C89 と FORTRAN 77 を対象。外部関数は `pure` か `impure` を宣言しなければならない（宣言のない外部関数は旧い意味で impure 扱い）。§12.9.7 外部オブジェクト: `ExternalObject` を拡張し、`constructor` と `destructor` を 1 つずつ持つ。`constructor` は初使用の前に 1 回、`destructor` は最後の使用の後に 1 回呼ばれる | [C60] | https://specification.modelica.org/maint/3.6/functions.html | 2026-12-16 | 本文を読んだ（該当節） |
| 5-11 | FMI 2.0.5: FMU が外部資源に依存するなら `documentation/externalDependencies.{txt|html}` に書く。OpenModelica の `RUNTIME_DEPENDENCIES_LEVEL=modelica`（既定）は、Modelica 関数が使う外部 C ライブラリなどのランタイムを FMU に足す | [C8][C24] | https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/2_3_fmu_distribution.adoc | 2026-12-16 | 一部 |
| 5-12 | DACCOSIM-NG は LGPL-3.0、`pushed_at` は 2026-11-26（GitHub API）。FMI 3 への対応は README に記述なし【未確認】 | [C58] | https://api.github.com/repos/EDF-Lab/daccosim-ng | 2026-12-16 | 本文を読んだ |
| 5-13 | この教材の CI: `precice` ジョブは C 製の熱 FMU と、OpenModelica 由来の 2 つの FMU（既定の陽的 Euler と CVODE）を `fmiprecice` 0.2.1（LGPL-3.0）で serial-explicit 連成し、定常値と比べる（run 42461793763、差 5.68e-14 K） | [C77][C75] | repo:src/Python/precice/README.md、.github/workflows/ci.yml | 2026-12-16 | 本文を読んだ（リポジトリの記録） |

### 2.6 比較表の材料（FMU の形式 × ソルバーの持ち主 × 刻みを決める者 × イベント × ロールバック）

FMI 2.0.5 と 3.0.2 の仕様の本文、およびこの教材の FMU の実測（リポジトリの記録）から、表の材料を作った。セルの数字は節番号（FMI 2.0.5 は「2/§」、FMI 3.0.2 は「3/§」）。

| 形式 | ソルバーの持ち主 | 刻みを決める者 | イベントの扱い | ロールバックの可否 | 根拠 |
| --- | --- | --- | --- | --- | --- |
| ME（FMI 2） | 取り込む側 | 取り込む側のソルバー | 取り込む側が指示子を見て位置を決め、`fmi2EnterEventMode`・`fmi2NewDiscreteStates` で進める。ステップイベントは `fmi2CompletedIntegratorStep` が知らせる | 時刻の限られた後戻り（2/§3.2）。状態の保存・復元は `canGetAndSetFMUstate` の宣言があるとき | 2/§3.1、§3.2.2、§3.3 |
| ME（FMI 3） | 取り込む側 | 取り込む側 | Event Mode と super dense time。`fmi3SetTime` の後戻りは 2 つ前の完了ステップまで | 同上（`canGetAndSetFMUState`） | 3/§3.1.1、§3.2.1、§2.4 |
| CS（FMI 2） | FMU（内蔵。種類は仕様の外） | マスターが通信刻み、FMU が内部刻み。可変通信刻みは `canHandleVariableCommunicationStepSize` | FMU の内部で処理、外から見えない | `canGetAndSetFMUstate` の宣言があるときだけ。`fmi2Discard` 後は保存した状態から再実行 | 2/§4.1.2、§4.2.2、§4.3.1 |
| CS（FMI 3） | FMU（内蔵） | マスターが通信刻み、FMU が early return で短縮できる。固定内部刻みは `fixedInternalStepSize` | `hasEventMode` のとき Event Mode（取り込み側が `fmi3EnterEventMode`）。無ければ FMU の内部。クロックは Event Mode 必須 | `canGetAndSetFMUState` の宣言があるとき。通信点の代数ループは状態を戻して `fmi3DoStep` をやり直す | 3/§4.2.1、§4.2.2、§4.4、§2.2.11 |
| SE（FMI 3） | FMU は部分モデルのコードだけ。時刻とスケジューリングは取り込む側（ソルバー内蔵の場合もあり） | 取り込む側のスケジューラ（クロックと優先度） | クロックの目盛りで部分モデルを起動。プリエンプションを支える | 状態の保存・復元は共通の仕組みで宣言可。SE の状態機械は Discard を Error と同じに扱う | 3/§5.1、§5.2、§2.2.8 |
| この教材の熱 FMU（C 製、FMI 2 CS） | FMU（保持入力の厳密な指数更新を 1 回） | マスター。可変刻み可 | イベント指示子 0 個、内部イベント無し | 不可（`fmi2GetFMUstate`・`fmi2SetFMUstate` は `fmi2Error`） | [C76] |
| OpenModelica 1.27.1 の CS（既定） | FMU（Forward Euler を通信刻みで 1 回） | マスター | 通信刻みの前後でイベントを検査 | 【未確認】（`canGetAndSetFMUstate` の宣言は xml を読んで確かめていない） | [C24] |
| OpenModelica の CS（`s:cvode`） | FMU（SUNDIALS CVODE を内蔵、ソースか共有ライブラリ） | マスター。CVODE は内部で可変刻み | CVODE のルート探索 | 【未確認】 | [C24][C26] |
| Simulink の CS（R2026b） | FMU（固定刻みのソルバーを要求） | マスターの通信刻みとモデルの固定刻み | 【未確認】 | 【未確認】 | [C35] |

## 3. 用語の対訳表

| 日本語 | 英語 | 1 行の意味 |
| --- | --- | --- |
| 通信刻み | communication step size | マスターが部品に頼む 1 回の進み幅 `h`（`doStep` の引数） |
| 通信点 | communication point | マスターと部品が値を交換する時刻 `tc_i` |
| 内部刻み | internal step size | FMU のソルバーが通信刻みの中で使う刻み。外から見えない |
| マスター（アルゴリズム） | master (algorithm) | 通信点の管理とデータ交換の係。FMI 3 では importer と呼ぶ |
| 取り込む側 | importer | FMU を読み込んで動かす側（FMI 3 の用語） |
| スレーブ | slave | CS の FMU（FMI 2 の用語） |
| Model Exchange（ME） | Model Exchange | FMU が導関数を出し、取り込む側が積分する形 |
| Co-Simulation（CS） | Co-Simulation | FMU が自分のソルバーを持つ形 |
| Scheduled Execution（SE） | Scheduled Execution | 取り込む側のスケジューラが部分モデルを起動する形（FMI 3） |
| 部分モデル | model partition | SE でクロックにより起動される、FMU の実行単位 |
| クロック | clock | イベントの発生時刻を外と同期する離散変数（FMI 3） |
| イベント指示子 | event indicator | 符号の変化で状態イベントを知らせる実数（ME） |
| 状態イベント・時間イベント・ステップイベント | state / time / step event | 状態で決まる、時刻で決まる、積分器の完了で決まるイベント |
| ステップ完了の通知 | completed integrator step | ME の積分器がステップを確定したと FMU に知らせる呼び出し |
| FMU 状態の保存と復元 | get / set FMU state | FMU の内部状態を丸ごと保存し、戻す機能。刻みのやり直しに使う |
| ロールバック | rollback | 刻みを棄却し、保存した状態に戻してやり直すこと |
| 入力の補間 | input interpolation | 通信刻みの間の連続入力を、微分などで滑らかに近似すること（FMI 2） |
| 中間更新 | Intermediate Update | FMU が刻みの途中でマスターを呼び返し入出力を更新する仕組み（FMI 3） |
| 早期リターン | early return | `doStep` が要求の時刻より手前で戻ること（FMI 3） |
| ゼロ次ホールド | zero-order hold | 刻みの間、入力を一定に保つこと |
| 外挿 | extrapolation | 過去の値から刻みの間の入力を予測すること |
| Jacobi 型 | Jacobi (parallel) | 全部品が同じ時点の値から並行に進む連成 |
| Gauss-Seidel 型 | Gauss-Seidel (serial) | 順序を決め、後の部品が先の新しい値を使う連成 |
| 陽的連成・陰的連成 | explicit / implicit coupling | 1 刻みに 1 回だけ進める連成、収束するまで繰り返す連成 |
| 代数ループ | algebraic loop | 出力が同時刻の相手の入力に直接依存し、交換だけでは解けない結合 |
| 緩和 | relaxation | 反復の更新量を係数で弱める（または強める）こと |
| 準 Newton 加速 | quasi-Newton acceleration | IQN-ILS など、過去の反復から Jacobian を近似して収束を速める方法 |
| 時間窓 | time window | preCICE が値を交換する 1 区間 |
| サブサイクリング | subcycling | 時間窓より小さい刻みで各参加者が複数回進むこと |
| 波形反復・時間補間 | waveform iteration / interpolation | 窓内の値の時間変化を補間してやり取りする方法 |
| 常微分方程式・微分代数方程式 | ODE / DAE | 微分だけの方程式、代数式を含む方程式 |
| 陰解法・陽解法 | implicit / explicit method | 次の値を方程式で解く方法、いまの値から直接作る方法 |
| BDF | backward differentiation formula | 剛性のある ODE・DAE に使う多段の陰解法（CVODE・DASSL） |
| クーラン数 | Courant number | 流れが 1 刻みで何セル進むかを表す無次元数 |
| 時間スキーム | time scheme (ddtSchemes) | OpenFOAM で時間微分の離散化を選ぶ設定 |
| 圧力速度連成 | pressure-velocity coupling | SIMPLE・PISO・PIMPLE など。圧力方程式で質量保存を課す方法 |
| 線形ソルバー | linear solver | 連立一次方程式 `Ax=b` を解く部分（PCG、GAMG、LU など） |
| 直接法・反復法 | direct / iterative method | 行列分解で解く方法、近似を繰り返して解く方法 |
| Newmark-β 法 | Newmark-β method | 構造動力学の陰解法（`β`・`γ`） |
| HHT-α 法・一般化 α 法 | HHT-α / generalized-α | 高周波を減衰させる Newmark の拡張 |
| 中心差分法 | central difference method | 陽的な構造動力学の積分法。刻みは最小周期で制限される |
| 修正節点解析 | modified nodal analysis (MNA) | 回路方程式の標準的な立て方 |
| Baumgarte 安定化 | Baumgarte stabilization | 拘束を微分した式との線形結合で拘束の逸脱を抑える方法 |
| index | (differential) index | DAE を ODE にするために微分する回数の目安 |
| 外部関数・外部オブジェクト | external function / external object | Modelica から C を呼ぶ仕組み、状態を持つ外部資源 |
| ソースコード FMU | source code FMU | 共有ライブラリでなく C のソースを入れた FMU |
| HIL | hardware-in-the-loop | 実機と模擬モデルを実時間でつなぐ試験 |

## 4. この教材で手元や CI で実際に確かめられそうな実験の案（案のみ・実行していない）

使える道具: OpenModelica 1.27.2・MSL 4.1.0、Python（numpy のみ。`requirements-fmi.txt` にも `scipy` は無いことを確かめた）、Rumoca、C 製の熱 FMU、FMPy 0.3.26。

1. **Jacobi と Gauss-Seidel と補間の比較（numpy のみ）。** 25 章の玩具を拡張し、(a) 保持入力、(b) 線形外挿、(c) サブサイクリングを比べる。誤差の次数と、部品が陽 Euler のときの `H < 2/λ` を表にする。CI の `core` に載せられる。
2. **ME と CS の分担を手で書く（numpy のみ）。** 熱容量の導関数関数を「ME の FMU」と見立て、(a) 自作の固定刻み RK4、(b) 自作の可変刻み（埋め込み RK）、(c) CS（厳密な指数更新）で比べる。イベント（床に当たる球）の位置決めを二分法で実装して、イベント指示子の働きを見せる。
3. **熱 FMU に刻みの途中の入力を与える（C 製 + Python）。** 外気温を正弦波にして、マスターが通信刻み H を変えたときの誤差（保持入力による 1 次の誤差）を測る。FMU に入力微分が無いので、サブサイクリングを自作して差を見る。25 章の preCICE の例と並べられる。
4. **状態を戻せない FMU の限界（Python）。** 熱 FMU を包んで状態の保存・復元を Python の側で（`T` を保存して再設定する疑似ロールバック）実装し、陰的連成（代数ループの緩和）が動くか試す。これは実 FMU のロールバックではなく、疑似であることを報告に書く。
5. **OpenModelica の CS の積分法を替える（omc）。** `ThermalPlant` を `--fmiFlags=s:euler` と `s:cvode` で書き出し、FMPy で通信刻み 10・1・0.1 s の誤差を比べる（21 章の追加）。FMU の `resources/*_flags.json` を書き換えた版も作り、再コンパイルなしに積分法が替わるかを確かめる。`modelDescription.xml` の `<CoSimulation>` の能力フラグ（`canGetAndSetFMUstate` など）を読んで表にする【未確認の解消】。
6. **OpenModelica の `-s` を替える（omc）。** 05 章の RC と `RoomControl` を dassl・ida・cvode・euler・rungekutta で実行し、`-lv=LOG_STATS` のステップ数と誤差を並べる（10 日の記録の延長）。
7. **FMPy で ME の FMU を解く（FMPy）。** OpenModelica で `fmuType="me"` の FMU を書き出し、`simulate_fmu(solver='Euler'|'CVode')` を替えて比べる。FMPy の CVode が必要とする SUNDIALS が Linux の wheel に含まれるかは確かめていない【未確認】。
8. **FMI-LS-DAE や OMSimulator の `ida`（omc）。** OMSimulator が手元か CI にあるなら、`--solver` を切り替えて SSP を実行する。
9. **Newmark・HHT・中心差分の自作（numpy のみ）。** 1 自由度のばね質点で、`β`・`γ`、HHT の `α`、中心差分の安定限界 `Δt < 2/ω`（`Δt/T < 1/π`）を表にする。08 章のばね質点の続き。
10. **Baumgarte と拘束の逸脱（numpy のみ）。** 振り子を直交座標と拘束で書き、index-3 のまま、index を下げて、Baumgarte で、それぞれの拘束の逸脱とエネルギーを比べる。
11. **OpenFOAM の `ddtSchemes` と `maxCo`（CI の openfoam ジョブ）。** solid-slab の `Euler` と `CrankNicolson` で時間の次数を比べる（26 章の追加）。固体だけの熱伝導では PISO・SIMPLE は出ない点に注意。
12. **Rumoca の積分法の特定。** `--dt` と許容差の意味を CLI の `--help` と公式 README から確かめ、27 章の【未確認】を減らす。（S119 の照合で、公式 docs とソースから `--solver` の名前・既定・`--dt` の意味は確認済み。残るのは「CI の Decay がどちらで解かれたか」の実測で、担当 B の E4 が受け持つ。）

## 5. 【未確認】の一覧と、所有者の判断が要りそうな点

#### 【未確認】

1. Dymola の公式マニュアルの CS の書き出しとソルバー（ログインが要り、読めなかった）。二次情報（Claytex ブログ）だけ。
2. Simulink の `exportToFMU` と「単体の FMU を書き出す」ページの食い違い（可変刻みの CS の FMU を作れるか）。要旨だけ。
3. Wolfram System Modeler の CS の FMU に入るソルバーの種類と、読んだ手引きの版。
4. OpenModelica の既定の積分法が Forward Euler から CVODE に変わる版（v1.27.1 と 1.27.2 は Euler、v2.0.0-dev は CVODE。変わった版は 1.27.2 と 2.0.0-dev の間で、どの版かは未確認）。S119 の照合で、`v1.27.2` を付けた URL は 404 だが、版を付けない `/1.27/fmitlm.html` は 200 で、本文は v1.27.2 の手引きの「Forward Euler [default]」だった（上の「1.27.2 の手引きは URL が 404」は、URL の綴りの違いによる取りこぼし）。
5. OSMC-PL・AGPL が FMU の再配布に及ぼす効力（本文に記述なし。法的判断は調べていない）。
6. OpenModelica が書き出す CS の FMU の `canGetAndSetFMUstate` などの宣言（xml を読んでいない）。
7. OpenModelica の DASSL の出自とライセンス。
8. FMPy 0.3.26 の Linux の wheel に SUNDIALS が含まれるか。
9. Kübler & Schiehlen（2000）、Newmark（1959）、Arnold & Günther（2001）、Schweizer & Lu（2014）、Schierz ほか（2012）の本文（書誌だけ確認）。
10. Gomes ほかの arXiv 版と ACM 掲載版（CSUR 51(3)）の内容の差。
11. Courant・Friedrichs・Lewy（1928）の原典の DOI。Petzold（1982）の DOI。【未確認（記憶）】
12. OpenFOAM の公式ドキュメントでのクーラン数の定義式（`maxCo` の説明のみ引いた）。
13. Abaqus・Ansys・LS-DYNA など商用 FEM の公式ドキュメント（ログインの壁）。
14. HIL のベンダー（dSPACE、OPAL-RT、Speedgoat）のドキュメント。
15. FMI-LS-DAE と他の layered standard（fmi-ls-bus、fmi-ls-struct など）の本文。
16. Reference FMUs の `fmusim` の ME ソルバー。
17. MUSCLE3 と FMI の関係。DACCOSIM-NG の FMI 3 対応。MpCCI の時間制御。
18. FMI 2.0.4 と 2.0.5 の差（2.0.5 の本文だけ読んだ）。
19. Sundials.jl のライセンス（URL が 404）。
20. preCICE の「参加者の時間積分をしない」という言い方は、公式ページの記述から読み取った【筆者の整理】であり、公式の文言ではない。
21. OMSimulator の読んだ手引きは開発版（v2.0.0-dev）。1.27 の OMSimulator の挙動と同じかは未確認。

#### 所有者の判断が要りそうな点

1. Dymola を、二次情報（ブログ）だけを根拠に載せるか、「公式文書を読めない」とだけ書くか。
2. Simulink の CS の固定刻みの記述が、MathWorks の別ページと食い違う。載せるなら「R2026b の `exportToFMU` の記述」と限定するか。
3. 教材で基準にする版（FMI 2.0.5 と 3.0.2 の両方、または片方）。
4. FEM・マルチボディ・回路の説明を、公式ドキュメント（OpenSees・MOOSE・ngspice・OpenFOAM）と原論文の書誌までで止めるか、教科書（Bathe、Hughes、Hairer・Wanner など）を足すか。教科書は本調査では読んでいない。
5. SciPy を実験用の依存に足すか（足さなければ自作の numpy 実装だけ）。
6. CI の preCICE を 3.5.0 に更新するか（現在 3.4.1）。
7. AGPL・LGPL の説明をどこまで教材に書くか（法的助言になるおそれがある）。
8. FMI-LS-DAE（alpha）と OMSimulator の `ida` を、教材のどこまで扱うか。

## 6. 網羅性の点検

スペシャリストを目指す学習者に必要だが、所有者の列挙にも、この調査の節にも無い話題（担当の範囲）。

- **FMU の初期化と DAE。** Initialization Mode での代数ループ、`InitialUnknowns`、整合な初期値、FMI-LS-DAE。
- **ヤコビアンと方向微分。** 陰解法のソルバーが ME の FMU に求める `providesDirectionalDerivative(s)`、FMI 3 の随伴微分（adjoint derivative）、スパース性。
- **許容誤差の渡し方。** `DefaultExperiment` の `tolerance`、`fmi2SetupExperiment` の相対許容誤差、公称値から作る絶対許容誤差。マスターが部品の許容誤差を決める責任。
- **イベントの反復と super dense time。** `fmi2NewDiscreteStates` の反復、ゼロ次ホールドと離散入力、時間の二重の添字。
- **サンプル値系と離散時間の FMU。** 制御器の FMU のサンプル周期（`stepSize`、FMI 3 のクロック）とゼロ次ホールドの関係。
- **エネルギー整合な連成。** 電力結合（power bond）、エネルギーの保存を意識した外挿と補正。連成の不安定（強い結合、剛い結合）への対処。
- **刻み制御の誤差見積もり。** リチャードソン外挿、埋め込み公式、PI 制御。マスターでの刻みの棄却と再実行のコスト。
- **並列実行と実行環境。** FMU のスレッド安全、プロセスごとの 1 インスタンス（`canBeInstantiatedOnlyOncePerProcess`）、マスターの並列化（Jacobi 型の利点）。
- **再現性と決定性。** 固定刻みと可変刻み、プラットフォーム間の数値の差、浮動小数点の演算順序。
- **FMU の検証と相互運用。** FMI Cross-Check、Reference FMUs、FMPy の `validate`。
- **Layered standard の全体。** fmi-ls-bus、fmi-ls-struct、fmi-ls-xcp、fmi-ls-wasm、fmi-ls-ref。
- **他の連成の標準。** HLA（High Level Architecture）、DIS、OPC UA、eFMI（組み込み向け）。
- **FEM・CFD の細部。** 要素の種類と積分、スペクトル半径と数値減衰、陰解法の収束判定、CFL 条件の厳密な導出、陽解法の質量集中、前処理（ILU、AMG）、疎行列の格納、並列分割。
- **マルチボディの細部。** 拘束の微分による index 低減、Gear-Gupta-Leimkuhler の安定化、射影法、接触・摩擦（非滑らかな系）。
- **回路の細部。** 時間刻みの誤差見積もり（LTE）、DC 動作点の求め方（ホモトピー）、収束しないときの対処。
- **HIL・リアルタイムの細部。** 固定刻みの選び方、オーバーラン、サンプル時刻の同期、遅れ（通信遅延）の補償、PLC・ECU とのインターフェース。
- **Modelica の内部で何が起きるか。** ソルバーの前の構造解析（BLT、tearing、index reduction）は担当 A・B の範囲かもしれないが、CS の FMU に入るコードの形（`sources/` の C）として、ここでも読む価値がある。
- **FMI の機械学習・サロゲートとの接続。** ニューラルネットの ME・CS FMU（ONNX 等）の扱い。
- **ソルバーのバージョン管理と再現。** FMU に同梱した SUNDIALS の版と、取り込む側が呼ぶ版が違うときの問題（FMPy は SUNDIALS 5 を要求、OpenModelica の FMU は 5.4.0、最新は 7.9.0）。
