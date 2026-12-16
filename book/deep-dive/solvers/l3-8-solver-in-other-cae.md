# L3-8 他の CAE でのソルバーの役割

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-1 用語と全体の地図](l1-1-glossary-map.md)、[L2-5 陰解法の中身](l2-5-implicit-newton.md)、[26 OpenFOAMと熱境界](../../chapters/26-openfoam.md)
- 読む時間: 約 30 分
- ここで分かること:
  - 「ソルバー」という語が、Modelica・CFD・構造・回路・建物のエネルギー計算で何を指すか（1 枚の対応表）
  - 時間の進め方・非線形や連成の反復・線形ソルバーの 3 層に分けて読む見方
  - この教材の OpenFOAM の例の、時間スキームと線形ソルバーの設定と、CI で測った次数

## 同じ語で、指すものが違う

Modelica では「ソルバー」は、ほぼ時間積分器（DASSL・CVODE など）です。その中で各刻みの Newton 法と線形ソルバーが働きます（L2-5）。他の分野では、同じ語が別の層を指します。次のように 3 層に分けて読むと整理できます（筆者の整理）。

1. 時間の進め方（Euler、BDF、Newmark、中心差分など）
2. 非線形や連成の反復（Newton 法、圧力と速度の反復）
3. 線形方程式を解く部分（直接法、Krylov 法、マルチグリッド）

OpenFOAM 自身が、この区別を文書に書いています。ユーザーガイドは「線形ソルバー」を行列方程式を解く方法と呼び、問題全体の方程式とアルゴリズムを表す `incompressibleFluid` のようなモジュール型のソルバーと分けます [549]。

| 分野（道具） | 時間の進め方 | 反復 | 線形ソルバー | 刻みを決める者 |
| --- | --- | --- | --- | --- |
| Modelica（OpenModelica） | DASSL・CVODE（BDF）、Euler、RK | 刻みごとの Newton | 密・疎の LU、Krylov | ソルバー（可変）か利用者（固定） |
| CFD（OpenFOAM v12） | `ddtSchemes`（Euler、backward、CrankNicolson ほか） | SIMPLE・PIMPLE | PCG・PBiCGStab・smoothSolver・GAMG | 利用者の `deltaT`、`maxCo` で調整 |
| 構造の動解析（OpenSees の文書） | Newmark（陰的）、中心差分（陽的） | 線形化して反復で解く | 線形化した系、質量が対角なら対角 | 利用者（安定限界あり） |
| 回路（ngspice） | 台形則（既定）、Gear（2〜6 次） | Newton–Raphson | 【未確認】 | ソルバー（打ち切り誤差の許容を持つ） |
| 建物のエネルギー計算（EnergyPlus） | 刻みごとの準定常の収支、壁は CTF か有限差分 | 予測子・修正子 | 有限差分の内側は Gauss–Seidel 反復 | 利用者（ゾーン）と可変（システム） |

## CFD: 時間スキーム、圧力と速度の連成、線形ソルバー

OpenFOAM v12 は、時間の項を `fvSchemes` の `ddtSchemes` で選びます。`Euler` は 1 次の陰的で bounded、`backward` は 2 次の陰的で非有界になりうる、`CrankNicolson` は 2 次の陰的で bounded（off-centering の係数は通常 0.9）、`localEuler` は局所の時間刻みで定常へ近づける擬似過渡です [548]。`Euler` は L1-3 の後退 Euler に当たります（筆者の対応）。刻みは `controlDict` の `deltaT` で、`adjustTimeStep` が `maxCo`（最大クーラン数）に従って変えます [550]。刻みは、誤差の見積もりではなくクーラン数で調整するのが通例です（文書は usually と書きます）。

圧力と速度の連成は、SIMPLE（定常向き）と PIMPLE（PISO と SIMPLE の組み合わせ）です。どちらも圧力方程式で質量保存を課し、速度を陽的に修正し、式を回すループが違います [549]。PISO は Issa（1986）、SIMPLE は Patankar・Spalding（1972）が原典です（書誌のみ [557]、[559]）。`fvSolution` の `solvers` は各式の線形ソルバーを選び、`tolerance`・`relTol`・`maxIter`（既定 1000）で止めます。過渡では `relTol` を 0 にするのが普通です [549]。

## 構造・回路・建物

