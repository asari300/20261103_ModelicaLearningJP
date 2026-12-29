# L3-4 Documentation 注釈（人が読む欄の書き方と、取り出し方）

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-4](l1-4-annotations.md)（`Documentation` は式も結果も変えない注記だと分かっていること）、[03 文法と方程式](../../chapters/03-language.md)の `annotation`（`03-language.md:53`）
- 読む時間: 約 30 分
- ここで分かること:
  - `Documentation(info, revisions)` の形と、HTML の文字列の中の `"` の書き方
  - ライブラリの文書を `UsersGuide` パッケージに置く作法と、`DocumentationClass = true` の意味
  - omc から文書を取り出す `getDocumentationAnnotation` が返すものと、文書が式も結果も変えないことの確かめ方

## 題材: 同じ式の部屋に、人が読む文書を付ける

L1-4 の `AnnotPlain`（式 2 本・変数 2 個）に、人が読む文書だけを付けます。`DocRoom` は 1 つのモデルに `info`（見出し・段落・リスト・リンク・`code`）と `revisions` を付けたもの、`DocPkg` は `UsersGuide`（`Overview` と `ReleaseNotes`）と部屋 `Room` を持つ小さなパッケージ、`BrokenDoc` は `info` のリンクの `"` を `\` なしで書いた誤りです。式は全部 `AnnotPlain` と同じです。

## Documentation の形

仕様では、`Documentation` は `info`（クラスの説明）・`revisions`（改訂履歴）・`figures`（図）を持つ record で、道具がこれをどう扱うかは決めません [1212]。`info` と `revisions` は文字列で、`<html>` で始まれば全体が HTML、そうでなければそのままの文字列です [1212]。HTML の中の `"` は、Modelica の文字列として `\"` と書きます。クラスへのリンクは `<a href="modelica://クラスの名前">` の形です [1212]。`DocRoom` の `info` には、このリンクが 1 つあります。

## 書き方の作法（MSL の約束）

MSL 4.1.0 の `UsersGuide.Conventions` が、文書の書き方を決めています [1218]。

- 見出しは `<h4>` から使います。`<h1>`〜`<h3>` は自動生成の文書が使うので書きません。
- 変数・パラメータは `<code>`、複数行のコードは `<blockquote><pre>` に入れます。
- 図は段落の外に置き、`src` と `alt` を付けます。
- クラスへのリンクは `modelica://` で、リンクの文字にはパッケージ名を含めます。
- 改訂履歴は `revisions` に書き、版番号・日付・作者・変更の内容を含めます。

`DocRoom` は見出しと `<code>` を約束どおりに使いましたが、リンクの文字は `overview` だけで、`revisions` は日付と 1 行だけです。約束に届かない例として読んでください。

## UsersGuide パッケージ

仕様は `DocumentationClass = true` を、そのクラスと中のクラス全部が `preferredView = "info"` を持つものとみなす注記と決めます。道具は、クラス名の代わりに説明文を出すなど、特別に表示してよいとされます [1212]。MSL の `Modelica.UsersGuide` はこの注記を持ちます（`UsersGuide/package.mo:5` [1219]）。中身は `Overview`・`Connectors`・`Conventions`・`ReleaseNotes`・`Contact` の 5 つで、手元の `package.order` と omc の `getClassNames` は同じ順でした。`DocPkg.UsersGuide` はその小型版です。`list` は、`UsersGuide` とその中の 2 つのクラスに `DocumentationClass = true` を表示し、`Room` には出しませんでした。

## 取り出し方（omc）

`getDocumentationAnnotation(クラス)` は、`info`・`revisions`・`infoHeader` の 3 つの文字列を返します [1217]。手元の omc は、`DocRoom` の `info` を 511 文字、`revisions` を 83 文字で返し、`.mo` に書いた文字列と 1 文字も違いませんでした（`\"` は `"` に戻っています）。印字は `\"` と escape されるので、比べるには `writeFile` で書いたファイルを読みます。`infoHeader` は 8 クラスとも空でした。`Documentation` を持たない `AnnotPlain` も、存在しない `DocPkg.Nope` も、エラーでなく空の 3 つ組でした。`getClassComment` はクラスの説明文字列、`getAnnotationNamedModifiers(クラス, "Documentation")` は書いた名前（`info`・`revisions`）を返します [1217]。`instantiateModel` の平らなモデルには `Documentation` がありません。文書は式の外にあります。

## 壊すとどうなるか

