# ノートの文の監査 2026-12-23（S183）

監査: Sonnet 5.5 のワーカー / 日付 2026-12-23 / 対象 `src/marimo/` のノート 62 本（章 36、ソルバー 12、最適化 14）と共有の部品 5 本の、文に直に書いた数字と、理由・因果の文。`main` 45defe2 から切った `feature/s183-notebook-prose-guard`。`path:line` は、直したあとの行番号。

試験（`tests/validation_groups.json` の core）はノートの `.py` を文字として読む（`ast`。marimo を import しない）。これまで試験は、ノートが動くこと、表示する数字が CSV と合うこと、部品の形を見ていた。解説の文に直に書いた数字と理由が、ページ・CSV・関数と合っているかは見ていなかった。

## 先頭に: 見つけた食い違い 4 件

| # | ノートと行 | 内容 | 根拠 | 直したか |
| --- | --- | --- | --- | --- |
| 1 | `src/marimo/ch13_aixlib_order_and_uses.py:117` | 「部屋全体のエネルギー収支は流れた量の 0.01 % 以内で閉じ」。ページは 0.1 % 以内（差は 0.006 %）。桁が 1 つ違う（小さく書いていたので、成り立つ範囲を過大に見せていた） | `book/chapters/13-aixlib.md:78-80`（流れた量 2.7e10 J の 0.1 % 以内。差は 0.004 %・0.006 %） | 直した: 「0.1 % 以内（差は 0.006 %）」。直す前の文は、`tests/test_marimo_prose_numbers.py` が落とす（次の節） |
| 2 | `src/marimo/dd_optimization_identify.py:65` | 「条件数が 1e6〜1e7 に届く多項式の当てはめ」。ページの表は次数 8 が 3.7e6、次数 9 が 4.9e7。1e7 には届くが、上限は 5e7 近い | `book/deep-dive/optimization/l2-1-least-squares-qr-svd.md:46-47` | 直した: 「3.7e6（次数 8）〜4.9e7（次数 9）」 |
| 3 | `src/marimo/dd_optimization_stop_start.py:218` | 「SciPy・Ipopt など他の道具の許容の挙動は、ページも実行していない（未実行）」。SciPy の Nelder–Mead 法・BFGS 法の既定の許容（`xatol`・`fatol` 1e-4、`gtol`）での止まり方は、L3-15 が同じ 33 章の当てはめで実行している（今日の S172 より前の L1-12 の文を写した） | `book/deep-dive/optimization/l3-15-libs-run.md:22-27,40` | 直した: SciPy は L3-15 が既定の許容で実行している（3 つの基準の比較ではない）と書き、Ipopt は未実行のまま。ページ側は下の「ページのほうの誤り」 |
| 4 | `src/marimo/dd_optimization_mpc.py:53-54` | スライド 2 は R = 2 で「N = 4 から先は変わらない」と書く。対話 1 で R = 3・N = 16 を選ぶと逸脱が戻る（12.69 → 12.75）が、ノートには理由が無かった。今日ページが理由を書いた（先読みが 1 日の終わりを越え、予報を 24 時間の周期で繰り返す） | `book/deep-dive/optimization/l1-9-multistep-mpc.md:51`。手元の再計算で R = 3 の逸脱は N = 1・4・8・16・24 で 14.098・12.697・12.689・12.749・12.863、R = 2 は N = 4 以上で 61.557 のまま（スライド 2 の「小数 2 桁では変わらない」は正しい） | 直した: 1 文を足した（数字を直に書かない形） |

加えて、S178 が `dd_solver_events.py:175` の「CVode の 68 回と 106 回は再初期化の欠如」を直したことを、再発防止の STALE の表に入れた（直す前の文は表の断片「再初期化の欠如で 68 回と 106 回だった」で落ちる）。

## ページのほうの誤り（直さず報告）

