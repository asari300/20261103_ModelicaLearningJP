# 監査: 「Modelica 言語と道具」の `analysis` の 3 ページ（L1-6・L2-10・L2-12）

- セッション: S289（2026-12-30）。監査役は書き手とは別（書き手の試験の合格は根拠にせず、数字を自分で計算し直し、手引きを原文で読み直し、手元の omc で組み合わせを足した）。L3-6 は範囲外。
- 対象: `book/deep-dive/language/` の `l1-6-linearize.md`・`l2-10-poles-tf.md`・`l2-12-compare-results.md`、演習 `exercises/analysis.md`、モデル `src/Modelica/language-experiments/analysis/`、記録 `data/language-analysis/`、`src/Python/language/analysis.py`、ノート `_dd_language.py` の analysis の節、書き手の試験 `tests/test_language_analysis.py`。
- 確認できた指摘: **12 件**（ページの言いすぎ・誤り 4 件、欠け 4 件、古い記述 1 件、誤字 1 件、コードの不具合 1 件、書き手の試験の固定 1 件）。数字の不一致は 0 件。
- 実行の区別: 手元の omc 1.28.0-dev.beta.2 は実行した（`omc_probes.py`、起動 3 回: `lin` 群・`cmp` 群・`cmp2` 群。1 回の中に `linearize` と `simulate` を複数含む）。omc 1.27.2 は手元に無く、CI の run 52532929014 と run 52568212029（main の 2116fd2、15 ジョブすべて success）のログの写しだけを使った。仕様（Modelica Language Specification）は、3 ページが扱うのは omc の関数と旗なので、該当の節が無く読んでいない。手引きは 1.27 の Compiler Flags・Simulation Runtime Flags・Scripting API・OMMatlab を取得して読んだ（取得 4 回）。

## 確認の範囲

| 見たもの | 方法 | 結果 |
| --- | --- | --- |
| 数字 | `analysis.py` を使わずに書き直した（`indep_analysis.py`: `.mo` の文字列から読んだ分数の定数、主小行列式の特性多項式、有理数の補間で作る分子、2 次の公式と Cardano の根、行列指数のステップ応答、RK4 の刻み 1 s、自前の走査の比較）。表は `indep_analysis.csv` | 85 組が合う（下の表）。数字の不一致は 0 |
| compare_results | 自前の走査と 300 組の乱数の結果で比べた | 値・組の数・範囲外の数が全部同じ。端の入力（NaN・長さの違い・空・重ならない時刻・3 行の同じ時刻）で 2 件が失敗（指摘 11） |
| 手引き | 1.27 の 4 ページ | `-deltaXLinearize`・`-l` の項、`linearize` の引数の既定、OMMatlab の頁に OMPython の語が無いこと |
| 手元の omc | `omc_probes.py` の 3 群（写しは `omc_probes_{lin,cmp,cmp2}.json`） | 指摘 2・4・5・6・8・12 |
| 1.27.2 | run 52568212029 の `openmodelica` ジョブのログから 10 ラベル 115 行を写した（`data/language-ci-1272/diag_run52568212029.csv`） | 結果の行数が手元と同じ（指摘 3） |
| 演習 | `exercises/analysis.md` の答えを自分の数字と比べた | 全部合う。直さない |

### 独立の計算で合ったもの

| 組 | 数 |
| --- | ---: |
| 5 モデルの A・B・C・D（`.mo` から組んだ行列と記録。最大の相対差 8.850e-9、8.850e-9、1.877e-9、1.596e-6、9.250e-6） | 5 |
| 手計算との最大の相対差（上の 5 つ）と記号の線形化 1.8e-16 | 6 |
| 伝達関数の分子・分母 5 モデルと H(0)（15.79・0.857・1・1） | 9 |
| 2 室の極（-1.0652e-4・-7.1348e-4）、時定数（9388 s・1402 s）、判別式 3.684e-7 | 5 |
| PID の根（-0.013157、-2.7149e-4 ± 6.1832e-4 j）と和・積 | 4 |
| PI の極（Kp = 0.05・0.2・0.5・1.0）、ζ = 0.452、wn = 7.746e-4、時定数 1667 s・4821 s | 8 |
| P の極 4 つと定常偏差 2.143・0.938・0.484 | 7 |
| 時間応答（2 室 6.792 K と 7.89 K、ピーク 1.292 K・1.246 K、`last_value` 5 つ） | 9 |
| 1.27.2 と手元の A の固有値の差（2.0e-12・3.4e-9・1.6e-12） | 3 |
| 放射の室（傾き 3 つ、313.3468 K、比 1.38） | 5 |
| L2-12 の数字（3.173e-2 K・5.895e-4 K・床・heater・1.064e-4・6.0e-2 s・グリッドだけの 2 つ・点の尺度 6.7 %・名目の尺度 2 つ） | 12 |
| 余裕 35・4.7・130 と比 7.9〜28・250〜768・37〜214 | 6 |
| 版の表 6 行 | 6 |

