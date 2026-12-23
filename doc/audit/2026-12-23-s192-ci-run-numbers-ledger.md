# 教材が「CI の run ○○ の値」と書いた数字の台帳（S192）

2026-12-23。章（`book/chapters/`）・演習（`book/exercises/`）・掘り下げ資料・付録・入口・`README.md`・`doc/reports/STATUS.md`・`src/**/README.md`・`src/marimo/`・図解のソース（`book/figures/explainers/*.src.html`）・`src/Python/figures/`・`src/Python/controls/` が引く run の番号を、機械で全部拾った（386 行、39 種類の run。章だけで 73 行、24 種類）。拾い方は正規表現 `(?<![0-9.])(4[2-8]|5[01])\d{9}(?!\d)`。日付つきの記録（`log/work/`・`doc/sessions/`・日付つきの `doc/reports/`・`doc/audit/`・`doc/plan/` の過去の行・`doc/research/`）、レンダラが作る `.html`、`slides/` は拾っていない（当時の記録・生成物）。`.github/workflows/ci.yml` のコメントが引く run（49783322508・49802544386）も範囲の外（触らない）。

各 run のログは `gh run view <run> --job <job id> --log` で、1 ジョブ 1 回取った（36 ジョブ、26 run）。行を `data/ci-run-numbers-2026-12/ci_log_lines.csv` に写した（253 行）。run・ジョブの成否・所要時間は `gh run view --json` と `gh api …/actions/runs/<id>` で `ci_runs.csv`（39 run）・`ci_jobs.csv` に写した。失敗した run の 1 回目の試行は `gh api …/actions/jobs/<id>/logs`（`gh run view --job` は最新の試行のログを返すので使えない）。S189・S190・S191 が写した分（`data/chapter-fixes-2026-12/`・`data/chapter-run-status-2026-12/`・`data/simplehouse-run-time-2026-12/`）は重ねていない。

## 分類の数（台帳の行。同じ run・同じ数字は場所を並べて 1 行）

| 分類 | 行数 |
| --- | --- |
| 合う | 83 |
| 合う（run は別の文） | 72 |
| 合う（run・ジョブの成否） | 29 |
| 合う（S191 が写した） | 1 |
| 数字が違う（直した） | 1 |
| run が違う（直した） | 2 |
| ログに出ない量 | 4 |
| ログに出ない量（直した） | 2 |
| ログが読めない（消えた・権限） | 0 |
| 合計 | 194 |

## 見つけたこと

- 章が根拠にする run の数字（章の 73 行、24 種類の run）は、ログの値と合った。run の取り違え（S191 の 42466555449 と 42465933711）は、ほかには章に無かった。
- 直したのは 5 件（いずれも章の結論は変わらない）: STATUS の止まりの分数、44457222808 の HTTP 200 の書き方、29 章の S008 と run の組み合わせ、図のコードのコメント、README の 48416949005 の説明（7 回目の試行を足した）。
- ログに出ない量（試験の assert や step の成功が根拠）は 4 件。うち 1 件は、ログに出ない「HTTP 200」を run の値として書いていたので、README と STATUS を直した（2 行）。章の数字を「その run のログの値」と書いたものはどれも、ログの行が CSV にある。
- 失敗・取り消しの run を引いている文は 10 run: 42460129162・42460275835（S016 の失敗）、42461476413（S018 の最初の run）、42465933711・42466173046（S025 の途中）、44449999172・44451724135・44454478529・44457222808（2026-11-19）、48416949005（precice が失敗。ibpsa-aixlib ジョブは success）。どれも文は失敗を失敗と書いている。

## run ごとの台帳（古い run から）

`README.md:79`・`README.md:108`・`doc/reports/STATUS.md:14・15` は 1 行に複数の run の文が入るため、同じ行が run ごとの複数の表に現れる（その run の文だけを見た。直した行は直す前の文で拾っている）。

「値は合う。run は別の文」は、値の形と run の番号が同じ行にあるが、別の文（「。」や README・STATUS の表のセルで区切られる）にあり、試験が文の対を取れない行。値は手でログと照合した。

### run 42457703276

- 2026-11-08、`main`、`f5c2a6a`、push、結論 **success**、5 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `book/chapters/20-fmi.md:96`、`book/chapters/20-fmi.md:97`、`book/figures/explainers/ch20-fmu-anatomy.src.html:124`、`src/Python/figures/fig_fmu_anatomy.py:30` | 9 | fmi／validate_all.py --fmi --ssp | 合う | `fmi_pass` = 9 件（行 334） |
| `book/chapters/19-ide-history.md:136`、`book/exercises/20-fmi.md:58`、`book/figures/explainers/ch20-fmu-anatomy.src.html:123` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、5 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 42457940336

- 2026-11-08、`feature/s010-precice`、`4bd13e7`、workflow_dispatch、結論 **success**、6 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:114`、`doc/reports/STATUS.md:20`、`src/Python/figures/fig_fmu_io.py:30` | 297.316666667 | precice／連成して定常値と比べる | 合う | `precice_T_end` = 297.316666667 K（行 1386） |
| `book/chapters/25-cosimulation.md:91` | 297.316667 | precice／連成して定常値と比べる | 合う（値は合う。run は別の文） | `precice_T_end` = 297.316666667 K（行 1386） |
| `README.md:114`、`book/chapters/25-cosimulation.md:91`、`book/figures/explainers/ch25-cosim-master.src.html:110`、`doc/reports/STATUS.md:20`、`src/Python/figures/fig_cosim_step.py:37` | 5.68e-14 | precice／連成して定常値と比べる | 合う | `precice_error` = 5.68e-14 K（行 1386） |
| `README.md:114`、`doc/reports/STATUS.md:20` | 362 | precice／連成して定常値と比べる | 合う | `precice_rows` = 362 行（行 1386） |
| `book/exercises/25-cosimulation.md:59` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、6 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 42458286935

- 2026-11-08、`feature/s011-openfoam-ci`、`bee2531`、workflow_dispatch、結論 **success**、7 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:115`、`book/chapters/26-openfoam.md:65`、`book/chapters/26-openfoam.md:101`、`book/figures/explainers/ch26-openfoam-exchange.src.html:97`、`doc/reports/STATUS.md:21`、`src/OpenFOAM/solid-slab/README.md:7`、`src/Python/figures/fig_recorded_convergence.py:61`、`src/marimo/ch26_openfoam_convergence.py:112` | 0.1124 | openfoam／教材のケースのまま 100 s | 合う | `slab100_analytic` = 0.1124 K（行 1710） |
| `README.md:115`、`doc/reports/STATUS.md:21`、`src/OpenFOAM/solid-slab/README.md:7` | 4.9e-4 | openfoam／教材のケースのまま 100 s | 合う | `slab100_fv1d` = 0.000491 K（行 1710） |
| `README.md:115`、`doc/reports/STATUS.md:21`、`src/OpenFOAM/solid-slab/README.md:7` | 0.001 | openfoam／定常まで（endTime 20000 s、deltaT 10 s） | 合う | `slab_steady` = 0.001 K（行 1733） |
| `book/exercises/26-openfoam.md:3`、`src/Python/figures/fig_recorded_convergence.py:60`、`src/Python/figures/fig_recorded_convergence.py:62` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、7 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 42458773915

