# 27 Rumoca：Rust 製のコンパイラで Decay を解く

## 学習目標・前提・時間

- Rumoca が `.mo` から何を出すか（solve IR とシミュレーション結果）を、段ごとに言える。
- CI の記録の x(10) を解析解 exp(-1) と比べ、差を数で示せる。
- 「コンパイルが通った」と「数値が合った」を別の確認として書き分けられる。

前提は [03](03-language.md) の未知数と方程式の数え方、[05](05-numerics.md) の陽 Euler。時間は 45 分。次は [28](28-controls.md)。Rumoca は手元に無く（`command -v rumoca` は何も返さない）、実行は CI の記録。[23](23-rust.md) の Rust（FFI で FMU を動かす）とは別の話で、こちらは Rust で書かれた Modelica のコンパイラ。

## 原理

CogniPilot の Rumoca は Rust 製の Modelica コンパイラで、Modelica のパッケージを記号的な式にして他の道具へ渡すことを目標にする [8]。段は parse、resolve、typecheck、instantiate、flatten、DAE で、DAE から solve IR（JSON）、シミュレーション、テンプレートによるコード生成が出る [8]。README は開発中でバグがあり得ると明記し、ライセンスは Apache-2.0 [8]。

対象は [Decay.mo](../../src/Modelica/rumoca/Decay.mo)。`der(x) = -k*x`、k = 0.1 1/s、x(0) = 1。

| 記号 | 意味 | 単位 |
| --- | --- | --- |
| k | 減衰率（parameter） | 1/s |
| x、t | 状態、時刻 | -、s |
| g | 陽 Euler の 1 ステップの倍率 | - |

## 式の導出と単位の確認

1. `der(x)` と `k*x` はどちらも 1/s。k t は無次元で、解は `x = exp(-k t)`。時定数 1/k は 10 s で、t = 10 s に exp(-1)。
2. [03](03-language.md) の数え方では、未知数は x の 1 つ（k は parameter）、方程式も 1 本。solve IR の状態 1・パラメータ 1 と合う。
3. 陽 Euler なら [05](05-numerics.md) の `g = 1 + λ dt` で、λ = -k、dt = 0.1 s から g = 0.99。

## 数値例 1: Rumoca の結果と解析解

CI の `rumoca` ジョブ（run 42466555449）は `--t-end 10 --dt 0.1`、許容差は既定で、101 点を書いた。x(10) は 0.36787963（全桁 0.367879627…）、exp(-1) は 0.36787944 で、全桁の差は 1.86e-7（8 桁の引き算は 1.9e-7）。全 101 点の最大差は 1.94e-7（基準は 1e-4）。ログの 4 行（t = 0 を除く）の差は 0.1 s で 1.91e-9、9.9 s で 1.88e-7 と、時間とともに大きい。

## 数値例 2: 陽 Euler を物差しにする

刻み 0.1 s の陽 Euler は 10 s に 0.99^100 = 0.36603、誤差は 1.85e-3。Rumoca の最大差の約 9500 倍で、CI の結果は刻み 0.1 s の陽 Euler ではない。公式の記述とソースでは、既定の `--solver` は `auto`（初期点の線形化が使えれば BDF、使えなければ陽 Runge–Kutta 系の rk-like）、許容誤差の既定は rtol = atol = 1e-6 [351][352][353]。CI の Decay は BDF と推定する。掘り下げ資料 [L3-4](../deep-dive/solvers/l3-4-rumoca-solvers.md) が手元で動かした v0.10.4（CI と同じ実行体、2026-12-16）では、`auto` が 4 モデルすべてで `bdf` とバイト単位で同じ出力で、最大差 1.94e-7 は `auto`・`bdf` と一致し、rk-like の 5.015e-07 と違った。CI の実行が使った方法の表示は見ていない。誤差を決めるのは方程式ではなく積分の方法で、[05](05-numerics.md) と同じ。

## 構成図

```mermaid
flowchart LR
  A["Decay.mo"] --> B["parse から flatten"] --> C["DAE"]
  C -->|"compile --emit solve-json"| D["solve IR: 状態 1、パラメータ 1"]
  C -->|"sim --t-end 10 --dt 0.1"| E["Decay.csv: 101 点"]
  D --> F["verify_decay.py"]
  E --> F
  F --> G["exp(-k t) との差 < 1e-4"]
```

IR を作るコマンドと積分するコマンドは別で、確かめることも別。IR は状態とパラメータの数、CSV は解析解との差。

