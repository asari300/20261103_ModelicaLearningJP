# 章の外の「未確認」の台帳（S172）

2026-12-23。`book/deep-dive/`（solvers・optimization）・`book/appendix/notebooks/`・`book/start/browser.md` の、【未確認】・未取得・「確かめていません」・「理由は調べていません」・「記憶による」の文を、S172 の開始時点（main 9efa129）で数えた。種類は、(a) 手元の小さな再計算、(b) 手元の omc 1.27.2 の実行、(c) 一次資料（ソース・公式文書）の取得、(d) この環境では確かめられない、(u) 今回は着手していない。分類は文の語句による一次分類を、解消した文だけ手で直した。(d) と (u) の理由は 1 行の目安で、個々の文の事情までは書いていない。

| 種類 | 文の数 | うち解消（一部を含む） |
| --- | --- | --- |
| (a) 再計算 | 22 | 22 |
| (b) omc の実行 | 14 | 14 |
| (c) 一次資料 | 16 | 16 |
| (d) 確かめられない | 122 | 0 |
| (u) 試したが未解明 | 6 | 0 |
| 合計 | 180 | 52 |

解消後の同じ語句を含む文は 165 文（解消した項目の注記に語句が残るものを含む）。

S178（2026-12-23）で (u) の 8 文に取り組み、7 文を解消した（表の数は S178 後。(u) は 54 から 47 に減り、そのうち 1 文は「試したが未解明」）。解消した行は下の表の各行に書いた。

S194（2026-12-23）で (u) の 46 文に実験で取り組んだ（表の数は S194 後）。22 文を解いた（解いた行は下の表に移した。うち (a) が 12 文、(b) が 8 文、(c) が 2 文）。5 文は試したが未解明（S178 の 1 文と合わせて (u) は 6 文）。19 文は手元では不可として (d) へ移した（理由は各行）。表の (a)(b)(c) の文の数には、S194 で解いた文を解いた方法の行に足した。手元の omc は 1.28.0-dev.beta.2 で、1.27.2 は導入されておらず再実行できない。omc の結果は新しい版のもので、1.27.2 で同じかは【未確認】。

## 解消した文（一部だけ解消したものを含む。残りは「確かめ方と結果」に書いた）