- 2026-11-08、`main`、`a7f5f05`、push、結論 **success**、7 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:79`、`README.md:108` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、7 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 42459071712

- 2026-11-08、`feature/s012-openmodelica-ci`、`a65c0a2`、workflow_dispatch、結論 **success**、8 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:125`、`doc/reports/STATUS.md:30` | 14.6 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_fluid_flow` = 14.62 kg/s（行 599） |
| `README.md:125`、`book/chapters/21-fmu-export.md:91`、`book/chapters/22-python-fmu.md:76`、`book/deep-dive/solvers/l3-5-fmu-embedded-solvers.md:36`、`book/figures/explainers/ch21-fmu-export-solver.src.html:71`、`doc/reports/STATUS.md:30`、`src/marimo/ch21_fmu_export_solver.py:96` | 0.96 | openmodelica／解析解・方程式版・FMU と比べる | 合う | `om_fmu10_err` = 0.96 K（行 600） |
| `README.md:125`、`book/chapters/21-fmu-export.md:91`、`book/deep-dive/solvers/l3-5-fmu-embedded-solvers.md:36`、`book/exercises/21-fmu-export.md:25`、`book/figures/explainers/ch21-fmu-export-solver.src.html:71`、`doc/reports/STATUS.md:30`、`src/Python/figures/fig_solver_om.py:28`、`src/Python/figures/fig_solver_om.py:242`、`src/Python/figures/fig_thermal_plant_euler.py:29`、`src/marimo/ch21_fmu_export_solver.py:96` | 0.0924 | openmodelica／解析解・方程式版・FMU と比べる | 合う | `om_fmu1_err` = 0.0924 K（行 601） |
| `book/figures/explainers/ch08-spring-heat-balance.src.html:80`、`src/Python/figures/fig_modelica_results.py:38`、`src/Python/figures/fig_numerics.py:27` | 3.58e-4 | openmodelica／解析解・方程式版・FMU と比べる | 合う | `om_heat_err` = 0.000358 K（行 594） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 3.6e-4 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_heat_err` = 0.000358 K（行 594） |
| `book/figures/explainers/ch08-spring-heat-balance.src.html:80`、`src/Python/figures/fig_modelica_results.py:40`、`src/Python/figures/fig_numerics.py:29` | 3.99e-4 | openmodelica／解析解・方程式版・FMU と比べる | 合う | `om_heat_parts_diff` = 0.000399 K（行 597） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 4e-4 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_heat_parts_diff` = 0.000399 K（行 597） |
| `book/chapters/05-numerics.md:91`、`book/figures/explainers/ch05-euler-stability.src.html:86`、`src/Python/figures/fig_numerics.py:24` | 2.72e-6 | openmodelica／解析解・方程式版・FMU と比べる | 合う | `om_rc_err` = 2.72e-06 V（行 592） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 2.7e-6 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_rc_err` = 2.72e-06 V（行 592） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 293.650 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_room_band_hi` = 293.650 K（行 598） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 292.650 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_room_band_lo` = 292.650 K（行 598） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 127 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_room_switches` = 127 回（行 598） |
| `book/figures/explainers/ch08-spring-heat-balance.src.html:80`、`src/Python/figures/fig_modelica_results.py:37`、`src/Python/figures/fig_numerics.py:26` | 1.19e-5 | openmodelica／解析解・方程式版・FMU と比べる | 合う | `om_spring_err` = 1.19e-05 m（行 593） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 1.2e-5 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_spring_err` = 1.19e-05 m（行 593） |
| `book/figures/explainers/ch08-spring-heat-balance.src.html:80`、`src/Python/figures/fig_modelica_results.py:39`、`src/Python/figures/fig_numerics.py:28` | 6.11e-16 | openmodelica／解析解・方程式版・FMU と比べる | 合う | `om_spring_parts_diff` = 6.11e-16 m（行 596） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 6e-16 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_spring_parts_diff` = 6.11e-16 m（行 596） |
| `README.md:125`、`doc/reports/STATUS.md:30`、`src/Python/figures/fig_thermal_plant_euler.py:30` | 5.68e-14 | openmodelica／解析解・方程式版・FMU と比べる | 合う | `om_fmu_euler_diff` = 5.68e-14 K（行 600） |
| `README.md:79`、`README.md:108`、`book/chapters/08-basic-models.md:99`、`book/chapters/08-basic-models.md:166`、`book/chapters/20-fmi.md:99`、`book/exercises/21-fmu-export.md:3`、`book/figures/explainers/ch20-fmu-anatomy.src.html:125`、`doc/reports/STATUS.md:14`、`src/Python/figures/fig_fmu_anatomy.py:31`、`src/Python/figures/fig_fmu_io.py:34`、`src/Python/figures/fig_modelica_results.py:7`、`src/Python/figures/fig_numerics.py:23`、`src/Python/figures/fig_solver_om.py:27`、`src/Python/figures/fig_solver_om.py:241`、`src/Python/figures/fig_thermal_plant_euler.py:5`、`src/Python/figures/fig_thermal_plant_euler.py:28`、`src/marimo/ch21_fmu_export_solver.py:6` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、8 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 42459651986

- 2026-11-08、`feature/s014-om-fmu-solver`、`f324c1d`、workflow_dispatch、結論 **success**、8 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:125`、`book/chapters/21-fmu-export.md:100`、`book/deep-dive/solvers/l3-5-fmu-embedded-solvers.md:37`、`book/exercises/21-fmu-export.md:27`、`book/figures/explainers/ch21-fmu-export-solver.src.html:75`、`doc/reports/STATUS.md:30`、`src/Python/figures/fig_solver_om.py:29`、`src/Python/figures/fig_solver_om.py:243`、`src/Python/figures/fig_thermal_plant_euler.py:31`、`src/marimo/ch21_fmu_export_solver.py:110` | 5.79e-4 | openmodelica／解析解・方程式版・FMU と比べる | 合う | `om_cvode10_err` = 0.000579 K（行 620） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 14.6 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_fluid_flow` = 14.62 kg/s（行 615） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 0.96 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_fmu10_err` = 0.96 K（行 616） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 0.0924 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_fmu1_err` = 0.0924 K（行 617） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 3.6e-4 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_heat_err` = 0.000358 K（行 610） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 4e-4 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_heat_parts_diff` = 0.000399 K（行 613） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 2.7e-6 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_rc_err` = 2.72e-06 V（行 608） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 293.650 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_room_band_hi` = 293.650 K（行 614） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 292.650 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_room_band_lo` = 292.650 K（行 614） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 127 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_room_switches` = 127 回（行 614） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 1.2e-5 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_spring_err` = 1.19e-05 m（行 609） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 6e-16 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_spring_parts_diff` = 6.11e-16 m（行 612） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 5.68e-14 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_fmu_euler_diff` = 5.68e-14 K（行 616） |

### run 42460129162

- 2026-11-08、`feature/s016-loop-by-name`、`b9839ab`、workflow_dispatch、結論 **failure**、8 ジョブ（success でないジョブ: openmodelica:failure）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `src/Python/controls/thermal_closed_loop.py:52` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | run が違う（直した） | 「run 42460129162 と 42460275835 で初期の 2 K の差」→ 初期の 2 K の差（first 291.15 K と 293.15 K）が出るのは 42460275835 のログだけ。42460129162 のログに first の欄は無く、最大差 1.42 K だけ（`s016_closed_diff_failed_run`）。先に落ちた試験: `test_the_closed_loop_comment_…` |

### run 42460275835

- 2026-11-08、`feature/s016-loop-by-name`、`68ac53c`、workflow_dispatch、結論 **failure**、8 ジョブ（success でないジョブ: openmodelica:failure）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `src/Python/controls/thermal_closed_loop.py:52` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | 合う（コメントをこの run だけにした） | ログの 632・634 行に `first 291.150000 K`（C 製）と `first 293.150000 K`（Modelica 由来）で、差は 2 K（`s016_first_temp_*`）。失敗した run（FAIL: closed loop ThermalPlantCVODE.fmu differs from the C FMU by 1.42 K） |

### run 42460522590

