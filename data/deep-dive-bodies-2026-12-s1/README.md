# data/deep-dive-bodies-2026-12-s1

掘り下げ資料 `book/deep-dive/solvers/l1-*.md` の本文の説明を、書き手と別に確かめた監査（S201、2026-12-24）の対照実験。監査報告は `doc/audit/2026-12-24-solver-l1-bodies.md`、試験は `tests/test_deep_dive_bodies_s1.py`。

- Python（標準ライブラリだけ）: `python3 src/Python/solvers/bodies_s1.py`。既存の `control.py`・`clocked.py`・`experiments.py`・`beyond_ode.py` を呼び、下の CSV を書き直す。Python 3.14.7。
- omc（手元の v1.28.0-dev.beta.2+cmake。教材と CI が固定する 1.27.2 ではない）: `python3 src/Modelica/solver-experiments/refresh_bodies_s1.py`。モデルは `OverCheck.mo`。作業物は一時フォルダに置いて消す。版によらない原則（初期条件が多くても食い違わなければ実行できる）だけを根拠にし、数値は根拠にしない。
- 試験は omc を呼ばず、CSV を読む。計算できるものは計算し直す。

| ファイル | ページ | 見たこと |
| --- | --- | --- |
| `work_by_target.csv` | L1-4 | 誤差の目標ごとの `f` の評価回数。0.1 V では RK4 が最も多い |
| `atol_scan.csv` | L1-6 | `y' = -y`、`rtol` 1e-6、`t` = 20 で `atol` を 1e-6 から 0 まで。`atol` を終わりの `y` より小さくしても誤差は `rtol` の程度に戻らない。0 にしても 87 歩 |
| `decay_growth.csv` | L1-6 | 減衰する解（`atol` 0）と増加する解の、走る長さに対する終わりの相対誤差。どちらも走る長さに比例する |
| `clock_steps.csv` | L1-10 | ゲイン 1・4、`Ts` を変えた可変刻みの試行の数と、5 s ごとの試行。応答が 34 倍に育っても 5 s ごとの試行は変わらない |
| `em_additive.csv` | L1-11 | Euler–Maruyama の強収束の傾き。乗法雑音（ページの例の型）は 0.6〜0.9 で、加法雑音は約 1。10 種・200 経路 |
| `be_time_steps.csv` | L1-11 | 線の方法の後退 Euler の誤差を、時間の歩数 10 と 100 で |
| `omc_over.csv`、`OverCheck.mo` | L1-9 | 初期条件が多すぎるモデル。矛盾するもの（ページの `Over`）は初期化が失敗し、`start` を 0.5 にして矛盾しなくしたものと、冗長な式を 2 本にしたものは実行できる |

- `em_additive.csv` の乗法雑音の傾きは刻みが粗いと 0.5 より大きく（0.92 から 0.60 へ下がる）、L1-11 の表（μ = σ = 0.5、N = 4〜256）と刻みの範囲・係数が違う。比べるのは同じ実験の 2 つの雑音の型。
- L1-6 の増加解の行は `atol` を `rtol` の 1000 分の 1 にした `control.growth`、減衰解は `atol` 0。
