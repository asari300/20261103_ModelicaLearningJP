# yomiyasu の記録 S288（L2-6 の地の文）

対象は S288 で書いた `book/deep-dive/language/l2-6-media-structure.md`。yomiyasu（3.4.1）の lint（`--doc-type article`）をかけた。意味・数値・見出し・コード・リンクは変えていない。

## 検査

- lint の候補は 9 件（warn 2、info 7）。読点を 5 か所外した（info の `pause_comma`）。lint をかけ直した後は 4 件（warn 2、info 2）。
- 字数（`prose_chars`）は上限 4000 に対して 3970 台（`tests/test_language_media.py` が 2500 以上 4000 以下を見る）。

## ビフォー/アフター

| 場所 | 元 | 後 | 理由 |
| --- | --- | --- | --- |
| 「Medium は定数と関数の束」 | 行番号は、手元の MSL 4.1.0 の写し | 行番号は手元の MSL 4.1.0 の写し | 短い主題のあとの読点で、外しても掛かり先は変わらない |
| 「2 つの書き方」 | `BaseProperties` を使う書き方は、`Medium.BaseProperties medium;` と置き | `BaseProperties` を使う書き方は `Medium.BaseProperties medium;` と置き | 同上 |
| 「4 つの媒体を同じ点で読む」 | `singleState` が真の 2 つは、圧力を上げても | `singleState` が真の 2 つは圧力を上げても | 同上 |
| 同上 | 表の不圧縮液 `Glycol47` は、表の値をそのまま返しません | 表の不圧縮液 `Glycol47` は表の値をそのまま返しません | 同上 |
| 「何と照合したか」 | 物性一定の水は、ライブラリの定数 | 物性一定の水はライブラリの定数 | 同上 |
| 出典の「行番号の写しは、omc に同梱の」 | - | 直さない | 出典の注記の短い主題。外すと「写しは」と「同梱の」の関係が読みにくくなる |
| 「ここで分かること:」のコロン | - | 直さない | 掘り下げ資料の型（`tests/test_deep_dive_shape.py` が見る見出し項目） |
| 全体（excess_list） | - | 直さない | 前提・ここで分かること・定数の一覧は項目の並びで、文にすると読みにくい |
| 全体の「版」 | - | 直さない | 「バージョン」に替える提案は採らない（このリポジトリは「版」にそろえている） |
