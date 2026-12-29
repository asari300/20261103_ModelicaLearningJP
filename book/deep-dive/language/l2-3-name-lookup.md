# L2-3 名前の解決と import

- 段: L2（規則と、壊れ方・直し方）
- 前提: [06 設計](../../chapters/06-design.md)のパッケージの節（`06-design.md:11`。`package.mo` と、名前を `.` でつなぐ書き方）。[L1-1 配列と for 方程式](l1-1-arrays-for.md)の、式と変数の数の数え方
- 読む時間: 約 30 分
- ここで分かること:
  - 式に書いた名前が、どの宣言を指すかの探索の順（そのクラスの宣言と継承、import、外側のクラス）と、`encapsulated` がそこで止めること
  - import の 4 つの形と、同じ名前を 2 か所から持ち込んだときの診断。import が継承されないこと
  - 「見つからない」の診断から、綴り・探索の止まり・同名の部品の取り違えを見分ける読み方

## 名前は、書いた位置から静的に探される

`Real y = v;` の `v` がどの宣言かは、シミュレーションの前に、`v` を書いた位置だけで決まります。仕様 5.3.1 は内側のクラスから外側へ向かい、各クラスで次の順に探すと定めます [1170]。

1. そのクラスの宣言（`extends` で継承した要素を含む）
2. 修飾つきの import の名前
3. `import A.B.*` が持ち込んだ名前

見つかったところで止まります。外側のクラスが `encapsulated` なら、そこで止まります。組み込みの型と関数だけは、止められたあとも見つかります [1170]。

`NameLab` は 1 つのパッケージで、`v` を 5 か所に宣言しました。`NameLab` 自身に 1、`Lib1` に 10、`Lib2` に 20、`Parent` に 3、モデルの中に 2 です。各モデルは `Real y = v;` を書くので、`y` の値が選ばれた宣言を表します。値は `der(Iy) = y` の状態 `Iy` を 1 s 走らせた終わりの値で読みます（定数やパラメータに等しい変数は、1.27.2 の結果の列に出ないモデルがあったためです。このモデルでは `y` の列も出ました）。

| モデル | 書いたもの | y | 選ばれた宣言 |
| --- | --- | --- | --- |
| FromEnclosing | `v` を宣言しない | 1 | `NameLab` の `v`（2 段外） |
| FromLocal | `constant Real v = 2;` | 2 | モデルの中 |
| FromInherited | `extends NameLab.Parent;` | 3 | 継承した `v` |
| ImportQualified | `import NameLab.Lib1.v;` | 10 | import した `v` |
| ImportRenamed | `import L = NameLab.Lib2;` と `L.v` | 20 | `Lib2` の `v` |
| ImportUnqualified | `import NameLab.Lib1.*;` | 10 | `Lib1` の `v`（外側の 1 より先） |
| ImportMulti | `import NameLab.Lib2.{v, w};` と `v + w` | 41 | 20 + 21 |
| QualifiedBeatsUnqualified | `import NameLab.Lib1.*;` と `import NameLab.Lib2.v;` | 20 | 修飾つきの `Lib2.v`。`w` は 11 |
| LocalBeatsUnqualified | `import NameLab.Lib1.*;` と `constant Real v = 2;` | 2 | モデルの中 |

`FromEnclosing` の `Examples` には `v` がなく、探索は 2 段外の `NameLab` まで進みました。継承した 3 と import した 10 は、どちらも外側の 1 より先に選ばれます。同じクラスの中では、宣言、修飾つきの import、`.*` の import の順で、これは最後の 2 行と `ImportClash` が示します。

## import の 4 つの形

`import NameLab.Lib1.v;` は名前 `v` を、`import L = NameLab.Lib2;` は別名 `L` を、`import NameLab.Lib1.*;` は公開の要素すべてを持ち込みます。`import NameLab.Lib2.{v, w};` は単独の import を 2 つ書いたのと同じです [1171]。クラスだけでなく `constant` も import できました。import の道の最初の名前は、外側のクラスではなく最上位から探されます [1171]。

import は継承されません [1170]。`ImportNotInherited` は、`import NameLab.Lib1.v;` をして `v` を読む親を `extends` し、子も `v` を読みます。親の値は 10 で、子の値は外側の 1 でした。エラーにならず、同じ名前が別の値を指すので、気づきにくい形です。

## encapsulated と先頭の点

`encapsulated` のパッケージの中は外側のパッケージの宣言を直接読めません。読むには import するか、先頭に点を付けます。`.NameLab.v` の最初の名前は最上位から探され、import を使わなくても、`encapsulated` の中から読めます [1170]。`Sealed.WithImport`（`import NameLab.v;`）と `Sealed.WithDot`（`.NameLab.v`）は、どちらも 1 でした。

先頭の点は `encapsulated` の外でも効きます。`LeadingDot` は `constant Real Lib1 = 5;` を持ちます。`Lib1` は 5、`.NameLab.Lib1.v` は 10 で、近くの部品に隠されたパッケージを点で呼び戻せます。

## 壊れ方: 診断をどう読むか

名前の探索で壊した 5 つのモデルは、どれも結果が出ませんでした。

| モデル | 何を壊したか | 診断の鍵（1.28.0-dev.beta.2） |
| --- | --- | --- |
| BrokenNotFound | 宣言のない名前 `vv` を読む | `Variable vv not found in scope Use.` |
| BrokenAmbiguous | `Lib1.*` と `Lib2.*` の両方が `v` を持つ | `v found in several unqualified import statements.` |
| BrokenQualifiedClash | 修飾つきの import が 2 つとも `v` | `Qualified import name v already exists in this scope.` |
| BrokenEncapsulated | `encapsulated` の中で、外側の `v` を読む | `Variable v not found in scope Use.` |
| BrokenShadowed | 部品 `Lib1` があるのに `Lib1.v` と書く | `Variable Lib1.v not found in scope Use.` |

