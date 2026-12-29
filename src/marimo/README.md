# `src/marimo/`: 章と掘り下げ資料のノートブック

ノートブックは 86 本ある（2026-12-29 に数えた）。章のノート 36 本（`chNN_<slug>.py`、下の最初の表）と、掘り下げ資料のノート 50 本（ソルバー 12 本の `dd_solver_*.py`、最適化 14 本の `dd_optimization_*.py`、空調・熱 16 本の `dd_hvac_*.py`、言語と道具 8 本の `dd_language_*.py`、下の 6 つの節）。`_` で始まる 7 本（`_common.py`・`_dd_*.py`）は共有の部品で、ノートではない。付録 A（[Notebook で学ぶ](../../book/appendix/notebooks/index.md)）が、OMNotebook・Jupyter（Julia）と比べて選び方を書いている。

小さな章ごとに、スライド・解説へのリンク・図・対話・`.mo` の実行を 1 本の marimo ノートブック（`chNN_<slug>.py`）にまとめる（S053）。本文（`book/chapters/`）が正本で、ノートブックは本文を写さない。

| ファイル | 章 |
| --- | --- |
| [ch01_learning_path.py](ch01_learning_path.py) | [01 Modelicaの全体像と学習経路](../../book/chapters/01-learning-path.md)（実行できる `.mo` が無い章。ノートの開き方とボタンの意味を最初の 1 枚で説明。RC の `.mo` は 05 章） |
| [ch02_environment_split.py](ch02_environment_split.py) | [02 実行環境を整える](../../book/chapters/02-environment.md)（実行できる `.mo` が無い章（`# no-mo:`）。`mise.toml`・`mise.lock`・`ci.yml`・要求ファイルを読んで、CI のジョブと mise の道具を選ぶと、手元の対応と版が出る。`omc` の有無と版を 1 回表示するだけ） |
| [ch03_declaration_equation_count.py](ch03_declaration_equation_count.py) | [03 Modelicaの文法と方程式](../../book/chapters/03-language.md)（`package.mo` の model を選ぶと宣言と方程式の一覧と数が出る。同じモデルを 05・08 章のノートが実行しているので、`.mo` のセルは置かない（`# no-mo:`）） |
| [ch06_package_design.py](ch06_package_design.py) | [06 再利用できるモデルの設計](../../book/chapters/06-design.md)（`package.mo` の model を、式の有無・`replaceable`・`redeclare` で絞る。`FluidCircuit` は CI が実行しているので、`.mo` のセルは置かない（`# no-mo:`）） |
| [ch04_connection_equations.py](ch04_connection_equations.py) | [04 非因果モデリングと接続](../../book/chapters/04-acausal.md)（接続集合の大きさ k のスライダーと、`package.mo` の部品版 model を選んで接続の式を数える対話。同じモデルを CI が動かすので、`.mo` のセルは置かない（`# no-mo:`）） |
| [ch07_msl_usage_map.py](ch07_msl_usage_map.py) | [07 Modelica Standard Libraryの地図](../../book/chapters/07-msl.md)（MSL の最上位のパッケージを選ぶと、`package.mo` のどの model がどのクラスを引くかが出る。実行する model は 08・09 章と CI が扱うので、`.mo` のセルは置かない（`# no-mo:`）） |
| [ch05_euler_stability.py](ch05_euler_stability.py) | [05 ODE・DAEと数値計算](../../book/chapters/05-numerics.md)（`.mo` の `RC` を実行する。CI の記録 2.72e-6 V と照合） |
| [ch08_spring_heat_balance.py](ch08_spring_heat_balance.py) | [08 RC・ばね質点・熱容量を比べる](../../book/chapters/08-basic-models.md)（`.mo` の `SpringMass` と `HeatCapacity` を実行する。CI の記録 1.19e-5 m・3.58e-4 K と照合） |
| [ch09_pipe_flow.py](ch09_pipe_flow.py) | [09 配管の流れと圧力損失](../../book/chapters/09-fluid-media.md) |
| [ch10_room_control.py](ch10_room_control.py) | [10 建物の熱と室温制御](../../book/chapters/10-building-thermal.md) |
| [ch11_pipe_heat_transport.py](ch11_pipe_heat_transport.py) | [11 Buildings：熱輸送・配管の遅れ・依存の読み方](../../book/chapters/11-buildings.md)（実行できる `.mo` が無い章。Buildings は CI の `buildings` ジョブだけが取得するので、SimpleHouse の CI の記録を出どころつきで読む） |
| [ch12_ibpsa_core_and_derivatives.py](ch12_ibpsa_core_and_derivatives.py) | [12 IBPSA：共通の核と、派生ライブラリでの読み方](../../book/chapters/12-ibpsa.md)（実行できる `.mo` が無い章。5 つのライブラリの `within`・`uses` の読み取り結果（要旨のみ）の表と、許容差のスライダー。11 章の図のモジュールの関数で計算） |
| [ch13_aixlib_order_and_uses.py](ch13_aixlib_order_and_uses.py) | [13 AixLib：低次の建物モデルと HVAC の部品、追加の依存の読み方](../../book/chapters/13-aixlib.md)（実行できる `.mo` が無い章。AixLib の宣言の読み取り結果（要旨のみ）と OpenModelica の試験ページの数、流量と nExt のスライダー。11 章・10 章の図のモジュールの関数で計算） |
| [ch14_rankine_balance.py](ch14_rankine_balance.py) | [14 蒸気サイクルの収支と ClaRa](../../book/chapters/14-clara.md)（実行できる `.mo` が無い章） |
| [ch15_heat_pump_cop.py](ch15_heat_pump_cop.py) | [15 VCLib と VCLibPy：ヒートポンプの COP](../../book/chapters/15-vclib.md)（実行できる `.mo` が無い章） |
| [ch16_library_selection_matrix.py](ch16_library_selection_matrix.py) | [16 ライブラリ比較：カタログの表を読み、計算の手間を見積もる](../../book/chapters/16-library-comparison.md)（実行できる `.mo` が無い章。`catalog/libraries.json` を読んで軸ごとに絞る表と、`N_runs × t_run` のスライダー） |
| [ch20_fmu_anatomy.py](ch20_fmu_anatomy.py) | [20 FMIとFMUの中身：modelDescription.xml の読み方と、Model Exchange・Co-Simulation の違い](../../book/chapters/20-fmi.md)（実行できる `.mo` が無い章。C 製の熱 FMU の xml と ZIP の構成の読み取りと、ME・CS の呼び出しの並び。FMU は作らず動かさない） |
| [ch22_fmu_io.py](ch22_fmu_io.py) | [22 PythonによるFMU実行：modelDescriptionを読み、入力を書いて doStep を呼ぶ](../../book/chapters/22-python-fmu.md)（実行できる `.mo` が無い章。`modelDescription.xml` の役割と start、記録した Feedthrough の入力と出力の 1 刻みの遅れ、Q の書き忘れ。FMU も FMPy も動かさない） |
| [ch23_rust_fmi_order.py](ch23_rust_fmi_order.py) | [23 RustとFMUライフサイクル：所有権で、作った順の逆に片付ける](../../book/chapters/23-rust.md)（実行できる `.mo` が無い章。Rust のソースを読んで、作る順と壊す順、`unsafe` の数を示す。22 章の 5 段を選ぶと Rust と Python の行が並ぶ。cargo も FMU も動かさない） |
| [ch24_ssp_tree.py](ch24_ssp_tree.py) | [24 SSPの構造とパラメータ：ZIP のツリーと、部品のつなぎ方](../../book/chapters/24-ssp.md)（実行できる `.mo` が無い章。`SystemStructure.ssd` を XML として読み、部品を選ぶとコネクタ・接続先・パラメータの binding が出る。`.ssp` も FMU も作らず動かさない） |
| [ch25_cosim_step.py](ch25_cosim_step.py) | [25 協調シミュレーションの master：通信刻みと誤差、代数ループ](../../book/chapters/25-cosimulation.md)（実行できる `.mo` が無い章。玩具の 2 部分系の master と代数ループの反復の Python の計算。preCICE・OpenFOAM は動かさない） |
| [ch26_openfoam_convergence.py](ch26_openfoam_convergence.py) | [26 OpenFOAMと熱境界](../../book/chapters/26-openfoam.md)（実行できる `.mo` が無い章。solid-slab の格子と刻みの収束の CI の記録を読み、期待される次数の線と比べる。解析解の温度分布は `check.py` の関数。OpenFOAM・preCICE は動かさない） |
| [ch27_rumoca_decay.py](ch27_rumoca_decay.py) | [27 Rumoca：Rust 製のコンパイラで Decay を解く](../../book/chapters/27-rumoca.md)（実行できる `.mo` が無い章（`# no-mo:`）。Rumoca v0.10.4 が `Decay.mo` を解いた CI の記録（run 42466555449）の 4 行を解析解と比べ、時刻と許容差を選ぶと差と判定が出る。陽 Euler は物差し。Rumoca は動かさない） |
| [ch35_sha256_example.py](ch35_sha256_example.py) | [35 FMUの流通と再現可能性：SHA-256 が保証することと、しないこと](../../book/chapters/35-fmu-distribution.md)（実行できる `.mo` が無い章。文字列と反転するビットを選ぶと、反転前後の SHA-256 と違うビット数が出る。`hashlib` だけで、FMU の取得も通信もしない） |
| [ch18_fossee_resource_map.py](ch18_fossee_resource_map.py) | [18 FOSSEE：OpenModelica の公開資料と、この教材との併用](../../book/chapters/18-fossee.md)（実行できる `.mo` が無い章（`# no-mo:`）。この教材の章を選ぶと、近い題の語と Completed Books の題が出る。表は図のモジュールの中にあり、通信しない。FOSSEE の解答コードも OMChemSim も取得せず動かさない） |
| [ch19_timeline.py](ch19_timeline.py) | [19 Modelica とその周りの版の年表：自分の版はどこにあるか](../../book/chapters/19-ide-history.md)（実行できる `.mo` が無い章（`# no-mo:`）。年表 37 行を読み、系列と 2 つの版を選ぶと月数（年だけの行は年数と範囲）が出る。`omc` が PATH にあれば版を表示するだけ。外には取りに行かない） |
| [ch17_domain_map.py](ch17_domain_map.py) | [17 他分野のライブラリ：カタログの分野の語で地図を作り、空白を数える](../../book/chapters/17-other-domains.md)（実行できる `.mo` が無い章。`catalog/libraries.json` を読んで、分野の語を選ぶとその語の件と空欄が見える表。16 章の図のモジュールの関数で計算） |
| [ch21_fmu_export_solver.py](ch21_fmu_export_solver.py) | [21 ModelicaからFMUを書き出す：ThermalPlantの陽Eulerと刻みの誤差](../../book/chapters/21-fmu-export.md)（ThermalPlant は FMU として CI が動かすので、ノートに `.mo` のセルは置かない（`# no-mo:`）。刻みのスライダーで陽 Euler の最大差を再計算） |
| [ch28_controls_step.py](ch28_controls_step.py) | [28 PID・オンオフ・1 ステップ MPC：同一プラントでの比較](../../book/chapters/28-controls.md)（実行できる `.mo` が無い章。室モデルの `.mo` は 10 章） |
| [ch32_integration_clock.py](ch32_integration_clock.py) | [32 FMU・制御・通信の分離：シミュレーション時刻と壁時計、信号の鮮度](../../book/chapters/32-integration.md)（実行できる `.mo` が無い章。記録した C 製熱 FMU の閉ループの再読みと PID・待ち関数の計算） |
| [ch29_register_encoding.py](ch29_register_encoding.py) | [29 Modbus のレジスタ：温度の符号化、float32 のバイト順、FC03 のフレーム](../../book/chapters/29-modbus.md)（実行できる `.mo` が無い章。Python の自作のサーバ処理をメモリ上で動かす計算で、ソケットは開かない） |
| [ch30_priority_array.py](ch30_priority_array.py) | [30 BACnet の優先度配列：書込み・解除の順と Present_Value](../../book/chapters/30-bacnet.md)（実行できる `.mo` が無い章。`MockAnalogOutput` のメモリ上の計算で、ソケットは開かない） |
| [ch31_dpt9_quantization.py](ch31_dpt9_quantization.py) | [31 KNX の DPT 9.001：2 バイト浮動小数の符号化と量子化誤差](../../book/chapters/31-knx.md)（実行できる `.mo` が無い章。`encode_dpt9`・`decode_dpt9` のメモリ上の計算で、ソケットは開かない） |
| [ch33_identification.py](ch33_identification.py) | [33 検証・推定・感度・不確かさ：一室の利得と 1R1C の同定](../../book/chapters/33-validation.md)（実行できる `.mo` が無い章。合成データの推定） |
| [ch34_ip_inventory.py](ch34_ip_inventory.py) | [34 国内外の知財と公開事例：このリポジトリが第三者の資産をどう扱うか](../../book/chapters/34-ip-cases.md)（実行できる `.mo` が無い章（`# no-mo:`）。資産を選ぶと、同梱・取得だけ・同梱しないの区分、記録されたライセンス、許諾の全文の置き場所が出る。リポジトリのファイルを読むだけで、外部へは取りに行かない） |
| [ch36_capstone_sweep.py](ch36_capstone_sweep.py) | [36 総合：一室とヒートポンプの離散熱収支、熱抵抗の掃引、3 方式の比較](../../book/chapters/36-integrated-hvac.md)（実行できる `.mo` が無い章。合成の一室の Python の計算） |
| [_common.py](_common.py) | 各ノートブックが共有する部品（図のモジュールの定数の差し替え、omc の実行） |

