# L2-8 式の過不足と構造的特異

- 段: L2（規則と、壊れ方・直し方）
- 前提: [03 文法と方程式](../../chapters/03-language.md)の未知数と方程式の数え方（`03-language.md:76`）、[L1-5](l1-5-read-diagnostics.md)の診断の読み方と最小例への縮小。[04 非因果モデリング](../../chapters/04-acausal.md)の `connect` が足す式
- 読む時間: 約 30 分
- ここで分かること:
  - 式が足りない・多い・数は合うのに解けない（構造的に特異）の 3 つを、同じ 2 室のモデルで作り分け、omc の診断で見分ける方法
  - 式と未知数の対応表を自分で書き、対応が付かない式と未知数を見つける手順（厳密に決まる）
  - `connect` が作る式の数え方と、つなぎ忘れ・二重の境界条件が式の数を変えにくいこと

## 数が合っていても解けるとは限らない

2 つの室 A・B の定常を考えます。室ごとに熱収支の式があり、ヒーターの出力 `QA`・`QB` は、室温を設定値 `Tset` に保つように決まるとします。未知数は `TA`・`TB`・`QA`・`QB` の 4 つです。仕様は未知数の数と式の数（`connect` が作る式を含む）が等しいことを釣り合いと呼びます [1158]。正しいモデル `SingFixed` の式は 4 本です。

| 式 | 現れる未知数 |
| --- | --- |
| E1 `0 = QA + GAB*(TB - TA) + GAo*(Tout - TA)` | QA、TA、TB |
| E2 `0 = QB + GAB*(TA - TB) + GBo*(Tout - TB)` | QB、TA、TB |
| E3 `TA = Tset` | TA |
| E4 `TB = Tset` | TB |

解く順序は対応表から読めます。1 つの未知数しか含まない E3 と E4 が `TA` と `TB` を決め、E1 が `QA`、E2 が `QB` を決めます。式と未知数が 1 対 1 に対応づくことを、構造的に解けると呼びます。結果は `TA = TB = 20`、`QA = 400`、`QB = 500` で、厳密解（`QA = GAo (Tset - Tout)`、`QB = GBo (Tset - Tout)`）と一致しました。

## 足りない・多い・数は合うのに解けない

`SingFixed` から式を 1 本ずつ変えて、3 つの壊れ方を作りました。

| モデル | 変えた所 | 式・変数 | 診断の鍵（1.28.0-dev.beta.2） |
| --- | --- | --- | --- |
| SingFew | E4（室 B の設定値）を消す | 3・4 | `Too few equations, under-determined system.` |
| SingMany | `TA = TB` を足す | 5・4 | `Too many equations, over-determined system.` |
| SingSquare | E2（室 B の収支）を `TA = TB` に替える | 4・4 | 検査は釣り合いと言い、翻訳で `System is structurally singular` |

どれも結果が出ません。`SingSquare` は式の数が変数の数と同じなので、検査は通ります。翻訳の段で、`Found equation without time-dependent variables: Tset = Tset`（時間で変わる変数を含まない式が残った）と、`structurally singular` の語が出ます。`TA = Tset`、`TB = Tset`、`TA = TB` の 3 本を順に代入すると `Tset = Tset` が残る、と読めます（omc の内部の処理は読んでいません）。

## 対応表を自分で書いて、対応が付かない所を探す

1. 未知数（`parameter` でない変数）を並べる。
2. 式ごとに、含まれる未知数を書く。
3. 未知数を 1 つしか含まない式から、その未知数に割り当てる。割り当てた未知数を、ほかの式から消す。
4. 続けて、割り当てられない式と、割り当てられない未知数を探す。

`SingSquare` の対応表は次のとおりです。

| 式 | 現れる未知数 |
| --- | --- |
| E1 `0 = QA + GAB*(TB - TA) + GAo*(Tout - TA)` | QA、TA、TB |
| E3 `TA = Tset` | TA |
| E4 `TB = Tset` | TB |
| E5 `TA = TB` | TA、TB |

E3・E4・E5 は `TA` と `TB` の 2 つしか含まないので、3 本の式に割り当てられる未知数は 2 つです。E1 は `QA` を決めますが、`QB` はどの式にも現れません。対応が付く式の最大数（最大マッチング）は 3 で、4 本のうち 1 本は割り当てられません。同じ数え方で、`SingFew` は 3 本の式に 4 つの未知数（割り当てられない未知数は 1 つ）、`SingMany` は 5 本の式に 4 つの未知数（割り当てられない式は 1 本）になり、omc が言う「1 本足りない」「1 本多い」と一致します。割り当てられない式の候補は、`SingMany` では E3・E4・E5 のどれでもありえます。omc が名指しするのは 1 本です。

`SingSquare` では、式の数と変数の数が同じでも、式から未知数への対応が付かない式が 1 本あります。式の数だけを見ても気づけません。仕様の 4.7 も、式の数が合っていても特異になる例（`u = 0` と `C * der(u) = 0` で、同じ情報が 2 回与えられる）を挙げています [1158]。

## 直す

足りないなら、割り当てられない未知数の式を足します。`SingFew` の候補は `QA`・`QB`・`TB` の 3 つで、現れる式の数（`QA`・`QB` は 1 本、`TB` は 2 本）では選べません。omc は `TB` を名指しし、消した式も `TB = Tset` でした。多いなら、割り当てられない式の候補（`SingMany` の `TA = TB`）を消します。数が合っているのに解けないなら、割り当てられない未知数（`SingSquare` の `QB`）の式を足し、重なった式（`TA = TB`）を消します。つまり E2 を戻します。直したモデルは `SingFixed` で、結果は上の厳密解と一致しました。

