# L1-7 結果ファイルの読み方と作図（csv と MATv4 の .mat を標準ライブラリだけで読む）

- 段: L1（もう少し詳しく）
- 前提: [03 文法と方程式](../../chapters/03-language.md)の「実行」の節（`03-language.md:125`。omc でモデルを動かす手順）、[L1-3](l1-3-discrete-events.md)のサーモスタット
- 読む時間: 約 40 分
- ここで分かること:
  - omc の結果の 2 つの形（csv と、既定の `.mat`）で、同じ 1 回の計算が同じ数字になること。列の集まりは違うこと
  - MATv4 の 6 つの行列の読み方（転置、`dataInfo` の表・番号・符号）と、標準ライブラリだけの読み手
  - 事象で同じ時刻の行が 2 つ並ぶことと、`variableFilter` で列を絞るとパラメータが残ること

## 題材: 2 つの結果ファイル

`simulate` の `outputFormat` は、既定が `"mat"` で、`"csv"` も選べます。`variableFilter` は、名前全体に当たる正規表現で、結果に残す変数を決めます [1217]。題材の `ResultRoom` は L1-3 と同じ室（熱容量 200000 J/K、壁 50 W/K、外気 0 度、ヒーター 500 W）で、パラメータ `tau = C / G`・別名 `Tcopy = T`・符号の逆の別名 `Tneg = -T`・熱損失 `Qloss` を足した 1 状態のモデルです。厳密解は `T = 10 (1 - exp(-t / 4000))` で、20000 s を 1000 s ごと 20 区間で動かしました。

## csv は、変数の列だけ

`ResultRoom` の csv（3133 バイト）は、先頭行が列名で、手元の omc では 22 行 8 列です（CI の 1.27.2 は 6 列。下の表）。列は `T`・`der(T)`・`Qloss`・別名 2 つとその微分で、**パラメータ（`C`・`G`・`Q`・`tau` など）は入りません**。行は 21 時刻（0〜20000 s）に、終わりの時刻 20000 s がもう 1 行です。

## mat は、6 つの行列

`.mat` は MATLAB level 4 の形式で、手引きは `Aclass`・`name`・`description`・`dataInfo`・`data_1`・`data_2` の順に並ぶと書きます。`Aclass` の 4 行目が `binTrans` のとき、変数ごとの行列は転置して書かれます [1267]。手元の `ResultRoom.mat`（2063 バイト）で観察した大きさは次のとおりです。

| 行列 | 型 | 行 × 列 | 中身 |
| --- | --- | --- | --- |
| `Aclass` | 文字 | 4 × 11 | `Atrajectory`・`1.1`・空・`binTrans` |
| `name` | 文字 | 11 × 14 | 1 列が 1 変数の名前（NUL で詰める） |
| `description` | 文字 | 47 × 14 | 1 列が 1 変数の説明 |
| `dataInfo` | int32 | 4 × 14 | 1 列が 1 変数の（表, 番号, 補間, 外挿） |
| `data_1` | double | 7 × 2 | パラメータ。1 行が 1 変数、列は開始と終了の時刻の値 |
| `data_2` | double | 4 × 22 | 時系列。1 行が 1 変数、先頭の行が時刻 |

手元の `name` には 14 の名前があります。時刻、`T`・`der(T)`・`Qloss`、パラメータ 6 つ、別名と別名の微分 4 つです。`dataInfo` の最初の数が 0 なら時刻、1 なら `data_1`、2 なら `data_2` の行で、2 つ目の数がその行の番号（1 から）です。**負の番号はその行の符号を反転した別名**です [1267]。

| 変数 | 表 | 番号 |
| --- | --- | --- |
| `time` | 0 | 1 |
| `T`・`Tcopy` | 2 | 2 |
| `Tneg` | 2 | -2 |
| `der(T)` | 2 | 3 |
| `der(Tneg)` | 2 | -3 |
| `Qloss` | 2 | 4 |
| `C`・`G`・`Gcopy`・`Q`・`Tout`・`tau` | 1 | 2〜7 |

`Gcopy`（値が `G` と同じパラメータ）は、`G` と同じ行ではなく、自分の行を持ちました。手引きは `dataInfo` の 3 つ目が 0 で線形補間、4 つ目が -1 で範囲の外は未定義と書きます。手元の 1 例では、-1 は `time` だけで、ほかの 4 つ目は 0（最初と最後の値を保つ）でした。