合計 85 組が一致、0 組が不一致。言い方が計算と合わなかったものは 4 件（指摘 1・2・7・8）。

## 指摘（確認できたもの）

### 1. L1-6・L2-10 の「OMPython や OMMatlab から読める [1252]」（出典が支えていない）

取得した 1.27 の `ommatlab.html` は OMMatlab の説明で、OMPython の語が無い（`linearize`・`getLinearStates`・`getLinearInputs`・`getLinearOutputs` はある）。L1-6 の文を「OMMatlab には…関数もあります」にし、[1252] の題を `references.md`・台帳・L2-10 の出典の節で「OMMatlab の節」に直した。

### 2. L1-6 の「1e-5 程度の誤差」と「方式は確かめていません」（言いすぎと確かめ不足）

5 モデルの相対差は 1.877e-9 から 9.25e-6 までで、「1e-5 程度」は最大の 1 件だけに当たる。9.25e-6 は 6e-7 という最小の要素の相対差で、絶対差は 5.5e-12。ほかの要素は絶対差 3.1e-10 以下。方式は、手引きの Simulation Runtime Flags に刻みの旗 `-deltaXLinearize`（既定 `sqrt(DBL_EPSILON*2e1)`）があり、手元で刻みを変えると誤差が動く（`LinLoopPID` の 6e-7 の要素の相対差: 1e-3 で 1.1e-9、1e-5 で 4.0e-9、既定で 9.2e-6、1e-8 で 4.2e-6、1e-10 で 4.7e-3、1e-12 で 0.28）。既定の値を明示しても同じ行列。式は線形なので打ち切りの誤差ではなく、原因は確かめていない。ページはこの範囲で書き直した。

### 3. L1-6 の「1.27.2 の結果の行数は次の run から」（古い記述）

run 52568212029 のログに `rows: 102, last time: 20000.0` が 8 回出た（`LinRoom1`・`LinRoom2`・`LinLoopP`・`LinLoopPI`・`LinLoopPID`・`LinRad` 2 つ・`LinNoIO`）。手元の記録（5 モデル、102 行）と同じ。ページ・出典の節・`provenance.md`・ノートと試験の注を直した。前の写しとの違いは、この 8 行が増えただけ（試験が行ごとに見る）。

### 4. L1-6 の「時刻は `stopTime`」の抜け（`stopTime` を渡さないとき）

手引きの `linearize` の引数 `stopTime` の既定は 1.0。手元で渡さずに `linearize(LinRad)` を呼ぶと experiment の StopTime（20000 s）で線形化した（x0 = 299.5372。RK4 の 20000 s の値と 1e-6 以内で同じ）。`stopTime = 5000` なら 5000 s（299.8319）。「よくある誤り」に 1 文を足した。

### 5. L1-6 の状態の並び（名前の順の細部）

手元で、宣言が (xb, xa) なら [xa, xb]、(b, A, a, B) なら [A, B, a, b]（大文字が小文字の前）、`x[1..11]` は添字の数の順（`x[2]` が `x[10]` の前）。ページは「名前の順」だけだったので 1 文を足した。

### 6. L1-6 の `--linearizationDumpLanguage` の既定（手引きと手元の食い違い）

手引き 1.27 は既定を `none` と書く。手元の 1.28.0-dev は旗なしでも `linearized_model.mo` を書き、`The options are: --linearizationDumpLanguage=none, modelica, matlab, julia, python.` と出した。1.27.2 は動かしていない。ページは「手元は旗なしでも書いた。1.27.2 は未確認なので旗を明示する」と書き、【未確認】に足した。

### 7. L2-10 の「速い実数の根は `-1/Tf = -0.01` に近い」（言いすぎ）

実際の根は -0.013157 で、-0.01 の 1.32 倍（32 % 左）。「より左（`-0.0132`）にあります」にした。

### 8. L2-12 の「時刻がちょうど等しい組は 16 組だけ」（どの組かが曖昧）

16 組は**結果それぞれの中**の組（切替 7 回 × 2、1426.7 s の横切り、終わりの時刻）。`ref` と `coarse` の間でちょうど等しい時刻は、格子の 11 点（0、2000、…、20000 s）だけで、事象の行はどれも一致しない（ずれは 4.4e-11 から 5.1e-10 s）。「1e-10 s ほど」も 5e-10 s 以内に直し、文を「結果それぞれの中で…16 組」にした。