構造の動解析では、Newmark 法が `β`・`γ` を持ちます。`2β ≥ γ ≥ 1/2` で無条件安定、2 次精度は `γ = 1/2` のときだけで、`γ = 1/2`・`β = 1/4` が平均加速度法です。加速度を未知数にして `β = 0` とすると、陽的な中心差分になり、安定には `Δt/Tn < 1/π`（`Tn` は最小の周期）が要ります。質量が対角で減衰が無ければ、連立方程式は解かずに済みます [551]、[552]。刻みの上限が最小の固有周期で決まる点は、L1-5 の剛性と同じ構造です。

回路の ngspice は、`METHOD` で Gear か台形則（既定）を選び、`MAXORD` は Gear が 2〜6（既定 2）、台形則で 1 なら後退 Euler になります。台形則の振動を抑える `XMU` もあります [553]。方程式の組み方の修正節点解析は用語集にあり、原典は Ho・Ruehli・Brennan（1975、書誌のみ [558]）です。

EnergyPlus は、時間刻みごとに準定常の熱収支を解き、境界値は刻みの間は一定の階段で扱います [554]。壁の熱伝導は、応答係数から作る伝達関数（CTF）の時系列か、有限差分（Crank–Nicolson は 2 次、fully implicit は 1 次）です [555]、[556]。有限差分の内側では、under-relaxation つきの Gauss–Seidel 反復で節点温度を更新します [556]。L3-7 の連成の Gauss–Seidel 型とは別の層の同名の方法です。室温は予測子・修正子で更新し、ゾーンの刻みは固定、システムの刻みは 1 分からゾーンの刻みまで可変です [554]。

## この教材の OpenFOAM の例（solid-slab）

1 m の固体スラブの熱伝導だけを解くので、圧力と速度の連成は出ません。`fvSolution` の `PIMPLE` には `nNonOrthogonalCorrectors 0` だけがあります。設定は次のとおりです。

| ファイル | 項目 | 値 |
| --- | --- | --- |
| `fvSchemes` | `ddtSchemes` の `default` | Euler |
| `fvSolution` | `solvers` の `e` | GAMG、tolerance 1e-6、relTol 0.1、maxIter 10 |

`eFinal` は `$e` を引き継いで `relTol` だけを 0 にします。CI の記録（Foundation 12、run 42460522590、2026-11-08）は、`Euler` による時間が 1 次、空間が 2 次であることを示します。誤差は解析解との最大誤差（空間）と、刻みを半分にした解どうしの最大差（時間）です。

| 変えたもの | 最大誤差（空間）・最大差（時間）K | 傾き（log2 の比） |
| --- | --- | --- |
| 空間（20・40・80 セル、刻み 0.0125 s） | 0.098342 → 0.024771 → 0.0063351 | 1.99・1.97 |
| 時間（40 セル、刻み 1・0.5・0.25・0.125 s の解どうしの差） | 0.0069695 → 0.0034818 → 0.0017403 | 1.00・1.00 |

時間の誤差には空間の誤差が混ざるので、解どうしの差で見ています（26 章）。

## 数値例（この教材で実行したもの）

この節の数値は、26 章の CI の記録（`data/recorded-convergence/`）と、リポジトリの設定ファイルを読んだものです。今回は OpenFOAM も FEM・回路・建物のツールも実行していません（未実行）。他の分野は公式文書の記述で、動かして確かめていません。

```bash
python3 src/Python/figures/fig_solver_cosim.py    # 表の行を CSV から作る（L3-7 の実験も一緒に回る）
```

## よくある誤り

- 「SIMPLE は時間積分法」: 圧力と速度を結ぶ反復で、時間スキームは `ddtSchemes` が別に決めます。確認: `fvSchemes` と `fvSolution` を見ます。
- 「線形ソルバーの許容誤差を締めれば時間の誤差が減る」: 1 刻みの式を解く精度と、時間の離散化の誤差は別です。確認: 刻みを半分にして傾きを見ます。
- 「Gauss–Seidel は連成の用語」: EnergyPlus では有限差分の内側の線形な反復です。どの層の話かを確かめます。

## もっと深く

- 前のページ: [L3-7 マスターアルゴリズムと連成の安定](l3-7-master-algorithm.md)
- ツール別・ライブラリ: [L3-2](l3-2-other-tools.md)、[L3-3](l3-3-libraries.md)
- 次のページ: [L3-9 外部のソルバーを借りる](l3-9-borrowing-solvers.md)
- 範囲外: マルチボディ、HIL、商用の FEM は一次の文書を読んでおらず、扱いません。

## 出典

