# S196 `omc-version-drift`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s196-omc-version-drift` |
| worktree | `.git-worktree/s196-omc-version-drift` |
| Phase | 保守（omc の版の差の洗い出し） |
| セッション文書 | `doc/sessions/S196-omc-version-drift/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

教材が根拠にする omc 1.27.2 の実行の記録を、手元の omc 1.28.0-dev.beta.2（2026-12-23 14:48 JST の `apt upgrade` で入った開発版）で回し直して比べ、版で変わる数字とふるまいを洗い出して、日付つきの報告書とデータにまとめる。教材の本文・演習・ノート・既存の記録は直さない（固定の版は 1.27.2 のまま）。既存の `data/` と `src/` を出力で上書きしないよう、作業用のコピーで回す。

## 決めたこと

- `src/` と `data/` をリポジトリの外にコピーし、既存の `refresh_*.py` を変えずに回した。そのままでは回らない 6 か所（`refresh_modelica_results.py`、`refresh_optimization_extra_b.py` の FMU 部分、`refresh_solver_extra_b.py` の omc 部分、`refresh_solver_om.py` の FMU の説明、`refresh_solver_fmu_types.py`、旗のプローブ）だけ、同じ関数を呼ぶドライバ（`src/Modelica/omc-version-drift/drv_*.py`）にした。
- 分類は、同じ（全桁）／丸め（相対差 1e-3 以内）／数字が違う／ふるまいが違う／回せない。実行時間の欄と `/tmp/tmp*` の名前は比べない。
- 1.28.0-dev で作った S194 の記録は、1.27.2 との比較に使わず、再現の確認にした。
- 「不具合」「改善」とは書かない。1.28.0-dev は開発版。

## やったこと

- 報告 `doc/reports/2026-12-23-omc-1.28-drift.md`、データ `data/omc-version-drift-2026-12/`（`summary.csv`・`cells.csv`・`behaviour.csv`・`impact.csv`・`ci_steps.csv`・`inventory.csv`・`provenance.json`・回し直した CSV 47 本・ログ）。
- 道具 `src/Modelica/omc-version-drift/`（`compare_records.py`・`find_impact.py`・ドライバ・README）。
- 試験 `tests/test_omc_version_drift.py`（`tests/validation_groups.json` の core に登録）。
- 上流の候補に「付 2」（LOG_SOLVER の行）と S196 の追記を足した（送っていない）。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` の索引の行、yomiyasu の記録。

## 検証

- omc の実行: 約 31 回、壁時計の合計は約 640 秒（10.5 分）。同時に 1 つだけ。実行の前に idle 40 % 以上・使える RAM 2000 MB 以上を確かめた。
- 回し直した CSV 47 本（`summary.csv` の「回した」）。1.27.2 の記録は 39 本: 同じ 16、丸め 4、数字が違う 8、ふるまいが違う 11。1.28.0-dev の記録（S194）8 本は全部同じ。回していない 99 本は、FMPy が要る 20、GitHub API 3、導出 4、omc を使わない 72。
- 数字が違った記録: `solver-om/tolerance.csv`・`solver-extra-b/omc_stiff.csv`・`unknowns-2026-12/gbode_methods.csv`・`open-causes-2026-12/euler_steps.csv`・`optimization-om/opt_runs.csv`・`modelica-results` の RoomControl・SpringMass・SpringMassComponents（およびセルの差 564 個）。
- CI の step（1.28.0-dev で）: `verify.mos` は成功、`verify_results.check` が 1 件 FAIL（HeatCapacityComponents 0.00126 > 1e-3）、`verify_msl_examples.py` が件数の照合 3 件 FAIL（checkModel の印字の形）、marimo の STRICT 5 本（ch05・08・09・10・21）は終了コード 0。FMU の検査（FMPy）は未実行。
- 教材で 1.27.2 の数字・ふるまいを書いた行の候補: 145 行・37 ファイル・19 の家族（`impact.csv`）。直していない。
- 新しい試験 16 件（`tests.test_omc_version_drift`）、約 0.3 s。omc・ネットワークは呼ばない。
- `check_docs.py`: スライド OK、リンク 文書 773 件・相対リンク 1909 件・切れ 0 件。`validate_repository.py`: 0 エラー。
- `build_figures.py --check`: 46 モジュール・491 ファイル・差 0・エラー 0（約 456 s）。
- `validate_all.py`（core 全体。main は b851c7a のままで merge は不要）: PASS=1385 FAIL=0 SKIP=0（1291 s）。
- 漏洩検査（ステージした差分の追加行。ログイン名・ホスト名・`/home/`・メール・トークン・課金などの語）: 0 件。`git log main..HEAD --format=%ae` は noreply だけ。
- 既存の `book/`・`src/marimo/`・既存の `data/`・`catalog/`・`.github/`・`.claude/` は変えていない（`git diff main --stat` の変更は索引・上流の候補・`validation_groups.json` だけ）。
- 1.27.2 の記録そのものの誤り: 見つからなかった。
- CI: S196 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- FMPy で動かす記録 20 CSV と、FMU の宣言の変化（`canGetAndSetFMUstate` など）の実行での確認。FMPy を新しく入れていない。
- Buildings・IBPSA・AixLib など外部ライブラリの記録（手元の版が CI の固定と違う、または同じと確かめられない）。
- 差の原因の切り分け（SUNDIALS の版と旗の修正を分けられていない）。
- 判断が要る事項は `doc/sessions/S196-omc-version-drift/解説書.md` の「次回」。