### 9. L2-12 の誤字

「8 と 600になりました」の空白。

### 10. L2-12 の `diffSimulationResults` の【未確認】（確かめられる範囲があった）

手元の 1.28.0-dev で `ref` と `coarse` に掛けると、既定でも `relTol = 1e-4`・`1e-5`・`1e-6`（`relTolDiffMinMax = 1e-6` も）でも `(true, {})`（`compare_results` は 3.173e-2 K 差と読む）。`tol4`（許容 1e-4）は `rangeDelta = 1e-6` を付けたときだけ `T`・`der(T)`・`onTime` が食い違った。出典の節に事実だけ足した（字数の余裕が無いので本文には足していない）。

### 11. `compare_results` の NaN と列の長さ（コードの不具合。失敗する試験で再現してから直した）

- NaN と数の比べで差が 0.0 になった（`nan > best` が偽）。NaN どうしと等しい値は 0、それ以外は無限大にした。
- 時刻と列の長さが違うと、走査される側は `IndexError`、もう片方は黙って切れた。`ValueError`（列の名前つき）にした。
- 直した後、書き手の試験 103 件と監査の試験が通る。ページの文は足していない（字数）。

### 12. 書き手の試験が古い文面と字数の上限を固定していた

`test_language_analysis.py` の字数の上限 3900（指示は 4000）、出典の節の run の集合が 1 つだけ、`相対 3.6e-9`・`5.9999445e-07` で相対 9.2e-6 の文面、注の「次の run まで【未確認】」。ページに合わせて直した（ノートの STRICT の omc の呼び出し数 10 と必須の照合は変えていない。ノートの注の 1 行だけ書き換えた）。

## 補足の確認（直さなかったもの）

- 入力だけ・出力だけの形は、ページが書く通り（`m = 1, p = 0` で `C`・`D` は `zeros(p, n)`・`zeros(p, m)`、出力だけは `m = 0` で `B` は `zeros(n, m)`、`u0 = zeros(0)`）。警告は無い。
- `compare_results` の端で、直さずに文書の通りの動きだったもの: 時刻が重ならないときの最大 0.0（`compared = 0`、`outside` が全部。閾値だけの照合なら通る）、`scale = 0` は絶対差、`columns` が空は黙る、`jump_times` は NaN を見ない、同じ時刻 3 行の真ん中は相手の右の値と比べる。
- `tol6` に `time_tol = 1e-6` を渡すと、切替 7 回のうち 4 回で 2 組の行が 1.6e-6 s 離れているので組が 13 になる（`ref`・`coarse` は 9。7 回の跳びは全部見つかる）。`time_tol = 2e-6` なら 9。ページには書いていない（字数）。
- `LinRad` の C は数値の線形化では 1 ちょうどにならない（0.99999964・0.9999998631・1.000000026）。ページは C = 1 と書いていない。
- 書き手のコメント「3e-7」は、`LinRad(T0=300)` の A の相対差が 4.2e-7 なので合わない。ページの数字ではない。

## 書き手の試験の抜け（足した試験 `tests/test_language_analysis_audit.py`、40 件）

1. 独立の計算（行列・伝達関数・極・時間応答・放射・L2-12 の数字・余裕）。
2. `compare_results` と自前の走査の乱数 300 組の一致、NaN・列の長さ・端の入力。
3. 手元の omc の記録 3 つ（名前の順・線形化の時刻・入力と出力の形・刻みと誤差・`diffSimulationResults`）。
4. 新しい run の写し（前の写しと文面が同じで `rows:` の 8 行だけ増えたこと）、台帳の行、`provenance.md`。
5. ページの直した文・字数・出典の番号。

## 再現

- 独立の計算: `.venv/bin/python data/language-analysis-audit-2026-12/indep_analysis.py`（標準ライブラリだけ。`indep_analysis.csv` を書く）。
- 手元の omc: `data/language-analysis-audit-2026-12/omc_probes.py <作業フォルダ> lin|cmp|cmp2`（作業フォルダも `TMPDIR` もリポジトリの中。omc 1.28.0-dev を確かめてから動く）。
- 写しの取り出し: `src/Modelica/language-experiments/analysis/extract_ci_1272_analysis.py`（入力は `gh run view 52568212029 --log` の保存。ログはコミットしない）。台帳: `data/language-annot-audit-2026-12/add_ci_rows.py`。
- 試験: `.venv/bin/python -m unittest tests.test_language_analysis_audit tests.test_language_analysis`（omc・通信なし）。