## ソルバーの掘り下げ資料のノート（`dd_solver_*.py`、S150）

章ではなく、[ソルバーの掘り下げ資料](../../book/deep-dive/solvers/index.md)の実験を、値を動かして確かめるノート。名前は `dd_solver_<主題>.py`（章のノートの `chNN_` と区別する）。型は上の章のノートと同じで、冒頭の 3 行（動かすもの・見るもの・確かめること）、スライド 4 枚、解説、対話、ページの CSV との照合、`.mo` の節（`# no-mo:`）の順。計算は `src/Python/solvers/` の関数を呼ぶだけで、ノートに算法を書かない。呼び出しの束ね・表の行・SVG の組み立ては共有の部品 `_dd_solver.py` にあり、既定の値と、ページが載せる格子の値で計算した結果が `data/solvers/`・`data/solver-cosim/`・`data/solver-fmu-types/` の CSV と一致することを `tests/test_marimo_dd_solver.py`（core）が見る。依存は `requirements-marimo.txt` のまま（図は `svgplot` の SVG）。サイトには載せない。

| ファイル | 対応ページ | 動かすもの |
| --- | --- | --- |
| [dd_solver_explicit_implicit.py](dd_solver_explicit_implicit.py) | [L1-3](../../book/deep-dive/solvers/l1-3-explicit-implicit.md)・[L1-5](../../book/deep-dive/solvers/l1-5-stiffness.md) | 剛さ λ と刻み（`2/λ` の倍率）、固有値 -1・-1000 の系の刻み。陽 Euler が発散する境目と、陰 Euler が発散しないこと |
| [dd_solver_order.py](dd_solver_order.py) | [L1-4](../../book/deep-dive/solvers/l1-4-order-accuracy.md)・[L2-1](../../book/deep-dive/solvers/l2-1-runge-kutta-butcher.md) | 方法（Euler・Heun・RK4・Dormand–Prince 5(4)）と刻みの範囲。両対数の誤差の図と傾き |
| [dd_solver_step_control.py](dd_solver_step_control.py) | [L1-6](../../book/deep-dive/solvers/l1-6-step-control.md)・[L2-2](../../book/deep-dive/solvers/l2-2-dormand-prince.md) | 許容誤差 rtol と剛さ。採用・棄却の数、刻みの列、固定刻みとの費用（ボタン） |
| [dd_solver_stability.py](dd_solver_stability.py) | [L2-3](../../book/deep-dive/solvers/l2-3-stability-regions.md) | 方法と z = λ·dt（実部・虚部）。安定領域の図に自分の点、200 歩後の大きさ |
| [dd_solver_events.py](dd_solver_events.py) | [L1-7](../../book/deep-dive/solvers/l1-7-dae-events.md)・[L3-6](../../book/deep-dive/solvers/l3-6-other-fmu-types.md)・[L3-9](../../book/deep-dive/solvers/l3-9-borrowing-solvers.md) | 暖房・ボール・零点の刻み、サーモスタットの検出の格子（切替の遅れの積み上がり） |
| [dd_solver_cosim.py](dd_solver_cosim.py) | [L3-7](../../book/deep-dive/solvers/l3-7-master-algorithm.md) | つなぎ方（Jacobi・Gauss–Seidel・保持・外挿・反復）、通信刻み、熱容量の比、λ·H。誤差と発散の境目 |
| [dd_solver_init.py](dd_solver_init.py) | [L1-9](../../book/deep-dive/solvers/l1-9-initialization.md) | 状態・出力の数、開始値とホモトピーの歩数（素の Newton・減衰つき・ホモトピーの収束と反復）、DAE の整合でない `z0` と刻み（S166） |
| [dd_solver_clock.py](dd_solver_clock.py) | [L1-10](../../book/deep-dive/solvers/l1-10-clocks.md) | ゲイン Kp・サンプル周期 Ts（スペクトル半径と行き過ぎ量）、固定刻み h がティックを割り切るか、可変刻みの歩数（不安定な設定で少なく見える罠）（S166） |
| [dd_solver_beyond_ode.py](dd_solver_beyond_ode.py) | [L1-11](../../book/deep-dive/solvers/l1-11-beyond-ode.md) | 熱方程式の格子 m と陽的 Euler の刻みの倍率、Euler–Maruyama の経路の数と種（強収束・弱収束）、遅延の 1 区間の歩数（S166） |
| [dd_solver_dense_output.py](dd_solver_dense_output.py) | [L2-9](../../book/deep-dive/solvers/l2-9-dense-output.md) | 固定刻み h の補間誤差、出力点の数と rtol（刻みを切る場合と密出力の f 評価）、イベント時刻の rtol（S166） |
| [dd_solver_stiff_methods.py](dd_solver_stiff_methods.py) | [L2-11](../../book/deep-dive/solvers/l2-11-radau-ros-imex.md) | 剛さ λ と歩数の組（次数低下）、歩数の候補の細かさ（目標の誤差ごとの最安の方法）、IMEX の歩数（S166） |
| [dd_solver_scale.py](dd_solver_scale.py) | [L2-10](../../book/deep-dive/solvers/l2-10-sparse-krylov.md)・[L3-11](../../book/deep-dive/solvers/l3-11-parallel-gpu.md) | 格子 m と並べ替えの fill-in、GMRES の前処理と尺度 s、ワーカーの数 P・鎖の長さ n・独立な計算の数 M（S166） |
| [_dd_solver_extra.py](_dd_solver_extra.py) | （部品） | 上の S166 の 6 本が共有する、呼び出しの束ね・表の行・SVG・CSV の読み出し。`_dd_solver.py` の表示の道具を使う。照合は `tests/test_marimo_dd_solver_extra.py` |
| [_dd_solver.py](_dd_solver.py) | （部品） | 上の 6 本が共有する、呼び出しの束ね・表の行・SVG・CSV の読み出し |

