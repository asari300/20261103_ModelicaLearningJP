# L3-8 Blocks と Complex の部品選び（式を自分で書くか、MSL の部品を使うか）

- 段: L3（実装・仕様・ツール別）
- 前提: [07 MSL](../../chapters/07-msl.md)の部品の表（`07-msl.md:20` の `Blocks` と `07-msl.md:21` の `ComplexBlocks` は表の 1 行ずつ）、[06 設計](../../chapters/06-design.md)の `block`（`06-design.md:84`）、[L1-3 離散事象の書き方](l1-3-discrete-events.md)の `ThermoWhen`
- 読む時間: 約 40 分
- ここで分かること:
  - L1-3 のサーモスタットと P 制御を MSL の部品で組むと、結果は式で書いた形と同じで、式と変数の数だけが 2 から 10 へ増えること
  - `Hysteresis` と `OnOffController` で、帯の与え方と出力 `y` の向きと `pre_y_start` の効き方が違うこと
  - `operator record` の `Complex` と `Modelica.ComplexMath` で、1 次の室のゲインと位相を求める形

## 題材: L1-3 の室を部品で組み直す

室は L1-3 と同じです（熱容量 200000 J/K、コンダクタンス 50 W/K、ヒーター 500 W、帯は 3〜6 度、0 度から始める）。`ThermoWhen` は `when` を自分で書きました。ここでは同じ判断を `Modelica.Blocks` の部品に任せ、結果と式の数を比べます。

## 1. Blocks にある部品

手元の omc（1.28.0-dev.beta.2）で、MSL 4.1.0 の `Modelica.Blocks` の下を数えました。`Interfaces` は部品でなく、部品が `extends` する入出力の型（`partial block` 43 個と `connector` 10 個）です。

| パッケージ | ブロック数 | 代表 |
| --- | --- | --- |
| `Logical` | 29 | `Hysteresis`・`OnOffController`・`Switch`・`Not`・`Timer` |
| `Nonlinear` | 7 | `Limiter`・`DeadZone`・`SlewRateLimiter` |
| `Math` | 58（`UnitConversions` の中に 26） | `Gain`・`Add`・`Feedback`・`BooleanToReal` |
| `Sources` | 31 | `Constant`・`Step`・`CombiTimeTable`（[L2-11](l2-11-time-tables.md)） |
| `Continuous` | 14 | `PI`・`PID`・`FirstOrder`・`TransferFunction` |
| `Discrete` | 8 | `Sampler`・`ZeroOrderHold`・`UnitDelay` |
| `Tables` | 4 | `CombiTable1Dv`・`CombiTable2Dv` |

選び方の目安は 1 つです。部品は式をそれぞれ 1 つ以上足し、図に描けて差し替えられます。式 1 本で済む判断を部品に分けると、式と変数の数が増えるだけです。

## 2. Hysteresis と OnOffController

`Hysteresis` の本体は `y = not pre(y) and u > uHigh or pre(y) and u >= uLow` で、`y` は帯の上で真です [1310]。ヒーターは「上を超えたら切」なので、`Not` で反転します（`BlkHyst`）。`ThermoWhen` の `when` と同じ 7 回切り替わり、時刻は厳密な値と 1.3e-5 s 以内、室温の最大誤差は 2.2e-8 でした。`ThermoWhen` との比べ方は [L2-12](l2-12-compare-results.md) の `compare_results`（`time_tol` 1e-6）で、`BlkHyst` の 648 点を `ThermoWhen` の曲線と比べた室温の差は最大 1.1e-9、`heater` の差は 0、7 回の切り替えの時刻のずれは最大 2.6e-7 s でした。`ThermoWhen` の事象の行まで含めて両側から比べると、室温の差は最大 4.3e-4 になります（行の間を直線でつないだ曲線との差を含みます）。式と変数は 3 から 8 に増えました。状態事象は 15 から 7 になりましたが、理由は調べていません。

`OnOffController` は帯を `reference` と `bandwidth` で与え、`y` が最初からヒーターの入です [1310]。`reference` 4.5・`bandwidth` 3 は `uLow` 3・`uHigh` 6 と同じ帯で、7 回、式 7 本でした。`bandwidth` 1 は 4〜5 度の帯で、22 回です。

