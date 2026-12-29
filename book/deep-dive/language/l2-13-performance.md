# L2-13 性能の測り方（翻訳・コンパイル・実行の時間を分けて測る）

- 段: L2（規則と、壊れ方・直し方）
- 前提: [L1-7](l1-7-result-files.md)（結果ファイルの行の数と大きさ）、[L2-1](l2-1-array-rules.md)（配列の壁と `for`）、[ソルバー L1-6](../solvers/l1-6-step-control.md)（刻みの制御と許容誤差）
- 読む時間: 約 40 分
- ここで分かること:
  - `simulate` が返す 7 つの時間と、統計・CPU 時間・プロファイラ・C の旗という、手元の版で動いた測る口
  - 壁の層の数 N を 80 倍にしたとき段ごとの時間がどう伸びたか。書き方・method・許容・結果ファイルの形・C の旗で、何が変わり何が変わらなかったか
  - 時間を測る約束（3 回・中央値・負荷）と、この教材の CI が時間を照合しない理由

## 題材: 1 回の simulate が通る段

`simulate` の戻り値は、結果ファイルの名前と messages のほかに、`timeFrontend`・`timeBackend`・`timeSimCode`・`timeTemplates`・`timeCompile`・`timeSimulation`・`timeTotal` の 7 つの時間（秒）を持ちます [1217]。手引きの例（v1.27.2 の文書の小さなモデル）は、0.0028・0.00066・0.00023・0.0012・0.179・0.0116・0.195 s で、C のコンパイルが全体のほとんどです [1217]。欄に説明の文は無く、名前の並びから、読む・並べ替える・コードの下書き・C の文字列・コンパイル・実行の順と読めます（定義は【未確認】）。

題材は L2-1 の壁 `WallDirect`（層 N 個、2 時間、許容 1e-10、出力 120 区間、`dassl`）です。時間は `omc_run.run_language_model` が持ち帰る印字から `performance.parse_times` が読みます（`omc_run.py` は変えません）。手元の omc は 1.28.0-dev.beta.2 で、**1.27.2 では未実行**です。

## 測る口（手元で動いたもの）

| 口 | 渡し方 | 得たもの |
| --- | --- | --- |
| 戻り値の 7 つ | `simulate(...)` を式として印字 | 段ごとの時間 |
| `-lv=LOG_STATS` | `simflags` | 実行体の内訳（ソルバー・出力）、刻み・右辺・ヤコビアンの評価の数と時間 [310] |
| `-cpu` | `simflags` | 結果の列 `$cpuTime`。最後の値 0.0364 s は、同じ実行の LOG_STATS の total 0.0364 s と一致 [310] |
| `--profiling=blocks+html` | `setCommandLineOptions` | `run_prof.json`・`.xml`・`.html` [1350] |
| `cflags="-O0"` | `simulate` の引数 [1217] | C のコンパイルの旗 |

`run_language_model` に `cflags` の口は無く、`query_language_model` に `simulate` の文を書きました。`--profiling=all_perf` などは動かしていません。

## 壁の大きさと時間