- 2026-11-08、`feature/s015-openfoam-coupling`、`52afece`、workflow_dispatch、結論 **success**、8 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:116`、`doc/reports/STATUS.md:23`、`src/OpenFOAM/solid-slab/README.md:9`、`src/Python/figures/fig_recorded_convergence.py:42`、`src/Python/figures/fig_solver_cosim.py:26` | 0.098342 | openfoam／収束（100 s。空間は 20→40→80 セルで刻み 0.0125 s、時間はセル 40 で刻み 1→0.5→0.25→0.125 s） | 合う | `conv_space_20` = 0.098342 K（行 1817） |
| `README.md:116`、`doc/reports/STATUS.md:23`、`src/OpenFOAM/solid-slab/README.md:9`、`src/Python/figures/fig_recorded_convergence.py:43`、`src/Python/figures/fig_solver_cosim.py:26` | 0.024771 | openfoam／収束（100 s。空間は 20→40→80 セルで刻み 0.0125 s、時間はセル 40 で刻み 1→0.5→0.25→0.125 s） | 合う | `conv_space_40` = 0.024771 K（行 1818） |
| `README.md:116`、`doc/reports/STATUS.md:23`、`src/OpenFOAM/solid-slab/README.md:9`、`src/Python/figures/fig_recorded_convergence.py:44`、`src/Python/figures/fig_solver_cosim.py:27` | 0.0063351 | openfoam／収束（100 s。空間は 20→40→80 セルで刻み 0.0125 s、時間はセル 40 で刻み 1→0.5→0.25→0.125 s） | 合う | `conv_space_80` = 0.0063351 K（行 1819） |
| `README.md:116`、`doc/reports/STATUS.md:23`、`src/OpenFOAM/solid-slab/README.md:9`、`src/Python/figures/fig_recorded_convergence.py:45` | 3.970 | openfoam／収束（100 s。空間は 20→40→80 セルで刻み 0.0125 s、時間はセル 40 で刻み 1→0.5→0.25→0.125 s） | 合う | `conv_space_ratio_1` = 3.970（行 1820） |
| `README.md:116`、`doc/reports/STATUS.md:23`、`src/OpenFOAM/solid-slab/README.md:9`、`src/Python/figures/fig_recorded_convergence.py:46` | 3.910 | openfoam／収束（100 s。空間は 20→40→80 セルで刻み 0.0125 s、時間はセル 40 で刻み 1→0.5→0.25→0.125 s） | 合う | `conv_space_ratio_2` = 3.910（行 1820） |
| `src/OpenFOAM/solid-slab/README.md:9`、`src/Python/figures/fig_recorded_convergence.py:48`、`src/Python/figures/fig_solver_cosim.py:27` | 0.0069695 | openfoam／収束（100 s。空間は 20→40→80 セルで刻み 0.0125 s、時間はセル 40 で刻み 1→0.5→0.25→0.125 s） | 合う | `conv_time_1` = 0.0069695 K（行 1821） |
| `src/OpenFOAM/solid-slab/README.md:9`、`src/Python/figures/fig_recorded_convergence.py:49`、`src/Python/figures/fig_solver_cosim.py:28` | 0.0034818 | openfoam／収束（100 s。空間は 20→40→80 セルで刻み 0.0125 s、時間はセル 40 で刻み 1→0.5→0.25→0.125 s） | 合う | `conv_time_2` = 0.0034818 K（行 1822） |
| `src/OpenFOAM/solid-slab/README.md:9`、`src/Python/figures/fig_recorded_convergence.py:50`、`src/Python/figures/fig_solver_cosim.py:28` | 0.0017403 | openfoam／収束（100 s。空間は 20→40→80 セルで刻み 0.0125 s、時間はセル 40 で刻み 1→0.5→0.25→0.125 s） | 合う | `conv_time_3` = 0.0017403 K（行 1823） |
| `README.md:116`、`doc/reports/STATUS.md:23`、`src/OpenFOAM/solid-slab/README.md:9`、`src/Python/figures/fig_recorded_convergence.py:51` | 2.002 | openfoam／収束（100 s。空間は 20→40→80 セルで刻み 0.0125 s、時間はセル 40 で刻み 1→0.5→0.25→0.125 s） | 合う | `conv_time_ratio_1` = 2.002（行 1824） |
| `README.md:116`、`doc/reports/STATUS.md:23`、`src/OpenFOAM/solid-slab/README.md:9`、`src/Python/figures/fig_recorded_convergence.py:52` | 2.001 | openfoam／収束（100 s。空間は 20→40→80 セルで刻み 0.0125 s、時間はセル 40 で刻み 1→0.5→0.25→0.125 s） | 合う | `conv_time_ratio_2` = 2.001（行 1824） |
| `README.md:117`、`book/chapters/26-openfoam.md:74`、`book/figures/explainers/ch26-openfoam-exchange.src.html:96`、`doc/reports/STATUS.md:24`、`src/OpenFOAM/solid-slab/README.md:11`、`src/Python/figures/fig_recorded_convergence.py:54`、`src/marimo/ch26_openfoam_convergence.py:111` | 302.793333 | openfoam／連成（run_field.py で foamRun を 10 s ごとに区切り、cold 面の熱流束を 0D の熱容量 1e5 J/K と交換、3000 s） | 合う | `coupling_T0D_end` = 302.793333 K（行 1769） |
| `README.md:117`、`doc/reports/STATUS.md:24`、`src/OpenFOAM/solid-slab/README.md:11`、`src/Python/figures/fig_recorded_convergence.py:57` | 9.7e-6 | openfoam／連成（run_field.py で foamRun を 10 s ごとに区切り、cold 面の熱流束を 0D の熱容量 1e5 J/K と交換、3000 s） | 合う | `coupling_drift_rel` = 9.74e-06（行 1770） |
| `README.md:117`、`doc/reports/STATUS.md:24`、`src/OpenFOAM/solid-slab/README.md:11`、`src/Python/figures/fig_recorded_convergence.py:55` | 1.35799e7 | openfoam／連成（run_field.py で foamRun を 10 s ごとに区切り、cold 面の熱流束を 0D の熱容量 1e5 J/K と交換、3000 s） | 合う | `coupling_hot_wall_J` = 1.35799e+07 J（行 1769） |
| `README.md:117`、`doc/reports/STATUS.md:24`、`src/OpenFOAM/solid-slab/README.md:11`、`src/Python/figures/fig_recorded_convergence.py:59` | 1.9e-5 | openfoam／連成（run_field.py で foamRun を 10 s ごとに区切り、cold 面の熱流束を 0D の熱容量 1e5 J/K と交換、3000 s） | 合う | `coupling_indep_0d` = 1.9e-05 K（行 1773） |
| `README.md:117`、`doc/reports/STATUS.md:24`、`src/OpenFOAM/solid-slab/README.md:11`、`src/Python/figures/fig_recorded_convergence.py:58` | 7.5e-5 | openfoam／連成（run_field.py で foamRun を 10 s ごとに区切り、cold 面の熱流束を 0D の熱容量 1e5 J/K と交換、3000 s） | 合う | `coupling_indep_slab` = 7.49e-05 K（行 1773） |
| `README.md:117`、`doc/reports/STATUS.md:24`、`src/OpenFOAM/solid-slab/README.md:11`、`src/Python/figures/fig_recorded_convergence.py:56` | 1.35798e7 | openfoam／連成（run_field.py で foamRun を 10 s ごとに区切り、cold 面の熱流束を 0D の熱容量 1e5 J/K と交換、3000 s） | 合う | `coupling_stored_J` = 1.35798e+07 J（行 1771） |
| `README.md:117`、`book/chapters/26-openfoam.md:74`、`doc/reports/STATUS.md:24`、`src/OpenFOAM/solid-slab/README.md:11` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | ログに出ない量 | ログに出るのは 300 区間のうち最後の 2 区間（step 299・300、1743・1744 行）だけ。単調な上昇は `check_coupling.py`（docstring 14 行）が確かめ、その step が success |
| `book/chapters/26-openfoam.md:65`、`book/chapters/26-openfoam.md:102`、`book/deep-dive/solvers/l3-8-solver-in-other-cae.md:52`、`book/exercises/26-openfoam.md:3`、`book/exercises/26-openfoam.md:53`、`book/figures/explainers/ch26-openfoam-exchange.src.html:87`、`src/Python/figures/fig_recorded_convergence.py:5`、`src/Python/figures/fig_recorded_convergence.py:41`、`src/Python/figures/fig_recorded_convergence.py:135`、`src/Python/figures/fig_recorded_convergence.py:163`、`src/Python/figures/fig_solver_cosim.py:6`、`src/marimo/ch26_openfoam_convergence.py:72` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、8 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 42460560782

- 2026-11-08、`feature/s016-loop-by-name`、`d08195f`、workflow_dispatch、結論 **success**、8 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:125`、`book/chapters/32-integration.md:127`、`book/chapters/36-integrated-hvac.md:182`、`book/exercises/32-integration.md:59`、`book/figures/explainers/ch32-integration-clock.src.html:85`、`doc/reports/STATUS.md:30`、`src/Python/figures/fig_integration_clock.py:30`、`src/marimo/ch32_integration_clock.py:108`、`src/marimo/ch32_integration_clock.py:172` | 0.0127 | openmodelica／解析解・方程式版・FMU と比べる | 合う | `om_closed_cvode_vs_C` = 0.0127 K（行 634） |
| `README.md:125`、`book/chapters/32-integration.md:127`、`book/chapters/36-integrated-hvac.md:182`、`book/exercises/32-integration.md:59`、`book/figures/explainers/ch32-integration-clock.src.html:85`、`doc/reports/STATUS.md:30`、`src/Python/figures/fig_integration_clock.py:29`、`src/marimo/ch32_integration_clock.py:108`、`src/marimo/ch32_integration_clock.py:172` | 0.0239 | openmodelica／解析解・方程式版・FMU と比べる | 合う | `om_closed_euler_vs_C` = 0.0239 K（行 633） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 5.79e-4 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_cvode10_err` = 0.000579 K（行 631） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 14.6 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_fluid_flow` = 14.62 kg/s（行 628） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 0.96 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_fmu10_err` = 0.96 K（行 629） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 0.0924 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_fmu1_err` = 0.0924 K（行 630） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 3.6e-4 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_heat_err` = 0.000358 K（行 623） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 4e-4 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_heat_parts_diff` = 0.000399 K（行 626） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 2.7e-6 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_rc_err` = 2.72e-06 V（行 621） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 293.650 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_room_band_hi` = 293.650 K（行 627） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 292.650 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_room_band_lo` = 292.650 K（行 627） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 127 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_room_switches` = 127 回（行 627） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 1.2e-5 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_spring_err` = 1.19e-05 m（行 622） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 6e-16 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_spring_parts_diff` = 6.11e-16 m（行 625） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 5.68e-14 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_fmu_euler_diff` = 5.68e-14 K（行 629） |
| `src/marimo/ch32_integration_clock.py:6`、`src/marimo/ch36_capstone_sweep.py:6`、`src/marimo/ch36_capstone_sweep.py:200` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、8 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 42460846215

- 2026-11-08、`feature/s017-cvode-diagnosis`、`53b86d8`、workflow_dispatch、結論 **success**、8 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:125`、`README.md:139`、`doc/reports/STATUS.md:30` | 0.0127 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_closed_cvode_vs_C` = 0.0127 K（行 646） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 0.0239 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_closed_euler_vs_C` = 0.0239 K（行 645） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 5.79e-4 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_cvode10_err` = 0.000579 K（行 643） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 14.6 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_fluid_flow` = 14.62 kg/s（行 640） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 0.96 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_fmu10_err` = 0.96 K（行 641） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 0.0924 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_fmu1_err` = 0.0924 K（行 642） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 3.6e-4 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_heat_err` = 0.000358 K（行 635） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 4e-4 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_heat_parts_diff` = 0.000399 K（行 638） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 2.7e-6 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_rc_err` = 2.72e-06 V（行 633） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 293.650 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_room_band_hi` = 293.650 K（行 639） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 292.650 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_room_band_lo` = 292.650 K（行 639） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 127 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_room_switches` = 127 回（行 639） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 1.2e-5 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_spring_err` = 1.19e-05 m（行 634） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 6e-16 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_spring_parts_diff` = 6.11e-16 m（行 637） |
| `README.md:125`、`doc/reports/STATUS.md:30` | 5.68e-14 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `om_fmu_euler_diff` = 5.68e-14 K（行 641） |
| `README.md:125`、`README.md:139`、`doc/reports/STATUS.md:30` | 0.903 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `s017_cvode_decay_ratio` = 0.9026（行 648） |
| `README.md:125`、`README.md:139`、`doc/reports/STATUS.md:30` | -0.042 | openmodelica／解析解・方程式版・FMU と比べる | 合う（値は合う。run は別の文） | `s017_cvode_first_jump` = -4.21e-02 K（行 648） |

