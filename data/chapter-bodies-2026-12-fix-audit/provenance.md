# S200（章の本文の監査 S197・S198・S199 が直した 36 件の独立の監査）の記録の出どころ

日付 2026-12-24。手元（WSL）で実行した。S197・S198・S199 の記録（`data/chapter-bodies-2026-12-{a,b,c}/`）は書き換えていない。

## stream_three.mo / stream_three.mos / stream_three.txt / stream_three.csv

- 目的: 04 章の「`stream` 変数は等号の式も和の式も足しません」を、3 つの端子を 1 つの接続集合につないだ場合でも確かめる（S197 の記録は 2 端子だけ）。
- 実行体: OpenModelica `v1.28.0-dev.beta.2+cmake`（手元。教材と CI の 1.27.2 ではない）。1.27.2 では回していない。章は版を書いた（「omc 1.28.0-dev で確認」）。
- 実行の形: 空の作業ディレクトリで `omc stream_three.mos` を 1 回。ネットワーク・外部ライブラリなし。`stream_three.txt` は出力そのもの（絶対パスを含まない）。`.log` は `.gitignore` で除かれるので、拡張子は `.txt`。
- 結果: `Three1`（`stream` 無し、3 部品、接続 2 本）は 6 式・6 変数、`Three2`（各部品が自分で `c.h` を定める）は 9 式・9 変数。差の 3 本は部品の自分の式で、接続の式は足されていない。`Three2In` は `inStream` を使う変数の 1 本の式が増えて 10 式。

## rust_order_mutation_rerun.csv

- 目的: S198 の `rust_order_mutation.csv`（23 章「入れ替えるとモックの試験が落ちる」）を、作業用のコピーで回し直した。リポジトリの `src/Rust/` は書き換えていない。
- 実行体: cargo 1.99.1。`cargo test --locked --offline -j 2 --no-fail-fast` を 3 回（書き換えなし、M1、M2）。コピーはリポジトリの `target/`（`.gitignore` 済み）に置き、終わってから消した。
- M1 は S198 と同じ（成功の経路の `drop` の入れ替え）。M2 は S198 の記述に従って自分で書き直した（`Option<Instance>` の置き場を `lib` の宣言より前に置く）。失敗した試験の集合は S198 と一致した。
- 読み取れること: 順序を入れ替えるとモックの試験が落ちる。落ちた理由（シグナルの種類）は確かめていない。順序そのものを記録して比べる試験ではない。

## cosim_closed_form.csv / mpc_swing_other_outdoor.csv / closed_loop_stop.csv / r_sweep_fine.csv / window_limit_mc.csv / gain_interval_seeds.csv

`src/Python/figures/chapter_bodies_fix_audit_records.py`（標準ライブラリと `src/Python/controls/extended.py` の PID だけ）が書く。S199 の記録と同じ主張を、別の書き方で確かめる。

- `cosim_closed_form.csv`: 25 章。Jacobi 型で部分が厳密なら 1 刻みの係数は `exp(-a1) + exp(-a2) - 1`（-1 と 1 の間で、H が大きくても -1 に届かない）。陽 Euler の部分は Jacobi 型で `1 - lam H`、Gauss-Seidel 型で `(1 - a1)(1 - a2)`。初期値は章の 17 ℃・5 ℃ と別の 30 ℃・-10 ℃。
- `mpc_swing_other_outdoor.csv`: 28 章。独立に書いた 1 ステップ MPC。外気 5 ℃の実測の半幅 0.0075 K は、必要な出力がちょうど Qmax の半分で、昇温と降温の 1 刻みの大きさが等しい 1 点の値。5.5 ℃では 0.0148 K で上限 0.015 K にほぼ届く。
- `closed_loop_stop.csv`: 32 章・36 章の数値例 6。自作の PID と厳密更新の 1R1C。Kp = 0.2・Ki = 0.0005・10 s で 293.051902 K・99.019 W（記録と一致）。Ki か刻みを半分にすると止まる点が上限に近づき、Kp = 0.5 では `Kp*e` だけで 1 を超えるので 293.15 K に届く。止まる温度の不足は `10 * Ki * e * dt` 以下。
- `r_sweep_fine.csv`: 36 章。ヒステリシスの逸脱は R = 5 の 9.04 から R = 6 の 9.13 K h へ増える（電力量は下がる）。MPC の逸脱が最小になるのは R = 2.1 以上。
- `window_limit_mc.csv`: 33 章。雑音を乱数で引いて、損失を無視する方式の二乗平均誤差が最小になる窓（種 2024、窓 150 s 刻み、4000 回）。S199 の閉じた式（窓 50 s 刻み）と近い値。
- `gain_interval_seeds.csv`: 33 章。温度差 2 K（半幅 0.2 K 一様）、電力 1 W（±2 % 一様）の利得の 95 % の幅。種 100〜109。電力の誤差を含めると 0.900〜1.100（章の種 34 の 0.900〜1.099 は種の幅の中）。温度差だけだと 0.905〜1.095。両端を取った最悪は 0.882〜1.122。