L3 の omc・Rumoca・FMPy が要る実験（L3-1・L3-4・L3-5・L3-6 の ME の FMU の一部）は、実行体が要るのでノートにしない。起動は下の「開き方」と同じ（`.venv-marimo/bin/marimo edit src/marimo/dd_solver_order.py`（先に `mise run marimo:check` で `.venv-marimo` を作る））。

## 最適化の掘り下げ資料のノート（`dd_optimization_*.py`、S151）

[最適化・スイープ・同定の掘り下げ資料](../../book/deep-dive/optimization/index.md)の実験を、値を動かして確かめるノート。名前は `dd_optimization_<主題>.py`。型は上のソルバーのノートと同じで、冒頭の 3 行、スライド 4 枚、解説、対話、ページの CSV との照合、`.mo` の節（`# no-mo:`）の順。計算は `src/Python/optimization/` の関数を呼ぶだけで、ノートに算法を書かない。呼び出しの束ね・表の行・SVG の組み立てと CSV の読み出しは共有の部品 `_dd_optimization.py` にあり、既定の値で計算した結果が `data/optimization*/` の CSV と一致することを `tests/test_marimo_dd_optimization.py`（core）が見る。依存は `requirements-marimo.txt` のまま（図は `svgplot` の SVG）。サイトには載せない。重い計算（1 秒を超えるもの）は `run_button` の後ろに置き、スクリプトとしての実行では動かさない。

乱数の扱い: 種は既定値（ページと同じ）に固定し、種を変えると結果が変わることをノートの中で見せる（1 回の結果を一般的な結論のように見せない）。`random()` だけを使う計算（無作為な点・局所探索・多スタート）は、版によらず CSV と同じなので試験が一致を assert する。`shuffle`・`choice`・`sample`・`randrange` を使う計算（ラテン超方格・Morris・差分進化）は、Python の版で列が変わりうる（CSV は 3.14.7 で作成、CI の `marimo` ジョブは 3.12）ので、ノートは「CSV と一致した数」を表示するだけにして、試験は性質（各軸の区間に 1 点ずつ、など）だけを見る。版に依存する照合を assert にしない。

