# 確かめる問い（Modelica 言語と道具の掘り下げ資料）names

[Modelica 言語と道具の掘り下げ資料](../index.md) の名前の持ち分のうち、書いたページ [L2-3 名前の解決と import](../l2-3-name-lookup.md)・[L2-4 inner・outer と置換の落とし穴](../l2-4-inner-outer.md)・[L2-6 媒体の構造と選び方](../l2-6-media-structure.md) を読んだあとに、手を動かして確かめる問いです。1 ページに 3 問、全部で 9 問あります。本文だけで解けるように作りました。

数値の出どころ: 手計算の答えは式の値です。「実行」の問いは `src/Python/language/names.py` の関数と表を `cd src/Python/language && python3 -c 'import names; print(...)'` の形で呼びます。新しい依存は要らず、数秒で終わります。omc は使いません。L2-6 の「実行」は `src/Python/language/media.py` を同じ形で呼びます。「誤り」の問いは、手元の omc の記録（`data/language-names/` の `diag.json`・`lookup.csv`・`inner.csv` と、`media/` の `diag.json`・`points.csv`・`counts.csv`、1.28.0-dev.beta.2）と、モデルのソースを読みます。解答の数字は、試験 `tests/test_language_names.py` が同じ計算をやり直して、書いた桁まで照合します。問題の文に書いて与えた数字は、本文の例とは別の条件です。

問いの種類は手計算・実行・誤りです。解答は末尾にまとめました。先に自分で答えてから見てください。

## L2-3 名前の解決と import

### 問 L2-3-1（手計算）

`NameLab` は、`v` を 5 か所に宣言したパッケージです（`NameLab` 自身に 1、`Lib1` に 10、`Lib2` に 20、`Parent` に 3）。`Lib1` と `Lib2` は `w` も持ちます（11 と 21）。次の 3 つのモデル（どれも `NameLab` の中の `Examples` にある）で、`y` を求めよ。(a) `import NameLab.Lib2.{v, w};` を書き、`Real y = v + w;`。(b) `import NameLab.Lib1.*;` と `import NameLab.Lib2.v;` を書き、`Real y = v;` と `Real z = w;`。(c) `import NameLab.Lib1.*;` と `import NameLab.Lib2.*;` を書き、`Real y = v;`。

ヒント: 同じクラスの中では、宣言、修飾つきの import、`.*` の import の順です。

### 問 L2-3-2（実行）

`names.LOOKUP` は、`NameLab` のモデルごとに、変数の値と、式・変数の数を持つ表です。(a) 値が 10 の変数を持つモデルと、その変数の名前を全部挙げよ。(b) 値が 1（`NameLab` 自身の `v`）の変数を、全部挙げよ。(c) (b) のうち、探索が外側のクラスへ進んだものと、`encapsulated` の中から import または先頭の点で読んだものを分けよ。

ヒント: `[(m, k) for m, (e, c) in names.LOOKUP.items() for k, v in e.items() if v == 10]` のように読みます。

### 問 L2-3-3（誤り）

「`encapsulated` のパッケージの中のモデルも、同じファイルの外側のパッケージの `v` は読める。`Variable v not found in scope Use.` は綴りの誤りの診断だ」という記述を直せ。記録 `data/language-names/diag.json` の `BrokenEncapsulated.Sealed.Use` と、`NameLab.mo` の `Sealed` を読み、直し方を 2 通り答えよ。

ヒント: `Sealed.WithImport` と `Sealed.WithDot` の書き方です。

## L2-4 inner・outer と置換の落とし穴

### 問 L2-4-1（手計算）

部屋の熱容量は C = 1e5 J/K、既定の壁の熱コンダクタンスは G = 50 W/K で、外の温度は 10 K、部屋は 0 K から始まる。壁の熱流は `k G (T - Tout)` で、`Plain` は k = 1、`Insulated` は k = 0.5 です。(a) `Plain` の壁の部屋と、`Insulated` の壁の部屋の時定数 τ = C/(k G) を求めよ。(b) `Insulated` の壁の部屋の 10000 s の温度を求めよ。(c) `constrainedby Layer(G = 80)` に書いて `Insulated` へ替えた部屋（`ConstrModifier`）の τ と 10000 s の温度を求めよ。

ヒント: 温度は `Tout (1 - exp(-t/τ))` です。