### run 42461476413

- 2026-11-08、`feature/s018-precice-modelica`、`57f04d3`、workflow_dispatch、結論 **failure**、8 ジョブ（success でないジョブ: precice:failure）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `book/chapters/22-python-fmu.md:51`、`book/exercises/22-python-fmu.md:70` | 297.316667 | precice／連成して定常値と比べる（C 製・Modelica 既定・Modelica CVODE） | 合う（値は合う。run は別の文） | `precice_T_end` = 297.316666667 K（行 1419） |
| `book/chapters/22-python-fmu.md:51`、`book/exercises/22-python-fmu.md:70`、`src/Python/figures/fig_fmu_io.py:29` | 248.458 | precice／連成して定常値と比べる（C 製・Modelica 既定・Modelica CVODE） | 合う | `precice_modelica_TEnv_unset_T_end` = 248.458333333 K（行 1420） |
| `book/exercises/22-python-fmu.md:70` | 48.9 | precice／連成して定常値と比べる（C 製・Modelica 既定・Modelica CVODE） | 合う（値は合う。run は別の文） | `precice_modelica_TEnv_unset_error` = 48.9 K（行 1420） |
| `book/chapters/22-python-fmu.md:77`、`book/exercises/22-python-fmu.md:74`、`book/figures/explainers/ch22-fmu-call-flow.src.html:102` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 failure、8 ジョブ、success でないジョブ: precice:failure（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 42461793763

- 2026-11-08、`feature/s018-precice-modelica`、`e794ca6`、workflow_dispatch、結論 **success**、8 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:114`、`doc/reports/STATUS.md:20` | 297.316666667 | precice／連成して定常値と比べる（C 製・Modelica 既定・Modelica CVODE） | 合う（値は合う。run は別の文） | `precice_T_end` = 297.316666667 K（行 1419）；`precice_modelica_TEnv_set_T_end` = 297.316666667 K（行 1420） |
| `book/chapters/22-python-fmu.md:51`、`book/chapters/25-cosimulation.md:91` | 297.316667 | precice／連成して定常値と比べる（C 製・Modelica 既定・Modelica CVODE） | 合う | `precice_T_end` = 297.316666667 K（行 1419）；`precice_modelica_TEnv_set_T_end` = 297.316666667 K（行 1420） |
| `README.md:114`、`book/chapters/22-python-fmu.md:51`、`book/chapters/25-cosimulation.md:91`、`doc/reports/STATUS.md:20`、`src/Python/figures/fig_cosim_step.py:38`、`src/Python/figures/fig_fmu_io.py:31`、`src/Python/precice/README.md:15` | 5.68e-14 | precice／連成して定常値と比べる（C 製・Modelica 既定・Modelica CVODE） | 合う | `precice_error` = 5.68e-14 K（行 1419）；`precice_modelica_TEnv_set_error` = 5.68e-14 K（行 1420）；`precice_cvode_error` = 5.68e-14 K（行 1433） |
| `README.md:114`、`doc/reports/STATUS.md:20` | 362 | precice／連成して定常値と比べる（C 製・Modelica 既定・Modelica CVODE） | 合う（値は合う。run は別の文） | `precice_rows` = 362 行（行 1419） |
| `book/chapters/22-python-fmu.md:77`、`book/figures/explainers/ch22-fmu-call-flow.src.html:102` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、8 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 42462334376

- 2026-11-08、`feature/s021-browser-ci`、`b5bea1c`、workflow_dispatch、結論 **success**、9 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:120`、`doc/reports/STATUS.md:13` | 7 | browser／core とブラウザの試験 | 合う | `browser_tests` = 7 件（行 549） |
| `README.md:79`、`README.md:108`、`doc/reports/STATUS.md:14` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、9 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 42463173336

