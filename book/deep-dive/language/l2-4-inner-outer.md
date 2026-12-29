# L2-4 inner・outer と置換の落とし穴

- 段: L2（規則と、壊れ方・直し方）
- 前提: [09 配管と媒体](../../chapters/09-fluid-media.md)の `inner Modelica.Fluid.System` を 1 つ置く説明（`09-fluid-media.md:47`）と、[06 設計](../../chapters/06-design.md)の置換の節（`06-design.md:29`）。[L2-3 名前の解決と import](l2-3-name-lookup.md)
- 読む時間: 約 35 分
- ここで分かること:
  - `outer` が、インスタンスの入れ子をたどって、いちばん近い `inner` を見つけること。`inner` が無いとき、型が合わないとき、`inner outer` のときに何が起きるか
  - `replaceable`・`redeclare`・`constrainedby` が通る形と、失敗する形（制約に合わない型、制約に無い要素、修飾の行き先、`final`、`each`）
  - 診断が指す行と、原因の行が違うときの読み方

## outer は、いちばん近い inner を見つける

09 章の `inner Modelica.Fluid.System system;` は、配管と境界のすべての部品が `outer` で読む共通の条件です。`outer` の宣言は、自分を囲むインスタンスの入れ子を上へたどって、同じ名前の `inner` のうち最も近いものを指します [1170]。近さは宣言を書いた位置ではなく、インスタンスの入れ子で決まります。

題材は建物の外気温です。`Site` は外気温 `Tout` を持ち、`Room` は `outer Site site;` で `Tout` を読む 1 室で、壁を通して `Tout` へ熱が流れます。`Nested` は、建物に `inner Site site(Tout = 10)` を置き、`Room roomA` と、自分の `inner Site site(Tout = 20)` を持つ `Annex`（中に `Room room`）を入れました。

| 部屋 | 読んだ inner | 最終の温度（K） | 厳密解 `Tout (1 - exp(-t/τ))`（K） |
| --- | --- | --- | --- |
| roomA | 建物の `site`（10 K） | 9.93262053 | 9.93262053 |
| annex.room | `Annex` の `site`（20 K） | 19.8652411 | 19.8652411 |

`Room` の中に、どの `inner` を読むかは書かれていません。`annex.room` は、近い `Annex` の 20 K を読みました。全部の行で測った厳密解との最大誤差は、roomA が 2.0e-9 K、annex.room が 4.0e-9 K です。式と変数は 8 と 8 でした。

![近い inner を読む部屋と、壁を替えた部屋の温度。点は omc、線は厳密解](../../../data/language-names-fig/l24_rooms.svg)

## inner が無いとき、型が違うとき

`inner` がどこにも無いとき、omc は止まりません。`NoInner` は `inner Site` を書かず、`An inner declaration for outer component site could not be found and was automatically generated.` の警告のあと、結果を出しました。足された `Site` は既定の `Tout = 0` なので、室温は 0 のままです。仕様も、1 つに決まる非 partial のクラスなら自動で足して診断を出すと定めます [1170]。

`inner` の型は `outer` の型の部分型でなければなりません [1170]。部分型は継承ではなく、持っている要素で決まります。`InnerStructural` の `Weather` は `Site` を `extends` せず `Tout` を持つだけで、通りました（9.93262053 K）。`BrokenInnerType` の `Weather` は `Tout` でなく `Text` を持つので、`Variable site.Tout not found in scope Room.` で止まります。`outer` の宣言に修飾は付けられません [1170]。`BrokenOuterMod` の `outer Site site(Tout = 5);` は `Modifier '(Tout = 5)' found on outer element site.` でした。

## inner outer は通り抜けではない

階層の途中で `inner` と `outer` を両方付けると、2 つの宣言を持つことになり、局所の参照は `outer` の方を指し、付けた修飾は `inner` の方にだけ掛かります [1170]。`Zone` は `inner outer Site site;` と `Room room;` を持ちます。建物の 10 K が届くと考えたくなりますが、`InnerOuterBare` の `zone.room.T` は 0 のままでした。`inner` の側は新しい `Site` で、`Tout` は既定の 0 です。外側の値を渡すには、`ZoneOffset` のように `inner outer Site site(Tout = site.Tout + 5);` と、修飾に書きます。`site.Tout` は外側の 10 を読み、`zone.room.T` は 15 K に向かい、最終の値は 14.8989308 K でした。

## 置換の落とし穴

`Room` の壁は `replaceable Plain wall constrainedby Layer;` です。`Layer` は `G`・`Ta`・`Tb`・`Q` を持つ partial な型で、`Plain` と `Insulated`（係数 `k` を持つ）がこれを継承します。`Room roomB(redeclare Insulated wall);` は `k = 0.5` の壁に替えます（`Redeclared`）。最終の温度は roomA が 9.93262053 K、roomB が 9.17915001 K で、`10 (1 - exp(-0.5 G t / C))` に合いました。次の 5 つは、失敗するか、意図と違う値になります。