## 標準ライブラリだけの読み手

[`data_io.py`](../../../src/Python/language/data_io.py) の読み手は `struct` だけを使います。1 つの行列は 5 つの int32 の頭（型・行・列・虚部の有無・名前の長さ）、名前、数の列で、数は列優先に並びます。

```python
m = read_matv4(path)                 # 行列の名前 -> 行・列・数の列
names = strings(m['name'])           # 1 列が 1 つの名前
for name, (table, index, *_) in zip(names, columns(m['dataInfo'])):
    sign = -1.0 if index < 0 else 1.0
    row = abs(index) - 1             # 表 2 は data_2 の行、表 1 は data_1 の行（先頭の列）
```

読めるのは、手元で観察した形（little endian、`binTrans`）だけで、ほかは `ValueError` にして、推測で読みません。

## csv と mat は同じ数字

`ResultRoom` の csv の 8 列 22 行を、mat から読んだ値と比べると、最大差は 5.7e-14（`Qloss` の列）でした。csv は 16 桁で書くので、差は倍精度の丸めの範囲です。mat だけにある 6 列はパラメータです。サーモスタット `ThermoWhen`（L1-3）は 232 行で、csv は 15495 バイト・6 列、mat は 12539 バイト・12 列、最大差は 3.6e-12（時刻の列）でした。`ResultRoom` の mat から読んだ `T` は厳密解と全部の行で最大誤差 4.8e-9 でした。`ThermoWhen` の室温は L1-3 の厳密な折れ線の解と全部の行で最大誤差 2.1e-8 で合い、その本文の値と同じです。大きさはこの 2 例では mat が csv の 0.66 倍と 0.81 倍でした。

## 版で違った所（手元と CI の 1.27.2）

CI の 1.27.2 は、この 2 つの結果を run 52545461330 のログに出しました。形は同じで、別名の微分の列だけが違いました。

| 項目 | 手元（1.28.0-dev.beta.2） | CI（1.27.2） |
| --- | --- | --- |
| `ResultRoom` の csv の列 | 8（`der(Tcopy)`・`der(Tneg)` あり） | 6（別名の微分なし） |
| `ResultRoom` の mat | 2063 バイト・14 変数 | 1903 バイト・12 変数 |
| `ThermoWhen` の mat | 12539 バイト・12 変数 | 12575 バイト・12 変数 |
| 行数（`ResultRoom`・`ThermoWhen`） | 22・232 | 同じ |
| 同じ時刻が 2 行ある時刻 | 1・16 | 同じ |
| `Tneg` の `dataInfo` | 表 2・番号 -2 | 同じ |
| csv と mat の最大の相対差 | （上の絶対差） | 2.2e-16・3.6e-16 |

別名の微分の列が結果に出るかは、版で違いました。理由は【未確認】です。列の数やファイルの大きさを「いつもこう」と書いたり、照合に使ったりしません。事象の時刻の行の書き方も版で違いました。1.27.2 は表の節点の事象の行を、節点の約 1e-10 s 後に 2 行書きます（run 52555870175。[L2-11](l2-11-time-tables.md)）。

## 事象の行、列の絞り込み、作図

サーモスタットの 232 行は 1000 s ごとの 201 行に、事象の行が足されたものです。同じ時刻が 2 行並ぶ時刻は 16 あります。入切の 7 回に 2 つずつ（2 つ目の組は約 2e-10 s 後）、最初の事象に 1 つ、終わりの時刻に 1 つです。入切の 1 つ目の組では、1 行目が事象の直前、2 行目が直後の値でした。**同じ時刻の 2 行で `heater` の値が違う組は 7 つ**で、入切の回数と同じでした。事象の無い `ResultRoom` も終わりの時刻 20000 s が 2 行で、csv も mat も 22 行です（手元の 1 例）。区間数 20 なのに 22 行なので、行を等間隔の格子と読むと、最後の 2 行で誤ります。時刻を鍵に 1 行を引いても、どちらの行かが決まりません。

`variableFilter = "T|Qloss"` で、csv は `time`・`T`・`Qloss` の 3 列になりました。mat は同じ 3 列に、**パラメータ 6 つが残り**ました（9 列）。別名 `Tcopy` は消えました。