- 2026-11-08、`feature/s020-precice-openfoam`、`21715bf`、workflow_dispatch、結論 **success**、9 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:111`、`doc/reports/STATUS.md:22` | 4.8e-11 | precice-openfoam／解析的な更新・独立モデル・収支と比べる | 合う | `pof_drift_rel` = 4.76e-11（行 1707） |
| `README.md:111`、`doc/reports/STATUS.md:22` | 9.9e-12 | precice-openfoam／解析的な更新・独立モデル・収支と比べる | 合う | `pof_indep_room` = 9.89e-12 K（行 1709） |
| `README.md:111`、`doc/reports/STATUS.md:22` | 5.1e-10 | precice-openfoam／解析的な更新・独立モデル・収支と比べる | 合う | `pof_indep_slab` = 5.09e-10 K（行 1709） |
| `README.md:111`、`book/chapters/25-cosimulation.md:92`、`book/figures/explainers/ch25-cosim-master.src.html:111`、`doc/reports/STATUS.md:22`、`src/Python/figures/fig_cosim_step.py:39` | 308.944657 | precice-openfoam／解析的な更新・独立モデル・収支と比べる | 合う | `pof_room_end` = 308.944657 K（行 1706） |
| `README.md:111`、`doc/reports/STATUS.md:22` | 309.197619 | precice-openfoam／解析的な更新・独立モデル・収支と比べる | 合う | `pof_steady` = 309.197619 K（行 1706） |
| `README.md:111`、`book/chapters/25-cosimulation.md:92`、`doc/reports/STATUS.md:22` | 2000 | precice-openfoam／解析的な更新・独立モデル・収支と比べる | 合う | `pof_windows` = 2000 窓（行 1706） |
| `book/chapters/26-openfoam.md:107`、`src/OpenFOAM/precice-slab/README.md:32`、`src/Python/figures/fig_cosim_step.py:40` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、9 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 42463390822

- 2026-11-08、`feature/s020-precice-openfoam`、`e6d13ab`、workflow_dispatch、結論 **success**、10 ジョブ（success でないジョブ: precice-openfoam-foundation12:failure）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:111`、`book/chapters/26-openfoam.md:107`、`book/exercises/26-openfoam.md:53`、`book/figures/explainers/ch26-openfoam-exchange.src.html:98`、`doc/reports/STATUS.md:22` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | 合う | Foundation 12 では adapter のビルドが fvCFD.H の欠落で止まる（job は failure で run 全体は success）。pof_f12_header_missing（precice-openfoam-foundation12 行 2628） |

### run 42463518569

- 2026-11-08、`feature/s023-lang-fmu`、`bc08e8f`、workflow_dispatch、結論 **success**、9 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:118`、`doc/reports/STATUS.md:25` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | ログに出ない量 | lang ジョブのログは試験名と ok だけ（`test_each_language_steps_the_c_fmu ... ok`、`Ran 2 tests`、309〜316 行）。60 刻みが 1e-9 K 以内、basics.csv と一致は試験の assert で、run の commit bc08e8f の `tests/test_lang_fmu.py:50`（`assertLess(…, 1e-9)`）と `tests/test_lang_examples.py:33`（`assertEqual`）。試験が通ったこと（job success）が根拠 |

### run 42465100400

- 2026-11-08、`feature/s020-precice-openfoam`、`4f72c12`、workflow_dispatch、結論 **success**、10 ジョブ（success でないジョブ: なし）、試行 2 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:79`、`README.md:108`、`doc/reports/STATUS.md:14` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、10 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 42465933711

- 2026-11-08、`feature/s025-buildings-rumoca`、`3da91ea`、workflow_dispatch、結論 **failure**、11 ジョブ（success でないジョブ: lang:failure;buildings:failure;precice:failure）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:109`、`book/chapters/16-library-comparison.md:43`、`book/figures/explainers/ch16-library-selection-matrix.src.html:83`、`book/figures/explainers/ch16-library-selection-matrix.src.html:86`、`book/figures/explainers/ch16-library-selection-matrix.src.html:96`、`doc/reports/STATUS.md:16`、`src/Modelica/external/README.md:30`、`src/Modelica/external/README.md:35`、`src/Python/figures/fig_catalog_matrix.py:34`、`src/Python/figures/fig_catalog_matrix.py:46`、`src/marimo/ch16_library_selection_matrix.py:115`、`src/marimo/ch16_library_selection_matrix.py:130` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（S191 が写した） | `data/simplehouse-run-time-2026-12/`（real 12.122 s・timeCompile 3.378 s・timeSimulation 0.124 s。S191 で引く run を直し済み） |

### run 42466173046

- 2026-11-08、`feature/s025-buildings-rumoca`、`c7d86f5`、workflow_dispatch、結論 **failure**、12 ジョブ（success でないジョブ: rumoca:failure;fmi:failure）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `src/Modelica/external/README.md:12` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | 合う | rumoca ジョブの取得が 504（6 行続く）。rumoca_fetch_504（rumoca 行 132） |

### run 42466555449

- 2026-11-08、`feature/s025-buildings-rumoca`、`dd39f58`、workflow_dispatch、結論 **success**、12 ジョブ（success でないジョブ: なし）、試行 2 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `book/figures/explainers/ch11-pipe-heat-transport.src.html:83`、`src/Modelica/external/README.md:30` | 1247 | buildings／SimpleHouse を検査・1 日実行 → verify_buildings.py | 合う | `bld_checkmodel_eq` = 1247 式（行 370） |
| `README.md:109`、`book/exercises/11-buildings.md:27`、`book/figures/explainers/ch11-pipe-heat-transport.src.html:83`、`doc/reports/STATUS.md:16` | 5.17e7 | buildings／SimpleHouse を検査・1 日実行 → verify_buildings.py | 合う | `bld_heater_J` = 51667037.553711176 J（行 487） |
| `book/exercises/11-buildings.md:27` | 0.85 | buildings／SimpleHouse を検査・1 日実行 → verify_buildings.py | 合う | `bld_heater_on_fraction` = 0.8524137931034482（行 481） |
| `README.md:109` | -1.1 | buildings／SimpleHouse を検査・1 日実行 → verify_buildings.py | 合う（値は合う。run は別の文） | `bld_outdoor_max` = -1.095079310344886 ℃（行 480） |
| `README.md:109` | -12.3 | buildings／SimpleHouse を検査・1 日実行 → verify_buildings.py | 合う（値は合う。run は別の文） | `bld_outdoor_min` = -12.28458024691355 ℃（行 480） |
| `README.md:109`、`book/exercises/11-buildings.md:27`、`book/figures/explainers/ch11-pipe-heat-transport.src.html:83`、`doc/reports/STATUS.md:16` | 5.10e7 | buildings／SimpleHouse を検査・1 日実行 → verify_buildings.py | 合う | `bld_radiator_J` = 51027138.14898013 J（行 486） |
| `README.md:109`、`doc/reports/STATUS.md:16` | 1.405e7 | buildings／SimpleHouse を検査・1 日実行 → verify_buildings.py | 合う（値は合う。run は別の文） | `bld_wall_port_J` = 14051532.495874748 J（行 484） |
| `README.md:109`、`book/exercises/11-buildings.md:27`、`book/figures/explainers/ch11-pipe-heat-transport.src.html:83`、`doc/reports/STATUS.md:16` | 1.403e7 | buildings／SimpleHouse を検査・1 日実行 → verify_buildings.py | 合う | `bld_wall_stored_J` = 14032280.65184976 J（行 483） |
| `README.md:109`、`book/figures/explainers/ch11-pipe-heat-transport.src.html:83`、`doc/reports/STATUS.md:16` | 22.00 | buildings／SimpleHouse を検査・1 日実行 → verify_buildings.py | 合う | `bld_zone_max` = 22.00004959798565 ℃（行 479） |
| `README.md:109`、`book/figures/explainers/ch11-pipe-heat-transport.src.html:83`、`doc/reports/STATUS.md:16` | 19.84 | buildings／SimpleHouse を検査・1 日実行 → verify_buildings.py | 合う | `bld_zone_min` = 19.8386617049739 ℃（行 479） |
| `book/chapters/27-rumoca.md:31`、`book/figures/explainers/ch27-rumoca-decay.src.html:27`、`book/figures/explainers/ch27-rumoca-decay.src.html:81`、`book/figures/explainers/ch27-rumoca-decay.src.html:105`、`src/Python/figures/fig_recorded_convergence.py:68`、`src/Python/figures/fig_recorded_convergence.py:232`、`src/Python/figures/fig_solver_rumoca.py:24`、`src/Python/figures/fig_solver_rumoca.py:146`、`src/marimo/ch27_rumoca_decay.py:109` | 1.94e-7 | rumoca／解析解と比べる（verify_decay.py） | 合う | `rumoca_max_error` = 1.9403256468208951e-07（行 184） |
| `README.md:110`、`book/chapters/27-rumoca.md:31`、`doc/reports/STATUS.md:18`、`src/Python/figures/fig_recorded_convergence.py:69`、`src/Python/figures/fig_recorded_convergence.py:232` | 1.9e-7 | rumoca／解析解と比べる（verify_decay.py） | 合う | `rumoca_max_error` = 1.9403256468208951e-07（行 184） |
| `book/chapters/27-rumoca.md:31` | 101 | rumoca／シミュレーション（t_end 10 s、出力間隔 0.1 s） | 合う | `rumoca_points` = 101 点（行 160） |
| `book/chapters/27-rumoca.md:31`、`src/Python/figures/fig_recorded_convergence.py:66` | 0.36787963 | rumoca／シミュレーション（t_end 10 s、出力間隔 0.1 s） | 合う | `rumoca_x10` = 0.36787962728322426（行 172） |
| `README.md:79`、`README.md:108`、`doc/reports/STATUS.md:14` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | 合う | 1 回目の試行（fmi・precice が失敗）のログに `HTTP Error 504: Gateway Time-out`（fmi）と `curl: (22) … 504`（precice）。fmi_fetch_504_attempt1（fmi-a1 行 272）；precice_fetch_504_attempt1（precice-a1 行 134） |
| `book/chapters/11-buildings.md:111`、`book/chapters/19-ide-history.md:136`、`book/chapters/27-rumoca.md:79`、`book/exercises/27-rumoca.md:3`、`src/Modelica/external/README.md:28`、`src/Modelica/rumoca/README.md:24`、`src/Python/figures/fig_catalog_matrix.py:33`、`src/Python/figures/fig_pipe_heat_transport.py:25`、`src/Python/figures/fig_pipe_heat_transport.py:26`、`src/Python/figures/fig_recorded_convergence.py:13`、`src/Python/figures/fig_recorded_convergence.py:63`、`src/Python/figures/fig_recorded_convergence.py:64`、`src/Python/figures/fig_recorded_convergence.py:65`、`src/Python/figures/fig_recorded_convergence.py:67`、`src/Python/figures/fig_recorded_convergence.py:83`、`src/Python/figures/fig_recorded_convergence.py:84`、`src/Python/figures/fig_solver_rumoca.py:23`、`src/marimo/README.md:31`、`src/marimo/ch11_pipe_heat_transport.py:209`、`src/marimo/ch27_rumoca_decay.py:48` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、12 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 42474954787

- 2026-11-08、`main`、`7bcadf5`、push、結論 **success**、12 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:79` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、12 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 44449999172

