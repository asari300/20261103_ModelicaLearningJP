# deep-dive-l2-fix-audit-2026-12

S203（ソルバー L2）と S204（最適化 L2）が掘り下げ L2 のページに入れた 48 件の直しを、別の定式化・別の種・細かい格子で独立に確かめた監査（S208）の記録です。報告は [`doc/audit/2026-12-24-deep-dive-l2-fix-audit.md`](../../doc/audit/2026-12-24-deep-dive-l2-fix-audit.md)、試験は `tests/test_deep_dive_l2_fix_audit.py` です。来歴は [`provenance.md`](provenance.md) にあります。

- 作り方: `.venv/bin/python src/Python/figures/deep_dive_l2_fix_audit_records.py [節...]`（節: `cosim rk4 rk4near gmres sens ramp output trial10 ridge mhe nsga sobol rosen`。全部で約 3 分。標準ライブラリと既存の `src/Python/{solvers,optimization}`。omc・通信は使わない）。
- 日付: 2026-12-24。omc は動かしていない。

| ファイル | 内容 | 確かめた本文 |
| --- | --- | --- |
| `cosim_windows.csv` | Gauss–Seidel・Euler（比 5.9・6）と Jacobi・1 次外挿（比 50）の不安定域（幅 0.01 の走査）と、直した `stability_limit` の値 | S205 の残り（L3-7） |
| `l25_every_step.csv` | RK4 の歩数を 1 歩ずつ探した結果（候補の 1.25 倍刻みでない）。目標 1e-3・1e-5、`n = 20・100`、密と三重対角の演算 | ソルバー L2-5 |
| `l25_rk4_near_limit.csv` | RK4 の歩数 26〜40 の `λ×刻み`と最大誤差（`n = 20`） | ソルバー L2-5 |
| `l210_gmres_rhs.csv` | GMRES の反復の回数。右辺がページの `1 + 0.5 sin i`、全部 1、乱数 3 種（`r1` から）。`s = 0.1・10`、`m = 5〜40` | ソルバー L2-10 |
| `l212_atol_scan.csv` | 感度を誤差の判定に入れる効果。`atol / rtol` = 1e-6・1e-3・0.1、`rtol` = 1e-2〜1e-8 | ソルバー L2-12 |
| `l24_ramp_y2zero.csv` | 次数を上げながら起動したときの観測した次数。`y''(0) = 0` の 2 つの問題（`y'''(0)` が 2 と 0）と、`y''(0) ≠ 0` の 1 つ、`k` = 3・4・6 | ソルバー L2-4 |
| `l29_cost_hump.csv` | 止める側の費用の山。出力点の数・許容誤差 1e-4・1e-6・1e-8 ごとの 1 区間あたりの試行数 | ソルバー L2-9 |
| `l22_trial10_split.csv` | L2-2 の試行 10 の棄却で、誤差の見積もりの増え方（同じ刻みで試行 9・10 の点を比べる） | ソルバー L2-2 |
| `o2_ridge_other_seeds.csv` | 多項式の次数 3・4 で、検証が最小の `λ` が 0 でない種の数（30 種、500〜529） | 最適化 L2-1 |
| `o2_mhe_seed_sets.csv` | `sd_d = 75`・到着コストなしの MHE。標本 10 組で窓 3・6・12・36 点の中央値と最悪 | 最適化 L2-13 |
| `o2_nsga_other_seeds.csv` | NSGA-II の個体数 20・40・80・160 の面積の割合（8 種、300〜307） | 最適化 L2-8 |
| `o2_sobol_other_seeds.csv` | 部屋の電力量の `ST`・`S1` で R が COP より上の回数（N = 1024、10 種、300〜309） | 最適化 L2-4 |
| `o2_rosenbrock_other_seeds.csv` | Rosenbrock の EI と乱択の比（2・4・8 変数、別の 64 種） | 最適化 L2-6 |
