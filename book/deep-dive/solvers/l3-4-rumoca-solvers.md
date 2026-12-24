# L3-4 Rumoca のソルバー

- 段: L3（実装・仕様・ツール別）
- 前提: [27 Rumoca](../../chapters/27-rumoca.md)、[L2-4 多段法](l2-4-multistep.md)、[L1-7 DAE とイベントの入口](l1-7-dae-events.md)
- 読む時間: 約 40 分
- ここで分かること:
  - Rumoca v0.10.4 で選べるもの（`--solver`、許容誤差、出力刻み）と、選べないもの
  - 手元で実行して分かったこと。`auto` は `bdf` と同じ出力になり、許容誤差・`--dt`・イベント・DAE の効き方が公式の記述と合う点と合わない点
  - v0.11.x での変更（ソースと文書を読んだだけで、動かしていない）

## 公式の記述と、選べるもの

CI が使う v0.10.4（`rumoca` ジョブ）の `--solver` の値は、`auto`・`bdf`・`rk-like`・`velimplicit` です。手引きの表（`solvers.md`）に載るのは前の 3 つで、表にない名前は、別の方法へ黙って替えず、有効な名前を挙げてエラーにする、と書かれています [351]。`velimplicit` は `--help` と `SimSolverMode` にあり、1 ms の固定刻みで線形陰的 Euler を使う、使うと決めたときだけの方法です [352]。

`auto` は、モデルの構造から選びます。ソースでは、BDF の初期の線形化ができれば BDF、できないときだけ rk-like になり、選択は 1 回の実行の間変わりません [353]。許容誤差の既定は相対・絶対とも 1e-6 です [352]。`--rtol`・`--atol` は `--help` にありますが、`cli.md` の表にはありません [440]。選べない方法もあります。`euler`・`dopri5`・`BDF` は、終了コード 2 のエラーでした。

## ソースで読んだ積分器

- `bdf`: diffsol の `Bdf`（可変刻み・可変次数の BDF）を、モデル交換（ME）の積分器として使います。非線形方程式はニュートン法と後退の直線探索で解き、行列は密です。絶対許容誤差は状態ごとに atol に公称値を掛けた値です [442]。diffsol 0.13.2 の `bdf.rs` と `line_search.rs` に、Rumoca 側の修正が入っています [443]。
- `rk-like`: Dormand–Prince の 5(4) 組です。誤差は、状態ごとの尺度（atol と rtol × 状態の大きさ）の最大ノルムで測り、1 を超えれば棄却します。次の刻みは 0.9 × 誤差の −0.2 乗を 0.2〜5 倍に収めて決めます。モデル側が試行点を拒否（Discard）したときは 0.25 倍に縮めます [446]。
- イベント: ホストが、受理した刻みの上で積分器の連続拡張（補間）を走査し、最初の交差を Illinois 型の割線法で絞ります。刻みは棄却も短縮もしません [444]。設計文書（SPEC_0038、状態は DRAFT）は、内部のソルバーの境界を FMI 3 の ME だけとします [445]。

## 手元の実行で分かったこと

v0.10.4 の実行体（SHA-256 は CI のピンと一致）で、4 モデルを 4 つの方法で解きました（2026-12-16、手元。CI ではない）。表は解析解との最大誤差です（Decay・Stiff2 は無次元、RC は V、RoomControl は K）。出力間隔は Decay 0.1 s、RC・Stiff2 0.01 s、RoomControl 60 s で、L3-1 の omc（500 区間）と測る点が違います。

- `auto` は、4 モデルすべてで `bdf` とバイト単位で同じ出力でした。
- CI の Decay の最大誤差 1.94e-7 は、手元の `auto` と `bdf` の値と一致し、`rk-like` の 5.015e-07 とは違います。27 章の【未確認】（CI の Decay がどの方法だったか）は、BDF らしいと推定できます。

| モデル | auto | bdf | rk-like | velimplicit |
| --- | --- | --- | --- | --- |
| Decay | 1.94e-07（bdf と同じ出力） | 1.94e-07 | 5.015e-07 | 1.839e-05 |
| RC | 2.52e-06（bdf と同じ出力） | 2.52e-06 | 3.537e-07 | 0.0001839 |
| Stiff2 | 1.283e-06（bdf と同じ出力） | 1.283e-06 | 1.855e-06 | 0.0009271 |
| RoomControl | 0.0002786（bdf と同じ出力） | 0.0002786 | 2.169e-05 | 6.64e-06 |