![サーモスタットの室温（mat の全部の行）。赤い点は同じ時刻が 2 行ある行](../../../data/language-data-fig/l17_thermo.svg)

作図はこの教材の既存のやり方です。標準ライブラリだけで SVG を書く部品（`src/Python/figures/svgplot.py`）に、読み手が返した列を渡します（`svgplot.line_chart(path, [{'name': 'T', 'x': time, 'y': T}], title=..., desc=..., x_label=..., y_label=...)`）。SVG は決まった文字列になるので、`scripts/build_figures.py --check` が、描き直した結果と差が無いことを確かめます。赤い点が事象の行で、入切のたびに 2 つずつ重なります。

## よくある誤り

- 「`data_2` の列が 1 変数」: `binTrans` では `name`・`dataInfo` は 1 列が 1 変数、`data_2` は 1 行が 1 変数です。大きさ（`name` が 11 × 14）を見て、行と列を取り違えません。
- 「別名は同じ値」: `Tneg` は `T` の符号を反転した別名で、`dataInfo` の番号が負です。符号を落とすと、値が正負で逆になります。
- 「csv にパラメータがある」: csv にはありません。`C` を読みたいときは、mat か、モデルでパラメータを変数に出します。
- 「行数は区間数 + 1」: 終わりの時刻の行が 2 回あり（`ResultRoom` は区間数 20 で 22 行）、事象の行も足されるので、サーモスタットは 232 行でした。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/data/ResultRoom.mo`](../../../src/Modelica/language-experiments/data/ResultRoom.mo) と [`events/ThermoWhen.mo`](../../../src/Modelica/language-experiments/events/ThermoWhen.mo)、記録は [`data/language-data/`](../../../data/language-data/files.csv)（手元の omc 1.28.0-dev.beta.2、method は `dassl`、許容 1e-10）です。小さい `.mat` を 2 つコミットしました（`ResultRoom.mat` 2063 バイト、`ThermoWhen.mat` 12539 バイト）。1.27.2 については、run 52545461330 のログに出た行だけを読みました（上の表）。ほかは【未確認】です。ノートは `src/marimo/dd_language_data.py` にあります。

```bash
python3 src/Modelica/language-experiments/data/refresh_language_data.py
.venv/bin/python -m unittest tests.test_language_data
```

1 本目は手元の omc で記録を書き直し、2 本目は記録と本文の数字を照合します（omc は動かしません）。

## もっと深く

- 結果の比べ方（参照結果と許容差、時間軸の違う 2 つの結果）: [L2-12](l2-12-compare-results.md)
- サーモスタットの事象: [L1-3](l1-3-discrete-events.md)。事象でソルバーが止まる仕組み: [ソルバー L1-7](../solvers/l1-7-dae-events.md)
- 表を入力にする: [L2-11](l2-11-time-tables.md)
- 確かめる問い: [exercises/data.md](exercises/data.md)

## 出典

- 確認日: 2026-12-30。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は CI の run 52545461330（`data/language-ci-1272/diag_run52545461330.csv`）と 52555870175 のログの行だけ。
- [1267] [OpenModelica User's Guide v1.27.2: Technical Details](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/technical_details.html)（確認日 2026-12-29。「The MATv4 Result File Format」の節を全部読んだ。`Aclass`・`name`・`description`・`dataInfo`・`data_1`・`data_2`、`binTrans` で転置されること、負の番号が符号を反転した別名であることを確かめた）。
- [1217] [OpenModelica 利用者の手引き 1.27: Scripting API](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/scripting_api.html)（確認日 2026-12-29。`simulate` の `outputFormat`（既定 `"mat"`）と `variableFilter`（名前全体に当たる正規表現）の項を読んだ。台帳の既存の項目に、この 2 つの引数の項を足して読んだ）。
- 【未確認】手引きの `data_2` の説明（1 行が 1 変数）と `binTrans`（「全部の行列を転置する」）の関係。手元の 1 例では `data_2` は 1 行が 1 変数だった。`binNormal` の形（読んでいない）。`dataInfo` の 3・4 つ目が 0 以外になる場合。1.27.2 の `.mat` の `description` の中身とファイルの先頭の並び（ログは変数の数・大きさ・`dataInfo` の行まで）。
