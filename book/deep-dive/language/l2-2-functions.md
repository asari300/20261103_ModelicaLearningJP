# L2-2 関数の規則

- 段: L2（規則と、壊れ方・直し方）
- 前提: [03 章](../../chapters/03-language.md)の関数の節（`03-language.md:60` の `twice` が 1 例だけ）。[L1-2](l1-2-record-enum.md)の record、[L1-1](l1-1-arrays-for.md)の `size`・`for`
- 読む時間: 約 35 分
- ここで分かること:
  - 関数に書けるものと書けないもの（`equation`・`der`・`when`・`time`・入力への代入）。配列・複数の出力・record の書き方
  - 既定値と名前つきの引数。スカラーの関数に配列を渡すと要素ごとに呼ばれること
  - 状態でない変数を関数で決めると、omc が関数を微分すること。`derivative` が要る場合

## 関数に書けるもの

関数は `function` で宣言する特別なクラスです。`input` と `output` が入出力で、局所変数は `protected` に置き、本体は 1 つの `algorithm` 節（か `external`）です [1200]。次の `wallG` は、層の厚さ `d[:]` と熱伝導率 `k[:]` を受け、熱抵抗を足して壁のコンダクタンスを返します。

```modelica
function wallG
  input Real d[:];
  input Real k[:];
  output Real G;
protected
  Real R;
algorithm
  R := 0;
  for i in 1:size(d, 1) loop
    R := R + d[i] / k[i];
  end for;
  G := 1 / R;
end wallG;
```

`FnWallG` は、これを 3 層（コンクリート・れんが・厚さ 0.05 m の木）の壁と、先頭 2 層だけの壁に呼びます。`C * der(T3) = wallG(d3, k3) * (Tout - T3)` の形で、呼び出しは式を増やさず、式 2 本・変数 2 個でした。コンダクタンスは 1.631 と 5.091 W/(m²K)、時定数 C/G は 12262 s と 3929 s で、厳密解との最大誤差（全部の行）は 1.1e-10 K と 1.1e-9 K でした。

`:` の大きさは呼ぶ引数で決まり、非入力の配列の大きさは入力から決めるか定数にします [1200]。`FnArrayOut` の `resist` は `output Real R[size(d, 1)]` で層ごとの抵抗を返し、`Real R[3] = resist(d3, k3)` と受けました。R は 0.0714・0.125・0.4167 m²K/W で、式 4・変数 4 でした。

入力は読み取り専用で、関数に `equation` 節は書けません [1200]。手元の omc は入力への代入を `Trying to assign to input component x.`（`BrokenFnInput`）、`equation` 節を `Equations are not allowed in function.`（`BrokenFnEq`）で止めました。`connect` は `equation` 節にしか書けないので、関数には書けません。`der`・`when`・`time` も止まりました。`time` は仕様の禁止の一覧（12.2）に無く、どこで禁じられているかは【未確認】です。関数の中の `if` や比較は、既定では事象を作りません [1200]。

## 複数の出力と record

出力は複数置け、呼ぶ側は左辺に組で書きます [1200]。`layerGC`（`FnRecord`）は、L1-2 の `Layer` から `G = k/d` と `C = ρ c d` を返し、`(G, C) = layerGC(concrete)` と呼びます。組の左辺は式 2 本に数えられ、式・変数は 6 でした。record を宣言すると同名の生成関数が暗黙に作られ、`Layer(k = 1.4, rho = 2240, c = 840, d = 0.05)` で値が作れます [1200]。コンクリートは G = 14・C = 188160、厚さ半分の層は 28・94080 で、時定数は 13440 s と 3360 s（4 分の 1）、最大誤差は 9.2e-11 K と 1.2e-9 K でした。

record を返す関数は `half := Layer(k = lay.k, ..., d = lay.d / 2)` と生成関数で書くと半分の層（G = 28）になりました（`FnRecordOut`）。`half := lay; half.d := lay.d / 2;` と 1 要素だけ変える書き方（`FnRecordCopy`）は、手元の版では書き換えが効かず G = 14 のままで、温度は厳密解から最大 0.47 K ずれました。原因は【未確認】です。

## 既定値と名前つきの呼び出し