| N | 刻み | 右辺の呼び出し | フロントエンド (ms) | バックエンド (ms) | C のコンパイル (s) | 実行 (ms) | 全体 (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | 384 | 404 | 2.86 | 6.42 | 0.633 | 13.7 | 0.667 |
| 50 | 635 | 667 | 3.95 | 18.9 | 0.668 | 13.7 | 0.724 |
| 200 | 889 | 1009 | 9.61 | 82.3 | 1.10 | 54.3 | 1.31 |
| 800 | 1038 | 1123 | 35.1 | 310 | 2.91 | 458 | 3.91 |

![段ごとの時間と層の数](../../../data/language-performance-fig/l213_stages.svg)

どの N も 3 回の中央値です。N が 80 倍で全体は 5.9 倍にとどまり、C のコンパイルが全体の 95%（N = 10）から 75%（N = 800）を占めます。N が小さいと 0.6 s 台で動かず、コンパイラを起こす固定の分があると読めます。式を並べる段は N にほぼ比例して伸び、バックエンドは 48 倍でした。式の数は N と同じです（`checkModel`）。

実行は、刻みの数 × 1 回の手間では説明しきれません。N = 10 から 800 で、刻みは 2.7 倍、右辺の呼び出しは 2.8 倍なのに、実行の時間は 33 倍でした。N = 800 の LOG_STATS では、ヤコビアンの評価は 45 回で 5.2 ms、ソルバー自身（コールバックを除く）が 384 ms で、時間の大半は右辺でもヤコビアンの評価でもなく積分法の内側にありました。理由は【未確認】です（線形代数だと決めつけません）。実行の時間は、実行体の内側の total より 10〜66 ms 長く、内訳は【未確認】です。

## 書き方・許容・method・出力・C の旗（N = 200）

| 設定 | 回数 | 刻み | 実行 (ms) | C のコンパイル (s) | 全体 (s) |
| --- | --- | --- | --- | --- | --- |
| `for`（`WallDirect`） | 3 | 889 | 58.9 | 1.19 | 1.44 |
| 配列の切り出し（`WallSlice`） | 3 | 889 | 69.8 | 1.19 | 1.42 |
| 200 本を書き下す（`WallWritten`） | 3 | 889 | 60.0 | 1.22 | 1.46 |
| 許容 1e-6（`dassl`） | 1 | 198 | 41.3 | 1.22 | 1.42 |
| `ida`・許容 1e-10 | 1 | 920 | 40.3 | 1.20 | 1.38 |
| `ida`・許容 1e-6 | 1 | 199 | 41.9 | 1.25 | 1.46 |
| 出力 6000 区間、csv | 1 | 889 | 749 | 1.18 | 2.06 |
| 出力 6000 区間、mat | 1 | 889 | 86.7 | 1.10 | 1.32 |
| 出力 120 区間、mat | 1 | 889 | 48.2 | 1.33 | 1.52 |
| `-O0` | 2 | 889 | 62.6 | 0.578 | 0.784 |
| 既定の旗 | 2 | 889 | 67.3 | 1.26 | 1.48 |

3 つの書き方は式 200・変数 200、刻み 889・右辺 1009 回で同じで、全体の時間は 3 つとも、3 回の最小から最大の範囲が重なります。最初に測った `for` の 1.31 s は別の時間帯で、C のコンパイルが 1 割短い（1.10 s）ので、時間帯をまたいで並べると書き方の差に見えます。上の `for` は、3 つを測った時間帯に測り直した値です。

許容を 1e-10 から 1e-6 に緩めると、刻みは 889 から 198 に減りました（`ida` も 920 から 199）。`dassl` と `ida` は同じ許容で刻みがほぼ同じで、時間は 1 回ずつなので順位を付けません。出力は、区間を 120 から 6000 にしても刻みは 889 のままで、csv の実行は 749 ms、mat は 86.7 ms でした。6000 区間の csv は実行体の total 707 ms のうちソルバーが 43 ms で、残りは出力です。結果は csv が 50 MB、mat が 19 MB でした。`-O0` は C のコンパイルを 1.26 s から 0.578 s に縮め、この小さな問題の実行の時間は、2 回の範囲が重なって変わりませんでした。

## プロファイラの読み方

非線形の表面の釣り合いを 1 つ持つ壁 `WallLoop`（N = 50）を `--profiling=blocks+html` で動かすと、`run_prof.json` の時間から、結果ファイルの作成が 51.3%、時間刻みが残りの 37.2%、初期化が 9.5% という内訳が引けました。式の塊は 2 つで、番号 153 は 2382 回呼ばれて 0.451 ms（6.7%）です。`.xml` が 153 を変数 `Ts` に結びつけ、非線形の方程式を解く塊と読めます。ODE だけの壁には、この塊がありません。手引きは、実行時間の 5〜25% の費用が増えると書きます [1350]。`blocks` で動かした `WallDirect`（N = 200）は 74.5 ms で、旗なしの 58.9 ms より 26% 長く、1 回なので幅は言えません。

## 時間は変わる: 測り方の約束

- **3 回測り、中央値と開きを書く。** 開きは（最大 − 最小）/ 中央値です。全体の開きは 3〜19%、フロントエンドは 28〜59% で、小さな値ほど開きが大きくなりました。差が開きより小さければ、違いとは言えません。
- **最初の 1 回を分ける。** 記録の 4 つの N で、1 回目が最も遅かったのは 1 つだけでした。この記録に、最初が遅い傾向はありません。
- **ほかの負荷を記録する。** 測る直前に、idle 70% 以上・load average 2 以下・空き 3000 MB 以上で、omc・core・node が動いていないことを見ました。記録の 34 行は全部「静か」です。満たさない間は 20 回まで 60 秒待ち、それでも満たさなければ「負荷あり」と書きます。
- **版と機械を書く。** 同じ中身の CI の 2 つの run で、ノートの step は 826 s と 1141 s 以上（打ち切り）で、比は 1.43 でした。ランナーの速さがばらつくので、CI は時間を照合せず、式の数・段の和が全体以下・許容を締めると刻みが増える、のような版に依らない関係だけを見ます。

## よくある誤り

- 「N を 4 倍にすれば時間も 4 倍」: N = 200 から 800 で、全体は 3.0 倍、実行は 8.4 倍でした。段ごとに伸び方が違います。
- 「刻みが同じなら実行の時間も同じ」: 6000 区間で刻みは 889 のまま、csv は 749 ms、mat は 86.7 ms でした。
- 「1 回測って決める」: 開きが 3〜19% あります。時間帯が違う値も並べません。

## 数値例（この教材で実行したもの）

モデルは [`WallLoop.mo`](../../../src/Modelica/language-experiments/tools/WallLoop.mo)・`WallWritten.mo`（`performance.written_wall` が書く）と、L2-1 の `WallDirect`・`WallSlice` です。記録は [`data/language-performance/`](../../../data/language-performance/runs.csv)（手元の omc 1.28.0-dev.beta.2、34 行。試し 3 回と `--help` などの短い呼び出しは含みません）。ノートは `src/marimo/dd_language_tools.py` にあり、記録を読むだけです。

```bash
python3 src/Modelica/language-experiments/tools/refresh_performance.py size
.venv/bin/python -m unittest tests.test_language_performance
```

1 本目は手元の omc で記録を足し、2 本目は記録と本文の数字を照合します（omc は動かしません）。

## もっと深く

- 刻みと許容: [ソルバー L1-6](../solvers/l1-6-step-control.md)。ヤコビアンと線形ソルバー: [ソルバー L2-5](../solvers/l2-5-implicit-newton.md)・[L2-10](../solvers/l2-10-sparse-krylov.md)
- 配列と `for`: [L1-1](l1-1-arrays-for.md)・[L2-1](l2-1-array-rules.md)。結果ファイル: [L1-7](l1-7-result-files.md)。旗: [L3-2](l3-2-diag-flags.md)
- CI で何を照合するか: [L3-6](l3-6-regression-tests.md)
- 確かめる問い: [exercises/tools.md](exercises/tools.md)

## 出典

- 確認日: 2026-12-30。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は未実行。手引きの取得は 4 回（simulationflags・scripting_api・profiler の 3 回が 200、`omcflags.html` が 404）。
- [1350] [OpenModelica 利用者の手引き 1.27: Modelica Performance Analyzer](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/profiler.html)（確認日 2026-12-30。本文を取得した。`--profiling` の値、出力の `_prof.html`・`_prof.xml`、5〜25% の費用を読んだ）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-30。`-cpu`・`-clock`・`-lv` の `LOG_STATS` の項を読んだ）。
- [1217] [OpenModelica 利用者の手引き 1.27: Scripting API](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/scripting_api.html)（確認日 2026-12-30。`simulate` の引数 `cflags` と戻り値 `SimulationResult` の 7 つの時間、手引きの例の値を読んだ。台帳の既存の項目に、この項を足して読んだ）。
- CI: run 52509959547・52511427736（同じ中身の step が 1141 s 以上と 826 s、比 1.43。`doc/sessions/S276-ci-openmodelica-timeout/解説書.md`）。`data/ci-run-numbers-2026-12/` の一覧から読んだ。
- 【未確認】7 つの時間の定義。N = 800 の実行が積分法の内側で長くなる理由。実行体の外側の 10〜66 ms の内訳。`blocks+html` の実行の時間に html の作成が入るか。`-cpu` の `$cpuTime` が 1 回の実行で LOG_STATS の total と一致する理由。`--profiling=all_perf` など。1.27.2 での値と、手引きに無い旗。
