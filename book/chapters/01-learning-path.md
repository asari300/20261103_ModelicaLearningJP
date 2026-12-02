# Modelicaの全体像と学習経路

## 学習目標・前提・時間

- Modelica の記述から結果までの流れ（物理の仮定、部品と方程式、翻訳、シミュレーション、検証）を順に説明できる。
- `data/basics/basics.svg` の 2 本の線（青が陽 Euler、赤が解析解）と軸と単位を読み、何と何を比べた図かを説明できる。
- 3 つのコースから自分の経路を選び、章の地図から次に開く章・図解・ノートを決められる。

前提はありません。プログラミング経験がなくても進められ、微分は変化の速さとして理解すれば始められます。時間は 30 分。次は [02 実行環境](02-environment.md) です。

## 原理

Modelica は物理系を方程式と部品の接続で記述する言語です。仕様はモデルを微分・代数・離散の方程式で記述し、どの変数をどの順に解くかを人が決めなくてよいとしています [51]。ツールがモデルを処理し、初期条件とソルバを指定してシミュレーションします。

```mermaid
flowchart LR
  A[物理の仮定] --> B[部品と方程式]
  B --> C[翻訳と初期化]
  C --> D[シミュレーション]
  D --> E[結果と検証]
```

最後に検証を置くのは、曲線が描けることと物理的に正しいことが別だからです。この章の最初の図は解析解のある最小のモデル（RC 回路）で、この流れの最後の段（結果と検証）だけを Python で先に体験します。

| 記号 | 意味 | 単位 |
| --- | --- | --- |
| v | コンデンサの電圧（状態） | V |
| V | 入力電圧（1 V） | V |
| R, C | 抵抗（1 Ω）、静電容量（1 F） | Ω、F |
| t | 時間 | s |
| dt | 数値計算の刻み（0.02 s） | s |

## 式の導出と単位の確認

1. RC の式は `C*der(v)=(V-v)/R` です。両辺は A（`C*der(v)` は F·V/s、`(V-v)/R` は V/Ω）で、R = C = V = 1 なら `der(v)=1-v`、`v(0)=0` になります。
2. この式の解析解は `v(t)=1-exp(-t)` V です。時定数 RC は 1 s で、t = 1 s の電圧は `1-exp(-1)=0.632` V です。
3. 数値解はいまの電圧に刻みと変化率の積を足して次の電圧を作る陽 Euler の更新 `v_next=v+dt*(1-v)` を繰り返して作ります。誤差が刻みにどう比例するかの導出は [05 ODE・DAEと数値計算](05-numerics.md) にあります。

## 数値例

R = C = V = 1、`v(0)=0`、dt = 0.02 s で、手計算します。1 ステップ後（t = 0.02 s）は `0+0.02*(1-0)=0.02` V、2 ステップ後（t = 0.04 s）は `0.02+0.02*(1-0.02)=0.0396` V で、`basics.csv` の 2 行目・3 行目と同じです。

50 ステップ後（t = 1 s）は閉じた形 `1-(1-dt)^n=1-0.98^50` から 0.63583 V です。解析解は 0.63212 V で、差は 0.00371 V です。5 s を 251 行（0〜5 s、0.02 s 刻み）で計算したときの最大誤差も 0.00371 V で、最大は t = 1 s にあります（理由は 05 章）。誤差は解析解の約 0.6 % で、予測の 0.632 V に近い値が出ていれば妥当です。結果の区分は Python の計算（手元で実行）で、Modelica の実行ではありません。

## 構成図

```mermaid
flowchart LR
  S[01 全体像] --> B[初級: 02〜05, 07, 08, 10]
  B --> P[実務: 06, 09, 11〜16, 20〜22, 28〜33]
  P --> R[研究: 23〜27, 34〜36]
  B -.-> F5[05 誤差と刻み]
  P -.-> F9[09 配管と 10 建物の熱]
  P -.-> F14[14, 15, 28, 33]
```