入力に `= 値` を付けると既定値です。位置の引数を先に、名前つきの引数を後に並べ、名前つきは順序を問わず、残りは既定値です [1200]。`FnDefaults` の `psat` は、飽和水蒸気圧の Magnus 型の近似式 `p0 exp(a Tc/(b + Tc))` です（係数は hvac の [L2-1](../hvac/l2-1-moist-air-formulas.md) の組。式の精度は主題外）。20 ℃ で、`psat(Tc)` は 2332.6 Pa、`psat(Tc, b = 237.7, a = 17.27)` は 2334.9 Pa、`psat(Tc, 17.62, 243.12, 600.0)` は 2289.9 Pa です。3 つの圧力が時定数 600 s で近づく応答の最大誤差（相対）は、全部の行で 4.5e-10 でした。

引数が足りないと `was not given by the function call, and does not have a default value.` で止まり（`BrokenFnArgs`）、同じ引数を位置と名前で 2 回渡すと `Slot Tc is already filled in call of psat.` です（`BrokenFnSlot`）。

## 表を読む関数と、ベクトル化

`FnInterp` の `interp` は折れ線の表を `for` と `if` で読みます。`tau * der(T) = interp(time, tt, To) - T` の厳密解は区間ごとの一次系の解をつないだもので、最大誤差は 8.1e-10 K でした。`time` は引数で渡します。

スカラーの関数に配列を渡すと、要素ごとに呼ばれます [1200]。`FnVector` は `tau * der(p) = psat(Tc) - p` に、5・15・25 ℃ の配列 `Tc` を渡します。式 3 本で、圧力は 872・1702・3160 Pa へ向かい、相対の最大誤差は 4.2e-10 でした。CI はベクトル化と配列・record を返す関数は結果が出たときだけ値を見ます（コード生成が版で分かれうるため）。

## 関数を微分させる形

`T = f(time)` と `C * der(T) = Q` の部屋は、T が式で決まるので、`der(T)` を得るために omc は式を時間で微分します（指数の低減）。必要な熱量 Q は C × f の導関数です。

| モデル | 関数 | 結果 | Q の最大誤差 |
| --- | --- | --- | --- |
| FnHoldSmooth | `20 + 3 sin(ωt)` | 出た | 7.1e-15 W |
| FnHoldRamp | 区間ごとの式 + `annotation(derivative = ramp_der)` | 出た | 1.4e-14 W |
| FnHoldNoDer | 同じ式、`derivative` なし | 出た | 1.4e-14 W |
| FnHoldInterp | `for` と `if` の補間、`derivative` なし | 出た | 1.4e-14 W |
| FnHoldExt | `external "C"` の erf、`derivative` なし | 手元は出ない。1.27.2 は出たが誤り | -（1.27.2 は 112 W） |
| FnHoldExtDer | 同じ erf + `derivative` | 出た | 3.6e-14 W |

Modelica で書いた 3 つの関数は `derivative` がなくても omc が微分しました。`external` の関数は、手元の omc ではないと止まりました。checkModel は通り（式 2・変数 2）、翻訳で `... is non-existent.` と出て、`Pantelides failed` で終わります。CI の 1.27.2 は止めず、`Q` が厳密解から最大 112 W ずれた結果を黙って出しました（厳密解の最大は約 63 W）。止まらない版は誤った値を出すので、微分される外部の関数には `derivative` を付けます。仕様は、Modelica で書いた関数には `derivative` より `smoothOrder` を勧めます [1200]。この実験は `smoothOrder` を書いていません。

`annotation` は `algorithm` 節のあとに置きます。`Inline = true` は、本体を呼び出し側に展開する提案です [1200]。`FnInline` は `FnDefaults` と同じ値で、最大差は 0 でした。

## 純粋さ