### 問 L2-4-2（実行）

`names.room_exact(t, tout, g, k)` は、部屋の温度の厳密解（K）を返す。(a) 時刻 2000 s の、`Nested` の 2 つの部屋（外が 10 K と 20 K、`g` と `k` は既定）の温度を求めよ。(b) 10 K の部屋が 9 K（90 %）に着く時刻を、`names.time_constant()` から求めよ。(c) `ZoneOffset`（`Tout = site.Tout + 5` で 15 K）の 10000 s の温度と、`InnerOuterBare`（修飾なし）の温度の差を求めよ。

ヒント: `InnerOuterBare` の `Tout` は既定の 0 です。

### 問 L2-4-3（誤り）

「`inner Site` を書き忘れたら、omc がエラーで教えてくれる。外側が 10 K のつもりなら、室温は 10 K に向かう」という記述を直せ。記録 `data/language-names/diag.json` の `NoInner.Use` と `inner.csv` の `NoInner.Use` の行を読め。10 K の `inner` があったときの最終温度も答えよ。

ヒント: 診断の語は `automatically generated` です。

## L2-6 媒体の構造と選び方

### 問 L2-6-1（手計算）

物性一定の水（`ConstantPropertyLiquidWater`、`cp_const = 4184`、`d_const = 995.586`）の 1 kg を、3 MPa・300 K から 1000 W で 100 s 加熱する。(a) 比エンタルピーの増分と、100 s 後の温度を求めよ。(b) 理想気体の `DryAirNasa` は `d = p/(R_s T)` で、`R_s = 8.314510 / 0.0289651159` J/(kg K)。300 K で 3 MPa のときの密度と、80 MPa のときの密度を求めよ。

ヒント: `m der(h) = Q` を 100 s で積分します。(b) の 80 MPa の値は 3 MPa の値の 80/3 倍です。

### 問 L2-6-2（実行）

`media.read_rows('points.csv')` は、4 つの媒体の 3 つの点（a: 3 MPa・300 K、b: 80 MPa・300 K、c: 3 MPa と別の温度）で omc が返した `h`・`d`・`cp` と、参照値の表を返す。(a) 点 a と点 b で `d` が違う媒体を挙げ、その比 `d(b)/d(a)` を求めよ。(b) 点 a・b・c の `cp` の参照値との相対の差が最も大きい媒体と点、その値を挙げよ。(c) `media.glycol_node_gap()` が返す 2 つの値は何の何か。

ヒント: `[r for r in rows if r['quantity'] == 'd']` のように読みます。相対の差の列は文字列です。

### 問 L2-6-3（誤り）

「`checkModel` が通れば `Medium` は決まっている。2 物質の `CombustionAir` に質量分率を 3 つ渡せば omc が大きさの違いをエラーで知らせる」という記述を直せ。記録 `data/language-names/media/diag.json` の `NoRedeclare` と `WrongXSize` を読み、それぞれ何が起きたかを述べよ。

ヒント: `NoRedeclare` は検査の文面の最後の 1 行と、`diag` の文を見ます。

## 解答

### 答 L2-3-1

(a) `{v, w}` は `Lib2` の `v`（20）と `w`（21）を持ち込むので、y は 41 です。(b) 修飾つきの `Lib2.v` が、`.*` で持ち込まれた `Lib1.v` に勝つので、y は 20 です。`w` は `Lib2` から import していないので、`Lib1` から持ち込まれた 11 で、z は 11 です。(c) `v` が 2 つの `.*` の import から見つかるので、あいまいでエラーになります（`v found in several unqualified import statements.`）。

### 答 L2-3-2

(a) `NameLab.Examples.ImportQualified` の `y`、`ImportUnqualified` の `y`、`ImportNotInherited` の `yp`、`LeadingDot` の `y` の 4 つです。(b) `FromEnclosing` の `y`、`ImportNotInherited` の `yc`、`Sealed.WithImport` の `y`、`Sealed.WithDot` の `y` の 4 つです。(c) 探索が外側のクラスへ進んだのは `FromEnclosing` の `y` と、親の import を引き継がず外側へ進んだ `ImportNotInherited` の `yc` です。`encapsulated` の中から読んだのは `Sealed.WithImport`（import）と `Sealed.WithDot`（先頭の点）です。