| path:line | 何が未確認だったか | 種類 | 確かめ方と結果 |
| --- | --- | --- | --- |
| book/appendix/notebooks/omnotebook.md:22 | 1.27.2 の GUI でどの描画部品が出るかは、GUI を動かしていないので【未確認】です。 | c | `graphcell.cpp` が OMPlot の `PlotWindow` を使うと確認。画面は (d)。 |
| book/appendix/notebooks/omnotebook.md:51 | OMNotebook が同じ経路を使うかは【未確認】です。 | c | `omcinteractiveenvironment.cpp` が omc を同じプロセスに組み込むと確認。 |
| book/appendix/notebooks/omnotebook.md:95 | 【未確認】GUI の OMNotebook でのセルの評価とプロット。 | c | `graphcell.cpp` が OMPlot の `PlotWindow` を使うと確認。画面は (d)。 |
| book/deep-dive/optimization/l2-2-kkt-sqp-interior-point.md:116 | 文書に設定はありますが [531]、切って確かめてはいません【未確認】。 | b | `ipopt.opt` で 0 にして解き直し、上限超えが 1e-11 未満になった。 |
| book/deep-dive/optimization/l2-3-adjoint.md:38 | IDA の `C` の感度の誤差が許容誤差と単調でない原因は、L3-3 でも切り分けていません【未確認】。 | c | `ida_solver.c` で感度が誤差の判定に入ると確認。単調でない原因は残る。 |
| book/deep-dive/optimization/l2-7-shooting.md:42 | L3-4 が omc の `q` を同じ離散化で評価し直した `J` は 14.319121 で、`q` の最大差 9.6e-07 kW は、Ipopt が境界をわずかに広げた分（ | b | L2-2 の `bound_relax_factor` 0 の実行で確認。 |
| book/deep-dive/optimization/l3-15-libs-run.md:76 | 原因は確かめていません。 | a | 範囲外の扱いは原因でないと判明。200 評価の差の原因は残る。 |
| book/deep-dive/optimization/l3-15-libs-run.md:79 | 中心を調べる設計かどうかは確かめていません。 | c | SciPy v1.18.1 `_complex.py` で重心を足すと確認。shgo の失敗の原因は SciPy が要る。 |
| book/deep-dive/optimization/l3-3-omc-forward-sensitivity.md:31 | 原因は切り分けていません。 | c | `ida_solver.c` で感度が誤差の判定に入ると確認。単調でない原因は残る。 |
| book/deep-dive/optimization/l3-3-omc-forward-sensitivity.md:113 | 【未確認】IDA が感度の誤差を制御する条件、`C` の感度の誤差が許容誤差と単調でない原因。 | c | `ida_solver.c` 564〜576 行で `IDASetSensErrCon` TRUE を確認。 |
| book/deep-dive/optimization/l3-4-omc-optimize.md:68 | 離散化の次数が違い、評価する点が違うからで、どちらが連続の真の値に近いかは調べていません。 | b | 区間を 4 倍にして np=1・3 を実行。np=3 は動かず、np=1 は動いた。 |
| book/deep-dive/solvers/l2-11-radau-ros-imex.md:17 | この教材の ROS2 は `γ = 1 + 1/√2` として（式は記憶による。 | c | OrdinaryDiffEq.jl の ROS2 の係数と照合し、1 歩の差 2.1e-16 以内。 |
| book/deep-dive/solvers/l2-8-comparison.md:27 | Rosenbrock の類  の表のセル | a | L2-11 の自作の実行で埋めた。 |
| book/deep-dive/solvers/l2-8-comparison.md:43 | Radau IIA  の表のセル | a | L2-11 の自作の実行で埋めた。 |
| book/deep-dive/solvers/l2-8-comparison.md:44 | Rosenbrock の類  の表のセル | a | L2-11 の自作の実行で埋めた。 |
| book/deep-dive/solvers/l2-8-comparison.md:211 | 【未確認】Radau IIA・Rosenbrock の類の 1 刻みの費用と DAE の扱い、`gbode` と個別の RK の名前の対応、`dassl` の元のコード（DASPK | b | gbode の名前一覧（ソース）と 9 方法の実行で対応を埋めた。 |
| book/deep-dive/solvers/l3-3-libraries.md:79 | DASPK2.0 を C に変換したもの  の表のセル | c | `dassl.c` が DDASKR を呼ぶことを確認。S178: Cdaskr（OpenModelica の DDASKR、固定の版 dfc66f9）の README が DASKR を DASPK の変種と書くと確認。マニュアルの「DASPK2.0」が DDASKR の元の版を指すかは残る（【未確認】）。 |
| book/deep-dive/solvers/l3-3-libraries.md:85 | OpenModelica の `cvode` と `ida` が組み込む SUNDIALS の版は、確かめていません。 | b | `libomcsimulation` の共有ライブラリの版（CVODE・IDA 5.4.0）を一覧にした。 |
| book/deep-dive/solvers/l3-7-master-algorithm.md:36 | 微分が効くかは【未確認】です。 | c | `fmu2_model_interface.c` で `fmi2DoStep` が入力を 1 階微分で外挿すると確認（FMU は未実行）。 |
| book/start/browser.md:18 | 利用条件や、止まったときの約束は見つけられませんでした【未確認】。 | c | Playground の README と手引きに利用条件の記述がないことを確認。 |
| book/start/browser.md:78 | それでも、古い版のディレクトリがいつまで残るかは分かりません【未確認】。 | c | Playground の README に保存期間の記述がないことと、自己ホスト用の zip を確認。 |
| book/start/browser.md:92 | 将来も使えるかは【未確認】）。 | c | 最新ビルドのソースのコメントにも `?config=` があると確認（将来の約束ではない）。 |
| book/start/browser.md:97 | 【未確認】: Playground の利用条件・負荷の上限・継続の約束、`?config=` の `data:` が将来も通るか、古い版のディレクトリの保存期間、Safari・Fi | c | Playground の README に保存期間の記述がないことを確認。 |
| book/deep-dive/optimization/l1-12-stop-scale-start.md:107 | 【未確認】Ipopt が `acceptable_tol` を使うときの反復の数（`acceptable_iter`）の既定。 | b | S194: 既定は 15。`tol` を届かない値にして書かないと 15 反復で止まり、15 と書いても同じ、3・8 と書けば 3・8 反復（omc 1.28.0-dev.beta.2（1.27.2 は未導入で再実行できない）、acceptable_iter.csv）。ページの出典の行に反映。文書の記述との照合は未。 |
| book/deep-dive/optimization/l1-13-validate-fit.md:35 | 残差が自己相関を持つと、区間の式が前提にする「独立」が崩れ、かつ推定値が偏るためです（偏りと狭さの寄与は切り分けていません）。 | a | S194: ページの説明（独立が崩れ、狭くなる）は当たらない。300 通りで式の標準偏差は推定値のばらつきの 1.35〜2.06 倍（広め）、推定値の中心は真値から 4.1〜16.8 標準偏差ずれる（偏り）。中心を基準にした被覆は 98〜100 %（interval_decomposition.csv）。ページを直した。 S195: 4.1〜16.8 は推定値のばらつきを単位にした値で、式の標準偏差を単位にすると 3.0〜8.1 倍。別の種でも同じ絵（interval_reseed.csv）。ページの単位を直した。 |
| book/deep-dive/optimization/l1-4-search-methods.md:90 | 事象（切り替え）や不連続を含むモデルでは、もっと大きくなりえますが、測っていません【未確認】。 | a | S194: 切り替えが標本の間にあると、目的関数の誤差は約 13 倍、勾配の相対誤差は刻み 1e-8 で 1.5e-01（滑らかな例 1.8e-04〜6e-07）。1 つの例（switch_noise.csv）。ページを直した。 |
| book/deep-dive/optimization/l1-7-pareto-front.md:54 | この違いが出る理由（2 乗にすると前線が凸になりやすいのか）は、調べていません。 | a | S194: 逸脱の前線は直線に近く（隣の設計を結ぶ弦の傾き 4.85〜6.21）、S2 は曲がっている（0.26〜373.7）。逸脱を 1.5 乗以上にすると 15 設計とも選ばれ、2 乗に限らない（pareto_power.csv、pareto_chords.csv）。ページを直した。 |
| book/deep-dive/optimization/l1-8-monte-carlo.md:69 | ラテン超方格（L1-1）は、同じ点数で平均の誤差を無作為より下げうる配置ですが、分位点の精度への効きはこの教材では測っていません【未確認】。 | a | S194: 行はすでに答え済み（500 回の繰り返しで、分位点への効きは平均より小さく、裾ほど小さい）。台帳の更新漏れ。残りは 107 行の「利得 1 つだけ」（入力 2 つ）。 |
| book/deep-dive/optimization/l2-10-experiment-design.md:94 | この 2 つの族では公称値に鈍感で、ほかの族は確かめていません。 | a | S194: C・G を 0.25〜4 倍にしても、矩形波の周期とパルスの長さの最良は動かない。デューティ比とランダム 300 本の族は、公称値が端（C が 0.25 倍、G が 4 倍）のときだけ動き、真のプラントでの効率は 94〜96 %（nominal_design.csv）。ページに反映。 S195: 矩形波の 21600 s は探した範囲の端（観測の全体の長さ）で、動かないのは強い結果でない。パルスの 4.5 時間は端でない（nominal_edge.csv）。ページを直した。 |
| book/deep-dive/optimization/l2-5-bayes.md:70 | ガウス分布の目標だけの結果で、尾根のある事後分布は確かめていません。 | a | S194: 尾根のある事後分布（7 点の窓）では、10 種の乱数で最適な提案幅 l は約 3（ガウスは 2.38）。最適の受理率は約 26 %（ridge_scale.csv）。ページに反映。 S195: 10 種すべてで、尾根では l = 3 が 2.38 より高く、ガウスでは 2.38 が高い（対応のある比較）。文の範囲を「この窓の尾根」に弱めた。 |
| book/deep-dive/optimization/l2-5-bayes.md:116 | 原因は切り分けていません。 | a | S194: 600 回で被覆は 85 %（G 512、C 508）。偶然ではない（3.8 標準偏差下）。チェーンを 5 倍にしても同じ、事前分布を広げると下がる（tau 3: 474、10: 437）。真値を事前分布から引くと 540 / 600（bayes_coverage_runs.csv）。ページに反映。 S195: 別の種（61000 から）でも同じ向き（bayes_reseed.csv）。事前分布から引く行は tau = 1 だけ（tau 3・10 は真値が桁外れで数値が壊れる）。 |
| book/deep-dive/optimization/l3-1-omc-override-sweep.md:56 | 従属していても、束縛が定数に畳まれる（`e` が評価済みで、`g` の式が定数になる）ときは変えられる、と読めますが、原因は切り分けていません。 | b | S194: 17 通りの束縛で、変えられるパラメータを含まなければ変えられる。`Evaluate` は原因でない（omc 1.28.0-dev.beta.2（1.27.2 は未導入で再実行できない）、override_map.csv）。ページに反映。 |
| book/deep-dive/optimization/l3-4-omc-optimize.md:48 | 原因は切り分けていません。 | b | S194: 同じファイルと手順を omc 1.28.0-dev.beta.2（1.27.2 は未導入で再実行できない） で動かすと `objective=-x2` は -0.5578 で `isMayer` と一致。版の違いと読める。ページと演習 L3-4-1 を直した。 |
| book/deep-dive/optimization/l3-4-omc-optimize.md:108 | 【未確認】`objective=` が効かない原因（手順の誤りか、この版の挙動か）。 | b | S194: 上と同じ。`x2(finalTime)` の形は omc 1.28.0-dev.beta.2（1.27.2 は未導入で再実行できない） でも読めない（objective_forms.csv）。1.27.2 での再実行は未。 |
| book/deep-dive/solvers/l1-4-order-accuracy.md:95 | 非常に細かい刻みの結果を基準にするなどの方法があります（方法の詳細は L2-2 以降にあり、【未確認】の部分があります）。 | a | S194: ロジスティック方程式で、より高次の方法（RK4 の細かい刻み）を基準にすれば厳密解の次数と小数 2 桁で一致。同じ方法の h/2 の基準ではオイラー 1.60。基準なしの三つの刻みは 1.04（reference_order.csv）。ページに反映。 |
| book/deep-dive/solvers/l1-8-choosing.md:100 | 公式が `gbode` を勧めているわけではなく、ほかのモデルは調べていません。 | b | S194: ほかの 5 モデル × 2 つの許容誤差（10 通り）で `gbode`（esdirk4）の最大差は dassl・cvode より小さく、`f` は dassl の 2.2〜4.3 倍（omc 1.28.0-dev.beta.2（1.27.2 は未導入で再実行できない）、gbode_other_models.csv）。ページに反映。 |
| book/deep-dive/solvers/l1-9-initialization.md:125 | 【未確認】`Heater` 以外の非線形の初期化での omc の挙動。 | b | S194: 3 モデル × 5 つの `-nls` × 8 開始値の 120 通りで 119 通りが成功。失敗は `-nls=newton` の、ヤコビアンが 0 の開始値だけ（omc 1.28.0-dev.beta.2（1.27.2 は未導入で再実行できない）、init_other_models.csv）。ページに反映。1.27.2 は【未確認】のまま。 |
| book/deep-dive/solvers/l2-10-sparse-krylov.md:68 | この教材では確かめていません [788]）。 | a | S194: ポアソン行列で、自然順の帯 Cholesky と前処理なしの CG の演算数を数えた。1 次元は 3000 倍 Cholesky が少なく、2 次元は n = 4096 で並び、3 次元は n = 216 で CG が 2.6 倍少ない（direct_vs_cg.csv。並べ替えと前処理は未）。ページに反映。 S195: 帯 Cholesky を乗加算、CG を flop で数えていて、比が 2 倍ずれていた。乗加算にそろえると、1 次元は Cholesky が 1600 倍少なく、2 次元は n = 1024 で並び（n = 4096 は CG が 1.8 倍少ない）、3 次元の n = 216 は CG が 5.2 倍少ない。ページと CSV を直した。 |
| book/deep-dive/solvers/l2-10-sparse-krylov.md:70 | これらがモデルの代数方程式の線形系を指すのか、`dassl` の Newton 行列も含むのかは、確かめていません【未確認】。 | b | S194: `-ls` は代数方程式の線形系にだけ働く。200 状態の ODE は旗で不変（歩数 252・`f` 302・ヤコビアン 40）。40 未知数の線形系は旗で選ばれる解法が変わる。`-ls=umfpack` はこの omc で実行失敗（omc 1.28.0-dev.beta.2（1.27.2 は未導入で再実行できない）、ls_scope.csv）。ページに反映。 S195: ida・cvode でも `-ls` は ODE を変えない（最大差 0）。対照の `-idaLS=spgmr` は歩数を 253 から 1511 に変える（ls_other_solvers.csv）。ページの【未確認】（`dassl` の Newton 行列）は答え済みにして消した。 |
| book/deep-dive/solvers/l2-11-radau-ros-imex.md:121 | 別の問題では確かめていません。 | b | S194: 5 モデル × 2 つの許容誤差の 10 通りすべてで、radauIIA3 の `f` は esdirk4 より少ない。歩数は Chain・Linear2 で多く、Robertson はヤコビアンの回数が多い（omc 1.28.0-dev.beta.2（1.27.2 は未導入で再実行できない）、gbode_other_models.csv）。ページに反映。 |
| book/deep-dive/solvers/l2-2-dormand-prince.md:104 | この結果はこの問題の 1 つの実行に限り、見積もりが保守的になる傾向が一般に成り立つかは確かめていません。 | a | S194: |y5−y4| が y5 の真の誤差以上になるのは刻みが小さいときだけ。ページの問題で λh = 5 では比 0.79、van der Pol・Lotka–Volterra の大きな刻みでも下回る。見積もりは y4 の誤差を追う（estimator_ratio.csv）。ページを直した。 S195: 反例の `λh = 5` は安定の限界 3.3 の外で、刻み制御は採用しない。採用された歩での反例は van der Pol（rtol 1e-6 で 103 歩中 3 歩）（estimator_accepted.csv）。ページの例を直した。 |
| book/deep-dive/solvers/l2-8-comparison.md:41 | BDF 1〜6  の表のセル | a | S194: 定刻み BDF 1〜4 を線形の DAE（index 1〜3、厳密な出発値）で測った。index 2 の y2 は k 次。index 3 の y3 は BDF1・2 で 1 次、BDF3・4 で 3 次（bdf_index.csv。1 例）。表のセルに反映。 S195: index 3 の y3 の「1 次」は、厳密な出発値から始めた始動の歩の誤差で、始動の後の BDF2 は 2 次（bdf_startup.csv）。セルを直した。 |
| book/deep-dive/solvers/l3-10-fixed-realtime.md:72 | ただし、強い非線形や大きな刻みでは確かめていません。 | a | S194: 5 つの問題（鎖 κ = 50・5e3・5e5、y'=-y³、Robertson）で、1 回で打ち切った Newton は発散しなかった。精度は落ちる（κ = 5e5、4 歩で 0.176、収束まで回すと 6.6e-05）（newton_cut.csv）。ページに反映。 S195: 歩ごとにヤコビアンを作り直した（線形陰的 Euler）場合の話。最初の歩のものを使い続けると κ = 5e3 以上で発散（newton_stale.csv）。ページに条件を足した。 |
| book/deep-dive/solvers/l3-5-fmu-embedded-solvers.md:40 | ## CVODE の許容誤差（21 章の【未確認】） | c | S194: 見出しは、ページ自身が答え済み（CVODE の許容誤差 1e-6 を FMU の中身から読んだ）。台帳の更新漏れ。 |
| book/deep-dive/solvers/l3-5-fmu-embedded-solvers.md:42 | 21 章は、CVODE 版の許容誤差を【未確認】としていました。 | c | S194: 同上。21 章の【未確認】はこのページで答え済み。 |

