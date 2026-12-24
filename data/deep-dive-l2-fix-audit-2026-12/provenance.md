# 来歴（S208）

- 作った日: 2026-12-24。手元の WSL、Python 3.14.7 の標準ライブラリと、この repository の `src/Python/solvers/`・`src/Python/optimization/` の関数だけ。omc・FMPy・Rumoca・SUNDIALS・SciPy・通信は使っていない（実行していない）。
- 入力: 新しい取得はしていない。参照した既存の記録は `data/deep-dive-bodies-2026-12-s2/`（S203）、`data/deep-dive-bodies-2026-12-o2/`（S204）、`data/optimization-l2b/shoot_solutions.csv`、`data/unknowns-2026-12/ipopt_relax.csv`、`data/optimization-om/opt_room_q.csv`、`data/solver-om/methods.csv`。
- 手元の omc は 1.28.0-dev.beta.2、教材と CI は 1.27.2。この CSV は omc を使っていないので、版に依らない。omc の値（9.6e-07 など）は上の既存の記録を読んだだけで、監査では再実行していない。
- 種: 最適化の別の種は、書き手が使った種と重ならない範囲（Ridge 500〜529、NSGA-II 300〜307、Sobol 300〜309、Rosenbrock の 64 種は先頭 7000 から、MHE は 0〜1800 を 200 刻み）。
- 作り直し: `deep_dive_l2_fix_audit_records.py` の節ごと。全部で約 3 分（`ridge` が約 87 秒）。試験は CSV を読むだけで、20 秒以内。
- 取りこぼしと限界: 走査の幅より狭い不安定域は見えない（`cosim_windows.csv` は幅 0.01、`stability_limit` は位置の 3 % 刻み。`cosim.py` の `shortcut:` の注記に書いた）。MHE の標本 10 組は、書き手の 1 組と同じ設定（`sd_d = 75`、到着コストなし）で、窓ごとの最悪は標本に依る。