「見つからない」だけでは綴りの誤りか、探索が止まったか、同名の部品に隠されたかは分かりません。診断の位置の行を開き、次の順に確かめます。その名前を、どこかで宣言しているか。その宣言は、探索の道（そのクラス、import、外側、`encapsulated` の手前まで）の上にあるか。もっと近くに、同じ名前の部品はないか。`BrokenAmbiguous` と `BrokenQualifiedClash` は、2 つ目のエラー（`Variable v not found`）が 1 つ目の結果です。原因は最初のエラーにあります。

import とローカルの宣言が同じ名前のとき（`ImportClash`: `import ….Lib1.v;` と `constant Real v = 2;`）、omc は通し、ローカルの 2 を読みました。仕様は探索の順で宣言を先に見つけ、禁じるのは修飾つきの import どうしの同名だけで、import とローカルの同名を禁じる文は 5.3.1 と 13.2.2 にありません [1170] [1171]。同名の import は、手元の omc ではその名前を読んだときだけ止まります（`.*` どうしも、修飾つきどうしも、読まなければ通りました）。仕様 13.2.2 は修飾つきどうしの同名を読まなくても禁じるので、通る形に頼らず、名前を替えます。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/names/NameLab.mo`](../../../src/Modelica/language-experiments/names/NameLab.mo) とその隣の `Broken*.mo`・`ImportClash.mo`、記録は [`data/language-names/`](../../../data/language-names/lookup.csv)（`lookup.csv`・`diag.json`・`provenance.json`）です。パッケージ 1 つを 1 ファイルに書き、`NameLab.Examples.FromLocal` のように点つきの名前で動かしました。omc は 1.28.0-dev.beta.2（手元）です。**CI の 1.27.2 でも、点つきの名前は動き、壊した 5 本は結果が出ず、診断の鍵の語も同じでした。`ImportClash` もローカルの 2 を読みました。** CI はノート `src/marimo/dd_language_names.py` で、`y` の値（宣言ごとの整数）と式・変数の数を照合し、壊したモデルは「結果が出ない」だけを見ます。

```bash
python3 src/Modelica/language-experiments/names/refresh_names.py
.venv/bin/python -m unittest tests.test_language_names
```

## よくある誤り

- 「import した名前は、継承した先でも使える」: import は継承されません。子は自分で import するか、親の部品として読みます。
- 「外側のパッケージの定数は、どこからでも読める」: 外側へ進む探索は、`encapsulated` のクラスで止まります。
- 「`.*` の import は、外側の同名より弱い」: 外側のクラスより先に探され、外側の同名を隠します。
- 「最後のエラーが原因」: 2 つ以上のエラーが出るときは、最初のエラーが原因で、あとのエラーはその結果です（`BrokenAmbiguous`）。

## もっと深く

- `inner`・`outer` の探索と、`redeclare`・`constrainedby` が失敗する形: [L2-4](l2-4-inner-outer.md)
- ライブラリの命名と `package.order`: L3-5（準備中）
- 確かめる問い: [exercises/names.md](exercises/names.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は CI の run 52470382787（main a26de6c。15 ジョブ成功）の結果で、写しは [`data/language-ci-1272/diag_run52470382787.csv`](../../../data/language-ci-1272/diag_run52470382787.csv)。
- 1.27.2 で確かめたこと（監査 S267）: 壊した 5 本の鍵の語と、診断の行・列の位置は手元の版と同じ。正しいモデルの列は `Iy`（と `y`）が全部 csv に在る。ノートが選ばれた値（宣言ごとの整数）と式・変数の数を照合し、`ImportMulti`・`ImportClash` は結果が出たとき値を照合した。値そのものはログに無く、照合が通ったこと（不一致なら run が落ちる）が根拠。
- 手元の版だけで確かめたこと（監査 S267。1.27.2 は未実行）: `.*` の import を 2 つ書いて同名を読まなければ通り、読めば `v found in several unqualified import statements.`。修飾つき import の同名も、読まなければ通った（`ImportsStar`）。記録は `data/language-names-audit-2026-12/`。
- [1170] [Modelica Language Specification 3.6 の第 5 章 Scoping, Name Lookup, and Flattening](https://specification.modelica.org/maint/3.6/scoping-name-lookup-and-flattening.html)（確認日 2026-12-29。原文の HTML で 5.3.1 の単純名の探索の順と import が継承されないこと、5.3.3 の先頭の点を読んだ）。
- [1171] [Modelica Language Specification 3.6 の第 13 章 Packages](https://specification.modelica.org/maint/3.6/packages.html)（確認日 2026-12-29。原文の HTML で 13.2 の import の書き方、13.2.1 の import の名前の探索、13.2.2 の規則を読んだ）。13.2 は、encapsulated の中で他のパッケージの定義を参照する方法は import だけと書くが、5.3.3 は先頭の点の名前も、import なしで encapsulated の中から読めると書く。本文は 5.3.3 に従い、手元の omc で確かめた（`Sealed.WithDot`）。
- 【未確認】1.27.2 の診断の全文（鍵の語と位置だけ手元の版と突き合わせた）。13.2 以外の章の節と、5.3.2・5.3.4。