## OpenModelica との違い（この教材でやったこと）

| | OpenModelica 1.27.2 | Rumoca v0.10.4 |
| --- | --- | --- |
| CI のジョブ | `openmodelica` | `rumoca` |
| 入力 | 教材の 8 モデル | `Decay.mo` の 1 モデル |
| 出力 | checkModel、simulate、FMU | solve IR、CSV |
| 比べた相手 | 解析解、方程式版、FMU | 解析解 |

同じ Decay を OpenModelica では動かしておらず、2 つのコンパイラどうしは比べていない。Rumoca の 1.94e-7（Decay）と OpenModelica の 2.72e-6 V（RC、[05](05-numerics.md)）は別のモデルと許容差で、優劣は言えない。MSL などの大きなライブラリ、構文の範囲、FMU の書き出しは試しておらず【未確認】。README に対応表は無い [8]。

## 実行

```bash
python3 src/Python/figures/fig_recorded_convergence.py
python3 scripts/build_figures.py --check
```

1 本目は `data/recorded-convergence/` に CSV 4 本と SVG 4 枚を作り、Rumoca は動かさない。2 本目は作り直した結果とバイト比較する。Rumoca の実行は CI だけで、版 v0.10.4 と SHA-256 は `.github/workflows/ci.yml` の `rumoca` ジョブが固定する。

## 期待結果と図の読み方

![Rumoca の記録と陽 Euler の誤差。陽 Euler は 5e-5 から 1.8e-3 へ増え、Rumoca の 4 行は 1e-9 から 1e-7 にある](../../data/recorded-convergence/rumoca_decay.svg)

横軸は時刻（s）、縦軸は解析解との差の常用対数。線は陽 Euler（Python）、点はログの 4 行、破線は記録の最大差。

| 内容 | 区分 | 根拠 |
| --- | --- | --- |
| x(10)、最大差、状態数、射影の失敗 0 回 | CI で実行（既存の記録） | run 42466555449（S025） |
| 図、陽 Euler の誤差 | 実行した（手元、Python の計算） | 図のモジュール（2026-12-03、S088） |
| Rumoca を実行 | 実行した（手元） | L3-4 |
| MSL、FMU、v0.11.1 | 未実行 | CI は v0.10.4 の Decay だけ |

## よくある誤りと切り分け

- `rumoca: command not found`: 手元に無い。成功を推測せず CI の記録で確かめる。
- IR が出たので合っているとした: IR は構造（状態 1、パラメータ 1）だけで、積分は別。確認: `verify_decay.py` の基準 2。
- `--dt 0.1` を積分の刻みと読んだ: 公式 docs では出力の間隔で、陽の経路では固定刻みにもなる [351]。記録は 101 点で、結果は Euler の 0.1 s と合わない（数値例 2）。

## 演習

[演習 27](../exercises/27-rumoca.md)。図解は [ch27-rumoca-decay.html](../figures/explainers/ch27-rumoca-decay.html)、ノートは `src/marimo/ch27_rumoca_decay.py`。

## まとめと次の章

- Rumoca は `.mo` から solve IR と CSV を出し、Decay の最大差は 1.94e-7（CI の記録）。
- 試したのは Decay の 1 モデルだけ。

## 制約と出典

- 確認日: 2026-12-03（積分法・`--dt`・最新の版は 2026-12-16）。【未確認】: 最大差の時刻、CI の Decay が BDF だったこと（推定）、CLI が許容誤差の既定を上書きするか、MSL・構文の範囲、FMU の書き出し。
- 版は v0.10.4（2026-11-02）に固定。最新は v0.11.1（2026-12-09）で、試していない [260]。
- [8] Rumoca の README（v0.10.4 と main で同一）。<https://raw.githubusercontent.com/CogniPilot/rumoca/main/README.md>（2026-12-03 UTC、本文を取得）。
- [260] Rumoca のリリース。<https://github.com/CogniPilot/rumoca/releases>（2026-12-16、API で最新の版と日付を取得）。
- [351] Rumoca docs の Solvers and Accuracy。<https://raw.githubusercontent.com/CogniPilot/rumoca/main/docs/user-guide/src/simulation/solvers.md>（2026-12-16、本文。v0.10.4 と同一）。
- [352] Rumoca の `SimOptions` の既定。<https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver/src/solver.rs>（同上、v0.10.4 の本文）。
- [353] Rumoca の `auto` の選択。<https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-sim/src/diffsol.rs>（同上、v0.10.4 の本文）。

[//]: # (chapter-type: v2)