実線がコースの順、点線が組み直し済みで図解とノートのある章への入口です。コースは [学習目次](../index.md) の 3 つで、実務は初級を終えてから、研究は実務を終えてから進みます。

## 章の地図

組み直した章には本文のほかに図解 HTML とノート（marimo）があります。図解はブラウザで開く 1 枚のページ、ノートは図とスライダーを動かせる Python のファイルです。表は [学習目次](../index.md) の節に合わせて 4 つに分けました。

**基礎と MSL（[学習目次](../index.md) の「基礎とMSL」）**

| 章 | 学ぶこと | 図解 | ノート |
| --- | --- | --- | --- |
| [02](02-environment.md) | 手元で動かすものと CI に任せるものの分け方（道具 9・タスク 11・CI 13 ジョブ） | [図解](../figures/explainers/ch02-environment-split.html) | `src/marimo/ch02_environment_split.py` |
| [03](03-language.md) | model・宣言・equation と algorithm、未知数と方程式の数え方 | [図解](../figures/explainers/ch03-declaration-equation-count.html) | `src/marimo/ch03_declaration_equation_count.py` |
| [04](04-acausal.md) | コネクタの potential と `flow`、`connect` が足す式の数え方 | [図解](../figures/explainers/ch04-connection-equations.html) | `src/marimo/ch04_connection_equations.py` |
| [05](05-numerics.md) | Euler の誤差と刻み、安定の限界 | [図解](../figures/explainers/ch05-euler-stability.html) | `src/marimo/ch05_euler_stability.py` |
| [06](06-design.md) | パッケージの構成、`extends`・`partial`、`replaceable`・`redeclare`、`block` | [図解](../figures/explainers/ch06-package-design.html) | `src/marimo/ch06_package_design.py` |
| [07](07-msl.md) | MSL の最上位 17 パッケージ、教材が引く 15 クラス、端子の型、要求した版と読み込まれた版 | [図解](../figures/explainers/ch07-msl-usage-map.html) | `src/marimo/ch07_msl_usage_map.py` |
| [08](08-basic-models.md) | RC・ばね質点・熱容量の対応とエネルギー収支 | [図解](../figures/explainers/ch08-spring-heat-balance.html) | `src/marimo/ch08_spring_heat_balance.py` |
| [09](09-fluid-media.md) | 配管の圧力損失と流量 | [図解](../figures/explainers/ch09-pipe-flow.html) | `src/marimo/ch09_pipe_flow.py` |
| [10](10-building-thermal.md) | 一室の熱と室温制御 | [図解](../figures/explainers/ch10-room-control.html) | `src/marimo/ch10_room_control.py` |

**ライブラリとツール選定**

| 章 | 学ぶこと | 図解 | ノート |
| --- | --- | --- | --- |
| [11](11-buildings.md) | 熱輸送と配管の遅れ、Buildings の依存の読み方 | [図解](../figures/explainers/ch11-pipe-heat-transport.html) | `src/marimo/ch11_pipe_heat_transport.py` |
| [12](12-ibpsa.md) | IBPSA の核と派生ライブラリの付け替え、`uses` の読み方 | [図解](../figures/explainers/ch12-ibpsa-core-and-derivatives.html) | `src/marimo/ch12_ibpsa_core_and_derivatives.py` |
| [13](13-aixlib.md) | AixLib の低次・高次、追加の依存、OpenModelica で使えるかの読み方 | [図解](../figures/explainers/ch13-aixlib-order-and-uses.html) | `src/marimo/ch13_aixlib_order_and_uses.py` |
| [14](14-clara.md) | 蒸気サイクルの収支 | [図解](../figures/explainers/ch14-rankine-balance.html) | `src/marimo/ch14_rankine_balance.py` |
| [15](15-vclib.md) | ヒートポンプの COP | [図解](../figures/explainers/ch15-heat-pump-cop.html) | `src/marimo/ch15_heat_pump_cop.py` |
| [16](16-library-comparison.md) | カタログの表の読み方と、実行回数 × 1 回の時間の見積もり | [図解](../figures/explainers/ch16-library-selection-matrix.html) | `src/marimo/ch16_library_selection_matrix.py` |
| [17](17-other-domains.md) | カタログの分野の語の地図、コネクタでの隣り合い、空白を数える | [図解](../figures/explainers/ch17-domain-map.html) | `src/marimo/ch17_domain_map.py` |
| [18](18-fossee.md) | FOSSEE の活動と OMChemSim の区別、公開資料の数（確認日つき）、題の語と章の対応、配布元の表示の読み方 | [図解](../figures/explainers/ch18-fossee-resource-map.html) | `src/marimo/ch18_fossee_resource_map.py` |
| [19](19-ide-history.md) | Modelica・MSL・FMI・SSP・OpenModelica の版の年表（37 行、年月は一次情報で確認、CI で動かした 5 行の印）と、2 つの版の間の月数の数え方 | [図解](../figures/explainers/ch19-timeline.html) | `src/marimo/ch19_timeline.py` |