| ファイル | 対応ページ | 動かすもの |
| --- | --- | --- |
| [dd_optimization_sweep.py](dd_optimization_sweep.py) | [L1-1](../../book/deep-dive/optimization/l1-1-sweep-and-doe.md) | 格子と失敗した点（R = 0）、点の配り方（格子・無作為・ラテン超方格）・点の数・種、変数の数と 1 回の時間（総時間）。平均の誤差（200 個の種、ボタン） |
| [dd_optimization_sensitivity.py](dd_optimization_sensitivity.py) | [L1-2](../../book/deep-dive/optimization/l1-2-sensitivity.md)・[L2-3](../../book/deep-dive/optimization/l2-3-adjoint.md) | 差分の刻み（10 の何乗か）、Morris の軌跡の本数と種、パラメータ数 N と前進感度の RK4 の刻み数 |
| [dd_optimization_identify.py](dd_optimization_identify.py) | [L1-3](../../book/deep-dive/optimization/l1-3-identification.md)・[L2-1](../../book/deep-dive/optimization/l2-1-least-squares-qr-svd.md)・[L2-5](../../book/deep-dive/optimization/l2-5-bayes.md) | 観測の窓・雑音の倍率・種。推定値・条件数・95 % 区間、種を変えた散らばり、正規方程式と QR（多項式の表はボタン） |
| [dd_optimization_search.py](dd_optimization_search.py) | [L1-4](../../book/deep-dive/optimization/l1-4-search-methods.md)・[L1-5](../../book/deep-dive/optimization/l1-5-gradient-methods.md)・[L1-6](../../book/deep-dive/optimization/l1-6-global-methods.md) | 初期点（近い・遠い）での全方法の評価回数、Rastrigin の方法・予算・種・成功率、黄金分割の区間（成功率の表の作り直しはボタン） |
| [dd_optimization_pareto.py](dd_optimization_pareto.py) | [L1-7](../../book/deep-dive/optimization/l1-7-pareto-front.md)・[L2-8](../../book/deep-dive/optimization/l2-8-nsga2.md) | 重み λ・ε 制約の上限・罰則の重み μ、逸脱の数え方、NSGA-II の前線（CSV を読んで重ねる）、失敗の返し方 |
| [dd_optimization_mpc.py](dd_optimization_mpc.py) | [L1-9](../../book/deep-dive/optimization/l1-9-multistep-mpc.md)・[L2-7](../../book/deep-dive/optimization/l2-7-shooting.md) | 予測区間 N と熱抵抗 R、全探索との比、不安定な系の成長率 λ と刻み数、3 つの射撃法 |
| [dd_optimization_constrained.py](dd_optimization_constrained.py) | [L2-2](../../book/deep-dive/optimization/l2-2-kkt-sqp-interior-point.md) | 罰則・障壁のパラメータの締め方、拡大ラグランジュ法の μ、SQP の始点、乗数と感度（部屋の障壁法はボタン） |
| [_dd_optimization.py](_dd_optimization.py) | （部品） | 上の 7 本が共有する、呼び出しの束ね・表の行・SVG・CSV の読み出し |

外した候補は無い（7 本とも、既定の値の実行が 0.9〜2.6 秒）。NSGA-II の再計算（約 25 秒）・Sobol 指数・ベイズ最適化・OpenModelica の実験は、重いか実行体が要るのでノートにしない。起動は下の「開き方」と同じ（`.venv-marimo/bin/marimo edit src/marimo/dd_optimization_search.py`）。

### 新しいページ（L1-12・L1-13・L1-15・L2-9〜L2-13・L3-11）のノート（S167）

S157・S160・S163 が足したページのうち、動かして学ぶ価値が高い 9 ページを 7 本のノートにした。型と決まり（計算は `src/Python/optimization/` を呼ぶだけ、依存を足さない、図は `svgplot`、サイトに載せない、重い計算はボタンの後ろ）は上の 7 本と同じで、共有の部品は `_dd_optimization_extra.py`、既定の値と CSV（`data/optimization-extra-a/`・`-extra-b/`）の照合は `tests/test_marimo_dd_optimization_extra.py`（core）が見る。これらの計算は `random()` だけを使う（`shuffle`・`choice`・`sample`・`randrange` は使わない）ので、Python の版によらず CSV と assert で一致する。種は既定でページと同じにし、ノートの中で種を変えると結果が動くことを見せる。

| ファイル | 対応ページ | 動かすもの |
| --- | --- | --- |
| [dd_optimization_stop_start.py](dd_optimization_stop_start.py) | [L1-12](../../book/deep-dive/optimization/l1-12-stop-scale-start.md) | 許容（1e-2〜1e-10）、目的関数の単位 s と勾配の許容、初期値 49 通りの方法と成功の判定 |
| [dd_optimization_validate.py](dd_optimization_validate.py) | [L1-13](../../book/deep-dive/optimization/l1-13-validate-fit.md) | 暖房の遅れ、雑音の組数と種、1 つの種の残差、正規性の検定の点数、多項式の次数の交差検証 |
| [dd_optimization_feasible_integer.py](dd_optimization_feasible_integer.py) | [L2-9](../../book/deep-dive/optimization/l2-9-constraints.md)・[L2-12](../../book/deep-dive/optimization/l2-12-mixed-integer.md) | 直線の制約の k、昼の最低温度、cx と余裕の許容、暖房の上限、制約の倍率 s と μ、ブロック数・断熱 R・分枝の規則（24 ブロックはボタン） |
| [dd_optimization_experiment_design.py](dd_optimization_experiment_design.py) | [L2-10](../../book/deep-dive/optimization/l2-10-experiment-design.md) | 入力の設計、矩形波の周期、仮定した公称の C、パルスの電力と長さ、当てはめの組数と種 |
| [dd_optimization_robust.py](dd_optimization_robust.py) | [L2-11](../../book/deep-dive/optimization/l2-11-uncertain-opt.md) | 設計用の標本の数と種、既知の R、30 組の取り直し（ボタン） |
| [dd_optimization_estimation.py](dd_optimization_estimation.py) | [L2-13](../../book/deep-dive/optimization/l2-13-state-estimation.md) | 雑音の種、フィルタの sd_d、窓の長さ・到着コストの有無・窓の中の sd_d、EKF の出発点 |
| [dd_optimization_events.py](dd_optimization_events.py) | [L1-15](../../book/deep-dive/optimization/l1-15-noise-events.md)・[L3-11](../../book/deep-dive/optimization/l3-11-ad-fmi3.md) | 刻みと判定、閾値 p と差分の幅 h、勾配降下の始点、入力の数 N |
| [_dd_optimization_extra.py](_dd_optimization_extra.py) | （部品） | 上の 7 本が共有する、呼び出しの束ね・表の行・SVG・CSV の照合 |

ノートにしていないページは、上の表の「対応ページ」に無い L1-8・L1-10・L1-11・L2-4・L2-6・L3-1〜L3-8（専用のノートが無い。ほかのノートが文中で触れるページはある）と、L3-9（並列の実測。壁時計が機械で変わる）、L3-10（商用ツールの表）、L3-15（SciPy・Optuna などの実行。依存が要り、使い捨ての venv で動かした記録）、L1-14（強化学習の 1 万日の学習）です。L3-12〜L3-14 は欠番。