- `book/deep-dive/optimization/l1-12-stop-scale-start.md:86`「ほかの道具（SciPy など）の許容の挙動は実行していません（未実行）」。L3-15（`l3-15-libs-run.md:40`）は同じ 33 章の当てはめを SciPy の既定の許容誤差（`xatol`・`fatol` が 1e-4）で実行し、対数座標の Nelder–Mead 法が 100.9632 で止まることを書いている。L1-12 に L3-15 への一言（SciPy の既定の許容は L3-15 が実行した）を足すのがよい。ノートは上の 3 のとおり直した。

## 洗い出しの方法と件数

1. 抜き出し（`tests/test_marimo_prose_numbers.py` の `notebook_numbers`）: 各ノート・部品の Python の構文木から、日本語を含む文字列（`mo.md`・表の見出し・ラベル）と `# no-mo:` の行を取り、f 文字列の `{...}` の中（その場の計算値）と docstring を除く。残りの文に直に書いた数字を、(a) 有効数字 3 桁以上、(b) 指数つき（1e-8）、(c) 単位・数え方つき（4 倍、3 s、20 ms、95 %、127 回、4 分の 1）、(d) 版（1.27.2）に分ける。日付と「N 秒ほど」の実行時間の目安は見ない。
2. 照合先: ノートが本文リンクで挙げたページ（章は本文と演習、掘り下げは L 番号のページ）、ノートが挙げた `data/` の CSV、試験の ALLOW（数字 → 根拠の計算 1 行）。単位つきはページに「同じ数 + 同じ種類の単位」があること（時間は s・ms・min・h・秒・時間・日、電力は W・kW を換算）。CSV は単位を持たないので、有効数字 3 桁以上の数字だけ。コードの定数（ノートと共有の部品と、ノートが名を挙げた `src/` の `.py` の数の定数）は、比・回数・割合を除いて、既定の値を写した文（G = 100 W/K、種 157 など）の根拠にする。
3. 直に書いた数字の数と、見つけた食い違い: 下の表。全部で、文に出る数字（桁の小さいものを含む）3970 個、照合した数字 1168 個（掘り下げ 26 本と部品 4 本で 635、章 36 本で 533）、ページにも CSV にもコードにも無く ALLOW に 1 行ずつ根拠を書いたもの 23 行。ALLOW の 23 行は算術の導出（1.414 = √2、65536 = 2^16、種 328 = 129 + 199 など）と、コードやページの数式の中の値（`mu=10.0`、`max(0.2,`）で、ページや CSV に写せないもの。
4. 照合先のどこにも無かった数字は最初の版（単位を見ない）で 26 件、単位と換算を見る版で 108 件、コードの定数と実行時間の目安を除いて 33 件の出現。33 件を 1 件ずつ読んだ。食い違いは上の 1・2 の 2 件。ほか 31 件の出現は算術の導出・コードの定数・ページの数式の中の値で、23 行の ALLOW に根拠を書いた（ch09 の 0.1 % は、ノート自身の CI 基準 `1e-3` の写し、など）。
5. 理由・因果の文: 掘り下げ 26 本と部品 4 本は日本語の理由・因果の語（ため・原因・と見られ・調べ・確かめ・切り分け・【未確認】ほか）を含む文を 186 行抜き出した。章 36 本は【未確認】・調べていない・推測の語を grep で抜き出した。どちらも今日変わったページ（`git diff 9efa129 45defe2 -- book/`）と、ノートを最後に変えたあとにページが変わった 57 組（ノートとページ）の差分と読み比べた。ページが消した古い言い方（「切って確かめてはいません」「16 刻みで戻る原因は切り分けていません」など 17 断片）が今のノートに残っていないことは、STALE の表で見る。残っていたのは上の 3・4 の 2 件。

### ノート別（照合した数字と食い違い）

列: 文に出る数字の個数（桁の小さいものを含む） / 照合した数字 / ALLOW の行 / 食い違い。