**FMI・SSP・連成**

| 章 | 学ぶこと | 図解 | ノート |
| --- | --- | --- | --- |
| [20](20-fmi.md) | `modelDescription.xml` の読み方、Model Exchange と Co-Simulation の違い | [図解](../figures/explainers/ch20-fmu-anatomy.html) | `src/marimo/ch20_fmu_anatomy.py` |
| [21](21-fmu-export.md) | Modelica から FMU を書き出す、ThermalPlant の陽 Euler と刻みの誤差 | [図解](../figures/explainers/ch21-fmu-export-solver.html) | `src/marimo/ch21_fmu_export_solver.py` |
| [22](22-python-fmu.md) | Python で FMU を動かす手順、入力の書き忘れと出力の 1 刻みの遅れ | [図解](../figures/explainers/ch22-fmu-call-flow.html) | `src/marimo/ch22_fmu_io.py` |
| [23](23-rust.md) | Rust から FMU を動かす手順と後始末の順序（作る順の逆に壊す。`unsafe` の数、`Drop`） | [図解](../figures/explainers/ch23-rust-ownership-order.html) | `src/marimo/ch23_rust_fmi_order.py` |
| [24](24-ssp.md) | SSP の ZIP のツリーと `.ssd` のつなぎ方（部品・コネクタ・接続・パラメータの binding）、検査が確かめること・確かめないこと | [図解](../figures/explainers/ch24-ssp-zip-structure.html) | `src/marimo/ch24_ssp_tree.py` |
| [25](25-cosimulation.md) | 協調シミュレーションの master、通信刻みと誤差、代数ループ | [図解](../figures/explainers/ch25-cosim-master.html) | `src/marimo/ch25_cosim_step.py` |
| [26](26-openfoam.md) | OpenFOAM のケースと、格子・刻みの収束、0D との受け渡し（CI の記録） | [図解](../figures/explainers/ch26-openfoam-exchange.html) | `src/marimo/ch26_openfoam_convergence.py` |
| [27](27-rumoca.md) | Rumoca が `Decay.mo` を solve IR と CSV にした記録と、解析解との差（CI） | [図解](../figures/explainers/ch27-rumoca-decay.html) | `src/marimo/ch27_rumoca_decay.py` |

**制御・検証・運用**