**`pre_y_start`**: どちらも `initial equation pre(y) = pre_y_start` で始めます。室温が帯の中（4.5 度）から始まるとき、`pre_y_start` が最初の状態を決めます。`Hysteresis` は既定の偽で `y` が偽、つまりヒーターが入です。真にすると切で始まります。`OnOffController` は既定の偽が切で、向きが逆です。同じ既定値でも、最初のヒーターは反対になります。

## 3. Limiter と式 1 本、Math で組む P 制御

P 制御 `Qh = Kp (Tset − T)`（Kp = 250 W/K、設定 4 度）に、出力を 0〜500 W に切る限度を付けます。部品は `Constant`・`Feedback`・`Gain`・`Limiter`（`BlkLimiter`）、式は `Qh = min(Qmax, max(Qmin, Kp (Tset − T)))` 1 本（`BlkMinMax`）です。

| 形 | 式・変数 | 室温の最大誤差 | 状態事象 |
| --- | --- | --- | --- |
| `BlkLimiter`（`Limiter`） | 10・10 | 1.1e-9 | 0 |
| `BlkLimiter`（`strict = true`） | 10・10 | 1.1e-9 | 0 |
| `BlkMinMax` | 2・2 | 1.1e-9 | 0 |
| `BlkPBlocks`（限度なし） | 7・7 | 1.8e-9 | 0 |

`Limiter` の本体は `smooth(0, if u > uMax then uMax else …)` で、`strict` を真にすると `noEvent` が付きます [1311]。`homotopyType` は初期化の簡略化の指定で、ここでは動かしていません。結果は 3 つで同じで、刻み数も 411 で一致しました。違いは式の数だけです。`Constant`・`Feedback`・`Gain` の 3 部品が 5 本、`Limiter` が 3 本を足します。限度の効き方は閉じた式で決まり、室温が 2 度に達する 893 s までは上限、その先は 3.333 度へ向かいます。

## 4. Complex: operator record の入口

`Complex` は `re` と `im` を持つ `operator record` で、演算子を `operator` の中の関数で定義します（`'constructor'`・`'+'`・`'*'`・`'/'`）[1312]。定義は仕様 14 章にあり、演算子は関数呼び出しの短縮です [1159]。`Real` と混ぜた `a * b` は、`Real` を `'constructor'.fromReal` で `Complex` にして解きます。規則に書かれた変換は `Real` から `Complex` への向きだけです。

1 次の室 `H(jω) = 1/(1 + jωτ)` を、τ = 10000 s（[L2-10](l2-10-poles-tf.md) の `LinRoom1` の極 −1e-4 の逆数）で 3 つの角周波数について、`Complex` の四則と `ComplexMath` の `abs`・`arg` で求めます [1313]。

| ω（rad/s） | ωτ | ゲイン | 位相（度） |
| --- | --- | --- | --- |
| 1e-5 | 0.1 | 0.99504 | −5.711 |
| 1e-4 | 1 | 0.70711 | −45.000 |
| 1e-3 | 10 | 0.09950 | −84.289 |

手計算の `1/√(1 + (ωτ)²)` と `−atan(ωτ)` との差は最大 2.2e-16 で、`Complex.'/'` の式を書き写した Python とも合いました。`exp` で `gain·exp(j·phase)` から組み直した値も 0.5 − 0.5j です。

## 壊した形