関数は既定で純粋で、同じ入力に同じ出力を返します [1200]。`impure` の関数は別の `impure` 関数・`when`・初期の式などからだけ呼べます。`WarnFnImpure` は純粋な関数から `impure` を呼びましたが、手元の omc は警告 1 つで、結果は出ました。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/arrays/`](../../../src/Modelica/language-experiments/arrays/FnWallG.mo)、記録は [`data/language-arrays/`](../../../data/language-arrays/l22_errors.csv)（`l22_*`・`provenance_s263.json`）です。omc は 1.28.0-dev.beta.2（手元）で、method は `dassl` を明示しました。1.27.2 の結果は出典の節にあります。CI のノート `src/marimo/dd_language_arrays.py` が要求するのは、4 つの状態の応答と、型の合わない呼び出し（`BrokenFnType`）の失敗だけです。規則の違反を検査で止める形は、版で見逃されることがあるので、結果が出たときだけ値を見ます。

```bash
python3 src/Modelica/language-experiments/arrays/refresh_arrays_l22.py
.venv/bin/python -m unittest tests.test_language_arrays_l22
```

| モデル | 診断の鍵の文（1.28.0-dev.beta.2） |
| --- | --- |
| BrokenFnType | `Type mismatch for positional argument 1 in BrokenFnType.psat(Tc="20").` |
| BrokenFnInput | `Trying to assign to input component x.` |
| BrokenFnEq | `Equations are not allowed in function.` |
| BrokenFnDer | `der is not allowed in a function.` |
| BrokenFnTime | `time is not allowed in a function.` |
| BrokenFnArgs | `was not given by the function call, and does not have a default value.` |
| FnHoldExt | `is non-existent.` |

## よくある誤り

- 「関数の中でも `time` や `der` が使える」: 手元の omc は止めます。時間は引数で渡します。
- 「record の 1 要素だけ変える代入が効く」: 手元の版では効きませんでした。生成関数で作ります。
- 「`external` の関数も勝手に微分される」: erf の例では、手元の版は止まり、1.27.2 は止まらずに誤った値を出しました。`derivative` を付けます。

## もっと深く

- 配列の大きさとスライス: [L2-1](l2-1-array-rules.md)
- 外部の C の関数を書く側: L3-3（準備中）。借用の文脈は [ソルバー L3-9](../solvers/l3-9-borrowing-solvers.md)
- 確かめる問い: [exercises/arrays.md](exercises/arrays.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は CI の run 52475830341（main の fa31e77）の `openmodelica` ジョブで動き、190 件のうち 1 件（`FnHoldExt` の `Q`）だけ合いませんでした。診断の文面の写しは `data/language-ci-1272/diag_run52475830341.csv`（出どころは同じフォルダの `provenance.md`）。
- 1.27.2 で合ったもの: 必須の 4 モデルと、結果が出ないことを求めた `BrokenFnType`。結果が出た `FnArrayOut`・`FnRecordOut`・`FnVector`・`FnInline`・`FnHoldSmooth`・`FnHoldRamp`・`FnHoldNoDer`・`FnHoldInterp`・`FnHoldExtDer` の値の照合。壊した 8 モデルは全部止まった。
- 1.27.2 で違ったもの: `FnHoldExt` は checkModel が通って式 2・変数 2、結果の列は `time, der(T), Q, T` で、`Q` の最大誤差は 112.259 W（CI のジョブのログの `AssertionError` の行）。`BrokenFnEq` は `Function double has more than one algorithm section or external declaration.` が先に出て、`BrokenFnSlot` の文は `Slot Tc already filled in a function call in component .`。`WarnFnImpure` は手元と同じ警告（`Pure function ... contains a call to impure function ...`）が出て、結果も出た。
- 1.27.2 の列: `FnRecord`・`FnRecordOut`・`FnRecordCopy` は `time, T, Tt, der(T), der(Tt), C, Ct, G, Gt`、`FnArrayOut` は `time, T, der(T), R[1], R[2], R[3]`、`FnUnset` は `time, T, der(T)`。`FnRecordCopy` の `G`・`Gt` の値は照合しておらず、ログにも無い。
- [1200] [Modelica Language Specification 3.6 の第 12 章 Functions](https://specification.modelica.org/maint/3.6/functions.html)（確認日 2026-12-29。12.1 の宣言、12.2 の特別なクラスとしての制限、12.3 の純粋な関数、12.4.1 の位置と名前の引数、12.4.3 の複数の出力、12.4.4 の初期化、12.4.5 の配列の大きさ、12.4.6 のベクトル化、12.6 の record の生成関数、12.7 の `smoothOrder`・`derivative`、12.8 の `Inline` を読んだ。12.4.2 の関数を引数にする規則、12.5・12.9 の外部関数は読んでいない）。
- 【未確認】1.27.2 が `FnHoldExt` の微分をどう作ったか。1.27.2 の `FnRecordCopy` の値（書き換えが効くか）。record の 1 要素の書き換えが効かなかった原因。`time` を禁じる規則が仕様のどこにあるか。関数の中の `if` が事象を作らない規則（12.8）は、読んだだけで、この実験では事象の数を確かめていない。
