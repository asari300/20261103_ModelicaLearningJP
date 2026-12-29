# L2-2 関数の規則

- 段: L2（規則と、壊れ方・直し方）
- 前提: [03 章](../../chapters/03-language.md)の関数の節（`twice` が 1 例だけ）。[L1-2](l1-2-record-enum.md)の record、[L1-1](l1-1-arrays-for.md)の `size`・`for`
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

入力は読み取り専用で、関数に `equation` 節は書けません [1200]。手元の omc は入力への代入（`BrokenFnInput`）も `equation` 節（`BrokenFnEq`）も止めました（文面は下の表）。`der`・`when`・`time` も止まりました。仕様は `time` を「モデルとブロックで使える変数」と書き（3.6.7）[1237]、禁止の一覧（12.2）に `time` は無く、関数での使用を禁じる文は見つかりませんでした。関数の中の `if` や比較は、既定では事象を作りません（12.8）[1200]。同じ `if` を `time` や状態への条件としてモデルに書くと事象は 2 回（時刻）と 1 回（状態）数えられ、関数の中では 0 回で、事象を作る注釈 `GenerateEvents = true` を付けても 0 回でした。

## 複数の出力と record

出力は複数置け、呼ぶ側は左辺に組で書きます [1200]。`layerGC`（`FnRecord`）は、L1-2 の `Layer` から `G = k/d` と `C = ρ c d` を返し、`(G, C) = layerGC(concrete)` と呼びます。組の左辺は式 2 本に数えられ、式・変数は 6 でした。record を宣言すると同名の生成関数が暗黙に作られ、`Layer(k = 1.4, rho = 2240, c = 840, d = 0.05)` で値が作れます [1200]。コンクリートは G = 14・C = 188160、厚さ半分の層は 28・94080 で、時定数は 13440 s と 3360 s（4 分の 1）、最大誤差は 9.2e-11 K と 1.2e-9 K でした。

record を返す関数は `half := Layer(k = lay.k, ..., d = lay.d / 2)` と生成関数で書くと半分の層（G = 28）になりました（`FnRecordOut`）。`half := lay; half.d := lay.d / 2;` と 1 要素だけ変える書き方（`FnRecordCopy`）は、手元の版では書き換えが効かず G = 14 のままで、温度は厳密解から最大 0.47 K ずれました。11.2.1 の読みでは G = 28 のはずで、食い違いです [1238]。出力 `half` へ全体を代入してから 1 要素を変える形は効かず、全要素の個別の代入と、局所変数 `tmp` で変えてから `half := tmp` と渡す形は効きました（出典の節）。

## 既定値と名前つきの呼び出し

入力に `= 値` を付けると既定値です。位置の引数を先に、名前つきの引数を後に並べ、名前つきは順序を問わず、残りは既定値です [1200]。`FnDefaults` の `psat` は、飽和水蒸気圧の Magnus 型の近似式 `p0 exp(a Tc/(b + Tc))` です（a・b は hvac の [L2-1](../hvac/l2-1-moist-air-formulas.md) の 2 組、p0 = 600 は仮の値。式の精度は主題外）。20 ℃ で、`psat(Tc)` は 2332.6 Pa、`psat(Tc, b = 237.7, a = 17.27)` は 2334.9 Pa、`psat(Tc, 17.62, 243.12, 600.0)` は 2289.9 Pa です。3 つの圧力が時定数 600 s で近づく応答の最大誤差（相対）は、全部の行で 4.5e-10 でした。

引数が足りないとき（`BrokenFnArgs`）と、同じ引数を位置と名前で 2 回渡したとき（`BrokenFnSlot`）も止まります（文面は下の表）。

## 表を読む関数と、ベクトル化

`FnInterp` の `interp` は折れ線の表を `for` と `if` で読みます。`tau * der(T) = interp(time, tt, To) - T` の厳密解は区間ごとの一次系の解をつないだもので、最大誤差は 8.1e-10 K でした。`time` は引数で渡します。

スカラーの関数に配列を渡すと、要素ごとに呼ばれます [1200]。`FnVector` は `tau * der(p) = psat(Tc) - p` に、5・15・25 ℃ の配列 `Tc` を渡します。式 3 本で、圧力は 872・1702・3160 Pa へ向かい、相対の最大誤差は 4.2e-10 でした。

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

Modelica で書いた 3 つの関数は `derivative` がなくても omc が微分しました。`external` の関数は、手元の omc ではないと止まりました。checkModel は通り（式 2・変数 2）、翻訳で `... is non-existent.` と出て、`Pantelides failed` で終わります。CI の 1.27.2 は止めず、`Q` が厳密解から最大 112 W ずれた結果を黙って出しました（厳密解の最大は約 63 W）。止まらない版は誤った値を出すので、微分される外部の関数には `derivative` を付けます。仕様は Modelica で書いた関数には `derivative` より `smoothOrder` を勧めます [1200]。手元の omc は、`smoothOrder = 2` を付けた `external` の erf も止めました。