## 空調・熱の掘り下げ資料のノート（`dd_hvac_*.py`、S241・S244）

[空調・熱の掘り下げ資料](../../book/deep-dive/hvac/index.md)の実験を、値を動かして確かめるノート。名前は `dd_hvac_<主題>.py`。型は上のソルバー・最適化のノートと同じで、冒頭の 3 行、スライド 4 枚、解説、対話、ページの CSV との照合、`.mo` の節（`# no-mo:`）の順。計算は `src/Python/hvac/` の関数を呼ぶだけで、ノートに算法を書かない。呼び出しの束ね・表の行・SVG の組み立ては共有の部品 `_dd_hvac.py` にあり、ページの既定の値で計算し直した結果が `data/hvac-*/` の CSV の全部の値と一致することを `tests/test_marimo_dd_hvac.py`（core）が見る。依存は `requirements-marimo.txt` のまま（図は `svgplot` の SVG）。サイトには載せない。ほとんどの計算は 0.3 秒以内なので、ボタンの後ろに置いたものは無い。遅いのは、気象のノートの合成の 1 年の表（初めの 1 回、1 秒ほど）、VAV の枝の図 21 点（初めの 1 回、数秒）、プラントの 1 日の図 11 点（初めの切り替え、数秒）。

16 本とも `# no-mo:` で、ノートから omc は動かさない。冷凍サイクルのノートだけは、ページが手元の omc で作った R134a の表（`data/hvac-refcycle-omc/cases.csv`、読むだけ）を読む。表にある温度・過熱度・効率しか選べない（物性の式は無い）。

| ファイル | 対応ページ | 動かすもの |
| --- | --- | --- |
| [dd_hvac_psychro.py](dd_hvac_psychro.py) | [L1-1](../../book/deep-dive/hvac/l1-1-psychrometrics.md)・[L1-2](../../book/deep-dive/hvac/l1-2-air-processes.md)・[L2-1](../../book/deep-dive/hvac/l2-1-moist-air-formulas.md)・[L3-1](../../book/deep-dive/hvac/l3-1-moistair-media.md) | 乾球温度・相対湿度・標高、コイルの入口と ADP・バイパス、近似式（Tetens・Sonntag・Bolton・Buck・Antoine）の範囲と誤差。露点・湿球・エンタルピーの表と湿り空気線図 |
| [dd_hvac_hx.py](dd_hvac_hx.py) | [L1-3](../../book/deep-dive/hvac/l1-3-heat-exchanger.md)・[L2-2](../../book/deep-dive/hvac/l2-2-effectiveness-ntu.md) | 流れの形・UA・両側の流量、NTU と熱容量比 Cr、水側の流量の割合・空気側の流量・抵抗の比 R、セルの数。有効度と熱量、両端の温度差と対数平均が出ない場合、部分負荷、セルの誤差 |
| [dd_hvac_pumpfan.py](dd_hvac_pumpfan.py) | [L1-4](../../book/deep-dive/hvac/l1-4-pump-fan-curve.md)・[L2-3](../../book/deep-dive/hvac/l2-3-affinity-power.md)・[L3-2](../../book/deep-dive/hvac/l3-2-fluid-movers.md) | 静揚程・回転数比・台数と並べ方、静揚程の割合と回転数（相似則のずれ）、流量の割合と効率の置き方（回転数制御と絞り）、空気の密度と固定の圧力損失 |
| [dd_hvac_envelope.py](dd_hvac_envelope.py) | [L1-6](../../book/deep-dive/hvac/l1-6-wall-heat-transmission.md)・[L2-12](../../book/deep-dive/hvac/l2-12-wall-finite-difference.md)・[L2-13](../../book/deep-dive/hvac/l2-13-convection-radiation.md) | 断熱の厚さと位置、周期とセルの数（解析解と RC 近似の減衰率・遅れ）、表面と室温の差・放射率（線形化の誤差）、構造と内表面の熱伝達の置き方 |
| [dd_hvac_refcycle.py](dd_hvac_refcycle.py) | [L1-5](../../book/deep-dive/hvac/l1-5-refrigeration-cycle.md)・[L2-8](../../book/deep-dive/hvac/l2-8-cycle-losses.md)・[L3-4](../../book/deep-dive/hvac/l3-4-r134a-media.md) | 蒸発温度・凝縮温度・圧縮機効率・過熱度・過冷却度（omc の表から選ぶ）。冷房と暖房の COP とカルノー COP、損失の内訳、MSL の `isentropicEnthalpy` の誤差 |
| [dd_hvac_vent.py](dd_hvac_vent.py) | [L2-15](../../book/deep-dive/hvac/l2-15-ventilation-co2.md)・[L2-16](../../book/deep-dive/hvac/l2-16-multizone.md) | 換気回数・人数・容積（CO2 と換気の熱損失）、50 Pa の換気回数・漏れの指数・温度差・高さ（煙突効果）、2 室をつなぐ壁の熱コンダクタンス |
| [dd_hvac_solar.py](dd_hvac_solar.py) | [L1-7](../../book/deep-dive/hvac/l1-7-solar-position.md)・[L1-8](../../book/deep-dive/hvac/l1-8-weather-data.md)・[L2-14](../../book/deep-dive/hvac/l2-14-window-solar-gain.md) | 緯度・日付・面の傾きと方位（南 0・西 +90）、ガラスへの入射角、庇の出・高さと時刻 |
| [dd_hvac_heatpump.py](dd_hvac_heatpump.py) | [L2-9](../../book/deep-dive/hvac/l2-9-heat-pump-part-load.md)・[L2-10](../../book/deep-dive/hvac/l2-10-seasonal-performance.md) | 外気温・送水温度・η・蒸発器の温度差（能力と COP）、インバータの回転数比・補機・発停の周期と時定数、合成の気候・容量・部分負荷の損失 Cd・霜取り（季節の COP と補助熱源）。冷媒の状態は omc の表（読むだけ） |
| [dd_hvac_network.py](dd_hvac_network.py) | [L2-4](../../book/deep-dive/hvac/l2-4-pipe-network.md)・[L2-5](../../book/deep-dive/hvac/l2-5-control-valve.md)・[L3-3](../../book/deep-dive/hvac/l3-3-network-pressure.md) | 水の供給のしかたと枝 1 の弁の開度、弁の特性・弁権限・コイルの熱容量流量の比、閉じた輪の取り方・補正の倍率・弦の管の初期流量（Hardy Cross の反復の回数） |
| [dd_hvac_nominal.py](dd_hvac_nominal.py) | [L2-6](../../book/deep-dive/hvac/l2-6-nominal-values.md)・[L2-7](../../book/deep-dive/hvac/l2-7-flow-regularization.md) | 公称の流量・差圧・正則化の幅・差圧、ニュートン法の初期値と幅、属性 `nominal` と設定（omc の記録を読む） |
| [dd_hvac_storage.py](dd_hvac_storage.py) | [L2-11](../../book/deep-dive/hvac/l2-11-stratified-storage.md)・[L3-5](../../book/deep-dive/hvac/l3-5-storage-components.md) | 層の数・打ち切る温度（取り出せる量と数値拡散）、流量・時間・物理（層の温度）、陽 Euler の Courant 数、逆転の差（熱コンダクタンス） |
| [dd_hvac_loads.py](dd_hvac_loads.py) | [L1-9](../../book/deep-dive/hvac/l1-9-heat-load.md)・[L2-17](../../book/deep-dive/hvac/l2-17-peak-load-sizing.md) | 窓の方位・外気の最高温度・人数・照明と機器・換気・天気・設定温度、室の熱容量と放射の割合、暖房の設計外気温・予熱の時間・2 室の組み合わせ |
| [dd_hvac_comfort.py](dd_hvac_comfort.py) | [L2-18](../../book/deep-dive/hvac/l2-18-thermal-comfort.md)・[L3-12](../../book/deep-dive/hvac/l3-12-domestic-codes.md) | 窓からの距離・窓の種類と幅・空気温度・外気温（作用温度）、体の対流熱伝達率・風速（重み）、換気回数・面を温める割合（暖房の出し方）。PMV・PPD は扱わない |
| [dd_hvac_tmyvav.py](dd_hvac_tmyvav.py) | [L3-6](../../book/deep-dive/hvac/l3-6-weather-reader.md)・[L3-7](../../book/deep-dive/hvac/l3-7-ahu-vav-assembly.md) | 日・緯度・経度（太陽時と高度の差）、日射を読む時刻のずらし（線形補間）、乾球温度・露点・雲量（空の温度）、ファンの回転数・ダンパーの開度と差圧、枝 2 の開度と保つ節点の圧力（速度一定と圧力一定の枝の流量・水力の動力） |
| [dd_hvac_renewables.py](dd_hvac_renewables.py) | [L3-10](../../book/deep-dive/hvac/l3-10-ground-solar-thermal.md)・[L3-11](../../book/deep-dive/hvac/l3-11-terminals-pv-battery.md) | 熱伝導率・ボーリングの本数と間隔・時間（地中の壁温）、太陽の位置・入口温度・流量・区間の数・止まった水の取得（集熱器）、供給温度・流量・要素の数（放熱器）、傾き・方位・日・緯度（PV）、電池の電力・時間・容量・1 日の収支 |
| [dd_hvac_plant.py](dd_hvac_plant.py) | [L3-8](../../book/deep-dive/hvac/l3-8-plant-assembly.md)・[L3-9](../../book/deep-dive/hvac/l3-9-chiller-cooling-tower.md) | チラーの負荷・冷却水温・冷水の出口温度（COP）、湿球温度・入口水温・ファンの信号・水流量（冷却塔の 3 つの式）、氷槽のモード・SOC・温度・流量、塔の出口設定・冷水流量（1 日の電力）、台数制御の負荷・冷却水温・ポンプの扱い |
| [_dd_hvac.py](_dd_hvac.py) | （部品） | 上の 16 本が共有する、呼び出しの束ね・表の行・SVG・CSV の照合（`compare_*`）。`_dd_solver.py` の表示の道具を使う |

