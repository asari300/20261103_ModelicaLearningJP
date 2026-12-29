# 監査: 「Modelica 言語と道具」の `diag` の 2 ページ（L2-9・L3-2）

- セッション: S278（2026-12-29）。監査役は書き手とは別（書き手の試験の合格は根拠にせず、数字を自分で計算し直し、仕様と手引きを原文で読み直し、手元の omc で組み合わせを足した）。
- 対象: `book/deep-dive/language/` の `l2-9-init-failures.md`・`l3-2-diag-flags.md`、演習 `exercises/diag.md` の L2-9・L3-2 の 6 問、モデル `src/Modelica/language-experiments/diag/Init*.mo`（5 本）、記録 `data/language-diag/init_*`、`refresh_language_diag_init.py`、ノート `src/marimo/dd_language_diag.py`・`_dd_language.py` の初期化の節。
- 確認できた指摘: **9 件**（ページの誤り・言いすぎ 3 件（1・2・3）、ページの欠け 3 件（4・5・6）、演習の誤り 1 件（7）、ノートの古い記述と緩い照合 2 件（8・9））。このほか試験の抜け 7 点（下）。
- 実行の区別: 手元の omc 1.28.0-dev.beta.2 は実行した（約 90 の実行を 2 回通した）。omc 1.27.2 は手元に無く、CI の run 52511427736（main の 7e27bbe、15 ジョブすべて success）のログの写しだけを使った。仕様は 8 章（8.6・8.6.1）、手引きは Simulation Flags と Compiler Flags を取得して読んだ（取得 3 回）。

## 確認の範囲

| 見たもの | 方法 | 結果 |
| --- | --- | --- |
| 数字 | 厳密解を `diag.py` を使わずに書き直した（`indep_numbers.py`: 行列の指数関数の `expm(A t)`、`decimal` 40 桁の Newton、`expm1`）。手元の omc の全行（102 行）と比べた | `InitFew` の最大誤差 6.79e-9、`InitAlg`（`Qh(fixed=false)`）の T 6.2e-9、`InitStart` 4.8e-9。根は 299.314662 K・-324.933238 K、`f` の最大の位置は -107.7217 K、最大値は Q = -1000 で -107.323。ページ・演習の数字は全部合う（直さない）。結果は 102 行（100 区間 + 時刻 20000 の重なり）で、一様な格子と読むと誤差が 0.033 になる（試験が見る） |
| 仕様 | 3.6 の 8.6・8.6.1 を取得して読んだ（`spec_checks.csv` に引用の対応） | ページの `[316]` の引用は合う。足りなかった文: `fixed` の既定、「矛盾しない `start` や初期の式を診断つきで取り除いてよい」（指摘 4） |
| 手引き | 1.27 の Simulation Flags・Compiler Flags を取得して読んだ | `LOG_STDOUT` は `-lv=-LOG_STDOUT` で止められる（ページは「常に有効」だけ）、`LOG_INIT_V` がある（指摘 3・6） |
| 組み合わせ | `omc_probes.py`（約 90 の実行。start の掃引、Q の掃引、足し方、パラメータ、旗） | 下の表と指摘 |
| 1.27.2 | run 52511427736 のログの `LANG-DIAG|Init…` を読み、写しを `data/language-ci-1272/diag_run52511427736.csv` に足した | 11 形の診断・値は手元と同じ。違う所は 3 つ（下） |

## 手元の omc で足した組み合わせ（1.28.0-dev.beta.2）

