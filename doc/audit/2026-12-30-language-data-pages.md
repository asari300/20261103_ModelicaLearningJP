# 監査: 「Modelica 言語と道具」の `data` の 3 ページ（L1-7・L2-11・L3-3）

- セッション: S290（2026-12-30）。監査役は書き手とは別（書き手の試験の合格は根拠にせず、数字を自分で計算し直し、仕様と手引きを原文で読み直し、手元の omc で組み合わせを足した）。
- 対象: `book/deep-dive/language/` の `l1-7-result-files.md`・`l2-11-time-tables.md`・`l3-3-external-functions.md`、演習 `exercises/data.md`（9 問）、モデル `src/Modelica/language-experiments/data/`（`ext/` を含む）、記録 `data/language-data/`（`ext/`、コミットした `.mat` 2 つを含む）、`src/Python/language/data_io.py`・`ext.py`、ノート `src/marimo/dd_language_data.py`、書き手の試験 3 本。
- 確認できた指摘: **6 件**（ページの誤り 1 件、ページの言いすぎ・欠け 3 件、書き手の補助関数の誤り 1 件、書き手の試験が誤りを固定していた 1 件）。
- 実行の区別: 手元の omc 1.28.0-dev.beta.2 は実行した（`omc_probes_a.py` 31 回の simulate を 1 プロセスで、`omc_probes_b.py` 3 回。ほかに記述の誤りを直す前の試し 1 回。omc のプロセスは合計 3 回）。omc 1.27.2 は手元に無く、CI の run 52545461330・52555870175 の写し（`data/language-ci-1272/`）だけを使った。仕様 3.6 の第 12 章 Functions と OpenModelica 1.27 の Technical Details は取得して読んだ（取得 2 回、200）。MSL は手元の `~/.openmodelica/libraries/` の読み取りだけ。

## 確認の範囲

| 見たもの | 方法 | 結果 |
| --- | --- | --- |
| MATv4 の読み方 | `struct` で頭の 5 つの int32・名前・列優先の数を読む読み手を別に書いた（`indep_data.py`）。保存の寸法と中身から向きを決め、書き手の `read_mat_result` と全部の値（`ResultRoom` 308 個、`ThermoWhen` 2784 個）で比べた | 全部合う（最大差 0.0）。向きは指摘 2 |
| 結果の数字 | 区間ごとの指数関数をつないだ厳密解と、別に書いた Runge-Kutta で、`ResultRoom` の `T`・`Qloss`、`ThermoWhen` の室温と入切の時刻 7 つを計算し、コミットした `.mat` の全部の行と比べた | 合う。`T` の最大誤差 4.7577e-9 と 2.1404e-8。入切は 3665.163・6437.752・8676.215・11448.804・13687.267・16459.855・18698.319 s。`Qloss = G (T - Tout)` の差は 0。ページの「1000 s」だけが合わない（指摘 1） |
| 手元の omc の取り直し | 同じ 2 つの結果を csv と mat で取り直した | 取り直した `.mat` は、コミットした 2 つとバイト単位で同じ（SHA-256）。csv は 3133・15495 バイトで記録と同じ。csv と mat の最大差 5.7e-14 と 3.6e-12、csv は最大 16 桁 |
| 表の室 | MSL の説明の文から表の評価を書き直し（説明の例 `[0,0;1,0;1,1;2,4;3,9;4,16]` の 0・1・2.5・4・23 を再現）、10 の組の全部の行で誤差・事象の数・刻み・誤差の検定の失敗を測った | 全部合う（`tables.csv` と一致）。誤差は 4.4e-9・6.0e-9・5.5e-9・1.1e-8・4.4e-9・5.6e-9・5.8e-9・1.3e-8、滑らかな補間と線形の差は `Tout` 2.0・`T` 1.2 |
| 外挿 | 補間 3 通り × 外挿 4 通りを 8 時間まで動かした | 下の表。`NoExtrapolation` は 3 つの補間とも検査が通り、18000 s で止まる |
| 壊した表 | 4 つ | 原因の文がページのとおり |
| 外部関数 | 仕様 12.9 から 12.9.7 まで全部と、MSL の `Sources.mo`・`Types.mo` を原文で読み、39 行の引用を `spec_checks.csv` に（`verify_spec_quotes.py` で全部が原文に在る）。手元の omc で 3 つの探りのモデル（`ext/`） | 下の指摘 4。引用は合う |
| 演習 | 9 問の答えを自分の数字と比べた | 全部合う。直さない |
| 1.27.2 | 写し（run 52545461330・52555870175）の行とページの表・節の値 | 合う |

外挿（手元の omc、8 時間、`Tout` と `Q`）。