許容誤差を `--rtol` と `--atol` の両方に同じ値で与えると、最大誤差は許容誤差に従って下がりました。1e-8 から 1e-10 では、Stiff2 の bdf が約 60 倍、rk-like が約 99 倍下がっています。片方だけ 1e-8 にすると、`--rtol` だけでは 1.283e-06 から 1.424e-06 と下がらず、`--atol` だけでは 5.409e-07 でした（Stiff2 の bdf）。

| 許容誤差 | RC・bdf | RC・rk-like | Stiff2・bdf | Stiff2・rk-like |
| --- | --- | --- | --- | --- |
| 1e-3 | 0.0004567 | 0.0004857 | 0.0005817 | 0.001903 |
| 1e-4 | 0.0001068 | 3.707e-05 | 9.057e-05 | 0.0001751 |
| 1e-6 | 2.52e-06 | 3.537e-07 | 1.283e-06 | 1.855e-06 |
| 1e-8 | 6.07e-08 | 3.772e-09 | 6.772e-08 | 1.659e-08 |
| 1e-10 | 1.282e-09 | 3.881e-11 | 1.128e-09 | 1.674e-10 |

| 片方だけ（Stiff2・bdf） | 最大誤差 |
| --- | --- |
| --rtol only（1e-8） | 1.424e-06 |
| --atol only（1e-8） | 5.409e-07 |

注釈の効き方は手引きと合いました。`experiment(Tolerance=1e-8)` は、直接の CLI の実行で出力を変えませんでした。手引きは `Tolerance` と `Interval` を scenario とブラウザの実行用と書きます [351]。`experiment(Solver="rk-like")` と `StopTime` は効きました（`--solver rk-like` と同じ出力、`--t-end` なしで t = 5 まで）。`support-status.md` の「直接の CLI は StopTime を無視する」は、この版の実行と合いません。同じ手引きの `cli.md` が「`StopTime` が既定」と書いており、文書の中で食い違っています [441]。

`--dt` は出力間隔でした（ソース [931]）。bdf の t = 1 の値は `--dt` が 0.1 でも 0.001 でも同じ 0.36787965074964857 で、rk-like も有効数字 10 桁までは同じでした。手引きは陽解法の固定刻みでもあると書きますが、この実行で効果は小さいものでした。Stiff2 の velimplicit は、`--dt` 0.001 だけ 0.1323 と大きくなりました。内部の刻みは 1 ms 固定で（既定 `step` 1.0e-3 [936]）、`--dt` は出力の時刻だけを選ぶので、0.001 では t = 0.001 が出力に入ります。後退 Euler の再計算は、上の表の記録に一致しました（Rumoca は未実行）。

| 出力間隔 `--dt` | 0.1 | 0.01 | 0.001 | 指定なし |
| --- | --- | --- | --- | --- |
| Stiff2・bdf | 1.278e-06 | 1.283e-06 | 2.866e-06 | 1.283e-06 |
| Stiff2・rk-like | 1.512e-06 | 1.855e-06 | 1.919e-06 | 1.861e-06 |
| Stiff2・velimplicit | 0.000184 | 0.0009271 | 0.1323 | 0.0009271 |

イベントについては、手引きの警告を確かめられませんでした。手引きは、切替が密な系で implicit が止まる（「Step size is too small」）と警告し、`rk-like` を勧めます [351]、[459]。手引きの例のサーモスタット（切替は厳密に 87 回）は、この実行では `auto` でも止まらず、87 回の切替を見つけました。時刻の誤差は bdf のほうが小さくなりました。

| モデル | 方法 | 初回の衝突時刻の誤差（s）、または切替の数 | 切替時刻の誤差の最大（s） |
| --- | --- | --- | --- |
| Ball | bdf | 1.974e-09 | |
| Ball | rk-like | 9.992e-15 | |
| Thermostat | auto | 87（厳密 87） | 0.000489 |
| Thermostat | bdf | 87（厳密 87） | 0.000489 |
| Thermostat | rk-like | 87（厳密 87） | 0.02048 |

一方、切替の多い RoomControl（86400 s、127 回）では、切替時刻の誤差は rk-like と velimplicit のほうが小さくなりました（下の表）。ただし velimplicit は約 180 秒、bdf は約 0.05 秒かかりました。