- 2026-11-19、`main`、`2826227`、push、結論 **cancelled**、12 ジョブ（success でないジョブ: openfoam:cancelled;precice:cancelled）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `doc/reports/STATUS.md:15` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | 数字が違う（直した） | 「17〜18分止まり」→「18〜19分止まり」。cancelled の 2 ジョブは openfoam 1158 s（19.3 分。インストールの step 1150 s）と precice 1066 s（17.8 分。step 1053 s）で、openfoam が 18 分に収まらない（ci_jobs.csv）。先に落ちた試験: `test_the_stuck_install_steps_…` |
| `README.md:79` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 cancelled、12 ジョブ、success でないジョブ: openfoam:cancelled;precice:cancelled（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 44451724135

- 2026-11-19、`main`、`ca46385`、push、結論 **cancelled**、12 ジョブ（success でないジョブ: precice:cancelled）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:79`、`doc/reports/STATUS.md:15` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 cancelled、12 ジョブ、success でないジョブ: precice:cancelled（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 44454478529

- 2026-11-19、`main`、`1e4561d`、push、結論 **failure**、12 ジョブ（success でないジョブ: openfoam:failure）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:149`、`doc/reports/STATUS.md:15` | 3 | openfoam／OpenFOAM 12 を入れる（Foundation の apt、版を固定） | 合う | `openfoam_apt_timeout_retries` = 3 回（行 671） |
| `README.md:79`、`README.md:149`、`doc/reports/STATUS.md:15` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | 合う | 「取得が失敗または 300 秒で止まった」が 1/3・2/3・3/3 回目に出て、exit code 1。openfoam_apt_timeout_retries（openfoam 行 671） |

### run 44457222808

- 2026-11-19、`main`、`e89f091`、push、結論 **failure**、12 ジョブ（success でないジョブ: precice-openfoam:failure）、試行 2 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:79`、`doc/reports/STATUS.md:15` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | ログに出ない量（一部） | `<!DOCTYPE html>` が bash に流れて exit code 2 になる所まではログにある（1481・1482 行、`esi_script_html`）。「HTTP 200」はこの run のログに出ない（curl -f が成功したことからの推定。状態の印字は S044 で足された） |
| `doc/reports/STATUS.md:15` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | ログに出ない量（直した） | README:150 に同じ（STATUS の「HTTP 200 の HTML で返り」を同じ形に直した） |
| `README.md:150` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | ログに出ない量（直した） | 「HTTP 200 の HTML を受け取り」→「HTML を受け取り（`curl -f` は成功。HTTP の状態はログに出ない）」。ログにあるのは `bash: line 1: <!DOCTYPE html>` と exit code 2（1481・1482 行）まで。先に落ちた試験: `test_the_http_status_of_the_html_run_…` |
| `README.md:79`、`README.md:150`、`doc/reports/STATUS.md:15` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | 合う | `bash: line 1: <!DOCTYPE html>` と exit code 2。esi_script_html（precice-openfoam 行 1481） |

### run 44458511976

- 2026-11-19、`main`、`222c1d4`、push、結論 **success**、12 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:79`、`README.md:151`、`book/chapters/16-library-comparison.md:49`、`doc/reports/STATUS.md:15`、`src/Python/figures/fig_catalog_matrix.py:39` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、12 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 44459563568

- 2026-11-19、`main`、`e3d7e9e`、push、結論 **success**、12 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `book/chapters/29-modbus.md:148`、`book/chapters/29-modbus.md:174` | 7 | rust／単体試験（ホスト） | 合う | `rust_esp32_passed` = 7 件（行 249） |
| `book/chapters/29-modbus.md:174` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | run が違う（直した） | 「CI は S008 の run 44459563568」→「CI は run 44459563568」。7 件は run 44459563568（S045 のマージ、2026-11-19）の rust ジョブのログ（249 行 `test result: ok. 7 passed`）に出るが、この run は S008 の run ではない。S008 の run は教材が引いていない。先に落ちた試験: `test_s008_is_not_called_…` |
| `README.md:79`、`README.md:152`、`doc/reports/STATUS.md:15` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | 合う | openfoam のログに「取得が失敗または 300 秒で止まった（1/5 回目）」、precice に「…120 秒…（1/3 回目）」と、取得元を替える `/etc/apt/apt-mirrors.txt` の切り替え前後が出る。mirror_switch_retry_openfoam（openfoam 行 578）；mirror_switch_retry_precice（precice 行 295） |
| `book/chapters/30-bacnet.md:126`、`book/chapters/31-knx.md:113`、`book/figures/explainers/ch29-register-encoding.src.html:146` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、12 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 46887221268