| モデル | 何をしたか | 診断・結果（1.28.0-dev.beta.2） |
| --- | --- | --- |
| BrokenRedeclareType | `Q` を持たない `Leaky` に替える | `Variable wall.Q not found in scope Room.` |
| BrokenConstrainedAccess | 既定の `Plain` の壁で `room.wall.k` を読む | `Variable room.wall.k not found in scope Use.` |
| BrokenFinalRedeclare | `final replaceable` の壁を `redeclare` する | `Redeclaration of final component wall is not allowed.` |
| BrokenEachOrder | 配列に `each redeclare` と書く | `No viable alternative near token: redeclare` |
| DeclModifier | 宣言の `wall(G = 80)` を、`redeclare` のあとに期待する | エラーなし。`G` は 50 に戻り、最終 9.17915001 K |

替え先は制約の型の部分型でなければなりません [1172]。`Leaky` は `Q` を持たないので、`Room` が `wall.Q` を読む行が止まります。診断は、置換を書いた `Use` の行でなく、読む側の `Room` の行を指します。

`k` は `Insulated` だけの要素で、制約の型 `Layer` に無い要素を読む形は、置換すると壊れます。`Insulated` に替えた `UseInsulated` は `kShown` が 0.5 で通りますが、既定の `Plain` では上の診断で止まります。仕様で読んだ節に、制約の型に無い要素へのアクセスの規則は見つかっていません【未確認】。

修飾の行き先は書いた場所で違います。宣言の `replaceable Plain wall(G = 80)` の `G = 80` は、`redeclare` のあとで消えます（`DeclModifier`、最終 9.17915001 K は `G = 50` の値）。`constrainedby Layer(G = 80)` に書くと、替えたあとも残りました（`ConstrModifier`、9.81684361 K）。仕様は、制約の型の修飾が以降の置換に引き継がれると書きます [1172]。`final` は置換を禁じ [1172]、配列には `each` を付け、omc は `redeclare` のあとに書く形だけを受け付けました（`redeclare each Insulated wall`。`EachWall` の 2 室はどちらも 9.17915001 K）。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/names/InnerLab.mo`](../../../src/Modelica/language-experiments/names/InnerLab.mo) と、隣の `Broken*.mo`・`NoInner.mo`、記録は [`data/language-names/`](../../../data/language-names/inner.csv)（`inner.csv`・`inner_profile.csv`・`diag.json`）です。部屋は熱容量 1e5 J/K、既定の壁は 50 W/K（時定数 2000 s）で、10000 s まで動かしました。omc は 1.28.0-dev.beta.2（手元）、method は `dassl` です。**CI の 1.27.2 でも、`BrokenFinalRedeclare` 以外の壊した例は結果が出ず、診断の鍵の語も同じでした。`BrokenFinalRedeclare` は止まらず、検査も実行も通りました（診断なし）。仕様は禁じる [1172] ので見逃しです。** CI はノート `src/marimo/dd_language_names.py` で、5 つの正しいモデルの温度を厳密解と照合します。`inner outer`・自動で足される `inner`・修飾の残り方は、結果が出たときだけ値を見ます。

```bash
python3 src/Modelica/language-experiments/names/refresh_names.py
.venv/bin/python src/Python/figures/fig_language_names.py
.venv/bin/python -m unittest tests.test_language_names
```

## よくある誤り

- 「`inner` を書き忘れても、エラーで気づく」: omc は自動で足して警告するだけで、結果が出ます。既定値の結果を、設定した値の結果と読み違えます。
- 「`inner outer` は、外側の値をそのまま下へ渡す」: `inner` の側は新しい宣言です。渡すには修飾に `site.Tout` と書きます。
- 「`redeclare` しても、元の宣言の修飾は残る」: `constrainedby` の修飾だけが残ります。
- 「制約の型に無い要素も、今の型にあれば読める」: 置換した先で壊れます。読む要素は制約の型に置きます。

## もっと深く

- 名前の探索と import: [L2-3](l2-3-name-lookup.md)
- 媒体 `Medium` の構造と、`replaceable package` の選び方: L2-6（準備中）
- `replaceable` と `redeclare` が通る形: [06 設計](../../chapters/06-design.md)
- 確かめる問い: [exercises/names.md](exercises/names.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は CI の実行（同日）の結果。
- [1170] [Modelica Language Specification 3.6 の第 5 章 Scoping, Name Lookup, and Flattening](https://specification.modelica.org/maint/3.6/scoping-name-lookup-and-flattening.html)（確認日 2026-12-29。5.4 の inner と outer の探索・修飾・型・inner が無いときの自動の追加、5.5 の inner outer を読んだ。取得は要約を通した読みで、全文の逐語ではない）。
- [1172] [Modelica Language Specification 3.6 の第 7 章 Inheritance, Modification, and Redeclaration](https://specification.modelica.org/maint/3.6/inheritance-modification-and-redeclaration.html)（確認日 2026-12-29。7.3 の置換の制約の型・修飾・`final`・`each` を読んだ。取得は要約を通した読み）。
- 【未確認】1.27.2 の診断の全文（鍵の語だけ手元の版と突き合わせた）。`final` の `redeclare` を 1.27.2 が無視したのか効かせたのか。制約の型に無い要素へのアクセスの規則。`final` を `redeclare` 側に付けた場合（`redeclare final`）の扱い。
