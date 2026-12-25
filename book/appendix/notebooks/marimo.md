# 付録 A-3 marimo のノートブック

- 前提: [付録 A の入口](index.md)
- 読む時間: 約 15 分
- ここで分かること:
  - この教材の marimo のノートが何を担当し、どこにあるか
  - OMNotebook・Jupyter（Julia）と何が違うか
  - 開き方と、どこまで検査しているか

## marimo とは

marimo はリアクティブな Python のノートです。あるセルを実行すると、そのセルに依存するセルが自動で実行し直されます。ノートはふつうの Python のファイル（`.py`）として保存されるので、Git の差分が読め、スクリプトとしても実行できます [882]。

この教材が固定した版は 0.26.0 で、Python 3.12 の専用の環境（`.venv-marimo`）に入れます。この性質がこの教材に合いました。`.ipynb` のように出力を消す手間がなく、ノートのファイルを `python` に渡して全セルを 1 回実行し、CI で検査できます。出力をコミットに含めないので、差分には式の変更だけが出ます。

## この教材での担当

marimo は、「読む・触る」担当です。本文（`book/chapters/`）が正本で、ノートは本文を写しません。スライド、図、スライダー、記録した値の表を置き、omc を呼ぶのはボタンを押したときだけです。

| 種類 | 本数 | 置き場 |
| --- | --- | --- |
| 章のノート | 36 本（章ごとに 1 本） | `src/marimo/ch01_*.py` から `ch36_*.py` |
| ソルバーの掘り下げ資料のノート | 12 本 | `src/marimo/dd_solver_*.py` |
| 最適化の掘り下げ資料のノート | 14 本 | `src/marimo/dd_optimization_*.py` |
| 空調・熱の掘り下げ資料のノート | 16 本 | `src/marimo/dd_hvac_*.py` |

合わせて 78 本です。1 本の型（スライド、解説、図、対話、`.mo` の実行）、開き方、検査の一覧は [src/marimo/README.md](../../../src/marimo/README.md) にあります。掘り下げ資料のノートは、[ソルバーの資料](../../deep-dive/solvers/index.md)と[最適化の資料](../../deep-dive/optimization/index.md)・[空調・熱の資料](../../deep-dive/hvac/index.md)の「動かして学ぶ」の節から行けます。

## 動かして見る例

05 章のノート（`ch05_euler_stability.py`）には、スライダーが 2 つあります。1 つは RC の刻み dt（1〜100 ms、既定 20 ms）、もう 1 つは `x' = -1000 x` の刻み（0.1〜4.0 ms、既定 1.5 ms）です。スライダーを動かすと、その値を使うセルだけが自動で実行し直され、図と数字が入れ替わります。Jupyter のように、上から順にセルを実行し直す必要はありません。

その下に、「omc で RC を実行する」ボタンがあります。押すまでは何も動きません。押すと、一時のフォルダで omc が `RC` を 5 s 実行し、結果を CI の記録と並べます。omc を入れていない人が開いても、ほかのセルは動きます。

## 違い

OMNotebook は Modelica の文を、Jupyter（Julia）は Julia の文を、セルに書いて実行します。marimo は Python の文で、図を作る関数や記録の読み出しは、リポジトリの図のモジュール（`src/Python/`）を呼びます。ノートに算法は書きません。

Modelica を動かす道は 1 つです。`mo.ui.run_button` を押したときだけ、一時のフォルダで omc を呼び、記録済みの値と並べます。omc が PATH に無いときは「未実行」と表示して、成功を装いません。

## 開き方

```bash
mise run marimo:check                                        # .venv-marimo を作り、検査して、全ノートを実行する
.venv-marimo/bin/marimo edit src/marimo/ch05_euler_stability.py   # 編集しながら開く
.venv-marimo/bin/marimo run src/marimo/ch05_euler_stability.py    # アプリとして開く
```

05 章のノートは、ボタンを押すと RC を `.mo` で実行し、解析解との最大誤差を CI の記録（2.72e-6 V）の隣に並べて、基準 1e-4 V 以内かどうかを判定します。記録の値との一致は見ません。同じ 2.72e-6 V を、Jupyter（Julia）のノートは `RC.csv` から計算して照合します。

## ブラウザだけで動かせるか

調査（S121）は `marimo export html-wasm`（Pyodide）がブラウザだけで動く HTML を作れることを、公式のガイドの記述として読みました。ただし omc は外部のプロセスなので Pyodide の中では動かず、この教材のノートは図のモジュールとリポジトリのファイルを読むので、そのままは書き出せません。書き出しの試験は未実行です。ブラウザで Modelica を動かしたいときは、[入口のページ](../../start/browser.md)の Playground を使います。

## どこまで検査しているか

- CI の `marimo` ジョブが、`marimo check` と、全ノートのスクリプトとしての実行（ボタンは押さない）を回します。固定したのは marimo 0.26.0 と 24 パッケージです（`requirements-marimo.txt`）。
- `openmodelica` ジョブの最後の step が、omc のセルを実際に動かして記録した値と照合します。
- ブラウザで開いて部品を動かす確認（`scripts/marimo_browser_check.py`）は、手元だけで、CI では回していません。章のノート 36 本は omc を起動するボタン 4 つを除いて確かめました（S154）。

OMNotebook と Jupyter（Julia）の検査が手元中心なのに対し、marimo は CI で回る点が違います。理由は、marimo が Python だけで動き、Julia・IJulia・OpenModelica を入れずに済むからです。

一方、marimo には、他の 2 つにある強みがありません。Modelica の文を直接書いて動かす場ではないので、モデルを書き換えて試したい人は OMNotebook か、手元の omc を使います。Julia の計算を自分で書く場でもありません。

## 数値例（この教材で実行したもの）

この付録では marimo のノートを新しく実行していません。数字は既存の記録にあります。

| 内容 | 数字 | 記録 |
| --- | --- | --- |
| 章のノート | 36 本 | `ls src/marimo/ch*.py` |
| 掘り下げ資料のノート | 42 本 | `ls src/marimo/dd_*.py` |
| ブラウザでの部品の操作 | 80 部品を動かして不具合 0 | S154 の記録（手元、Chromium） |

## よくある誤り

- 誤り: marimo の図を、本文の根拠にする。確認: 図は記録の CSV を描いたもので、根拠は本文の記録と CI です。
- 誤り: ボタンを押さずに、omc の結果が出ないと不具合だと思う。確認: ボタンを押したときだけ omc が動きます。
- 誤り: `marimo export html` の出力を、オフラインで開ける資料として配る。確認: 書き出した HTML は外部の CDN からスクリプトを読むので、オフラインでは開けません（S101）。

## もっと深く

- [src/marimo/README.md](../../../src/marimo/README.md)（ノートの一覧、型、検査）
- [OMNotebook で RC と熱容量を動かす](omnotebook.md)
- [Jupyter（Julia）で RC と熱容量を解く](jupyter.md)

## 出典

- 確認日: 2026-12-17。
- [882] [marimo のドキュメント](https://docs.marimo.io/)（確認日 2026-12-17。リアクティブ、`.py` で保存、Git で扱いやすい、スクリプトとして実行できる。本文を取得）
- この教材の記録: `src/marimo/README.md`、`requirements-marimo.txt`、`.github/workflows/ci.yml` の `marimo` ジョブ、S154 の作業記録。
- 【未確認】marimo の最新の版（固定は 0.26.0）。