- 2026-12-02、`main`、`232c44e`、push、結論 **success**、13 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `book/chapters/22-python-fmu.md:53` | 5 | fmi／core・FMI・SSP の群 | 合う | `fmi_missing_input_warnings` = 5 行（行 472） |
| `book/chapters/22-python-fmu.md:74`、`book/figures/explainers/ch22-fmu-call-flow.src.html:112`、`src/Python/figures/fig_fmu_io.py:32` | 9 | fmi／core・FMI・SSP の群 | 合う | `fmi_pass` = 9 件（行 489） |
| `book/chapters/22-python-fmu.md:76`、`book/exercises/22-python-fmu.md:74`、`book/figures/explainers/ch22-fmu-call-flow.src.html:113` | 0.96 | openmodelica／解析解・方程式版・FMU と比べる | 合う | `om_fmu10_err` = 0.96 K（行 676） |
| `book/chapters/24-ssp.md:51`、`book/chapters/24-ssp.md:105`、`src/Python/figures/fig_ssp_tree.py:29` | 5 | fmi／core・FMI・SSP の群 | 合う | `ssp_pass` = 5 件（行 503） |
| `book/exercises/23-rust.md:60`、`book/figures/explainers/ch23-rust-ownership-order.src.html:114`、`src/marimo/ch23_rust_fmi_order.py:91` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | ログに出ない量 | `t=1 output=2` は ci.yml の step の名前で、試験は値を印字しない。実 FMU の試験は `test reference_feedthrough_at_communication_points ... ok`（350 行） |
| `book/chapters/19-ide-history.md:136`、`book/chapters/23-rust.md:29`、`book/chapters/23-rust.md:84`、`book/chapters/35-fmu-distribution.md:94`、`book/exercises/24-ssp.md:55`、`book/exercises/24-ssp.md:56`、`book/exercises/35-fmu-distribution.md:49`、`book/figures/explainers/ch24-ssp-zip-structure.src.html:111`、`book/figures/explainers/ch35-sha256-pins.src.html:125`、`src/Python/figures/fig_fmu_io.py:33`、`src/Python/figures/fig_rust_fmi_order.py:29`、`src/Python/figures/fig_rust_fmi_order.py:30`、`src/Python/figures/fig_rust_fmi_order.py:31`、`src/Python/figures/fig_sha256_example.py:30`、`src/Python/figures/fig_ssp_tree.py:30`、`src/Python/figures/fig_ssp_tree.py:31`、`src/marimo/ch22_fmu_io.py:119`、`src/marimo/ch24_ssp_tree.py:92`、`src/marimo/ch35_sha256_example.py:92` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、13 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 46891730483

- 2026-12-02、`main`、`f12ef6f`、push、結論 **success**、13 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `book/chapters/04-acausal.md:143`、`book/figures/explainers/ch04-connection-equations.src.html:118` | 12 | openmodelica／検査・実行・FMU の生成 | 合う | `cm_HeatCapacityComponents` = 12 式（行 490） |
| `book/chapters/03-language.md:123`、`book/chapters/03-language.md:143`、`book/chapters/04-acausal.md:143`、`book/exercises/04.md:31`、`book/figures/explainers/ch03-declaration-equation-count.src.html:90`、`book/figures/explainers/ch04-connection-equations.src.html:118` | 23 | openmodelica／検査・実行・FMU の生成 | 合う | `cm_RCComponents` = 23 式（行 482）；`cm_SpringMassComponents` = 23 式（行 486） |
| `book/chapters/03-language.md:110`、`book/chapters/04-acausal.md:85`、`book/chapters/04-acausal.md:97`、`src/Python/figures/fig_modelica_results.py:7`、`src/Python/figures/fig_modelica_results.py:45`、`src/marimo/ch03_declaration_equation_count.py:6`、`src/marimo/ch03_declaration_equation_count.py:38`、`src/marimo/ch03_declaration_equation_count.py:170`、`src/marimo/ch03_declaration_equation_count.py:209`、`src/marimo/ch04_connection_equations.py:6`、`src/marimo/ch04_connection_equations.py:27`、`src/marimo/ch04_connection_equations.py:214`、`src/marimo/ch04_connection_equations.py:232` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、13 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 46892562086

- 2026-12-02、`main`、`6161b93`、push、結論 **success**、13 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `book/chapters/07-msl.md:82` | 72 | openmodelica／検査・実行・FMU の生成 | 合う | `cm_FluidCircuit` = 72 式（行 478） |
| `book/chapters/07-msl.md:82` | 12 | openmodelica／検査・実行・FMU の生成 | 合う | `cm_HeatCapacityComponents` = 12 式（行 490） |
| `book/chapters/07-msl.md:82` | 23 | openmodelica／検査・実行・FMU の生成 | 合う | `cm_RCComponents` = 23 式（行 482）；`cm_SpringMassComponents` = 23 式（行 486） |
| `book/chapters/07-msl.md:86`、`book/chapters/07-msl.md:138`、`book/chapters/07-msl.md:139`、`book/chapters/11-buildings.md:65`、`book/chapters/19-ide-history.md:136`、`book/exercises/07.md:48`、`book/figures/explainers/ch07-msl-usage-map.src.html:84`、`book/figures/explainers/ch07-msl-usage-map.src.html:100`、`src/Modelica/external/README.md:10`、`src/marimo/ch07_msl_usage_map.py:6`、`src/marimo/ch07_msl_usage_map.py:110` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、13 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 46897821491

- 2026-12-02、`main`、`5fd0860`、push、結論 **success**、13 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `book/chapters/02-environment.md:98`、`book/figures/explainers/ch02-environment-split.src.html:102` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、13 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 46904892717

- 2026-12-02、`main`、`09010c1`、push、結論 **success**、13 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:79` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、13 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 46907461132

- 2026-12-02、`main`、`e217ff0`、push、結論 **success**、13 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:79` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、13 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 47007480352