`annotation` は `algorithm` 節のあとに置きます。`Inline = true` は、本体を呼び出し側に展開する提案です [1200]。`FnInline` は `FnDefaults` と同じ値で、最大差は 0 でした。

## 純粋さ

関数は既定で純粋で、同じ入力に同じ出力を返します [1200]。`impure` の関数は別の `impure` 関数・`when`・初期の式などからだけ呼べます。`WarnFnImpure` は純粋な関数から `impure` を呼びましたが、手元の omc は警告 1 つで、結果は出ました。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/arrays/`](../../../src/Modelica/language-experiments/arrays/FnWallG.mo)、記録は [`data/language-arrays/`](../../../data/language-arrays/l22_errors.csv)（`l22_*`・`provenance_s263.json`）です。omc は 1.28.0-dev.beta.2（手元）で、method は `dassl` を明示しました。CI のノート `src/marimo/dd_language_arrays.py` が要求するのは、4 つの状態の応答と、型の合わない呼び出し（`BrokenFnType`）の失敗だけです。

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
| BrokenFnSlot | `Slot Tc is already filled in call of psat.` |
| FnHoldExt | `is non-existent.` |

## よくある誤り

- 「関数の中でも `time` や `der` が使える」: 手元の omc は止めます。時間は引数で渡します。
- 「record の 1 要素だけ変える代入が効く」: 出力に全体を代入したあとでは、手元の版では効きませんでした。生成関数か局所変数で作ります。
- 「`external` の関数も勝手に微分される」: erf の例では、手元の版は止まり、1.27.2 は止まらずに誤った値を出しました。`derivative` を付けます。

## もっと深く

- 配列の大きさとスライス: [L2-1](l2-1-array-rules.md)
- 外部の C の関数を書く側: L3-3（準備中）。借用の文脈は [ソルバー L3-9](../solvers/l3-9-borrowing-solvers.md)
- 確かめる問い: [exercises/arrays.md](exercises/arrays.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は CI の run 52475830341（main の fa31e77）の `openmodelica` ジョブで動き、190 件のうち 1 件（`FnHoldExt` の `Q`）だけ合いませんでした。run 52487171643（main の d731e01、15 ジョブ成功）のログに `FnHoldExt` の `Q` の範囲が、run 52516679096（main の 6b4dac1、15 ジョブ成功）のログに `Q` の形と `FnRecordCopy` の値が出ました。診断の文面と値の写しは `data/language-ci-1272/diag_run52475830341.csv`・`diag_run52487171643.csv`・`diag_run52516679096.csv`（出どころは同じフォルダの `provenance.md`）。
- 1.27.2 で合ったもの: 必須の 4 モデルと、結果が出ないことを求めた `BrokenFnType`。結果が出た `FnArrayOut`・`FnRecordOut`・`FnVector`・`FnInline`・`FnHoldSmooth`・`FnHoldRamp`・`FnHoldNoDer`・`FnHoldInterp`・`FnHoldExtDer` の値の照合。壊した 8 モデルは全部止まった。
- 1.27.2 で違ったもの: `FnHoldExt` は checkModel が通って式 2・変数 2、結果の列は `time, der(T), Q, T`。値は run 52487171643 のログに出た: 242 行、`T` の最大誤差 7.1e-15 K、`Q` の最大誤差 112.259 W、`Q` の最小 -111.111 W・最大 111.111 W（厳密解は 1.148〜62.69 W）。`|Q|` は C × 4 / 3600 = 111.111 W に等しく（4 は T の 18〜22 K の幅、3600 s は erf の引数の尺度）、符号が正と負の両方に出た。run 52516679096 のログでは、`Q` は正 121 行・負 120 行・0 が 1 行（7200 s）で、時刻の 1 次式の並びでした（0 s で -111.1 W、720 s ごとに約 11.11 W ずつ増え、14400 s で 111.1 W。12 行おきの 21 点が全部この直線の上）。`C der(T)` との差は最大 8.5e-14 W、`der(T)` の列は ±0.00111111 K/s です。一方、`T` の列の差分から求めた `C dT/dt` は 1.19〜62.68 W で、厳密解の範囲と合います。つまり `T` は正しく、`der(T)` の列だけが違います。この 21 点は `der(T)` = 2u/3600（u = (time − 7200)/3600）に一致し、erf の導関数 (2/√π) exp(−u²)/3600 の形ではありません。外部の関数の微分を何に置き換えたかは【未確認】です。`BrokenFnEq` は `Function double has more than one algorithm section or external declaration.` が先に出て、`BrokenFnSlot` の文は `Slot Tc already filled in a function call in component .`。`WarnFnImpure` は手元と同じ警告（`Pure function ... contains a call to impure function ...`）が出て、結果も出た。
- 1.27.2 の列: `FnRecord`・`FnRecordOut`・`FnRecordCopy` は `time, T, Tt, der(T), der(Tt), C, Ct, G, Gt`、`FnArrayOut` は `time, T, der(T), R[1], R[2], R[3]`、`FnUnset` は `time, T, der(T)`。`FnRecordCopy` は run 52516679096 のログで `G` = 14、`Gt` = 14、`Ct` = 188160（書き換えが効けば 28 と 94080）、最後の行の `T - Tt` は 0 で、1.27.2 でも書き換えは効きませんでした（手元と同じ）。
- 手元の omc で、監査（S271）が足した実験（`data/language-functions-audit-2026-12/`）:
  - 事象: `if` を関数に入れると事象は 0 回、同じ `if` をモデルに書くと時刻の事象 2 回（`time` への条件）・状態の事象 1 回。`GenerateEvents = true` の関数は 0 回のまま（仕様の 12.8 は「通常どおり事象を作る」と書く。手元の版は従っていない）。
  - 微分: `FnHoldSmooth` は関数が展開され、導関数は式の `2.18e-4 cos(7.27e-5 time)` として生成された。`FnHoldRamp` と `FnHoldExtDer` は書いた導関数を呼び、`FnHoldNoDer`・`FnHoldInterp`・`smoothOrder = 1` を付けた同じ ramp は、omc が作った `$DER$` の関数を呼んだ。`smoothOrder = 2` を付けた `external` の erf は止まった。
  - ベクトル化: 大きさの違う 2 つの配列を渡した `add({1,2,3}, {10,20})` は、12.4.6 の 4 番目の手順では不正な呼び出しだが、手元の版は検査と翻訳を通し、`{11, 22, 3}` を出した。

record の書き換え（パラメータの record と、`d` が時間で変わる変数の record のどちらでも同じ結果）:

| 関数の本体 | 厚さを半分にしたか |
| --- | --- |
| `half := lay; half.d := lay.d / 2;` | しない（G = 14） |
| `output Layer half = lay;` のあと `half.d := lay.d / 2;` | しない |
| `half := lay; half.d := half.d / 2;` | しない |
| `half.k := lay.k; …; half.d := lay.d / 2;`（全要素を個別に） | した（28） |
| `tmp := lay; tmp.d := lay.d / 2; half := tmp;`（局所変数 `tmp`） | した |
| `half := Layer(k = lay.k, …, d = lay.d / 2);` | した |
| `half.d := lay.d / 2; half := lay;` | しない（後の全体の代入が `d` を上書きするので、仕様どおり 14） |

1 行目の形は、C のコードを作る前の段（最初のバックエンドの式の表示）で、すでに `thin.d = conc.d` の形で、関数の呼び出しが消えていた。どの段で書き換えが落ちたかは【未確認】で、omc の不具合と決めてはいない。

- [1200] [Modelica Language Specification 3.6 の第 12 章 Functions](https://specification.modelica.org/maint/3.6/functions.html)（確認日 2026-12-29。12.1 の宣言、12.2 の特別なクラスとしての制限、12.3 の純粋な関数、12.4.1 の位置と名前の引数、12.4.3 の複数の出力、12.4.4 の初期化、12.4.5 の配列の大きさ、12.4.6 のベクトル化、12.6 の record の生成関数、12.7 の `smoothOrder`・`derivative`、12.8 の `Inline`・`GenerateEvents` を読んだ。12.4.2 の関数を引数にする規則、12.5・12.9 の外部関数は読んでいない）。
- [1237] [Modelica Language Specification 3.6 の第 3 章 Operators and Expressions](https://specification.modelica.org/maint/3.6/operators-and-expressions.html)（確認日 2026-12-29。3.6.7 の組み込み変数 `time`、3.8.4 の離散時間の式「関数の中の式は離散時間の式として振る舞う」、3.7.2 の事象を起こす関数、演算子 3.21 の `noEvent` を読んだ）。
- [1238] [Modelica Language Specification 3.6 の第 11 章 Statements and Algorithm Sections](https://specification.modelica.org/maint/3.6/statements-and-algorithm-sections.html)（確認日 2026-12-29。11.1 の algorithm 節、11.2.1 の単純な代入文、11.2.1.2 の代入できる変数を読んだ）。
- 【未確認】1.27.2 が `FnHoldExt` の外部の関数の微分を何に置き換えたか（`der(T)` の値の形までが読めた）。record の書き換えが、omc のどの段で落ちるか（1.27.2 でも効かないことは読めた）。関数を禁じる文が `time` について仕様の 12 章・3 章に無いと言い切ること（読んだ節に無かった、までが事実）。