| 方法 | 切替の数 | 切替時刻の誤差の最大（s） |
| --- | --- | --- |
| auto | 127 | 0.1787 |
| bdf | 127 | 0.1787 |
| rk-like | 127 | 0.01402 |
| velimplicit | 127 | 0.004284 |

剛い系（Van der Pol、mu = 1000、t = 3000）では、bdf が 0.1 秒未満で終わり、rk-like は 7 秒ほどかかりました。velimplicit は完了しませんでした。手引きと合います。

| 方法 | 結果 | x(3000) |
| --- | --- | --- |
| auto | 完了 | -1.5105276452102403 |
| bdf | 完了 | -1.5105276452102403 |
| rk-like | 完了 | -1.5106066920574392 |
| velimplicit | 完了せず（[EX001] non-finite derivative evaluation for state 'y'） | |

DAE は、index 1・2・3 の小さな例を解きました。手引きの `support-status.md` は、高 index の多くをダミー導関数の方法で下げると書き、直交座標の振り子の一部は構造的に特異として拒否される、と述べます [441]。この教材の定式化（長さ 1 の直交座標の振り子、index 3）は拒否されず、`--inspect structure` が「y、vy を積分する」と示しました。

| モデル・方法 | 最大誤差 | 拘束の残差の最大 | 積分された変数 |
| --- | --- | --- | --- |
| Dae1・bdf | 5.646e-06 | （拘束なし） | （すべて） |
| Dae2・bdf | 4.462e-07 | 0 | （すべて） |
| Pendulum・bdf | （厳密解なし） | 1.986e-10 | y, vy |
| Pendulum・rk-like | （厳密解なし） | 1.876e-10 | y, vy |

## v0.11.x での違い（取得状態を併記）

v0.11.0（2026-11-30）と v0.11.1（2026-12-09）は、ソースと文書を読んだだけで、実行体は動かしていません（取得状態: `solver.rs`・`diffsol.rs` は本文、リリースノートは GitHub の API の応答だけ）。読んだ範囲の違いは次のとおりです。

- `SimSolverMode::FixedStep`（名前は `fixedstep`、1 ms の刻み、古典的な 4 次）が加わり、`DiffsolMethod` の列挙が消えました [448]。
- `auto` が、BDF の初期の線形化ができないときに rk-like を選ぶ作りは、v0.11.1 にも残っています [449]。
- v0.11.0 のノートには、NDF の誤差の次数の修正と、疎な LU 分解の再利用があります [447]。

この教材は、v0.10.4 に固定したままです。上の実行結果が v0.11.x でも同じかは【未確認】です。

## 数値例（この教材で実行したもの）

```bash
python3 src/Modelica/solver-experiments/refresh_solver_rumoca.py --rumoca <v0.10.4 の実行体>   # SHA-256 を照合して実行
python3 src/Python/figures/fig_solver_rumoca.py                                                # CSV から図と照合の表を作る
python3 -m unittest tests/test_solver_rumoca_fmu_types_results.py
```

![RC と Stiff2 の最大誤差と許容誤差（log10）](../../../data/solver-rumoca/tolerance_error.svg)

値は [`data/solver-rumoca/`](../../../data/solver-rumoca/runs.csv) にあります。

## よくある誤り

- 「`auto` は、状況を見て rk-like に切り替える」: ソースでは、選択は 1 回の実行の最初に決まります。確認: 出力を `--solver bdf` と比べます。
- 「`experiment(Tolerance=...)` で、直接の CLI の許容誤差が決まる」: この版の実行では変わりませんでした。確認: `--rtol --atol` と比べます。
- 「`--dt` を小さくすれば、bdf の精度が上がる」: t = 1 の値は同じで、出力点が増えるだけでした。確認: 2 通りの `--dt` で同じ時刻の値を比べます。

## もっと深く

- 前のページ: [L3-1 OpenModelica のソルバー](l3-1-openmodelica-solvers.md)、[L2-5 陰的ソルバーとニュートン法](l2-5-implicit-newton.md)
- 次のページ: [L3-6 他の FMU 形式とソルバー](l3-6-other-fmu-types.md)
- 他のツール: [L3-2](l3-2-other-tools.md)

## 出典