## connect が作る式

`connect` は、接続集合ごとに式を作ります。ポテンシャルの変数（温度）は等しいという式を k - 1 本、`flow` の変数（熱流）は和が 0 という式を 1 本です（仕様 9.2 の例では、3 つの端の集合から等式が 2 本できます）。どこにも接続されない `flow` の変数は、1 つだけの接続集合になり、0 に等しいという式が付きます [1160]。

接続の誤りを、`Fix`（温度を保つ）と `Cond`（熱コンダクタンス）で作りました。

| モデル | 誤り | 式・変数 | 結果 |
| --- | --- | --- | --- |
| ConnOk | 正しい | 8・8 | 壁を流れる熱 800 W（20 K × 40 W/K） |
| ConnForgot | 壁の外側をつなぎ忘れた | 8・8 | 診断なし。熱流がすべて 0、壁の外側の温度は 20 |
| ConnDoubleFix | 外側に 2 つ目の温度源をつないだ | 10・10 | 出ない。`Found equation without time-dependent variables: right2.T0 = right.T0` |

つなぎ忘れは、`flow` の 0 の式が足されるので式の数は変わらず、診断も出ません。結果は出ますが、モデルは別物です。`ConnDoubleFix` は、2 つの温度源が同じ接続集合（3 つの端）に入ります。温度の側では、等式 2 本と温度源の式 2 本が 3 つの温度を決めるので 1 本余り、`flow` の側では、和の式 1 本が `right.p.Q` と `right2.p.Q` の 2 つを決められません。対応が付かず（最大マッチングは 10 本中 9 本）、構造的に特異です。診断が言う `right2.T0 = right.T0` は温度の側で、温度源を同じ 0 度にしても同じ診断で止まりました（監査の実験）。診断に `structurally singular` の語は出ません。この例では式の数が変わらず、「足りない」「多い」と言われませんでした。コネクタが仕様の釣り合い（`flow` の数が、それ以外の変数の数と等しい。9.3.1）を守るかぎり、つなぎ忘れで「足りない」と言われる形は、作れませんでした。`flow` の無いコネクタ（仕様の違反で、omc は `Connector p is not balanced` と警告します）なら作れ、つなぎ忘れで `Too few equations` と言われました（監査の実験）。

## 数値的な特異

構造的に解けても、ある値で行列が特異になることがあります。この教材では作っていません【未実行】。対応は付くのに、初期化や実行の途中で求解の失敗が出る形で見分けます。初期化は [ソルバー L1-9](../solvers/l1-9-initialization.md)、Rumoca が構造的特異を拒否する例は [ソルバー L3-4](../solvers/l3-4-rumoca-solvers.md) に降ります。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/diag/`](../../../src/Modelica/language-experiments/diag/SingFixed.mo)、記録は [`data/language-diag/`](../../../data/language-diag/counts.csv) です。手元の omc は 1.28.0-dev.beta.2 で、**新しいモデルを CI の 1.27.2（run 52452157985）で実行したところ、式と変数の数、壊した例が結果を出さないこと、`Grow1` の厳密解との差、`QA`・`QB` と熱流の値は合いました。`TA`・`TB`・壁の両面の温度は、結果の csv に列が無く、値は読めていません（原因は【未確認】）。** 診断の鍵の語は手元の版と同じで、`ConnDoubleFix` の診断も同じ文でした（[L1-5](l1-5-read-diagnostics.md) の版の表）。 対応表と最大マッチングは `src/Python/language/diag.py` に実装し、`.mo` の式から作った表を omc の式・変数の数と突き合わせます。

```bash
python3 src/Modelica/language-experiments/diag/refresh_language_diag.py
.venv/bin/python -m unittest tests.test_language_diag
```

## よくある誤り

- 「式の数と変数の数が同じなら解ける」: `SingSquare` は 4・4 です。対応表で確かめます。
- 「`connect` を忘れると式が足りなくなる」: `ConnForgot` は 8・8 で、診断も出ません。
- 「温度源を増やせば安心」: `ConnDoubleFix` のように、同じ接続集合の 2 つの温度源は特異です。
- 「診断が言った式を消す」: 割り当てられない式の候補は複数あります。意図した式を残します。

## もっと深く

- 診断の読み方と最小例への縮小: [L1-5](l1-5-read-diagnostics.md)
- 配列と `for` の式の数: [L1-1](l1-1-arrays-for.md)・[L2-1](l2-1-array-rules.md)
- 確かめる問い: [exercises/diag.md](exercises/diag.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は、新しいモデルを CI の run 52452157985 で動かした結果を数値例の節に書いた（文面の写しは `data/language-ci-1272/`）。
- [1158] [Modelica Language Specification 3.6 の第 4 章 Classes, Predefined Types, and Declarations](https://specification.modelica.org/maint/3.6/class-predefined-types-and-declarations.html)（確認日 2026-12-29。4.7 の Balanced Models の節（局所と大域の釣り合いの定義と、釣り合っても特異になる例）を読んだ）。
- [1160] [Modelica Language Specification 3.6 の第 9 章 Connectors and Connections](https://specification.modelica.org/maint/3.6/connectors-and-connections.html)（確認日 2026-12-29。9.2 の接続集合から式を作る節（ポテンシャルは等号、`flow` は和が 0。接続されない `flow` は 1 要素の集合）と、9.3.1 のコネクタの釣り合い（`flow` の数 = それ以外の変数の数）を読んだ）。
- 最大マッチングによる構造的な解ける・解けないの判定は、このページの Python の実装と実験で、出典に結び付けていない。
- 【未確認】OpenModelica の手引きの診断の節。数値的な特異の例。
