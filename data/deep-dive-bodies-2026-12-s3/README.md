# deep-dive-bodies-2026-12-s3

ソルバーの掘り下げ資料 L3（`book/deep-dive/solvers/l3-*.md`）の本文を、書き手と別に確かめた監査（S205）の対照の記録です。報告は [`doc/audit/2026-12-24-solver-l3-bodies.md`](../../doc/audit/2026-12-24-solver-l3-bodies.md)、試験は `tests/test_deep_dive_bodies_s3.py` です。

- 作り方: `python3 src/Python/solvers/bodies_s3.py`（標準ライブラリだけ。約 9 秒。omc・FMPy・Rumoca・通信は使わない）。試験が同じ関数で作り直した結果とこの CSV の一致を確かめます。
- 日付: 2026-12-24。入力は `data/solver-om/tolerance.csv`（omc 1.27.2 の手元の実行の記録）と `src/Python/solvers/{cosim,fixed_rt}.py` の関数で、新しい実行は omc では行っていません。
- 手元の omc は 1.28.0-dev.beta.2 ですが、この CSV には使っていません。

| ファイル | 内容 | 確かめた本文 |
| --- | --- | --- |
| `cosim_jacobi_linear_limits.csv` | 部品が厳密で入力が 1 次外挿の Jacobi 型の安定の限界 `λH`（C2/C1 を振る。幅 0.01 の細かい走査。20 まで無ければ空） | L3-7 |
| `cosim_gs_euler_limits.csv` | 部品が Euler の Gauss–Seidel 型の限界。閉じた式、写像の細かい走査（幅 0.005）、`cosim.stability_limit`（S205 の時点では、比 5.9 と 6 で粗い走査が幅の狭い不安定域を飛ばして 8.07・8.17 を返していた。S208 で走査を細かくして直し、今は閉じた式と合う） | L3-7 |
| `cosim_gs_euler_order.csv` | 部品の順序を替える（比 r と 1/r）と限界は同じ | L3-7 |
| `fixed_stable_edge.csv` | 固定刻みの Euler・RK4 が安定になる最小の歩数（20〜400 を調べた）と、そのときの刻み・演算・最大誤差。表の刻みの点も | L3-10 |
| `tolerance_pairs.csv` | 許容誤差を 100 分の 1 にしたときの歩数比と最大誤差比（dassl、RC と Stiff2 の 6 組ずつ） | L3-1 |
| `work_at_error.csv` | Stiff2 の同じ最大誤差での f 評価回数（dassl・gbode・cvode。対数補間） | L3-1 |

CSV の数字の見方は、監査報告の 3 節にあります。