| 組み合わせ | 差 | 診断 | 結果 |
| --- | --- | --- | --- |
| `InitFew` + `initial equation der(TW) = 0` | 0 | なし | 出る。`TW` の最初の行 2.3077（= 100 × 3 ÷ 130。`start` の 8 は使われない） |
| `InitFew` + `initial equation TA = 3` | 0 | `Error: Initialization problem is structural singular`・`not fully specified`・`over specified` | 出る。`TW` は 8 |
| `InitFew`（`TW(fixed=true)`）+ `initial equation TA = 3` | +1 | `over specified` | 出る。`InitFew` と同じ値 |
| `InitFew`（`TW(fixed=true)`）+ `initial equation der(TW) = 0` | +1 | `over specified`、実行で `0 != -7.4 = $START.TA - TA` | 出ない。名指しは `TA`、足した条件は `TW` |
| `InitOver` の `start` を 10、10+1e-9、10+1e-6、10+5e-6、10+1e-5、10-1e-5 | +1 | `over specified` | 出る（T は 10 のまま） |
| `InitOver` の `start` を 10.00002、10.00005、10.0001、10.001、10.1、11、20、9.9999 | +1 | `over specified`、実行で `0 != <start - 10> = $START.T - T` | 出ない。残差は `start - 10` に等しい（`$START.T` は `start` の値） |
| `InitNonlin`（`Q=100`）の `start` を -1000 から -107.7218 | 0 | なし | 負の解 -324.9332 |
| `InitNonlin`（`Q=100`）の `start` を -107.721734502 から 10000 | 0 | なし | 正の解 299.3147 |
| `InitNonlin` の `Q` を -890 | 0 | なし | 出る。`start` -130 で -126.2521、-100・-80・300 で -86.7810（f の最大 -107.72 K をはさむ 2 つの根） |
| `InitNonlin` の `Q` を -892、-892.6 | 0 | なし | 出る（-97.55、-104.37） |
| `InitNonlin` の `Q` を -892.7、-893、-895、-900 | 0 | 診断は空、実行で `non-linear system` の失敗 | 出ない。境目は Q = -892.6767（f の最大が 0） |
| `parameter Real p(start = 2)`（束縛なし） | - | `Parameter p has no value, and is fixed during initialization (fixed=true), using available start value (start=2) as default value.` | 出る。p は 2 |
| `parameter Real p(start = 2, fixed = false)` + `initial equation p = 7` | - | なし | 出る。p は 7 |
| `parameter Real p(start = 2, fixed = false)`（式なし） | - | `not fully specified` | 出る。p は 2 |

## 指摘（確認できたもの）

### 1. L3-2 の出典の run の一覧が、表の行を持たない run を含む（根拠の誤り）

- 場所: `l3-2-diag-flags.md` の「出典」の確認日の行（9 つの run）。
- 書いてあったこと: 1.27.2 は run 52433045849・52441958705 ほか 7 つのログの写し。
- 事実: この 2 つの run の写し（`diag_run52433045849.csv`・`diag_run52441958705.csv`）は `arrays` のモデルだけで、L3-2 の表のモデル（`Grow1`・`SingFew`・`StepTimeIf`・`FnHoldExt`・`BrokenAssert`・`BrokenFinalRedeclare`・`UnitBadOff`・`SingFixed`・`ConnDoubleFix`）を 1 つも持たない。親の写し（`LANG-DIAG` の全行）でも同じ。残る 7 つの run はそれぞれ表のモデルの行を持つ。
- 直し: 2 つを外し、旗の 3 回を持つ run 52511427736 を足した（8 つ）。
- 試験: `Pages.test_l3_2_cites_the_runs_that_have_its_rows_and_not_the_two_that_have_none`（書き手の試験は件数 9 を固定していた。8 に直した）。

### 2. L3-2 の「『足りない』は実行のログに答えがありません」（言いすぎ）

- 場所: `l3-2-diag-flags.md:29`（直す前）。
- 事実: `-lv=LOG_INIT_V` は `SOLUTION OF THE INITIALIZATION` に全部の状態の値を並べる（`[2] Real TW(start=8, nominal=1) = 8 (pre: 8)`）。名前は在る。ただし、どの変数を固定とみなしたかは言わず、`-d=initialization` の `Assuming fixed start value` に当たる行は無い。`LOG_INIT` は開始と終わりの行だけ（ページの記述どおり）。
- 直し: 「実行のログに固定とみなした変数の名前がありません（`LOG_INIT_V` は全部の状態の値を並べるだけです）」。旗の表に `LOG_INIT_V` の行。
- 試験: `Flags.test_the_verbose_run_flag_lists_every_state_value_but_does_not_say_which_start_was_assumed`。

### 3. L3-2 の「`LOG_STDOUT`・`LOG_ASSERT` は常に有効」（欠け）

- 場所: `l3-2-diag-flags.md:17`。
- 事実: 手引きは「always active, can be disabled with -lv=-LOG_STDOUT」。手元で `-lv=-LOG_STDOUT` を付けると、`LOG_STDOUT` の `dassl` の警告が消えた。
- 直し: 「（`-lv=-LOG_STDOUT` で止められます）」。
- 試験: `Flags.test_the_always_on_stream_can_be_switched_off`。

### 4. L2-9 に `fixed` の既定と、仕様の「矛盾しない条件は取り除いてよい」が無い（欠け）