空調・熱の掘り下げ資料の 16 の持ち分は、すべてノートがある（S247 で気象ファイルと空調機・熱源プラント・地中熱と電気の 3 本が揃った）。熱的快適のノートに PMV・PPD は無い（`comfort.py` に式が無い。有料の規格を読んでいない）。換気のノートに風による圧力は無い（`vent.py` に関数が無い）。壁のノートに時定数を返す関数は無いので、単位面積の熱容量と、周期ごとの減衰率・遅れで見せる。

## Modelica 言語と道具の掘り下げ資料のノート（`dd_language_*.py`、S249）

[Modelica 言語と道具の掘り下げ資料](../../book/deep-dive/language/index.md)の実験を、値を動かして確かめるノート。名前は `dd_language_<持ち分>.py`。型は上のノートと同じ（冒頭の 3 行、スライド 4 枚、解説、対話、ページの記録との照合）だが、**omc のセルを持つ**点が hvac のノートと違う。モデルは `src/Modelica/language-experiments/<持ち分>/`、計算の部品は `src/Python/language/`（標準ライブラリだけ）、記録は `data/language-<持ち分>/`。

共有の部品 `_dd_language.py`（marimo を import しない）が、omc を動かす `run_language_model`、記録を読む `read_rows`・`read_json`、照合の `compare`・`at_most`・`require` を持つ。壊したモデルは、診断を返り値に入れて返す（例外にしない）。CI の `openmodelica` ジョブは `MODELICALEARNING_STRICT_OMC=1 sh scripts/marimo_check.sh` で、`dd_*.py` のうち omc のセルを持つこのノートも動かす。そこでは記録でなく、厳密に決まる量（式と変数の数、定常の直線、N 個の式の厳密解、連続の解析解との誤差の記録）と、Tolerance の 1000 倍の許容で照合する。診断の文面は版で違うので CI では見ず、`LANG-DIAG|...` の行でログに出す。使い方の手順は [掘り下げ資料の README](../../book/deep-dive/README.md) の「Modelica 言語と道具の資料に特有の決まり」にある。