## 残した文

| path:line | 何が未確認か | 種類 | 理由と、解消に要るもの |
| --- | --- | --- | --- |
| book/appendix/notebooks/jupyter.md:108 | 【未確認】ブラウザの画面（Jupyter Notebook・JupyterLab）でノートを開いて操作したときの見え方。 | d | GUI を実行していない。画面を操作できる環境で解消 |
| book/appendix/notebooks/marimo.md:91 | 【未確認】marimo の最新の版（固定は 0.26.0）。 | d | 最新版・公式 HTML・外部の記述の現状は、取得の許可または別の版の実行体が要る |
| book/appendix/notebooks/omnotebook.md:26 | Windows と macOS の配布に何が入るかは【未確認】です。 | d | この機械（Linux）で試せない。該当の OS で実行すれば解消 |
| book/appendix/notebooks/omnotebook.md:50 | 画面でどう見えるかは未確認です。 | d | GUI を実行していない。画面を操作できる環境で解消 |
| book/deep-dive/optimization/l1-1-sweep-and-doe.md:124 | 【未確認】ラテン超方格の原論文の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-10-surrogate.md:104 | 【未確認】[426]・[427] の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-11-cost-reproducibility.md:46 | 理想の 4 倍・8 倍に届かないのは、起動と、ほかのプロセスとの CPU の取り合いのためと考えられます（切り分けていません）。 | u | S194: 試したが未解明。起動の費用（0.01〜0.1 s）、ほかのプロセス（なし、idle 95 %）、仕事の割り振り（16 本を 4 で割り切れる）は原因でない。4 並列で 1 つの仕事が 1.36 倍遅くなる。論理 CPU の割り当て（1 コア 1 つか 2 つか）で差は 4.5 %。原因は未解明で、VM の下の CPU の構造が見えないため（parallel_record.csv、parallel_pinned.csv）。ページを直した。 S195: 「ほかのプロセス（なし、idle 95 %）」は測る前の記録で、測定中の負荷は未記録。負荷を記録して 4 回測り直すと、4 並列の 1 つの仕事は 1.1〜1.4 倍で、負荷の重さとの関係は見えない（parallel_load.csv）。ページを直した。 |
| book/deep-dive/optimization/l1-11-cost-reproducibility.md:124 | 【未確認】[395] の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-12-stop-scale-start.md:41 | 解には着いていても、勾配の丸め誤差が、スケールした 1e-6 より大きくなったためと考えられます（切り分けていません）。 | a | S178 で解消: 勾配の丸めではなく、目的関数の丸めで直線探索が x を動かさない（停止点の元の単位の勾配 8.48e-9、f の丸めの変化 3.2e-15 に対し予測の減少 1.6e-20、絶対許容 1e-6 に届くのは s が約 118 未満）。ページを直した。 |
| book/deep-dive/optimization/l1-13-validate-fit.md:92 | 【未確認】[821]〜[824] の本文（`d` の分布と判定の表、交差検証の有効性の条件）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-14-multifidelity-rl.md:100 | 【未確認】[851]〜[854] の本文（多忠実度の補正の理論、Q 学習の収束の条件、建物への適用の実績）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-15-noise-events.md:111 | 階層・イベントの記述の有無は確かめていないので、上の結果は手元の実行で、手引きの記述ではない）。 | d | S194 で (d) へ: 一次資料（手引きの階層・イベントの記述）の取得が要る。実験では切れない |
| book/deep-dive/optimization/l1-15-noise-events.md:112 | 【未確認】[855]・[856] の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-2-sensitivity.md:121 | 本文の `μ*` は後の文献の定義で、原論文の記述ではない【未確認】）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-2-sensitivity.md:123 | 【未確認】Morris の `μ*` の定義の出どころ、刻みの目安 `√ε`・`ε^(1/3)` の教科書の記述（一般論として書いた）、OpenModelica の感度が階層モデル | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-3-identification.md:123 | 【未確認】教科書の本文（上の [341]）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-4-search-methods.md:131 | 【未確認】教科書・原論文の本文（[340]・[341]）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-5-gradient-methods.md:117 | 【未確認】[380]〜[386]・[341] の本文（更新式の導出・収束の理論）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-6-global-methods.md:50 | 保証のある方法（分枝限定など）は、ここでは扱いません【未確認】。 | d | S194 で (d) へ: 範囲の宣言（保証のある方法を扱わない）。実験の対象でない |
| book/deep-dive/optimization/l1-6-global-methods.md:97 | 【未確認】[387]・[388] の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-7-pareto-front.md:127 | 【未確認】教科書・原論文の本文（[420]・[421]）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-8-monte-carlo.md:107 | 【未確認】[391] の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l1-9-multistep-mpc.md:51 | 16 刻みで戻る原因は切り分けていません。 | a | S178 で解消: 1 日の終わりを越えて予報を 24 時間周期で繰り返す先読みが原因。終わりで切ると N = 8・16・24 の逸脱は 12.6934 でそろう。許容 1e-9 でも 12.749 で原因ではない。ページを直した。 |
| book/deep-dive/optimization/l1-9-multistep-mpc.md:114 | 【未確認】[422]〜[424] の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-1-least-squares-qr-svd.md:147 | 【未確認】[520]・[521]・[525] の本文（誤差の目安 `ε κ` と `ε κ²`、正則化の理論）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-10-experiment-design.md:33 | 最初の立ち上がりは `C` に、そのあとの冷える区間は `G` に効き、2 つが別々の時間に現れるため、分けて決まると考えられます（切り分けていません）。 | a | S178 で解消: 3 時間のパルスの情報は、C の 83 % が加熱中、G の 84 % が冷却中から来る。ページに書いた。 |
| book/deep-dive/optimization/l2-10-experiment-design.md:75 | 切ったあとの冷える区間が短くなり、`G` を決める情報が減るためと考えられます（切り分けていません）。 | a | S178 で解消: 理由は『G の情報が減る』ではない。G の情報は 3579、4219、4365 と増え、G と C の相関が -0.58、-0.75、-0.85 と強まって sd_G が上がる。ページを直した。 |
| book/deep-dive/optimization/l2-10-experiment-design.md:128 | 【未確認】[826]・[827] の本文（D 最適の定義の細部、動的モデルの設計の標準の方法）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-11-uncertain-opt.md:108 | 【未確認】[828]〜[831] の本文（SAA の収束の条件、確率制約の標本近似の保証、「最悪の場合」の集合の作り方）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-12-mixed-integer.md:95 | 【未確認】[845]〜[847] の本文（分枝限定法の収束の条件、切除平面との組合せ、計算の複雑さの結果）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-13-state-estimation.md:103 | 【未確認】[848]〜[850] の本文（フィルタの最適性の条件、MHE の安定性の結果）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-2-kkt-sqp-interior-point.md:116 | Ipopt の実装は読んでおらず（[504] は書誌のみ）、差の理由は調べていません。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-2-kkt-sqp-interior-point.md:160 | 【未確認】[341]・[526]〜[530] の本文（KKT の前提条件、感度、`m μ` の式）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-3-adjoint.md:80 | これは一般論で、ここでは試していません【未確認】。 | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/optimization/l2-3-adjoint.md:120 | 【未確認】[571]〜[573] の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-4-sobol.md:125 | 【未確認】[574]〜[576]・[342] の本文（分散分解の条件、推定式の導出、収束の速さ）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-5-bayes.md:60 | `2.38/√d` は本文の式として知られますが、本文は未取得なので、数値で確かめました。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-5-bayes.md:162 | Project Euclid の本文は、ボット確認の応答が返り、取得できなかった（【未取得】）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-5-bayes.md:168 | 【未確認】[625]〜[633] の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-6-gp-bo.md:66 | Nelder–Mead 法は 16 回のうち 2 回、最大が 2117.5 のまま動きませんでした（出発点が `J` の平らな領域に入ったためと考えられますが、切り分けていません） | a | S178 で解消: 最初の辺（+0.25）が立方体の外へ出て、外の点を縁へ寄せて評価するため、36 回のうち 35 回が外で重複 16・29 回。内向き（-0.25）なら差 0.04・0.72。ページを直した。 |
| book/deep-dive/optimization/l2-6-gp-bo.md:146 | 【未確認】[634]〜[639] の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-7-shooting.md:32 | 大きな問題ほど疎な形が有利になるという一般論は、教科書にあります [580]・[581]（未読【未確認】）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-7-shooting.md:63 | 区間ごとの計算を並列にできる利点も言われます【未確認】。 | d | 該当のライブラリ・実行体・環境が手元にない、または追加依存が要る |
| book/deep-dive/optimization/l2-7-shooting.md:101 | 【未確認】[422]・[580]〜[584] の本文（多重射撃が不安定な系に強い理由、並列の利点、疎な形の有利さ）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-8-nsga2.md:102 | 【未確認】[421]・[641] の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l2-9-constraints.md:147 | 【未確認】[341] の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l3-1-omc-override-sweep.md:111 | 【未確認】変えられない理由の内部（`isValueChangeable` が偽になる条件の網羅）。 | u | S194: 試したが未解明。17 通りの束縛の実験の範囲では規則が書けるが、`isValueChangeable` のソースでの条件の網羅は読んでいない。 |
| book/deep-dive/optimization/l3-10-commercial-more.md:48 | 取得できなかったので、SimulationX については何も書きません（未取得）。 | d | 商用ツール・403 のサイト。ライセンスまたは取得許可があれば解消 |
| book/deep-dive/optimization/l3-10-commercial-more.md:72 | 取れなかったことを、機能が無いことと読む: SimulationX は 403 で未取得。 | d | 商用ツール・403 のサイト。ライセンスまたは取得許可があれば解消 |
| book/deep-dive/optimization/l3-10-commercial-more.md:90 | 【未確認】SimulationX の最適化機能（403 で未取得）。 | d | 商用ツール・403 のサイト。ライセンスまたは取得許可があれば解消 |
| book/deep-dive/optimization/l3-11-ad-fmi3.md:104 | 【未確認】[843] の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/optimization/l3-15-libs-run.md:217 | 【未確認】SciPy の差分進化が自作より 200 評価で成功率が高い原因。 | d | 該当のライブラリ・実行体・環境が手元にない、または追加依存が要る |
| book/deep-dive/optimization/l3-2-fmi-flags.md:89 | 別のモデルで返るかは【未確認】）。 | u | S194: 試したが未解明。4 モデル × 2 つの旗の FMU 8 本は、どれも `providesDirectionalDerivative` が false で、「Function not implemented」の文言を持つ（omc 1.28.0-dev.beta.2（1.27.2 は未導入で再実行できない）、fmu_directional.csv）。FMU は呼んでいないので、返るかは未。 |
| book/deep-dive/optimization/l3-2-fmi-flags.md:139 | 【未確認】`tunable` のパラメータの実際の挙動。 | d | S194 で (d) へ: FMI 3.0 の FMU は omc が書き出せず、`tunable`・`fmi2SetFMUstate` の呼び出しは FMI の呼び出し口を自前で書く必要があり、FMPy も使えない |
| book/deep-dive/optimization/l3-5-om-tools.md:12 | ## 確かめたこと、確かめていないこと | d | S194 で (d) へ: 見出し。OMPython は依存を増やさない方針で入れていない |
| book/deep-dive/optimization/l3-5-om-tools.md:59 | それが GitHub の OMSens（Python）の全体を含むかは【未確認】です。 | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/optimization/l3-5-om-tools.md:113 | 【未確認】`libomsensplugin.so` と GitHub の OMSens（Python）の関係の範囲。 | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/optimization/l3-6-py-libs.md:224 | 【未確認】SciPy の `trf` の中身と SLSQP・`shgo` の内部。 | d | 該当のライブラリ・実行体・環境が手元にない、または追加依存が要る |
| book/deep-dive/optimization/l3-7-commercial.md:19 | その手引きは取得していないので、最適化の算法の名前は【未確認】です。 | d | S194 で (d) へ: 商用ツールの手引き。手元にない |
| book/deep-dive/optimization/l3-7-commercial.md:71 | 同じ入力から同じ数字が出るかは確かめていません。 | d | S194 で (d) へ: 商用ツール。手元にない |
| book/deep-dive/optimization/l3-7-commercial.md:91 | SimulationX は 403 で未取得のままです。 | d | 商用ツール・403 のサイト。ライセンスまたは取得許可があれば解消 |
| book/deep-dive/optimization/l3-7-commercial.md:104 | 算法の名前は確かめていません。 | d | S194 で (d) へ: 商用ツール。手元にない |
| book/deep-dive/optimization/l3-7-commercial.md:135 | 【未確認】商用ツールの実行結果（未実行）。 | d | 商用ツール・403 のサイト。ライセンスまたは取得許可があれば解消 |
| book/deep-dive/optimization/l3-8-boptest-genopt.md:69 | BOPTEST の license は【未確認】で、条件の詳細は各リポジトリの文面を読んでください。 | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/optimization/l3-8-boptest-genopt.md:87 | 「古いから動かない」: 最後の push が 2016 年であることは事実ですが、動くかは確かめていません。 | d | S194 で (d) へ: Java と Docker が要る |
| book/deep-dive/optimization/l3-8-boptest-genopt.md:105 | 【未確認】BOPTEST と GenOpt の実際の動作（Docker・Java を使わず未実行）。 | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/optimization/l3-9-parallel.md:62 | 評価が 19 ms でも 4 並列で 2.6 倍止まりなのは、世代内の個体数 12 が 4 で割り切れて 3 回待つ（理想は 4 倍）ことと、受け渡しと立ち上げのためと考えられます | d | 該当のライブラリ・実行体・環境が手元にない、または追加依存が要る |
| book/deep-dive/optimization/l3-9-parallel.md:117 | 【未確認】[825] の本文（「信じる値で埋める」の名前と式の細部）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l1-1-glossary-map.md:107 | 【未確認】「どの層の問題かの切り分けの順序」は筆者の整理で、一次情報では確かめていません。 | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/solvers/l1-10-clocks.md:100 | 【未確認】OpenModelica でクロックつきモデルがどう実行されるか（旗の説明だけを読んだ）。 | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/solvers/l1-11-beyond-ode.md:114 | 【未確認】[799]〜[803] の本文（収束次数の定義、不連続の扱い、線の方法の安定の議論は、実験の傾きと SciML の文書で確かめた範囲の記述で、教科書の本文とは照合していな | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l1-2-model-to-solver.md:84 | 他のツールの内部の手順は確かめていません。 | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/solvers/l1-2-model-to-solver.md:115 | 【未確認】Pantelides の算法の手順と、BLT・tearing・状態選択の実装（教科書・論文は未読）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l1-3-explicit-implicit.md:108 | 【未確認】DASSL の原版と OpenModelica が呼ぶ DDASKR（根探索つきの後継）の違いの詳細。 | d | S194 で (d) へ: DASSL と DDASKR の違いはソースの比較が要る。一次資料の取得で解消 |
| book/deep-dive/solvers/l1-4-order-accuracy.md:111 | 要約経由で読んだ二次情報で、原文の確認は【未確認】）。 | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/solvers/l1-4-order-accuracy.md:114 | 【未確認】教科書・原論文の本文（上の [313] を含む）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l1-5-stiffness.md:73 | ただし Wikipedia の説明は、この比は剛性の必要条件でも十分条件でもなく、剛性の定義は 1 つに決まらないと書いています [45]（調査では要約経由で読んだ記述で、原文の確 | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/solvers/l1-5-stiffness.md:99 | 【未確認】剛性の定義の諸説（Wikipedia が引く文献の本文を読んでいない）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l1-6-step-control.md:114 | 【未確認】MATLAB・Simulink の許容誤差の既定の記述（この資料では引いていません）。 | d | 商用ツール・403 のサイト。ライセンスまたは取得許可があれば解消 |
| book/deep-dive/solvers/l1-7-dae-events.md:131 | 【未確認】DDASKR の根探索の機能の一次情報（netlib の目録の説明だけ読みました。 | d | 最新版・公式 HTML・外部の記述の現状は、取得の許可または別の版の実行体が要る |
| book/deep-dive/solvers/l1-8-choosing.md:142 | 【未確認】商用ツールの選び方の助言（L3-2 は文書の記述だけ）。 | d | 商用ツール・403 のサイト。ライセンスまたは取得許可があれば解消 |
| book/deep-dive/solvers/l2-1-runge-kutta-butcher.md:105 | RK4 が長く標準の方法であり続けた理由の 1 つは、段数と次数がちょうど釣り合う最後の次数だからです（この理由づけは筆者の整理で、一次情報では確かめていません）。 | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/solvers/l2-1-runge-kutta-butcher.md:141 | 【未確認】根つき木と次数条件の対応の導出、Butcher の段数の障壁の原論文（Wikipedia の記述を引いた二次情報）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l2-10-sparse-krylov.md:111 | 【未確認】GMRES の原論文の本文（「残差が最小」の定義の厳密な形）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l2-11-radau-ros-imex.md:44 | 理由の議論は教科書にあります [314] が、本文を読んでいません【未確認】。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l2-11-radau-ros-imex.md:144 | 【未確認】次数低下の理論（段次数との関係の証明）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l2-12-sensitivity.md:95 | 【未確認】[756] の現在の記述（台帳の記録は S128 の時点）。 | d | 最新版・公式 HTML・外部の記述の現状は、取得の許可または別の版の実行体が要る |
| book/deep-dive/solvers/l2-2-dormand-prince.md:41 | 1980 年の原論文 [324] は書誌しか確認しておらず、原論文との照合は【未確認】です。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l2-2-dormand-prince.md:152 | 【未確認】1980 年の原論文の係数との照合。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l2-3-stability-regions.md:117 | 【未確認】Dahlquist の定理の原論文と証明（Wikipedia の記述を引いた二次情報）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l2-4-multistep.md:154 | 【未確認】Dahlquist の壁の原論文と証明。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l2-5-implicit-newton.md:125 | 【未確認】Curtis・Powell・Reid の原論文（色分けの考え方は自分の実装で確かめました）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l2-6-dae-math.md:138 | 【未確認】Pantelides の算法の原論文の手順（この教材の実装との異同）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l2-7-not-recommended.md:27 | これは Simulink の記述で、Modelica のツールに当てはまるかは確かめていません。 | d | 商用ツール・403 のサイト。ライセンスまたは取得許可があれば解消 |
| book/deep-dive/solvers/l2-7-not-recommended.md:31 | 高 index の DAE に多段法を使ったときの収束の理論は、教科書の話題とされますが、内容は【未確認】です。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l2-7-not-recommended.md:118 | 【未確認】教科書の本文（上記 2 冊）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l2-8-comparison.md:13 | 確かめていないことは【未確認】、動かしていない項目は「測定なし」「未扱い」と書きます。 | d | S194 で (d) へ: 書き方の約束の説明文。実験の対象でない |
| book/deep-dive/solvers/l2-8-comparison.md:66 | 両者の関係は【未確認】です。 | d | S194 で (d) へ: DDASKR と DASPK の版の対応は一次資料が要る |
| book/deep-dive/solvers/l2-8-comparison.md:72 | Dormand–Prince 5(4)  の表のセル | d | S194 で (d) へ: 表のセルの根拠が Rumoca・SciPy。動かさない条件 |
| book/deep-dive/solvers/l2-9-dense-output.md:26 | 論文の本文との照合は【未確認】で、かわりに 2 つを分数のまま検算しました。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l2-9-dense-output.md:119 | 【未確認】Shampine の論文の本文と `P` の照合。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l3-1-openmodelica-solvers.md:72 | `euler` の歩数が多い（99212）理由は未確認です。 | b | S178 で解消（omc 1.27.2、手元、2026-12-23）: 統計の重複。実際の呼び出しは 757 回で、報告の歩数は state event のたびに累積を足し直した値（6 本の実行で式が一致）。ページを直した。上流への報告候補に追記。 |
| book/deep-dive/solvers/l3-1-openmodelica-solvers.md:154 | 最新版は未確認です。 | d | 最新版・公式 HTML・外部の記述の現状は、取得の許可または別の版の実行体が要る |
| book/deep-dive/solvers/l3-1-openmodelica-solvers.md:199 | 【未確認】`-cvode*` の挙動（指定と逆の方法が選ばれる）が最新版で同じか。 | d | 最新版・公式 HTML・外部の記述の現状は、取得の許可または別の版の実行体が要る |
| book/deep-dive/solvers/l3-10-fixed-realtime.md:89 | 【未確認】`-rt` の実際の動作。 | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/solvers/l3-11-parallel-gpu.md:53 | 差の理由（プロセスの起動、メモリ、CPU の共有）は調べていません【未確認】。 | u | S194: 試したが未解明。上と同じ記録。原因の候補のうち起動・競合・割り振りは外れ、VM の CPU の構造は手元で切り分けられない。 S195: 上と同じ（parallel_load.csv）。 |
| book/deep-dive/solvers/l3-11-parallel-gpu.md:59 | この教材では、これらのフラグで速くなるかを確かめていません。 | u | S194: 試したが未解明。`-jacobianThreads` はこの omc の実行体が受け付けず（invalid command line option）、速さを測れない。`--parmodauto` は未実行。1.27.2 では受け付けたかは不明（omc 1.28.0-dev.beta.2（1.27.2 は未導入で再実行できない）、jacobian_threads.csv）。ページに反映。上流の候補として記録。 |
| book/deep-dive/solvers/l3-11-parallel-gpu.md:104 | 【未確認】[808][809] の本文。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l3-12-more-tools.md:13 | 取得できなかったページ（`jmodelica.org` と `www.simulationx.com` の入口は、取得時に 403 でした）は、回避せず未取得として扱います。 | d | 商用ツール・403 のサイト。ライセンスまたは取得許可があれば解消 |
| book/deep-dive/solvers/l3-12-more-tools.md:61 | JModelica 本体（コンパイラ）の公開版の番号と、最後の公開日は、公式の文書で確かめられませんでした【未確認】。 | d | 最新版・公式 HTML・外部の記述の現状は、取得の許可または別の版の実行体が要る |
| book/deep-dive/solvers/l3-12-more-tools.md:97 | 【未確認】`jmodelica.org` と `www.simulationx.com` の入口（403、未取得）。 | d | 商用ツール・403 のサイト。ライセンスまたは取得許可があれば解消 |
| book/deep-dive/solvers/l3-2-other-tools.md:88 | 許容誤差の既定は、この文書群では確かめていません。 | d | S194 で (d) へ: 商用ツールの許容誤差の既定。手元にない |
| book/deep-dive/solvers/l3-2-other-tools.md:105 | Modelon の Radau5ODE・RodasODE・Dopri5 が、Modelon の公開ライブラリ Assimulo の同名の解法 [475] と同じ実装かは【未確認】で | d | 商用ツール・403 のサイト。ライセンスまたは取得許可があれば解消 |
| book/deep-dive/solvers/l3-2-other-tools.md:168 | 【未確認】Dymola のソルバーの一覧（次数・剛さ）の公式の記述。 | d | 商用ツール・403 のサイト。ライセンスまたは取得許可があれば解消 |
| book/deep-dive/solvers/l3-3-libraries.md:69 | RADAU5・DOPRI5・DOP853・RODAS・SEULEX  の表のセル | d | S194 で (d) へ: RADAU5・DOPRI5・RODAS・SEULEX は原本の取得が要り、SciPy・SUNDIALS を直接は動かさない条件 |
| book/deep-dive/solvers/l3-3-libraries.md:71 | 次数や刻み制御の細部は【未確認】です。 | d | S194 で (d) へ: 同上 |
| book/deep-dive/solvers/l3-3-libraries.md:111 | 対応は名前と方法の系統までで、同じ入力から同じ数字が出るかは確かめていません。 | d | S194 で (d) へ: 同上。同じ入力から同じ数字が出るかは、これらのライブラリを動かす必要がある |
| book/deep-dive/solvers/l3-3-libraries.md:156 | 【未確認】RADAU5・DOPRI5・RODAS・SEULEX の原本の記述。 | d | S194 で (d) へ: 同上。原本の記述が要る |
| book/deep-dive/solvers/l3-4-rumoca-solvers.md:28 | 27 章の【未確認】（CI の Decay がどの方法だったか）は、BDF らしいと推定できます。 | d | 該当のライブラリ・実行体・環境が手元にない、または追加依存が要る |
| book/deep-dive/solvers/l3-4-rumoca-solvers.md:55 | Stiff2 の velimplicit は、`--dt` 0.001 だけ 0.1323 と大きくなりました（原因は調べていません）。 | a | S178 で解消（Rumoca は未実行）: velimplicit は内部の固定刻み 1 ms（ソースの既定）の後退 Euler で、--dt は出力の時刻だけを選ぶ。再計算が記録の 3 つの最大誤差に一致。ページを直した。 |
| book/deep-dive/solvers/l3-4-rumoca-solvers.md:109 | 上の実行結果が v0.11.x でも同じかは【未確認】です。 | d | 該当のライブラリ・実行体・環境が手元にない、または追加依存が要る |
| book/deep-dive/solvers/l3-4-rumoca-solvers.md:154 | 【未確認】v0.11.x の実行体での結果。 | d | 該当のライブラリ・実行体・環境が手元にない、または追加依存が要る |
| book/deep-dive/solvers/l3-5-fmu-embedded-solvers.md:8 | 1.27.2 の FMU の積分法（Euler、CVODE）を、通信刻みを振って比べた結果と、21 章の【未確認】（CVODE の許容誤差）の答え | d | 該当のライブラリ・実行体・環境が手元にない、または追加依存が要る |
| book/deep-dive/solvers/l3-5-fmu-embedded-solvers.md:97 | OpenModelica 本体のライセンスが FMU の再配布にどう及ぶかは、調べていません（法的な判断ではありません）。 | d | 該当のライブラリ・実行体・環境が手元にない、または追加依存が要る |
| book/deep-dive/solvers/l3-5-fmu-embedded-solvers.md:141 | 【未確認】FMI 2.0.5 の節番号（4.1.1・4.1.2・4.2.2・4.3.1）は、原文の見出しの並びから数えました。 | d | S194 で (d) へ: 公式 HTML の節番号の照合。一次資料の取得が要る |
| book/deep-dive/solvers/l3-5-fmu-embedded-solvers.md:141 | 公式 HTML の目次では確かめていません。 | d | 最新版・公式 HTML・外部の記述の現状は、取得の許可または別の版の実行体が要る |
| book/deep-dive/solvers/l3-6-other-fmu-types.md:153 | 【未確認】FMI 3.0.2 の ME のスキーマ（`3_3_model_exchange_schema.adoc`）は 404 で、`needsCompletedIntegrat | d | 該当のライブラリ・実行体・環境が手元にない、または追加依存が要る |
| book/deep-dive/solvers/l3-7-master-algorithm.md:137 | 【未確認】総説の ACM 版（51(3)、2018）の本文（読んだのは arXiv 版の PDF）。 | d | 書籍・論文・規格の本文は取得できない（有償・著作物）。読める版の入手で解消 |
| book/deep-dive/solvers/l3-8-solver-in-other-cae.md:26 | 回路（ngspice）  の表のセル | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/solvers/l3-8-solver-in-other-cae.md:63 | 他の分野は公式文書の記述で、動かして確かめていません。 | d | S194 で (d) へ: OpenFOAM・有限要素の実行体が手元にない |
| book/deep-dive/solvers/l3-8-solver-in-other-cae.md:97 | 【未確認】ngspice の線形ソルバー（行列の解き方）。 | d | 一次情報が無い、またはツール・環境（Docker・Java・実時間）が手元にない |
| book/deep-dive/solvers/l3-9-borrowing-solvers.md:59 | MpCCI など他の連成ソフトは【未確認】です。 | d | 該当のライブラリ・実行体・環境が手元にない、または追加依存が要る |
| book/deep-dive/solvers/l3-9-borrowing-solvers.md:89 | 履歴が残るとなぜ根を見落とすのかは【未確認】です。 | u | S178 で試したが未解明: FMPy 0.3.26 の simulation.py は、連続状態が変わったときだけ solver を初期化し直すと確認した。CVODE の内部で履歴が根の検出を妨げる理由は、FMPy・SUNDIALS を動かせず確かめていない。【未確認】のまま。 |
| book/deep-dive/solvers/l3-9-borrowing-solvers.md:151 | 【未確認】MpCCI・MUSCLE3・DACCOSIM など、preCICE 以外の連成ソフトの公式の記述。 | d | 該当のライブラリ・実行体・環境が手元にない、または追加依存が要る |
| book/start/browser.md:88 | 自動化したブラウザの制約か操作の誤りかは【未確認】）。 | d | GUI を実行していない。画面を操作できる環境で解消 |