| 補間 | `HoldLastPoint` | `LastTwoPoints` | `Periodic` | `NoExtrapolation` |
| --- | --- | --- | --- | --- |
| 線形 | 6 度・300 W | 24 度・1200 W | 8 度・0 W | 18000 s で停止 |
| 一定 | 6 度・300 W | **24 度・1200 W** | 8 度・0 W | 18000 s で停止 |
| 滑らか | 6 度・300 W | **45 度・1650 W** | 8 度・0 W | 18000 s で停止 |

## 指摘（確認できたもの）

### 1. L1-7 のサーモスタットの格子は 100 s ごと（数値の誤り）

- 場所: 「事象の行、列の絞り込み、作図」の最初の文「1000 s ごとの 201 行」。
- 事実: `ThermoWhen.mo` の `Interval` は 100 s。232 行は 201 の格子（100 s ごと）、事象の 30 行、終わりの時刻のもう 1 行。1000 s ごとなら 21 行にしかならない。
- 直し: 「100 s ごとの 201 行」。書き手の試験（`test_language_data.py` の `'1000 s ごとの 201 行'`）が誤りを固定していたので、あわせて直した。
- 試験: `IndependentMatReader.test_the_rows_of_the_thermostat_are_a_100_s_grid_plus_the_event_rows`、`PagesAfterTheAudit.test_l17_the_thermostat_grid_is_100_s`。

### 2. L1-7 の「変数ごとの行列は転置」は、3 つの行列にしか当たらない（言いすぎ・【未確認】の解消）

- 場所: 「mat は、6 つの行列」と出典の【未確認】。
- 事実: 手引きは `Aclass` の 4 行目が `binTrans` のとき全部の行列を転置すると書く。保存の寸法は、`name` 11×14・`description` 47×14・`dataInfo` 4×14 が、手引きの n×m・n×4 の転置。`Aclass` 4×11（文字の 4 行がそのまま並ぶ）・`data_1` 7×2・`data_2` 4×22 は手引きの書く寸法のまま（手引き自身が `data_2` を「1 行が 1 変数、1 行目が時刻」と書く）。書き手の「`data_2` は 1 行が 1 変数」は正しかった。
- 直し: 「`name`・`description`・`dataInfo` は転置、`Aclass`・`data_1`・`data_2` は手引きの書く寸法のまま」と書き、【未確認】のこの 1 項を外した。`data_1` の表の行は「1 行目は時刻（開始と終了）、2〜7 行目がパラメータ」に（保存の中身: 1 行目は 0 と 20000）。
- 補足: 保存の `name`・`description` の行数は「最長の名前の長さ + 1」（NUL 1 つ分）。手引きは「最長」と書く。ページは行数を式で書いていないので直さない。
- 試験: `IndependentMatReader`（6 件）、`PagesAfterTheAudit.test_l17_says_which_matrices_are_transposed`。

### 3. L2-11 の `ConstantSegments` + `LastTwoPoints`（【未確認】の解消）

- 事実: MSL の説明（`Sources.mo` の 1774〜1779 行）と手元の omc で、一定の補間でも `LastTwoPoints` は最後の 2 行の直線（8 時間で 24 度・1200 W）。滑らかな補間は 45 度・1650 W（手元の 1 例。導関数から出る値と思われるが、理由は確かめていない）。保つ・周期は 3 つの補間で同じ値。
- 直し: 外挿の節に 2 文足し、【未確認】の 1 項を外した。同じ節の重複を削って字数 4000 に収めた。
- 試験: `IndependentTables.test_the_constant_segments_with_last_two_points_extrapolate_linearly`、`test_no_extrapolation_stops_at_the_end_of_the_table_for_the_three_interpolations`。

### 4. L3-3 の戻り値・配列・列挙型・型の食い違い（欠け・曖昧）

- 事実（仕様 12.9.2・12.9.5.2・12.9.5.3・12.9.1.1・12.9.1.2・12.9.6.2、手元の omc の 3 モデル）:
  - 外部呼び出しを式で書くと左辺の出力が C の戻り値で、ほかの出力はポインタ（出力が 2 つでも）。呼び出しを書かず出力が 1 つのときも戻り値。ページの「戻り値が 1 つで」は不十分。
  - 呼び出しを書かない配列は、アドレスのあとに `size_t` の大きさが続く。2×3 の行列は行優先で渡る（`r = 230.42`。列優先なら 230.54）。
  - 列挙型は 1 から数えた整数。`String` を返すのは、リテラル・入力の文字列・確保関数の文字列（リテラルの戻りと `const char **` の出力は手元で動いた）。
  - `Include` に書いたプロトタイプの型が `Real` の引数と食い違う例（`int`）は、止まらず、診断も無く、1.5 が 1、4.5 が 4 に切り捨てられて渡った。
  - `Include` の無い関数は `_functions.h` に生の `extern` が書かれ、`Include` のある関数のプロトタイプはコメントの中。