| ノート | 数字 | 照合 | ALLOW | 食い違い |
| --- | --- | --- | --- | --- |
| `_dd_optimization.py` | 7 | 3 | 0 | 0 |
| `_dd_optimization_extra.py` | 21 | 15 | 0 | 0 |
| `_dd_solver.py` | 3 | 3 | 0 | 0 |
| `_dd_solver_extra.py` | 16 | 4 | 0 | 0 |
| `ch01_learning_path.py` | 75 | 8 | 0 | 0 |
| `ch02_environment_split.py` | 32 | 2 | 0 | 0 |
| `ch03_declaration_equation_count.py` | 35 | 3 | 0 | 0 |
| `ch04_connection_equations.py` | 64 | 6 | 0 | 0 |
| `ch05_euler_stability.py` | 76 | 23 | 0 | 0 |
| `ch06_package_design.py` | 30 | 0 | 0 | 0 |
| `ch07_msl_usage_map.py` | 47 | 11 | 0 | 0 |
| `ch08_spring_heat_balance.py` | 85 | 35 | 0 | 0 |
| `ch09_pipe_flow.py` | 37 | 8 | 1 | 0 |
| `ch10_room_control.py` | 35 | 15 | 0 | 0 |
| `ch11_pipe_heat_transport.py` | 69 | 35 | 0 | 0 |
| `ch12_ibpsa_core_and_derivatives.py` | 76 | 29 | 0 | 0 |
| `ch13_aixlib_order_and_uses.py` | 76 | 17 | 0 | 1 |
| `ch14_rankine_balance.py` | 35 | 10 | 2 | 0 |
| `ch15_heat_pump_cop.py` | 30 | 3 | 1 | 0 |
| `ch16_library_selection_matrix.py` | 44 | 13 | 0 | 0 |
| `ch17_domain_map.py` | 48 | 4 | 0 | 0 |
| `ch18_fossee_resource_map.py` | 30 | 6 | 0 | 0 |
| `ch19_timeline.py` | 69 | 14 | 0 | 0 |
| `ch20_fmu_anatomy.py` | 39 | 2 | 0 | 0 |
| `ch21_fmu_export_solver.py` | 76 | 42 | 0 | 0 |
| `ch22_fmu_io.py` | 53 | 17 | 0 | 0 |
| `ch23_rust_fmi_order.py` | 37 | 1 | 0 | 0 |
| `ch24_ssp_tree.py` | 19 | 2 | 0 | 0 |
| `ch25_cosim_step.py` | 67 | 12 | 1 | 0 |
| `ch26_openfoam_convergence.py` | 99 | 34 | 0 | 0 |
| `ch27_rumoca_decay.py` | 78 | 32 | 0 | 0 |
| `ch28_controls_step.py` | 55 | 16 | 0 | 0 |
| `ch29_register_encoding.py` | 70 | 11 | 0 | 0 |
| `ch30_priority_array.py` | 73 | 5 | 0 | 0 |
| `ch31_dpt9_quantization.py` | 93 | 38 | 0 | 0 |
| `ch32_integration_clock.py` | 58 | 25 | 0 | 0 |
| `ch33_identification.py` | 50 | 22 | 0 | 0 |
| `ch34_ip_inventory.py` | 18 | 0 | 0 | 0 |
| `ch35_sha256_example.py` | 42 | 13 | 0 | 0 |
| `ch36_capstone_sweep.py` | 69 | 19 | 0 | 0 |
| `dd_optimization_constrained.py` | 79 | 19 | 1 | 0 |
| `dd_optimization_estimation.py` | 76 | 22 | 0 | 0 |
| `dd_optimization_events.py` | 97 | 38 | 1 | 0 |
| `dd_optimization_experiment_design.py` | 87 | 53 | 1 | 0 |
| `dd_optimization_feasible_integer.py` | 106 | 31 | 4 | 0 |
| `dd_optimization_identify.py` | 74 | 23 | 1 | 1 |
| `dd_optimization_mpc.py` | 101 | 19 | 1 | 1 |
| `dd_optimization_pareto.py` | 52 | 5 | 0 | 0 |
| `dd_optimization_robust.py` | 93 | 25 | 1 | 0 |
| `dd_optimization_search.py` | 79 | 26 | 1 | 0 |
| `dd_optimization_sensitivity.py` | 63 | 11 | 1 | 0 |
| `dd_optimization_stop_start.py` | 61 | 12 | 0 | 1 |
| `dd_optimization_sweep.py` | 75 | 33 | 1 | 0 |
| `dd_optimization_validate.py` | 80 | 33 | 0 | 0 |
| `dd_solver_beyond_ode.py` | 75 | 27 | 0 | 0 |
| `dd_solver_clock.py` | 71 | 31 | 0 | 0 |
| `dd_solver_cosim.py` | 69 | 20 | 0 | 0 |
| `dd_solver_dense_output.py` | 56 | 24 | 1 | 0 |
| `dd_solver_events.py` | 73 | 33 | 0 | 0 |
| `dd_solver_explicit_implicit.py` | 69 | 16 | 0 | 0 |
| `dd_solver_init.py` | 71 | 19 | 0 | 0 |
| `dd_solver_order.py` | 40 | 5 | 0 | 0 |
| `dd_solver_scale.py` | 75 | 17 | 0 | 0 |
| `dd_solver_stability.py` | 51 | 12 | 1 | 0 |
| `dd_solver_step_control.py` | 66 | 20 | 2 | 0 |
| `dd_solver_stiff_methods.py` | 95 | 36 | 1 | 0 |