- 確認日: 2026-12-16。Rumoca v0.10.4 の実行体は手元で実行（2026-12-16）。
- [351] [Rumoca docs: Solvers and Accuracy（`solvers.md`）](https://raw.githubusercontent.com/CogniPilot/rumoca/main/docs/user-guide/src/simulation/solvers.md)（確認日 2026-12-16。選べる名前、許容誤差と注釈、`--dt`。v0.10.4・v0.11.0・v0.11.1 のタグと同じ本文）。
- [931] [Rumoca v0.10.4: `cli.rs`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca/src/cli.rs)（確認日 2026-12-23。484 行「Optional fixed output interval (dt). If omitted, runtime chooses automatically.」。本文を取得）。
- [936] [Rumoca v0.10.4: `rumoca-solver-velimplicit/src/me_integrator.rs`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver-velimplicit/src/me_integrator.rs)（確認日 2026-12-23。「Fixed-step linearly implicit Euler」、`VelImplicitConfig` の既定は `step: 1.0e-3`・`jacobian_reuse: 200`（52・53 行）。本文を取得）。
- [352] [Rumoca v0.10.4: `solver.rs`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver/src/solver.rs)（確認日 2026-12-16。`SimOptions` の既定、`SimSolverMode`。本文を取得）。
- [353] [Rumoca v0.10.4: `diffsol.rs`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-sim/src/diffsol.rs)（確認日 2026-12-16。`select_auto_integrator`。本文を取得）。
- [440] [Rumoca v0.10.4: `cli.md`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/docs/user-guide/src/tools/cli.md)（確認日 2026-12-16。`--solver`、`--dt`、`--t-end`。本文を取得）。
- [441] [Rumoca v0.10.4: `support-status.md`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/docs/user-guide/src/language/support-status.md)（確認日 2026-12-16。高 index、StopTime、止まる警告。本文を取得）。
- [442] [Rumoca v0.10.4: `rumoca-solver-diffsol/src/me_integrator.rs`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver-diffsol/src/me_integrator.rs)（確認日 2026-12-16。BDF の積分器。本文を取得）。
- [443] [Rumoca v0.10.4: `vendor/diffsol/RUMOCA_PATCH.md`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/vendor/diffsol/RUMOCA_PATCH.md)（確認日 2026-12-16。diffsol 0.13.2 への修正。本文を取得）。
- [444] [Rumoca v0.10.4: `rumoca-solver/src/fmi_me/root.rs`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver/src/fmi_me/root.rs)（確認日 2026-12-16。イベントの探索。本文を取得）。
- [445] [Rumoca v0.10.4: `SPEC_0038_UNIFIED_FMI_EXECUTION.md`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/spec/SPEC_0038_UNIFIED_FMI_EXECUTION.md)（確認日 2026-12-16。状態は DRAFT。本文を取得）。
- [446] [Rumoca v0.10.4: `rumoca-solver-rk45/src/me_integrator.rs`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver-rk45/src/me_integrator.rs)（確認日 2026-12-16。Dormand–Prince 5(4)、誤差と刻みの制御。本文を取得）。
- [447] [Rumoca v0.11.0 のリリースノート（GitHub の API）](https://api.github.com/repos/CogniPilot/rumoca/releases/tags/v0.11.0)（確認日 2026-12-16。応答の本文だけを読んだ）。
- [448] [Rumoca v0.11.1: `solver.rs`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.11.1/crates/rumoca-solver/src/solver.rs)（確認日 2026-12-16。`FixedStep`。本文を取得）。
- [449] [Rumoca v0.11.1: `diffsol.rs`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.11.1/crates/rumoca-sim/src/diffsol.rs)（確認日 2026-12-16。`auto` の選択。本文を取得）。
- [459] [Rumoca v0.10.4: `troubleshooting.md`](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/docs/user-guide/src/troubleshooting.md)（確認日 2026-12-16。「Step size is too small」。本文を取得）。
- 【未確認】v0.11.x の実行体での結果。Windows・macOS の実行体。`--dt` が rk-like の内部の刻みにどう効くか（`cli.rs` は読んだが、積分器は未読）。Stiff2 の velimplicit の 0.1323 を、Rumoca 自体で内部の刻みから確かめること（後退 Euler の再計算とは一致）。CI の Decay が BDF だったこと（推定）。