- 2026-12-03、`main`、`f9d8fc2`、push、結論 **success**、14 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:79`、`doc/reports/STATUS.md:17`、`src/Modelica/external/README.md:76` | 816 | ibpsa-aixlib／AixLib の SimpleRoomOneElement を検査・1 年実行 | 合う（値は合う。run は別の文） | `ib_aixlib_eq` = 816 式（行 594） |
| `README.md:79`、`doc/reports/STATUS.md:17`、`src/Modelica/external/README.md:76` | 343 | ibpsa-aixlib／IBPSA の PlugFlowPipe を検査・1000 s 実行 | 合う（値は合う。run は別の文） | `ib_plugflowpipe_eq` = 343 式（行 463） |
| `README.md:93`、`book/chapters/02-environment.md:98`、`src/Modelica/external/README.md:69` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、14 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 48304977822

- 2026-12-09、`main`、`4ef0ad1`、push、結論 **success**、14 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `doc/reports/STATUS.md:17` | 816 | ibpsa-aixlib／AixLib の SimpleRoomOneElement を検査・1 年実行 | 合う（値は合う。run は別の文） | `ib_aixlib_eq` = 816 式（行 631） |
| `doc/reports/STATUS.md:17`、`src/Modelica/external/README.md:100` | 264 | ibpsa-aixlib／Chemical の HeatingOfWater を検査・実行 | 合う | `ib_chemical_eq` = 264 式（行 761） |
| `doc/reports/STATUS.md:17` | 343 | ibpsa-aixlib／IBPSA の PlugFlowPipe を検査・1000 s 実行 | 合う（値は合う。run は別の文） | `ib_plugflowpipe_eq` = 343 式（行 496） |
| `doc/reports/STATUS.md:17`、`src/Modelica/external/README.md:100` | 208 | ibpsa-aixlib／PowerSystems の Units を検査・実行 | 合う | `ib_powersystems_eq` = 208 式（行 916） |
| `book/chapters/09-fluid-media.md:124`、`book/figures/explainers/ch09-pipe-flow.src.html:117`、`src/Python/figures/fig_modelica_results.py:55` | 14.6 | openmodelica／解析解・方程式版・FMU と比べる（verify_results.py） | 合う | `om_fluid_flow` = 14.62 kg/s（行 677） |
| `book/chapters/09-fluid-media.md:124`、`book/figures/explainers/ch09-pipe-flow.src.html:117`、`src/Python/figures/fig_modelica_results.py:47`、`src/Python/figures/fig_modelica_results.py:55`、`src/marimo/ch09_pipe_flow.py:188` | 14.62 | openmodelica／解析解・方程式版・FMU と比べる（verify_results.py） | 合う | `om_fluid_flow` = 14.62 kg/s（行 677） |
| `book/exercises/08.md:54`、`book/figures/explainers/ch08-spring-heat-balance.src.html:80` | 3.58e-4 | openmodelica／解析解・方程式版・FMU と比べる（verify_results.py） | 合う（値は合う。run は別の文） | `om_heat_err` = 0.000358 K（行 672） |
| `book/chapters/08-basic-models.md:109`、`book/figures/explainers/ch08-spring-heat-balance.src.html:80` | 3.99e-4 | openmodelica／解析解・方程式版・FMU と比べる（verify_results.py） | 合う（値は合う。run は別の文） | `om_heat_parts_diff` = 0.000399 K（行 675） |
| `book/figures/explainers/ch05-euler-stability.src.html:86` | 2.72e-6 | openmodelica／解析解・方程式版・FMU と比べる（verify_results.py） | 合う（値は合う。run は別の文） | `om_rc_err` = 2.72e-06 V（行 670） |
| `book/chapters/10-building-thermal.md:70` | 293.650 | openmodelica／解析解・方程式版・FMU と比べる（verify_results.py） | 合う（値は合う。run は別の文） | `om_room_band_hi` = 293.650 K（行 676） |
| `book/chapters/10-building-thermal.md:70` | 292.650 | openmodelica／解析解・方程式版・FMU と比べる（verify_results.py） | 合う（値は合う。run は別の文） | `om_room_band_lo` = 292.650 K（行 676） |
| `book/chapters/10-building-thermal.md:70`、`book/chapters/10-building-thermal.md:116`、`book/figures/explainers/ch10-room-control.src.html:117`、`src/marimo/ch10_room_control.py:97` | 127 | openmodelica／解析解・方程式版・FMU と比べる（verify_results.py） | 合う | `om_room_switches` = 127 回（行 676） |
| `book/figures/explainers/ch08-spring-heat-balance.src.html:80` | 1.19e-5 | openmodelica／解析解・方程式版・FMU と比べる（verify_results.py） | 合う（値は合う。run は別の文） | `om_spring_err` = 1.19e-05 m（行 671） |
| `book/figures/explainers/ch08-spring-heat-balance.src.html:80` | 6.11e-16 | openmodelica／解析解・方程式版・FMU と比べる（verify_results.py） | 合う（値は合う。run は別の文） | `om_spring_parts_diff` = 6.11e-16 m（行 674） |
| `README.md:93`、`book/chapters/05-numerics.md:93`、`book/chapters/09-fluid-media.md:79`、`src/Python/figures/fig_modelica_results.py:7`、`src/Python/figures/fig_modelica_results.py:46`、`src/marimo/ch05_euler_stability.py:206`、`src/marimo/ch08_spring_heat_balance.py:208`、`src/marimo/ch10_room_control.py:183` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、14 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 48414584544

- 2026-12-09、`main`、`99fec15`、push、結論 **success**、14 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:79`、`book/chapters/02-environment.md:98` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、14 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 48416949005

- 2026-12-09、`main`、`69c378a`、push、結論 **failure**、14 ジョブ（success でないジョブ: precice:failure）、試行 7 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `README.md:79`、`doc/reports/STATUS.md:17`、`src/Modelica/external/README.md:76` | 816 | ibpsa-aixlib／AixLib の SimpleRoomOneElement を検査・1 年実行 | 合う | `ib_aixlib_eq` = 816 式（行 730） |
| `README.md:79`、`doc/reports/STATUS.md:17`、`src/Modelica/external/README.md:100` | 264 | ibpsa-aixlib／Chemical の HeatingOfWater を検査・実行 | 合う（値は合う。run は別の文） | `ib_chemical_eq` = 264 式（行 864） |
| `README.md:79`、`doc/reports/STATUS.md:17`、`src/Modelica/external/README.md:132` | 347 | ibpsa-aixlib／OMChemSim の Heater を検査・実行 | 合う | `ib_omchemsim_eq` = 347 式（行 1153） |
| `README.md:79`、`doc/reports/STATUS.md:17`、`src/Modelica/external/README.md:76` | 343 | ibpsa-aixlib／IBPSA の PlugFlowPipe を検査・1000 s 実行 | 合う | `ib_plugflowpipe_eq` = 343 式（行 591） |
| `README.md:79`、`doc/reports/STATUS.md:17`、`src/Modelica/external/README.md:100` | 208 | ibpsa-aixlib／PowerSystems の Units を検査・実行 | 合う（値は合う。run は別の文） | `ib_powersystems_eq` = 208 式（行 1023） |
| `README.md:79`、`doc/reports/STATUS.md:17`、`src/Modelica/external/README.md:132` | 253 | ibpsa-aixlib／VirtualFCS の CycleBatteryCell を検査・実行 | 合う | `ib_virtualfcs_eq` = 253 式（行 1358） |
| `README.md:79` | （上の値とは別の事実。直した行・ログに出ない量・取得の止まり） | — | 合う（7 回目の試行を書き足した） | `precice` が「開始されず failure」なのは 1〜6 回目の試行（step なし、3 s 前後で failure。理由は教材の範囲外）。run のページが今見せるのは 7 回目（2026-12-16 開始）で、`precice` は始まり download-artifact で `Artifact not found for name: modelica-fmus`（ログ 1626 行）。README に 7 回目を書き足した。失敗した run を引いている（ibpsa-aixlib ジョブは success）。先に落ちた試験: `test_a_run_that_is_cited_…` |
| `README.md:93`、`book/chapters/16-library-comparison.md:64`、`book/chapters/17-other-domains.md:115`、`book/chapters/17-other-domains.md:150`、`book/chapters/18-fossee.md:80`、`book/exercises/16-library-comparison.md:39`、`book/exercises/18-fossee.md:3`、`book/figures/explainers/ch16-library-selection-matrix.src.html:57`、`book/figures/explainers/ch17-domain-map.src.html:98`、`doc/reports/STATUS.md:82`、`src/Modelica/external/README.md:136`、`src/marimo/ch16_library_selection_matrix.py:104`、`src/marimo/ch17_domain_map.py:125` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 failure、14 ジョブ、success でないジョブ: precice:failure（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

### run 51244138043

- 2026-12-23、`main`、`0e1cb67`、push、結論 **success**、15 ジョブ（success でないジョブ: なし）、試行 1 回

| 場所 | 文が述べる数字・事実 | ジョブ／step | 分類 | 根拠（ログの行。値は `ci_log_lines.csv`） |
| --- | --- | --- | --- | --- |
| `book/chapters/02-environment.md:98`、`book/chapters/23-rust.md:84`、`book/chapters/23-rust.md:85`、`book/exercises/23-rust.md:58`、`book/figures/explainers/ch23-rust-ownership-order.src.html:113`、`src/marimo/ch23_rust_fmi_order.py:92` | run・ジョブの成否・件数・日付・所要時間（数字の値の形を持たない文） | — | 合う（run・ジョブの成否） | 結論 success、15 ジョブ、success でないジョブ: なし（`ci_runs.csv`・`ci_jobs.csv`。ジョブ数・SHA・日付・ブランチ・所要時間の書き方は `tests/test_ci_run_numbers.py` が見る） |