| 章 | 学ぶこと | 図解 | ノート |
| --- | --- | --- | --- |
| [28](28-controls.md) | PID・オンオフ・MPC の比較 | [図解](../figures/explainers/ch28-controls-step.html) | `src/marimo/ch28_controls_step.py` |
| [29](29-modbus.md) | Modbus のレジスタの符号化と FC03 のフレーム | [図解](../figures/explainers/ch29-register-encoding.html) | `src/marimo/ch29_register_encoding.py` |
| [30](30-bacnet.md) | BACnet の優先度配列、書込みと解除の順、Present_Value | [図解](../figures/explainers/ch30-priority-array.html) | `src/marimo/ch30_priority_array.py` |
| [31](31-knx.md) | KNX の DPT 9.001、2 バイト浮動小数の符号化と量子化誤差 | [図解](../figures/explainers/ch31-dpt9-quantization.html) | `src/marimo/ch31_dpt9_quantization.py` |
| [32](32-integration.md) | シミュレーション時刻と壁時計、信号の鮮度 | [図解](../figures/explainers/ch32-integration-clock.html) | `src/marimo/ch32_integration_clock.py` |
| [33](33-validation.md) | 利得の推定と 1R1C の同定 | [図解](../figures/explainers/ch33-identification.html) | `src/marimo/ch33_identification.py` |
| [34](34-ip-cases.md) | モデルと教材の公開・再利用に関わる権利の区別、このリポジトリの同梱・取得だけ・同梱しないの分け方、カタログのライセンス欄（9/15）、公開事例の確かめ直し | [図解](../figures/explainers/ch34-ip-handling.html) | `src/marimo/ch34_ip_inventory.py` |
| [35](35-fmu-distribution.md) | SHA-256 が保証すること・しないこと、1 バイトと ZIP の作り直しでハッシュがどう変わるか、このリポジトリの固定（ハッシュ・指紋・タグ） | [図解](../figures/explainers/ch35-sha256-pins.html) | `src/marimo/ch35_sha256_example.py` |
| [36](36-integrated-hvac.md) | 一室の熱収支、熱抵抗の掃引、3 方式の比較 | [図解](../figures/explainers/ch36-capstone-sweep.html) | `src/marimo/ch36_capstone_sweep.py` |

表の 35 章（02〜36）が組み直し済みで、この 01 章も組み直し済みです。これで 36 章すべてが章の型に組み直されています。

## 実行

リポジトリ直下で実行します。

```bash
python3 src/Python/examples/basics.py
python3 src/Python/examples/basics.py --output /tmp/modelica-basics
cmp /tmp/modelica-basics/basics.svg data/basics/basics.svg
```

1 本目は `data/basics/` の CSV と SVG を作り直し、`rows=251 max_error=0.00370976` と出力先を表示します。2 本目は同じ計算を別のフォルダへ書きます。3 本目は、できた SVG がリポジトリの図と同じバイト列かを比べます（同じなら何も表示されません）。使うのは Python の標準ライブラリだけです。

## 期待結果と図の読み方

![RC 回路の応答。青が陽 Euler（dt = 0.02 s）、赤が解析解で、0〜5 s の間ほぼ重なる](../../data/basics/basics.svg)

横軸は時間で、左の縦線が 0 s、右端が 5 s です。縦軸は電圧で、下の横線が 0 V、縦 1 V が 180 px（1 s が 100 px）に当たります。SVG に目盛りの数字は無く、軸の意味は上の説明と `basics.py` の座標の式から読みます。

青が陽 Euler、赤が解析解です。どちらも 0 V から上がり、1 V へ近づきます。1 s で約 0.63 V、5 s でほぼ 1 V です。2 本は重なって見えます。最大の差 0.00371 V は縦の約 0.7 px で、線の太さより小さいためです。赤が後から描かれるので、重なる所は赤が上に見えます。

見る点は 3 つです。曲線は上に凸で、初めの傾きが最も大きいこと。青が赤より少し上で、両者の間が見分けにくいこと。表示が `rows=251` であること。結果の区分は Python の計算（手元で実行）で、OpenModelica の結果ではありません。OpenModelica の `RC` は CI が別に実行した記録があり、[05 ODE・DAEと数値計算](05-numerics.md) の数値例 3 で比べます。

## 図解とノートの開き方

図解の HTML はファイルをブラウザで開くだけで読めます。ノートは marimo で開きます。

```bash
mise run marimo:check
.venv-marimo/bin/marimo run src/marimo/ch01_learning_path.py
```