## 試験の範囲と限界

- `tests/test_marimo_prose_numbers.py`（core、SKIP 0、標準ライブラリだけ、約 3.3 秒）。62 本のノートと共有の部品 4 本（`_dd_*`）を全部見る。章と掘り下げで基準を変えなかった（ALLOW が 23 行で収まった）。
- 守れるのは、文に直に書いた数字が、ページ・CSV・コード・ALLOW のどこかにあること。数字がページにあっても、その文脈で正しいかは機械では分からない（ページの別の場所の同じ数字で通る）。単位つきの数字は同じ種類の単位まで見るので、1 の「0.01 %」は落ちる。単位の無い 3 桁の数字は数だけを見る。
- 理由・因果の文は機械で守れない。STALE の表は、ページが消した古い言い方がノートに戻らないことだけを見る。ページを直すたびに、消えた文の断片を足す運用が要る。
- f 文字列の `{...}` の中の値はその場の計算なので見ない。ノートの数字の表示と CSV の照合は、これまでの `tests/test_marimo_dd_*.py` が見ている。
- 直す前のノートで失敗することの確認（実行した、手元）: 13 章（0.01 %）と最適化の同定（1e7）の、直す前の文を一時ファイルに置いて照合すると、数字の 2 件はそれぞれ落ちる。S178 の直す前の `dd_solver_events.py` は数字ではなく理由の文なので STALE の表の断片で落ちる。試験には 13 章の 0.01 % が落ち、0.1 % が通ることを確かめる小さな試験も入れた。

## 検証

- `mise run marimo:check` 相当（`sh scripts/marimo_check.sh`）: `marimo check` 62 本、各ノートのスクリプト実行 62 本、`tests.marimo_strict` 7 件 OK（実行した、手元）。
- `scripts/marimo_browser_check.py`（実ブラウザ。手元の `.venv-browser`）: 直したノート 4 本（ch13・同定・停止基準・MPC）の部品 14 個を全部動かし、14 個とも出力が変わり、既定に戻すと元に戻った。不具合 0。押したボタン 1（同定の「多項式の表を作り直す」）。`--skip-label omc` を付けて実行したが、直したノートに omc のボタンは無く、押さなかった部品は 0。

## 触らなかったもの・未実行

- `book/`（ページの誤りは上の 1 件を報告だけ）、`catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`data/`、`src/Python/`・`src/Modelica/`、requirements、`mise.toml`、`scripts/marimo_browser_check.py`、`log/sessions/`。ノートの部品・セルの構造・ファイル名・本数（62）は変えていない。
- 章のノートの、掘り下げのような理由の文の全文の読み比べは、grep で抜き出した範囲まで。章 36 本のうち、ノートを最後に変えたあとにページ（本文か演習）が変わったのは 01・02・03・05・06・07・08・11・15・19・22・24・25・27・29・32・33・34・35・36 章で、その差分を読み、ノートの該当の文と読み比べた（食い違いは 0 件。差分の多くは出典の番号の付け替えと確認日）。
