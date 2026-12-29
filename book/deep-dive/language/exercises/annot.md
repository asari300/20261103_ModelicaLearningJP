# 確かめる問い（Modelica 言語と道具の掘り下げ資料）annot

[Modelica 言語と道具の掘り下げ資料](../index.md) の注記・単位の持ち分のうち、書いたページ [L1-4 annotation の読み方](../l1-4-annotations.md)・[L2-5 単位と displayUnit](../l2-5-units-displayunit.md)・[L3-4 Documentation 注釈](../l3-4-documentation.md) を読んだあとに、手を動かして確かめる問いです。1 ページに 3 問、全部で 9 問あります。本文だけで解けるように作りました。

数値の出どころ: 手計算の答えは式の値です。「実行」の問いは `src/Python/language/annot.py` の関数を `cd src/Python/language && python3 -c 'import annot; print(...)'` の形で呼びます。新しい依存は要らず、数秒で終わります。omc は使いません。「誤り」の問いは、手元の omc の記録（`data/language-annot/` の `override.csv`・`units.csv`・`hide.csv`、1.28.0-dev.beta.2）を読みます。解答の数字は、試験 `tests/test_language_annot.py` が同じ計算をやり直して、書いた桁まで照合します。問題の文に書いて与えた数字は、本文の例とは別の条件です。

問いの種類は手計算・実行・誤りです。解答は末尾にまとめました。先に自分で答えてから見てください。

## L1-4 annotation の読み方

### 問 L1-4-1（手計算）

熱容量 200000 J/K、外気へのコンダクタンス 50 W/K、外気 0 度の部屋で、ヒーターは 500 W、室温は 0 度から始まる。熱損失は `Qloss = G (T - Tout)` である。(a) 5000 s 後の室温を求めよ。(b) そのときの `Qloss` を求めよ。(c) 平衡のとき、`Qloss` は何 W か。

ヒント: 室温は `10 (1 - exp(-t / 4000))` です。時定数は 200000 ÷ 50 です。

### 問 L1-4-2（実行）

`AnnotPlain` に、実行時に `-override=Q=1000` を渡したときの 20000 s 後の室温は、`annot.room_exact(20000.0, 1000.0)` で求められる。(a) その値を求めよ。(b) `Q = 2000` のときの値も求め、比を取れ。(c) `data/language-annot/override.csv` の `AnnotPlain` の行の `T_last` と、(a) の値の差を読め。

ヒント: 20000 s は時定数の 5 倍で、ほぼ平衡です。室温は `Q` に比例します。

### 問 L1-4-3（誤り）

「`Evaluate = true` を付けたパラメータ `Q` も、`-override=Q=1000` で替えれば、室温は 19.9 度に変わる」という記述を直せ。`data/language-annot/override.csv` の `AnnotEval` の行を読み、最後の室温と、`warned_not_possible` の値から、何が起きたかを答えよ。

ヒント: 仕様は、`Evaluate = true` のとき、翻訳（記号処理）のあとにパラメータの値は変えられないと書きます。

## L2-5 単位と displayUnit

### 問 L2-5-1（手計算）

熱容量 200000 J/K、壁 50 W/K、外気 273.15 K、ヒーターの利得 1000 W/K の比例制御の部屋で、設定温度を 24 度 C にした。(a) 設定温度を K で書け。(b) 平衡の室温を K と度 C で求めよ。(c) 時定数（s）を求めよ。

ヒント: 平衡は `(Kp Tset + G Tout) / (Kp + G)`、時定数は `C / (Kp + G)` です。

### 問 L2-5-2（実行）

設定温度に 22 と書いた罠のモデル（`UnitTrapWrong`）の 2000 s 後の室温は `annot.unit_room_exact(2000.0, 22.0)`、正しく 295.15 と書いたモデル（`UnitTrapRight`）は `annot.unit_room_exact(2000.0, 295.15)` で求められる。(a) それぞれ求めよ。(b) 差を求めよ。(c) 罠のモデルのヒーター出力 `annot.unit_q_exact(2000.0, 22.0)` の符号は何を意味するか。

ヒント: 出力 `Q` は `Kp (Tset - T)` です。

### 問 L2-5-3（誤り）

「型に `displayUnit = "degC"` を付けたから、`Tset = 22` と書けば 22 度 C の設定になる。単位の検査を付ければ、間違いも見つかる」という記述を直せ。`data/language-annot/units.csv` の `UnitTrapWrong` と `UnitCheckTrap` の行を読み、(a) 最後の室温は何 K か、(b) 単位の検査を付けた `UnitCheckTrap` は警告を出したか、を答えよ。

ヒント: `displayUnit` が働くのは表示だけで、値は `unit` で読まれます。

## L3-4 Documentation 注釈

### 問 L3-4-1（手計算）

