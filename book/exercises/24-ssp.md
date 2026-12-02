[//]: # (chapter-type: v2)
# 演習24 SSPの構造とパラメータ：ZIP のツリーと、部品のつなぎ方

特に断らない限り、対象は `src/Python/ssp/SystemStructure.ssd`（19 行）と `resources/` の 2 つの XML、検査は `src/Python/ssp/build_ssp.py`。数は `src/Python/figures/fig_ssp_tree.py` が XML とソースから数えた値に合わせてある。この演習では SSP を作らず、実行もしない。

## 問題1 ツリー

(a) SSP 2.0 が ZIP のルートに必ず置くよう求めるファイルは何か。
(b) `build_ssp.py:15` の `FILES` が挙げるエントリを 4 つ書け。`resources/` の下にあるのはどれか。
(c) リポジトリに無いものはどれか。どうやって手に入れるか。

## 問題2 数える

`SystemStructure.ssd` の Component、Connector、Connection、ParameterBinding の数を答えよ。ParameterBinding はどの部品にあるか。その部品の行は何行か。

## 問題3 パラメータ

`parameters.ssv` の `gainSetting` の値 2.0 は `mapping.ssm` を通ると、どの部品のどの変数に適用されるか。`ParameterMapping` が無ければ、この値はどう扱われるか。

## 問題4 検査が拒否するか

次の変更を `validate()` は拒否するか。拒否するなら、どの確認（行）か。

(a) `SystemStructure.ssd` の最初の `<ssc:Real/>` を `<ssc:Integer/>` にする。
(b) Connection の `start` を `second` の入力、`end` を `first` の出力にして、向きを逆に書く。
(c) 3 つ目の部品 `third` を足す。
(d) `first` の `source` を `res/Feedthrough.fmu` にする。

## 問題5 結果の区分

次を「実行した（手元）」「CI で実行（既存の記録）」「未実行」に分けよ。

(a) 図のモジュールが Component を 2 と数えたこと。
(b) `--ssp` の 5 件が通ったこと。
(c) CI で `--xsd` つきの検査が通ったこと。
(d) 作った `.ssp` を SSP の実行器で読み、2 つの FMU の連成を走らせたこと。

## 発展問題 向きを仕様どおりにする

SSP の仕様では、Connection の `start`・`end` は向きを表さない。`build_ssp.py:62` は start を output、end を input に固定している。固定を外すと、検査は何を決めなければならないか。

### ヒント

1: `data/ssp-tree/ssp_tree.csv`。
2: 図のモジュールの出力 `ssd_elements.csv`。行は `SystemStructure.ssd` の中の行。
3: `.ssm` の `source` と `target`。
4: (b) は `build_ssp.py:62` 付近、(c) は 40 行付近。
5: 手元で動かしたか、記録を引くか、動かしていないか。
発展: 向きはコネクタのどの属性が決めるか。

### 解答と評価基準

1. (a) `SystemStructure.ssd`。(b) `SystemStructure.ssd`、`resources/Feedthrough.fmu`、`resources/parameters.ssv`、`resources/mapping.ssm`。`resources/` の下は後ろの 3 つ。(c) `Feedthrough.fmu`。`scripts/fetch_reference_fmu.py` が版と SHA-256 を固定して取得する。評価基準: 4 つのエントリと、MUST のルートの 1 つを分けている。
2. Component 2、Connector 2、Connection 1、ParameterBinding 1。ParameterBinding は `first` にあり、`first` の Component は 5 行目（`SystemStructure.ssd:5`）、binding は 9 行目。評価基準: 数を図のモジュールの出力と同じ値で答えている。
3. `first` の `Float64_fixed_parameter`（FMU の固定パラメータで、信号のゲインではない）。`ParameterMapping` が無ければ、`gainSetting` という名前の変数に適用しようとし、無ければ無視される。評価基準: `.ssv` の名前と部品の変数の名前が別であることを述べている。
4. (a) 拒否する。コネクタの型が FMU の `Real` と合わない（`build_ssp.py:48`）。CI の試験がある（run 46887221268）。手元でも拒否を確かめた。(b) 拒否する。start の端が output でないので `invalid connection endpoint`（`build_ssp.py:62`）。手元で拒否を確かめた（S087）。(c) 拒否する。部品が 2 つでない（`build_ssp.py:40`）。手元で確かめた。(d) 拒否する。`source` が FMU のエントリと一致せず `missing FMU reference`（`build_ssp.py:43`）。手元で確かめた。評価基準: CI の試験がある（a）と、手元で確かめただけの（b）〜（d）を分けている。
5. (a) 実行した（手元）。(b) CI で実行（run 46887221268 の `fmi` ジョブ）。(c) 未実行（CI は `--xsd` を付けない。`build_ssp.py:80`）。(d) 未実行（実行器を使っていない）。評価基準: 構造の検査と連成の実行を混ぜていない。

発展の解答。向きは両端のコネクタの kind（input・output）で決まるので、各端の kind から、データがどちらへ流れるかを導く必要がある。システム自身のコネクタとのつなぎ、同じ入力に複数の出力が入る衝突、kind が unspecified の扱いも決める。仕様は許す組み合わせを表で定める。評価基準: 向きを start・end でなく kind から導くと述べている。この変更はこの教材のコードには入れていない。