1 本目は専用の環境 `.venv-marimo` を作って検査します。2 本目はノートをアプリとして開きます。コードも見て編集するなら `marimo run` を `marimo edit` に替えます [52]。スライダーを動かすと、図のモジュールがもう一度計算し、一時フォルダに図を作り直します。リポジトリのファイルは書き換わりません。

`.mo` を実行するノート（05 章など）には、ボタンがあります。ボタンを押したときだけ OpenModelica（`omc`）が一時フォルダでモデルを動かし、解析解との差を出します。開いただけでは動きません。`omc` が無い機械では「未実行」と表示され、記録済みの値（出どころつき）だけが見えます。この 01 章のノートに実行できるモデルは無く、RC の実行は 05 章のノートにあります。

## よくある誤りと切り分け

- `python3: can't open file`: リポジトリ直下以外から実行しています。確認: `pwd` と `ls src/Python/examples/basics.py`。
- 図に線が 1 本しか見えない: 2 本が重なっています。確認: `data/basics/basics.csv` の `rc_numeric` と `rc_exact` の列を同じ行で比べ、差が 0.004 V 以下か。
- 青と赤が重なったので Modelica が正しく動いたと考える: この図は Python の Euler と解析解の比較です。確認: 実行したのは `python3` だけで、`omc` を呼んでいないこと。Modelica の `RC` は CI の記録か 05 章のノートのボタンで確かめます。
- `--output` を付けたのに `data/basics/` が変わらない: 出力先を変えたのでリポジトリの図は作り直されません。確認: 表示の最後の `output=` の行。

## 演習

[演習 01](../exercises/01.md) の「図の軸を読む」「手計算の Euler」「出力の比較」「誤りの指摘」「経路を選ぶ」の 5 問と、発展問題「予測、計算、比較」の 1 問。

仕組みの図解は [ch01-learning-path.html](../figures/explainers/ch01-learning-path.html)。スライドと図とスライダーをまとめたノートは `src/marimo/ch01_learning_path.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- Modelica は物理を方程式と部品で書き、翻訳、シミュレーション、検証の順に進めます。曲線が描けることと正しいことは別です。
- 最初の図は、青が陽 Euler、赤が解析解の RC の応答で、最大差は 0.00371 V（縦の約 0.7 px）です。これは Python の計算で、Modelica の実行ではありません。
- 経路は初級、実務、研究の 3 つです。組み直した章には図解とノートがあり、ノートのボタンは押したときだけ `omc` を動かします。

次は [02 実行環境](02-environment.md) です。初級の経路で刻みと誤差を先に見たいなら [05 ODE・DAEと数値計算](05-numerics.md) へ進めます。

## 制約と出典

- 確認日: 2026-12-02。Python 3.14.7 で実行（手元の python3）。
- 理想化: R = C = V = 1 の RC 1 つだけです。数値はこの設定の値で、他のモデルへの精度保証ではありません。図は Python の計算で、Modelica・FMU・実機の結果ではありません。
- 【未確認】: Modelica 仕様 3.6 の 1 章（概要）の本文。取得できたのは概要（Abstract）で、1 章は目次だけでした。「非因果」「部品と接続」の記述は仕様の本文で確かめていません。
- [51] [Modelica Language Specification 3.6](https://specification.modelica.org/maint/3.6/)（確認日 2026-12-02 UTC。Version 3.6、2023-03-09。概要で、モデルは微分・代数・離散の方程式で記述され、どの変数を手で解くかを決めなくてよいこと。要約モデル経由）。言語の定義は旧章から引き続きこの仕様を参照します。シミュレータ固有の対応は別に確認してください。
- [52] [Apps（marimo 文書）](https://docs.marimo.io/guides/apps/)（確認日 2026-12-02 UTC。`marimo run notebook.py` はノートをアプリとして配置し、サーバーを起動すること。`marimo edit` の例はこのページに無く、[src/marimo/README.md](../../src/marimo/README.md) の記録による。要約モデル経由）。

[//]: # (chapter-type: v2)
