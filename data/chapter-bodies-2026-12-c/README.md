# 25〜36 章の本文の監査（S199、記号 c）の再計算の記録

2026-12-23。`src/Python/figures/chapter_bodies_c_records.py`（標準ライブラリと既存の `src/Python` の関数だけ。omc・cargo・通信は使わない）が書く。実行した値は、この README と `tests/test_chapter_bodies_c.py` が使う。

| ファイル | 内容 | 使う章 |
| --- | --- | --- |
| `cosim_factor_tail.csv` | 1 刻みの係数。Jacobi 型で部分が厳密、Jacobi 型で部分が陽 Euler、Gauss-Seidel 型で部分が陽 Euler（H = 4000〜24000 s） | 25 章 |
| `mpc_swing_by_outdoor.csv` | 1 ステップ MPC の振れの半幅の上限（`dt*Qmax/(2*C)`）と、後半 12 時間の実測の半幅、24 時間の切替の回数と割合（外気 0・5・10・15・19 °C、dt = 10 s と 60 s） | 28 章 |
| `window_limit_by_noise.csv` | 損失を無視する窓の方式で、偏りと雑音の二乗和の平方根が最小になる窓と、そのときの誤差（雑音の半幅 0.2・0.1・0.05・0.02 K） | 33 章 |
| `r_sweep_wide.csv` | 統合の例の R を 2〜12 K/kW まで広げた電力量と逸脱（`hvac_capstone.simulate`。R = 2〜6 は既存の `data/capstone-sweep/r_sweep.csv` と同じ値） | 36 章 |

## 読み方

- 区分はすべて「実行した（手元、Python の玩具の計算）」。実物の連成・実機の値ではない。
- `cosim_factor_tail.csv`: Jacobi 型で部分が厳密な係数は H とともに単調に下がり、24000 s で -0.360（-1 には届かない）。Gauss-Seidel 型で部分が陽 Euler の係数は 16000 s で -0.36 で、Jacobi 型の -1 にならない（`H < 2/lam` の限界は Jacobi 型だけ）。
- `mpc_swing_by_outdoor.csv`: 実測の半幅は上限を超えない。外気 5 °C（必要な出力がちょうど半分）で上限の半分、ほぼ毎刻み切り替える（0.979）。外気 0 °C では切替の割合が 0.646。
- `window_limit_by_noise.csv`: 雑音を半分にすると最小の合計誤差は 10.18 % から 7.25 % になり、最小の窓も 1550 s から 1050 s に短くなる。「10 % 前後が限界」は雑音の半幅 0.2 K のときの値。
- `r_sweep_wide.csv`: MPC の逸脱は R = 2.5 でもう 3 方式の最小。ヒステリシスの逸脱は R = 8 の 8.974 から R = 12 の 12.531 へ増える（PID と MPC は下がり続ける）。