- 場所: 「初期条件は数えられる」「多い: 冗長と矛盾」。
- 事実: 仕様 8.6 は「パラメータは `fixed` の既定が true、ほかの変数は false」と、「矛盾しない `start` や初期の式は診断つきで取り除いてよい」を書く。状態と代数変数で既定は違わない（依頼の「状態・パラメータ・代数変数で違う」は、パラメータだけが違うと読み直した）。手元の omc も束縛の無いパラメータの `start` を使うとき `Parameter p has no value, and is fixed during initialization (fixed=true), using available start value ...` と言う。`InitOver(T(start=10))` が通ることの仕様上の根拠はこの 2 文目。
- 直し: 2 文を足した。
- 試験: `CountsAreNotEnough.test_fixed_of_a_parameter_defaults_to_true`。

### 5. L2-9 の「差の符号で足りない・多い」は、条件がどの変数にあるかを見ない（欠け）

- 場所: 「初期条件は数えられる」。
- 事実: `InitFew` に `initial equation TA = 3` を足す（`TA` に 2 つ、`TW` に 0）と、与えた条件は 2、状態は 2 で差は 0 なのに、`Error: Initialization problem is structural singular` と `not fully specified`・`over specified` が出る。結果は出て、`TW` は `start` の 8。つまり差は必要条件にすぎない。`Error:` が出て結果が出る例でもある（L1-5 の「`Error:` が出ると結果は出ません」の範囲は、検査・翻訳の誤りの 19 モデルに限る）。逆の形（`TW(fixed=true)` と `initial equation der(TW) = 0`）は、足した条件は `TW` なのに実行の診断が `TA` を名指しする。
- 直し: 本文 1 文、よくある誤りに 1 行、足し方を変えた表。
- 試験: `CountsAreNotEnough` の 4 件。

### 6. L2-9 の【未確認】のうち、手元の実験で確かめられたもの（欠け）

- 場所: 「出典」の【未確認】。
- 事実: (a) `$START.T` は `T` の `start` の値: `start` を 9.9999・10.001・10.1・11・20 にすると、実行の診断の残差は `start - 10`（-0.0001・0.001・0.1・1・10）。翻訳の警告 `It was not possible to determine if the initialization problem is consistent, because of not evaluable parameters/start values during compile time` も出る（1.27.2 も同じ）。(b) `-d=initialization` は `over specified` のとき、取り除いた式を挙げる: `InitOver`・`InitAlg` は `T = $START.T`、`InitStart`（`T(fixed=true)`）は `initial equation` の `T = 0.0`。取り除く式の選び方の規則は未確認。`InitAlg` が `T` を名指しするのは、取り除かれた式が `T = $START.T` だから。(c) 矛盾の許容: start と定常 10 の差が 1e-5 は通り、2e-5 は止まる。設定値かどうかは未確認。
- 直し: 本文に (a)・(b)・(c) を短く、【未確認】を残りに絞る。
- 試験: `IndependentNumbers.test_the_start_value_symbol_is_the_start_value_and_the_tolerance_of_a_consistent_start_is_about_1e_minus_5`、`CountsAreNotEnough.test_the_removed_equation_is_named_by_the_compile_flag_and_it_is_not_always_the_start`。

### 7. 演習 L3-2-2 の答えの桁（誤り）

- 場所: `exercises/diag.md:133`（直す前）。
- 書いてあったこと: 「小数第 8 位（4.7795422）まで同じです」。
- 事実: 4.7795422 は小数第 7 位まで。手元の 4.77954223 と 1.27.2 の 4.779542230744856 は小数第 8 位（4.77954223）まで同じ。
- 直し: 括弧の中を 4.77954223 に。
- 試験: `Pages.test_the_exercise_answer_about_the_decimals_is_right`。

### 8. ノートの「初期化の `Init*` は 1.27.2 で未実行」（古い記述）

- 場所: `src/marimo/dd_language_diag.py:242` の表の 1.27.2 の行、`_dd_language.py:1106` の注。
- 事実: run 52511427736 で 5 本とも動いた。
- 直し: 動いたことと、同じだった範囲に。書き手の試験の期待を同じに直した。

### 9. ノートの `Qh` の列が「在れば見る」のまま（緩い照合）

- 場所: `_dd_language.py` の `diag_init_live_all` の `alg_free`（`optional=True`）。
- 事実: 1.27.2 の csv にも `Qh` の列が在った（`columns: time, T, der(T), Qh`）。
- 直し: 必須に戻した。手元の STRICT（`dd_language_diag.py`、omc 1回）は rc 0。書き手の試験を「`Qh` が無ければ落ちる」に直した。

## 補足の確認（直さなかったもの）