- 直し: 戻り値の文を置き換え、列挙型・`String` の戻り・呼び出しを書かない配列・行優先の確認・型の食い違いを足した。「`ExtInterp` も `ExtLoss` と同じく」を、最大誤差（1.3e-8）と、差が 0 であること（`ExtLoss` と同じく）に分けた。出典の「12.9.5 の例は冒頭だけ」を直し、台帳 [1300] の注（`book/references.md`・`doc/research/sources-book.json`）も合わせた。
- 試験: `L3Spec`（8 件）、`PagesAfterTheAudit.test_l33_says_which_output_is_the_value_...`。

### 5. 書き手の補助関数 `data_io.table_y` が、一定の補間の `LastTwoPoints` を定数にしていた（誤り）

- 場所: `src/Python/language/data_io.py` の `table_y`（表の最後より後の枝）。
- 事実: 説明の文と手元の omc は直線。どの run も 8 時間までは動かさない一定の補間を使うので、今の記録とページの数字は変わらない。呼び手は、ノート `dd_language_data.py`・`refresh_language_data.py`・書き手の試験。
- 直し: 後の枝を `hold` だけに（最初の行より前の枝は、omc で確かめていないので変えず、docstring に書いた）。
- 試験: `WriterHelperAfterTheAudit`（先に落ちることを確かめてから直した）。書き手の試験 97 件は直したあとも通る。

### 6. 書き手の試験が、ページの誤りと古い【未確認】の文を固定していた（試験の古さ）

- 場所: `tests/test_language_data.py` の `1000 s ごとの 201 行`（指摘 1）と、出典の【未確認】の文の針（指摘 2）。直した。

## 補足の確認（直さなかったもの）

- `NODE_TOL`（1e-3 s）。書き手の窓は、跳びのある節点の前後 1e-3 s の行に、左の値と右の値のどちらも許す。代役の結果で突くと、9e-4 s 遅れ・早まり、左右の行き来、事象の行が 1 つしか無い形は、`Tout`・`Q` の行の照合だけでは通る（窓の外・2 つ前の区間の値・線形の表は落ちる）。ただしこの遅れは `T` を 2.88e-3 K/s × 遅れだけずらし、ノートの `T` の照合（1e-7 K）が約 3e-5 s から止める（試験 `NodeToleranceProbes`）。実際に誤りが通る形は見つからなかったので、値は変えない。1.27.2 の最大のずれは 1.9e-10 s なので、窓を 1e-6 s に狭めても足りる。窓の判断は書き手と持ち主に任せる。
- 演習 9 問の答えは全部合う。直さない。
- L3-3 の 1.27.2 の文（S288 が入れた。run 52575472434）は、main を取り込んだあと、写し `diag_run52575472434.csv` の行と 1 つずつ照合した（式・変数・行・列、最大誤差 4.7446e-9 と 1.27682e-8、`ExtObject` の 4 行、壊した 3 つの位置 `21:29`・`0x1`・`0x16`・`9:22`、run の 15 ジョブ）。誤りは見つからず、直していない。試験 `Ci1272Ext`（4 件）。

## 書き手の試験の抜け（足した試験 `tests/test_language_data_audit.py`、49 件）

1. 読み手を `data_io.py` と別に書き、2 つの `.mat` の全部の値を比べた（向きは保存の寸法と中身で決める）。
2. 厳密解を `data_io.py` と別の書き方（閉じた形と Runge-Kutta）で、結果の全部の行に。
3. 手元の omc の取り直し（31 + 3 回の実行、`omc_probes_a.json`・`omc_probes_b.json`）。コミットした `.mat` と同じバイト。
4. 外挿 4×3、壊した表、`NoExtrapolation` の停止。
5. `NODE_TOL` を突く代役の結果（遅れ・早まり・行き来・事象の行の欠け・2 つ前の区間・線形の表）と、`T` の照合が止める遅れの下限。
6. 外部関数: 仕様の引用 39 行、手元の実験の値、プロトタイプの形。
7. ページの字数（3978・4000・3999）、古い語の不在。

## 再現

- 独立の計算: `data/language-data-audit-2026-12/indep_data.py`（標準ライブラリだけ）。
- 手元の omc: `omc_probes_a.py`・`omc_probes_b.py <作業フォルダ>` のあと `summarize_a.py`・`summarize_b.py <作業フォルダ>`（`TMPDIR` はリポジトリの中。omc の版を確かめてから動く）。
- 仕様の引用: `verify_spec_quotes.py <仕様のテキスト> <手引きのテキスト> <MSL のフォルダ>`。
- 試験: `.venv/bin/python -m unittest tests.test_language_data_audit`（49 件、omc・通信なし）。