| モデル | 起きたこと |
| --- | --- |
| `BrokenBlkBand`（`uLow` 6、`uHigh` 3） | 検査は通り、実行が初期化で止まる。`Hysteresis limits wrong (uHigh <= uLow)`（`Logical.mo:523`） |
| `BrokenBlkType`（`Hysteresis` の `Boolean` を `Gain` の `Real` へ） | 検査で止まる。`The connectors in connect(hyst.y, power.u) are not type compatible.`（13 行目） |
| `BrokenBlkComplex`（`Real gain = H`） | 検査で止まる。`Type mismatch in binding gain = H, expected subtype of Real, got type Complex.`（7 行目） |

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/events/blocks/`](../../../src/Modelica/language-experiments/events/blocks/BlkHyst.mo)、記録は [`data/language-events/blocks/`](../../../data/language-events/blocks/blocks_runs.csv)（手元の omc 1.28.0-dev.beta.2、method は `dassl`）です。1.27.2 では未実行で、最初の CI の run のあとで確かめます。数えた部品は `msl_blocks.csv` にあり、本文の行番号は手元の MSL 4.1.0 の写しの `Logical.mo` と `Nonlinear.mo` の行です。ノートの STRICT が必須にするのは、室温と積算時間の厳密解との差、`Complex` の値（列が在るとき）、壊した 3 本が結果を出さないことだけで、式の数・事象・切り替えの回数と時刻は `LANG-DIAG` に出すだけです。

```bash
python3 src/Modelica/language-experiments/events/blocks/refresh_language_blocks.py
.venv/bin/python -m unittest tests.test_language_blocks
```

1 本目は手元の omc で記録を書き直し（omc の起動 21 回）、2 本目は記録と本文の数字を照合します。

## よくある誤り

- 「`Hysteresis` の `y` はヒーターの入」: 上の帯で真なので、ヒーターは `Not` を通した値です。`OnOffController` は逆で、`y` がそのままヒーターです。
- 「`uLow` と `uHigh` の大小は検査が見る」: `BrokenBlkBand` は `checkModel` が通りました。`assert` は実行の初期化で効きます。
- 「`Limiter` を `strict` にすると事象が止まる」: この例は `strict` の真偽にかかわらず状態事象 0 でした。`strict` の効きは、不連続が事象になる条件で変わります（調べていません）。
- 「`Complex` を `Real` の変数に入れても暗黙に実部が取れる」: 型の不一致で止まります。`.re`・`.im`・`abs` で取り出します。

## もっと深く

- `when`・`pre` で自分で書く形: [L1-3](l1-3-discrete-events.md)。`min`・`max`・`smooth` で事象を作らない書き方: [L2-7](l2-7-smooth-noevent.md)。状態機械: [L3-1](l3-1-state-machines.md)
- 2 つの結果の比べ方: [L2-12](l2-12-compare-results.md)。`Complex` の極と伝達関数: [L2-10](l2-10-poles-tf.md)。部品の `package.order` と版: [L3-5](l3-5-library-conventions.md)
- 確かめる問い: [exercises/events.md](exercises/events.md)

## 出典

- 確認日: 2026-12-30。omc 1.28.0-dev.beta.2 で実行（手元）。MSL の部品数は omc の `getClassNames`・`getClassInformation` で数えた。
- [1159] [Modelica Language Specification 3.6 の第 14 章 Overloaded Operators](https://specification.modelica.org/maint/3.6/overloaded-operators.html)（確認日 2026-12-30。14.1・14.3・14.5 を読んだ。14.7 の例は読んでいない）。
- [1310] [Modelica Standard Library v4.1.0 の Blocks/Logical.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Blocks/Logical.mo)（確認日 2026-12-30。`Hysteresis`・`OnOffController` を読んだ。ほかの部品は読んでいない。手元の写しと `diff` で差が無い）。
- [1311] [Modelica Standard Library v4.1.0 の Blocks/Nonlinear.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Blocks/Nonlinear.mo)（確認日 2026-12-30。`Limiter` を読んだ。手元の写しと `diff` で差が無い）。
- [1312] [Modelica Standard Library v4.1.0 の Complex.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Complex.mo)（確認日 2026-12-30。`'constructor'`・`'*'`・`'+'`・`'/'`・`'String'` を読んだ。手元の写しとの差は `revisionId` の 1 行だけ）。
- [1313] [Modelica Standard Library v4.1.0 の ComplexMath.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/ComplexMath.mo)（確認日 2026-12-30。`j`・`exp`・`abs`・`arg` を読んだ。手元の写しと `diff` で差が無い）。
- 【未確認】1.27.2 でのこれらのモデルの動き（式の数・事象・`Complex` の展開）。`Limiter` の `homotopyType` の効き。`Math` の `Gain`・`Feedback`・`BooleanToReal` と `Sources.Constant` の本体（部品として使い、数を数えただけで、ソースは読んでいない）。`Hysteresis` で状態事象が `when` の約半分になる理由。`Limiter` が `strict` に関わらず事象 0 になる理由。仕様 14.2・14.4・14.6・14.7。