- 表の「差」と警告の語（11 行）: 手元・1.27.2 とも 11 行すべて合う。`InitOver`・`InitAlg`・`InitStart(T(fixed=true))` が翻訳で `It was not possible to determine ...` も言うことは、1.27.2 でも同じ。
- 「`start = 300` は 299.3147、`start = -300` は -324.9332」: 合う。境目は `f` の最大の位置（-107.7217 K。`start` が最大の位置そのものでも正の解）。ページに足した。
- 「`-lv=LOG_NLS` は反復 4418 回、最後の T -107.7」: 手元・1.27.2 とも合う。違うのは関数評価の回数（6415 回と 6421 回）。
- `getErrorString()` を同じ段で 2 回読むと 2 回目は空（手元）。ページに足した。1.27.2 での確認は未実施。
- `--tearingMethod=omcTearing`: 解の無い系では同じ失敗。解の有る系での効果は未確認のまま。
- 仕様 8.6.1 は「DAE（高指数）では、追加の式は高々 n 個」と書く。ページの「初期条件が n 個要る」は ODE の話で、ページは ODE と限定している。直さない。

## 書き手の試験の抜け（足した試験 `tests/test_language_diag_init_audit.py`、35 件）

1. 厳密解を `diag.py` と別の書き方で、結果の全部の行に。結果が 102 行で時刻 20000 が重なること。
2. start が根を選ぶ境目（f の最大）と、根が消える Q の境目。
3. 矛盾しない `start` の許容と、`$START.T` が `start` の値であること。
4. 差が 0 でも足りない例、名指しされた変数と足した条件の食い違い、`fixed` の既定、取り除かれた式。
5. 旗: `LOG_INIT_V`、`-lv=-LOG_STDOUT`、解の無い系への `-d=initialization`・`--tearingMethod`、`getErrorString` の 2 回目の読み。
6. 1.27.2 の写し: 診断の鍵の語・値が手元と同じこと、違う所、台帳、抽出の道具。
7. L3-2 が引く run の番号が、表の行を持つこと。

## B: CI の omc 1.27.2 の値の反映

- 写し: `data/language-ci-1272/diag_run52511427736.csv`（21 ラベル、153 行、列は `model,line,text`）と `provenance.md` の節。`data/ci-run-numbers-2026-12/ci_runs.csv`・`ci_jobs.csv` に run 52511427736 の行（15 ジョブ）。
- 手元と同じ所: 検査が通り、式と変数の数が同じ。診断の鍵の語（`not fully specified`・`over specified`・`inconsistent due to the following equation`・`not evaluable parameters/start values`・`Solving non-linear system 3 failed`）と、残差の数（-10・-20・3）、`-d=initialization` の `Assuming fixed start value`、`LOG_INIT` の開始・終わりの 7 行、`LOG_NLS` の 4418 回と最後の T -107.7376。値は `few`（最後 TA=15.0576853、TW=10.385337）・`over_start10`・`nl_neg`。
- 違う所（不具合とは決めない）:

| 項目 | 手元（1.28.0-dev.beta.2） | CI の 1.27.2 |
| --- | --- | --- |
| 検査の数の行 | `The model is globally balanced with 2 equation(s) and variable(s).` | `Class InitFew has 2 equation(s) and 2 variable(s).` |
| `dassl` の警告 | `LOG_STDOUT` に `Integration method dassl is deprecated ...`（旗つき 3 回にも） | 旗つき 3 回のメッセージに無い |
| `LOG_NLS`（`Q=-1000`）の関数評価 | 6415 回（反復 4418 回・ヤコビアンの評価 2749 回） | 6421 回（反復・ヤコビアンの評価は同じ） |

- 1.27.2 で未実行のもの: 足し方を変えた表、境目の掃引、`LOG_INIT_V`、`-d=initialization` の `redundant` の文、`InitOver`・`InitNonlin(Q=-1000)` の `-lv=LOG_INIT`。
- 字数: L2-9 3832 → 3987、L3-2 2876 → 3246（`prose_chars`。上限 4000。表・出典の節は数えない）。書き手の試験の上限 3900 はこのシリーズの上限 4000 に直した。

## 再現

- 独立の計算: `.venv/bin/python data/language-diag-init-audit-2026-12/indep_numbers.py`（標準ライブラリだけ）。
- 手元の omc: `data/language-diag-init-audit-2026-12/omc_probes.py`（`TMPDIR` はリポジトリの中。omc 1.28.0-dev を確かめてから動く）。
- 写しの取り出し: `extract_ci_1272_init.py`（入力は `gh run view 52511427736 --log` の保存。ログはコミットしない）。
- 試験: `.venv/bin/python -m unittest tests.test_language_diag_init_audit`（35 件、omc・通信なし）。