- 確認日: 2026-12-17。
- [548] [OpenFOAM v12 ユーザーガイド: fvSchemes](https://doc.cfd.direct/openfoam/user-guide-v12/fvschemes)（確認日 2026-12-17。`ddtSchemes`（steadyState・Euler・backward・CrankNicolson・localEuler）の説明。本文を取得）。
- [549] [OpenFOAM v12 ユーザーガイド: fvSolution](https://doc.cfd.direct/openfoam/user-guide-v12/fvsolution)（確認日 2026-12-17。線形ソルバーとモジュール型ソルバーの区別、`tolerance`・`relTol`・`maxIter`、SIMPLE・PIMPLE。本文を取得）。
- [550] [OpenFOAM v12 ユーザーガイド: controlDict](https://doc.cfd.direct/openfoam/user-guide-v12/controldict)（確認日 2026-12-17。`deltaT`、`adjustTimeStep`、`maxCo`。本文を取得）。
- [551] [OpenSees 文書: Newmark Integrator](https://opensees.github.io/OpenSeesDocumentation/user/manual/analysis/integrator/Newmark.html)（確認日 2026-12-17。Newmark 法の β・γ、無条件安定の条件、平均加速度法、β = 0 で陽的な中心差分。本文を取得）。
- [552] [OpenSees 文書: CentralDifference Integrator](https://opensees.github.io/OpenSeesDocumentation/user/manual/analysis/integrator/CentralDifference.html)（確認日 2026-12-17。中心差分の安定条件 Δt/Tn < 1/π、質量が対角なら対角のシステム。本文を取得）。
- [553] [Ngspice User’s Manual（Version 47+ 開発版、2026-11-15）](https://ngspice.sourceforge.io/docs/ngspice-manual.pdf)（確認日 2026-12-17。`METHOD`・`MAXORD`・`XMU`・`TRTOL`、Newton-Raphson、用語集の MNA。PDF を mutool で文字に抽出し、該当の記述だけ読んだ（765 ページ）。該当節を取得（一部））。
- [554] [EnergyPlus Engineering Reference 26.2: Summary of Time-marching Solution](https://bigladdersoftware.com/epx/docs/26-2/engineering-reference/summary-of-time-marching-solution.html)（確認日 2026-12-17。公式のドメインではない（EnergyPlus の README が「Big Ladder の独立したアーカイブ」と書く）。階段状の境界値、予測子・修正子、ゾーンの刻みとシステムの刻み。本文を取得）。
- [555] [EnergyPlus Engineering Reference 26.2: Conduction Through The Walls](https://bigladdersoftware.com/epx/docs/26-2/engineering-reference/conduction-through-the-walls.html)（確認日 2026-12-17。公式のドメインではない（EnergyPlus の README が「Big Ladder の独立したアーカイブ」と書く）。応答係数と伝達関数（CTF）の時系列の解。本文を取得）。
- [556] [EnergyPlus Engineering Reference 26.2: Conduction Finite Difference Solution](https://bigladdersoftware.com/epx/docs/26-2/engineering-reference/conduction-finite-difference-solution.html)（確認日 2026-12-17。公式のドメインではない（EnergyPlus の README が「Big Ladder の独立したアーカイブ」と書く）。Crank–Nicolson（2 次）と fully implicit（1 次）、Gauss–Seidel 反復と under-relaxation。本文を取得）。
- [557] [Issa（1986）Solution of the implicitly discretised fluid flow equations by operator-splitting（J. Comput. Phys. 62）](https://doi.org/10.1016/0021-9991%2886%2990099-9)（確認日 2026-12-17。PISO の原典の書誌（書誌のみ）。要旨のみ）。
- [558] [Ho・Ruehli・Brennan（1975）The modified nodal approach to network analysis（IEEE Trans. Circuits Syst. 22）](https://doi.org/10.1109/tcs.1975.1084079)（確認日 2026-12-17。修正節点解析の原典の書誌（書誌のみ）。要旨のみ）。
- [559] [Patankar・Spalding（1972）A calculation procedure for heat, mass and momentum transfer in three-dimensional parabolic flows（Int. J. Heat Mass Transfer 15）](https://doi.org/10.1016/0017-9310%2872%2990054-3)（確認日 2026-12-17。SIMPLE の原典の書誌（書誌のみ）。要旨のみ）。
- 【未確認】ngspice の線形ソルバー（行列の解き方）。OpenSees の非線形反復の既定。EnergyPlus の版による違い（26.2 を読んだ）。教科書・原論文の本文（書誌のみ）。マルチボディ・HIL・商用の FEM。