### 答 L2-3-3

`v` は綴りの誤りでなく、`encapsulated` が探索を止めたために見つからなかった名前です。`v` は外側の `BrokenEncapsulated` に宣言されています。`encapsulated` のパッケージの中は、外側のパッケージの宣言を直接読めません。直し方は、`import NameLab.v;` を書く（`Sealed.WithImport`）か、先頭に点を付けて `.NameLab.v` と書く（`Sealed.WithDot`）かです。どちらも `y` は 1 でした。

### 答 L2-4-1

(a) `Plain` は 1e5 / 50 = 2000 s、`Insulated` は 1e5 / (0.5 × 50) = 4000 s です。(b) 10 (1 - exp(-10000/4000)) = 10 (1 - exp(-2.5)) = 9.17915 K です。(c) 1e5 / (0.5 × 80) = 2500 s で、10 (1 - exp(-4)) = 9.81684 K です。`constrainedby` を書いた宣言の `G = 80` は、替えたあとで消えますが、`constrainedby` に書いた `G = 80` は残ります（`constrainedby` を書かなければ、宣言の修飾が残ります）。

### 答 L2-4-2

(a) 2000 s は時定数に等しいので、`Tout (1 - exp(-1))` で、10 K の部屋は 6.32121 K、20 K の部屋は 12.6424 K です。(b) `-τ ln(0.1)` = -2000 × ln(0.1) = 4605.17 s です。(c) `ZoneOffset` は `room_exact(10000, 15)` = 14.8989 K、`InnerOuterBare` は 0 K で、差は 14.8989 K です。`inner outer` の `inner` 側は新しい `Site` なので、修飾に `site.Tout` を書かないと外側の値は届きません。

### 答 L2-4-3

`inner` が無いとき、omc は止まらず、`An inner declaration for outer component site could not be found and was automatically generated.` の警告を出して、既定の `Tout = 0` の `Site` を足します。記録の `NoInner.Use` は結果が出て、室温は 0 K のままです（`inner.csv` の `final` が 0）。10 K の `inner` があれば、最終温度は 9.93262 K です（`SubtypeInner` の `room.T`）。仕様も自動の追加と診断を定めるので、エラーにならないのは仕様どおりで、警告を読み落とすと既定値の結果を設定した値の結果と読み違えます。

### 答 L2-6-1

(a) 増分は 1000 × 100 / 1 = 1e5 J/kg で、温度は 300 + 1e5 / 4184 = 323.9006 K です。物性一定なので `d` は 995.586 kg/m3 のままです。(b) `R_s` = 8.314510 / 0.0289651159 = 287.0525 J/(kg K) で、3 MPa は 3e6 / (287.0525 × 300) = 34.8368 kg/m3、80 MPa は 34.8368 × 80/3 = 928.982 kg/m3 です。

### 答 L2-6-2

(a) `AirIdeal` と `WaterIF97` です。比は `AirIdeal` が 928.982094 / 34.8368285 = 26.6667（80/3）、`WaterIF97` が 1029.67429 / 997.85294 = 1.03189 です。物性一定の水と `Glycol47` は `singleState` が真で、`d` は 2 つの点で同じです。(b) `WaterIF97` の点 c（500 K）で、相対の差は 2.25e-5 です（点 a は 1.25e-6、点 b は 6.21e-6）。ほかの 3 つの媒体は 1e-15 の桁です。(c) 2 次の最小二乗の多項式が 9 つの表の節点から離れた最大の距離で、密度が 1.4328 kg/m3、`cp` が 4.3973 J/(kg K) です。

### 答 L2-6-3

`NoRedeclare` は `checkModel` が通ります（式 23、変数 28 と、置換の要る部品があるという注記）が、実行のビルドで `Medium is partial, name lookup is not allowed in partial classes.` と止まり、結果は出ません。`checkModel` が通るのは `Medium` が決まっている証拠になりません。`WrongXSize` は検査も実行も通り（式 5、変数 5）、診断はありません。混合気体の `setState_pTX` は大きさ 3 の `X` を検査せず、`state.X` は先頭の 2 つの `{0.5, 0.3}` になります（記録の手元の版で）。直し方は、`Medium` を `redeclare` する、`X` の大きさを `nX` か `nX - 1` にそろえる、の 2 つです。