`info` に次の HTML を書く。`<html><h4>Room</h4><p>See the <a href="modelica://DocPkg.UsersGuide.Overview">overview</a>.</p><ul><li>one</li><li>two</li></ul></html>` (a) この文字列を `.mo` の `info = "..."` に書くとき、`\` を何個書き足す必要があるか。(b) `<h4>`・`<p>`・`<ul>`・`<li>`・`<a>` の開きタグはそれぞれ何個か。

ヒント: `"` は文字列の中で `\"` と書きます。`href` の値は 1 組の `"` で囲まれています。

### 問 L3-4-2（実行）

`DocRoom` の `info` は `.mo` に書いた文字列を、`annot.documentation_sources('DocRoom')['DocRoom']['info']` で読める。(a) その文字数と、`annot.html_counts` が数える `<li>` と `<code>` の数を求めよ。(b) `data/language-annot/doc.csv` の `DocRoom` の行の `api_info_chars` と、(a) の文字数を比べよ。(c) `revisions` の文字数も求めよ。

ヒント: `annot.html_counts(文字列)` は、タグの名前をキーにした数の辞書を返します。

### 問 L3-4-3（誤り）

「`info` の HTML のリンクは、`<a href="modelica://DocPkg.UsersGuide.Overview">` のまま、`.mo` に書けばよい」という記述を直せ。`data/language-annot/doc_diag.json` の `BrokenDoc` を読み、(a) 誤りの行と列、(b) omc が結果を出したか、を答えよ。

ヒント: 文字列の中の `"` は、`\"` と書きます。

## 解答

### 答 L1-4-1

(a) `10 (1 - exp(-5000 / 4000))` = 7.135 度。(b) `Qloss = 50 × 7.135` = 356.7 W。(c) 平衡では熱損失がヒーターの出力に等しく、500 W。

### 答 L1-4-2

(a) 19.865 度（平衡は 20 度で、`1 - exp(-5)` = 0.99326 を掛けた値）。(b) `Q = 2000` では 39.730 度で、`Q = 1000` の 2 倍（式が線形で、室温は `Q` に比例する）。(c) 記録の `T_last` は 19.8652411、(a) の値との差は 1e-7 より小さい（積分の誤差の範囲）。

### 答 L1-4-3

記録では、`AnnotEval` の最後の室温は 9.93262053 で、`Q = 500` のときの値（9.933 度）のままだった。`warned_not_possible` は True で、omc は「`Q` は上書きできない」という警告を出した。`Evaluate = true` のパラメータは翻訳時に値が使われ、`-override` が効かない。直した文は「`Evaluate = true` を付けたパラメータは `-override` で替えられない。替えたいなら、注記を外す」。注記のない `AnnotPlain` では、同じ上書きで 19.865 度になった。

### 答 L2-5-1

(a) 24 + 273.15 = 297.15 K。(b) `(1000 × 297.15 + 50 × 273.15) / 1050` = 296.007 K、すなわち 22.857 度 C（設定温度 24 度 C に届かない。壁から逃げる分の偏差が残る）。(c) `200000 / 1050` = 190.48 s。

### 答 L2-5-2

(a) 罠のモデルは 33.966 K、正しいモデルは 294.102 K。(b) 差は -260.136 K（罠のほうが 260 K 低い）。(c) 出力は -11966 W で、負である。罠のモデルでは、設定の 22 K が室温の 273 K より遥かに低いので、制御は強く冷やそうとする。冷やす向きの出力は、暖房のヒーターでは起こらない値で、取り違えに気づく手がかりになる。

### 答 L2-5-3

`displayUnit` は表示だけで、値は `unit`（K）で読まれる。`Tset = 22` は 22 K で、記録の最後の室温は 33.9661 K（約 -239 度 C）だった。単位の検査を付けた `UnitCheckTrap` は警告を出さなかった（`inconsistent_warning` は False）。22 も 295.15 も単位は K で整合しているからである。直した文は「度 C の設定温度は、値を K に直して（`22 + 273.15`）書く。単位の検査は、数の取り違えを見つけない」。

### 答 L3-4-1

(a) `"` は 2 個（`href` の値を囲む 1 組）なので、`\` は 2 個書き足す。`href=\"modelica://DocPkg.UsersGuide.Overview\"` になる。(b) `<h4>` は 1 個、`<p>` は 1 個、`<ul>` は 1 個、`<li>` は 2 個、`<a>` は 1 個。

### 答 L3-4-2

(a) 511 文字で、`<li>` は 3 個、`<code>` は 5 個（`annot.html_counts` の値）。(b) `api_info_chars` は 511 で、同じ。omc が返した文字列は、`.mo` に書いた文字列と同じ文字数だった。(c) `revisions` は 83 文字。

### 答 L3-4-3

誤りの位置は 14 行 54 列（`BrokenDoc.mo:14:54`）で、`Missing token: ')'` と言った。結果は出なかった（`produced_result` は false）。文字列の中の `"` は `\"` と書くので、直した文は「リンクの `"` は `\"` と書く（`href=\"modelica://DocPkg.UsersGuide.Overview\"`）。書かないと、`info` の文字列がそこで終わり、構文の誤りで読み込みが止まる」。