| ファイル | 対応ページ | 動かすもの |
| --- | --- | --- |
| [dd_language_arrays.py](dd_language_arrays.py) | [L1-1](../../book/deep-dive/language/l1-1-arrays-for.md)・[L2-2](../../book/deep-dive/language/l2-2-functions.md) | セルの数 N（断面の図と式の数）、時刻、壊したモデルの選択（診断の文）、omc のボタン（検査と実行）。L2-2 の分は、層の数と時間（壁のコンダクタンスと時定数）、関数を微分させる 6 つの形の表、関数の診断の選択 |
| [dd_language_diag.py](dd_language_diag.py) | [L1-5](../../book/deep-dive/language/l1-5-read-diagnostics.md)・[L2-8](../../book/deep-dive/language/l2-8-singular-systems.md)・[L2-9](../../book/deep-dive/language/l2-9-init-failures.md)・[L3-2](../../book/deep-dive/language/l3-2-diag-flags.md) | モデルの選択（診断を段ごとに読む）、2 室のモデルの式と未知数の対応表（最大マッチング）、初期化の例と旗つきの実行の記録、omc のボタン（24 のモデルの検査と実行。初期化の 5 つは診断が出ない形だけ値を照合し、1.27.2 で未実行） |
| [dd_language_names.py](dd_language_names.py) | [L2-3](../../book/deep-dive/language/l2-3-name-lookup.md)・[L2-4](../../book/deep-dive/language/l2-4-inner-outer.md)・[L2-6](../../book/deep-dive/language/l2-6-media-structure.md) | 壊したモデルの選択（診断の文）、時刻（部屋の温度。厳密解）、omc のボタン（名前の探索・inner と outer・置換のモデルを点つきの名前で実行）。S257 |
| [dd_language_events.py](dd_language_events.py) | [L1-3](../../book/deep-dive/language/l1-3-discrete-events.md)・[L2-7](../../book/deep-dive/language/l2-7-smooth-noevent.md)・[L3-1](../../book/deep-dive/language/l3-1-state-machines.md)・[L3-8](../../book/deep-dive/language/l3-8-blocks-complex.md) | 帯の選択（入切の時刻・周期・デューティ）、滑らかな段の幅の選択（尖った切り替えとの差）、状態機械の時計の周期の選択（入切の遅れ）、MSL の部品の帯の幅・出力の上限・周波数の選択と `pre_y_start` のスイッチ（閉じた式と記録）、omc のボタン（events のモデルの検査と実行。状態だけを必ず読む。`StateGraph`・17 章の状態機械・壊した例は起きたことを LANG-DIAG に出すだけ。L3-8 の `events/blocks/` は室温・積算時間・Complex の値・壊した 3 本だけを必ず読み、STRICT の omc の実行は 10 回足す。S286） |
| [dd_language_units.py](dd_language_units.py) | [L1-4](../../book/deep-dive/language/l1-4-annotations.md)・[L2-5](../../book/deep-dive/language/l2-5-units-displayunit.md) | 設定温度の選択（K で書いた値と、22 を K と読んだ罠の室温）、`-override` の Q の選択（厳密解）、omc のボタン（annot のモデルの検査と実行。状態 T だけを必ず読む。列・`-override`・`experiment` の既定・単位の警告は起きたことを LANG-DIAG に出すだけ）。S266 |
| [dd_language_analysis.py](dd_language_analysis.py) | [L1-6](../../book/deep-dive/language/l1-6-linearize.md)・[L2-10](../../book/deep-dive/language/l2-10-poles-tf.md)・[L2-12](../../book/deep-dive/language/l2-12-compare-results.md) | 手計算の行列と omc の線形化の表（状態の並びの取り違えを含む）、P の Kp の選択（極と時定数）、PI の Kp の選択（極とステップ応答の図）、omc のボタン（analysis のモデルを検査・実行し、同じ呼び出しで `linearize`。必ず読むのは式と変数の数・状態の時間応答・放射の部屋の T と、1.27.2 と手元で同じだった `linearize` の量（状態・入力・出力の数と名前の並び、手計算の行列との相対差、記号の線形化、放射の部屋の A・B）。行列の最後の桁・結果の行数は LANG-DIAG に出すだけ）、L2-12 の節（`ThermoWhen` の 3 つの結果の記録の照合と、許容・補間・比べる量を選ぶ表。omc は呼ばない）。S275・S283 |
| [dd_language_data.py](dd_language_data.py) | [L1-7](../../book/deep-dive/language/l1-7-result-files.md)・[L2-11](../../book/deep-dive/language/l2-11-time-tables.md) | `.mat` の変数の選択（標準ライブラリだけの読み手が返す `dataInfo` と値）、表の読み方の選択（記録）、外挿と終わりの時刻の選択（厳密解）、omc のボタン（data のモデルの実行。必ず読むのは T の厳密解との最大誤差と、csv の式・変数の数だけ。mat の中身・滑らか・周期・壊した表の診断は起きたことを LANG-DIAG に出すだけ。STRICT の omc の実行は 12 回）。S280 |
| [dd_language_tools.py](dd_language_tools.py) | [L3-5](../../book/deep-dive/language/l3-5-library-conventions.md)・[L3-7](../../book/deep-dive/language/l3-7-omedit.md)・[L2-13](../../book/deep-dive/language/l2-13-performance.md) | 読むだけのページ（L2-13 は手元で測った記録を読むページ）のノート。omc のセルも `_dd_language.py` も使わない（`# no-mo:`）。名前の種類と名前の選択（1 文字目の約束）、`package.order` の形の選択（仕様 13.4.1 の扱い）、変換の規則の選択（実例の規則を 1 行のモデルに当てる文字列の書き換え）、MSL の写しを数えた記録・この教材のライブラリの表・OMEdit の手引きを数えた記録。OMEdit も omc も動かさない。S291 で L2-13 の節を足した: 壁の大きさ N を選ぶと段ごとの時間の棒と表、N = 200 の設定を選ぶと同じ表、段を選ぶと 3 回の値・中央値・開き。時間は `data/language-performance/runs.csv` の記録を読み、測り直さない（試験は段の和 ≦ 全体など、版に依らない関係だけ）。S282 |
| [_dd_language.py](_dd_language.py) | （部品） | 上の 7 本（`dd_language_tools.py` を除く）と、これから足す持ち分のノートが共有する、omc の実行（method と実験の注釈を必ず渡す）、記録の読み出しと照合、STRICT の照合の関数 |

## 開き方

```bash
mise run marimo:check                       # 依存を .venv-marimo に入れ、検査して、各ノートブックを実行する
.venv-marimo/bin/marimo edit src/marimo/ch09_pipe_flow.py   # 編集しながら開く
.venv-marimo/bin/marimo run src/marimo/ch09_pipe_flow.py    # アプリとして開く（コードは隠れる）
```

- スライドとして見るには、`marimo edit` の右下のプレビューで Layout を Slides にする。スライドの順はセルの順で、ノートブックの上から「スライド 1〜6」のセルが並ぶ。スライドにしないセル（対話・`omc`）は、右のサイドバーで Skip にする。marimo はその設定を `layouts/` に保存する（このリポジトリには置いていない）。
- 手元だけで開くには `--headless --host 127.0.0.1 -p <空いているポート> --no-token` を付ける（`marimo run` の `--host` の既定は 127.0.0.1。S101 に 05・08・09・10・12・16・21・25・29・35 章で `marimo run`、09 章で `marimo edit` が動くことを確かめた）。`marimo edit` / `marimo run` は notebook の隣に `__marimo__/session/*.json` を作る（`.gitignore` 済み）。
- 静的な HTML への書き出しは `marimo export html src/marimo/chNN_*.py -o out.html`（コードを消すなら `--no-include-code`）。この教材はコミットしない。書き出した HTML は `cdn.jsdelivr.net` からスクリプトを読むので、オフラインでは開けない（S101、下の節）。
- `python src/marimo/ch09_pipe_flow.py` はスクリプトとして全セルを 1 回実行する（CI がこれを使う）。UI の値は既定値で、ボタンは押されない。
- ブラウザで開いて部品を動かす確認は、手元だけ（CI では回さない。S153）。`.venv-browser`（`mise run browser:test` と同じ作り）と `.venv-marimo` が要り、`.venv-browser/bin/python scripts/marimo_browser_check.py [ノート ...] [--shots DIR]` で、既定は `dd_*.py` の 50 本（約 50 分。S241・S244 の 13 本は 1 本あたり 1〜2 分。S249 の言語のノートは omc のボタンを押さない限り数秒）。章のノートは `src/marimo/ch*.py --skip-label omc`（36 本、約 15 分。omc を動かすボタンは押さない。S154）。ページから部品を列挙して 1 つずつ動かし、出力が変わるか・既定に戻すと元に戻るか・ボタンの所要時間・図が空でないか・セルの例外を見る。

## 1 本の型

上から次の順。以後の章もなぞる。

1. 題と学習目標（本文と同じ目標、本文への相対リンク）
2. スライド 6 枚前後（1 セル 1 枚、1 枚 1 メッセージ。数値は図のモジュールの値を埋め込む）
3. 解説（本文・図解 HTML・図のモジュールへのリンクと、手を動かす所だけ。本文の要約は書かない）
4. 図（`data/<topic>/*.svg` と `book/figures/explainers/chNN-<slug>.html`（`_common.explainer_html` が Excalidraw の SVG を data: URI にして iframe へ）を読んで表示する。作り直さない。図解のソースは `.src.html`、Excalidraw は `.excalidraw` と `-diagram.svg`、S054）
5. 対話（スライダー 1〜2 個。`common.rebuild(fig, 定数=値)` で図のモジュールの `build` を一時フォルダへ呼び直す）
6. `.mo` の実行（記録済みの値の表、ボタン、ボタンを押したときだけ `omc`）
7. 演習へのリンク