`BrokenDoc` は、`href=` の後ろの `"` を `\` なしで書きました。手元の omc は `BrokenDoc.mo:14:54-14:54` で `Missing token: ')'` と言い、続けて `Failed to load package BrokenDoc` と言って、結果を出しませんでした。位置は 2 つ目の `"` の次の文字で、文字列がそこで閉じたと読んだように見えます。L1-4 の `BrokenAnnot` は文面が違いますが、どちらも読み込みで止まります。

## よくある誤り

- 「`info` の中の `"` はそのまま書ける」: 書けません。`\"` と書きます。
- 「文書を付けると結果が変わる」: 式 2・変数 2 のまま、T の最大誤差は 4.8e-9、`AnnotPlain` との最大差は 0 でした。
- 「平らにしたモデルに文書が残る」: 残りません。取り出しは `getDocumentationAnnotation` です。
- 「存在しないクラスを聞くと失敗する」: 空の 3 つ組が返ります。空だけでは、書いていないのかクラス名の綴り違いか分かりません。
- 「`info` は道具が必ず HTML で表示する」: 仕様は扱いを決めません [1212]。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/annot/`](../../../src/Modelica/language-experiments/annot/DocRoom.mo)、記録は [`data/language-annot/`](../../../data/language-annot/doc.csv)（手元の omc 1.28.0-dev.beta.2）です。

| クラス | `info` の文字数 | 取り出した文字数 | 同じか | `<li>` | `<a>` |
| --- | --- | --- | --- | --- | --- |
| `DocRoom` | 511 | 511 | 同じ | 3 | 1 |
| `DocPkg` | 91 | 91 | 同じ | 0 | 0 |
| `DocPkg.UsersGuide.Overview` | 128 | 128 | 同じ | 2 | 0 |
| `DocPkg.UsersGuide.ReleaseNotes` | 53 | 53 | 同じ | 0 | 0 |
| `DocPkg.Room` | 169 | 169 | 同じ | 0 | 1 |

MSL の `Modelica.UsersGuide` の `info` は 4193 文字で、`<a>` が 21 あります（読むだけで、書き換えていません）。

```bash
python3 src/Modelica/language-experiments/annot/refresh_language_annot_doc.py
.venv/bin/python -m unittest tests.test_language_documentation
```

1 本目は手元の omc で記録を書き直し、2 本目は記録と本文の数字を照合します（omc は動かしません）。

omc 1.27.2 では、この L3-4 のモデルは未実行です。API の戻り値と診断の文面は版で変わりうるので、上の数字は手元の記録として読み、CI の 1.27.2 で確かめるまでは必須の照合にしません（式と変数の数、T の厳密解との差、`BrokenDoc` が結果を出さないことだけを必須にします）。

## もっと深く

- 注記の 3 通りの働き: [L1-4](l1-4-annotations.md)
- 単位・`displayUnit`: [L2-5](l2-5-units-displayunit.md)
- 確かめる問い: [exercises/annot.md](exercises/annot.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。omc 1.27.2 では、この L3-4 のモデルは未実行。
- [1212] [Modelica Language Specification 3.6 の第 18 章 Annotations](https://specification.modelica.org/maint/3.6/annotations.html)（確認日 2026-12-29。18.2 の Documentation と 18.2.1 の info・revisions・リンク、18.7 の DocumentationClass を読んだ）
- [1217] [OpenModelica 利用者の手引き 1.27: Scripting API](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/scripting_api.html)（確認日 2026-12-29。`getDocumentationAnnotation`・`getClassComment`・`getAnnotationNamedModifiers` の項を読んだ）
- [1218] [Modelica Standard Library v4.1.0 の UsersGuide/Conventions.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/UsersGuide/Conventions.mo)（確認日 2026-12-29。Documentation の Format（Code・Figures・Hyperlinks）、Structure、RevisionHistory を読んだ。手元の 4.1.0+maint.om のこのファイルと同じ）
- [1219] [Modelica Standard Library v4.1.0 の UsersGuide/package.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/UsersGuide/package.mo)（確認日 2026-12-29。冒頭の `DocumentationClass=true` を読んだ。手元の 4.1.0+maint.om のこのファイルと同じ）
- 【未確認】omc 1.27.2 での API の戻り値と診断の文面。`figures`（図の記述）と、`info` が `<html>` で始まらない文字列の返り値。OMEdit など、道具ごとの表示。`infoHeader` の用途（手引きは名前だけ）。