## `.mo` の実行の約束

- 実行できるモデルが無い章（14 章の ClaRa は CI に入っていない）は、ファイルの先頭近くに `# no-mo: 理由` の行を置き、ボタンも omc も置かずに「この章に実行できるモデルは無い」と理由を書く。試験がこの形を見る（S055）。

- `mo.ui.run_button` を押したときだけ `omc` を動かす（モデルの実行）。開いただけ・スクリプト実行・CI の `marimo` ジョブでは動かさない。例外は `# no-mo:` の 02・19 章で、開いたときに `omc --version` を 1 回呼んで版を表示する（読むだけで、モデルは動かさない）。
- `omc` が PATH に無いときは「未実行」と表示し、記録済みの値（出どころつき）だけを見せる。成功を装わない。
- 作業ディレクトリは一時フォルダで、リポジトリに生成物を残さない（`_common.run_modelica`）。
- 環境変数 `MODELICALEARNING_STRICT_OMC=1` のときだけ、ボタンなしで `omc` を動かし、値が合わなければ例外にする。CI の `openmodelica` ジョブの最後の step がこれを使う。
- 「手元で実行した」結果は、教材の数値の根拠にしない。根拠は本文の記録と CI。

## 検査

| 場所 | 内容 |
| --- | --- |
| `tests/test_marimo_notebooks.py`（core、marimo を import しない） | 構文、`marimo.App(` と `app.run()`、参照するパスの実在、外部 URL なし、`/home/` なし、組み直した章に対応するノートブックがある、図解 HTML に `.src.html` があり `.excalidraw` に JSON と SVG がある |
| `tests/test_marimo_dd_solver.py`（core、marimo を import しない） | `dd_solver_*.py` の静的な検査と、`_dd_solver.py` の計算の CSV との照合（S150） |
| `tests/test_marimo_dd_solver_extra.py`（core、marimo を import しない） | S166 の `dd_solver_{init,clock,beyond_ode,dense_output,stiff_methods,scale}.py` の部品 `_dd_solver_extra.py` を、既定の値・ページの格子の値・スライダーと選択肢の全域で計算し、CSV と照合する。静的な検査は上の試験が同じ型で見る |
| `tests/test_marimo_dd_optimization.py`（core、marimo を import しない） | `dd_optimization_*.py` の静的な検査と、`_dd_optimization.py` の計算の CSV との照合。乱数の版依存は性質だけ（S151） |
| `tests/test_marimo_dd_optimization_extra.py`（core、marimo を import しない） | S167 の 7 本の部品 `_dd_optimization_extra.py` を既定の値で計算し、`data/optimization-extra-a/`・`-extra-b/` の CSV と照合する |
| `tests/test_marimo_dd_hvac.py`（core、marimo を import しない） | `dd_hvac_*.py` の静的な検査と、`_dd_hvac.py` の `compare_*` がページの CSV の全部の値（41 の関数、件数も固定。S244 は主張の試験も足した）と一致すること（S241） |
| `tests/test_marimo_dd_language.py`（core、marimo も omc も使わない） | `dd_language_*.py` の静的な検査と、`_dd_language.py` の記録の照合（40 件）。CI の omc の照合（`arrays_live_all`）を、代役の結果（N 個の式の厳密解から作った表）で動かし、ずれると量・記録・今・許容を並べて落ちること、method とモデルの実験の注釈を実行に渡すこと、壊したモデルが例外でなく結果として返ることを見る（S249） |
| `tests/test_marimo_prose_numbers.py`（core、標準ライブラリだけ） | 85 本のノートと部品の文に直に書いた数字（有効数字 3 桁以上・指数・単位つき）が、ノートが挙げたページ・`data/` の CSV・コードの定数・試験の ALLOW の表（数字 → 根拠の計算）のどれかにあること。ページが消した古い言い方がノートに戻らないこと（STALE の表）。理由の文は機械では守れない（S183） |
| `tests/test_entry_docs_counts.py`（core） | 入口の文書（この README を含む）に書いたノートの本数が、`ls` で数えた本数と合う（S171） |
| CI の `marimo` ジョブ | `marimo check src/marimo/ch*.py src/marimo/dd_*.py`、各ノートブックをスクリプトとして実行（omc なし） |
| CI の `openmodelica` ジョブの最後の step | 上と同じ `scripts/marimo_check.sh` を `MODELICALEARNING_STRICT_OMC=1` で動かし、omc のセルを実行する |

## marimo について確かめたこと（確認日 2026-12-02）

- 版は 0.26.0、ライセンス Apache-2.0、Python 3.11 以上: https://pypi.org/pypi/marimo/json
- スクリプトとして `python notebook.py` で動き、`marimo check notebook.py` で検査できる: https://docs.marimo.io/guides/scripts/
- `marimo run` はアプリ表示、スライドは `marimo edit` のアプリのプレビューの Layout で選ぶ（セルの順がスライドの順。固定の 1280×720）: https://docs.marimo.io/guides/apps/
- `mo.ui.run_button` の値は、押されるまで False: https://docs.marimo.io/api/inputs/run_button/
- `marimo check` の終了コードは文書に無く、手元（0.26.0）では、整ったノートブックで 0、`_common.py` のようなノートブックでないファイルを渡すと 1 だった。ディレクトリを渡すと `_common.py` で落ちるので、`ch*.py` を渡す。
- スライドのレイアウトの JSON（`layouts/*.slides.json` のセルごとの型）の書式は文書に無い【未確認】。手書きせず、marimo の UI に保存させる。

## S101 で描画して確かめたこと（確認日 2026-12-03）

- `marimo export html` で 36 本すべてが書き出せ、Chromium（幅 1280、Playwright）で開くと例外・トレースバック・壊れた画像は無かった。`marimo.ui` の見た目は既定のライトのまま、OS のダークに追従しない（05 章をダークの設定で開いても背景は白）。
- 書き出した HTML は `https://cdn.jsdelivr.net/npm/@marimo-team/frontend@0.26.0/...` を 251 件読む（1 ファイルあたり。他のホストへの要求は無し）。ネットワークが無いと開けない。`marimo export html-wasm` は自己完結の対話 HTML だと公式文書にある: https://docs.marimo.io/guides/exporting/（`export html` の CDN 利用は文書から読み取れず、ネットワーク要求を数えて確かめた）。
- 書き出しや `marimo run` で開いただけでは `omc` は動かない。動いたのは 02・19 章の `omc --version` だけで、ボタンを押したときだけ（05・08・09・10 章）モデルの実行が 1〜2 回動く。
- `mo.md` に複数行の値を f-string で埋めるときは、字下げに頼らず行を `"\n".join` で組む（marimo が cleandoc を掛けるので、埋めた行だけ字下げが残り、見出しが生の `###` で出る・箇条書きが入れ子になる）。`tests/marimo_strict.py` の `MarkdownIndentTest` がこれを見る。
