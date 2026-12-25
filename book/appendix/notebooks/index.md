# 付録 A Notebook で学ぶ（入口）

- 前提: [05 ODE・DAE と数値計算](../../chapters/05-numerics.md) の RC を読んでいること。手元の道具は [02 実行環境](../../chapters/02-environment.md)
- 読む時間: 約 20 分
- ここで分かること:
  - OMNotebook・Jupyter（Julia）・marimo の 3 つで、何ができて何が違うか
  - 同じ RC を動かしたときの数字が章と記録のどれと一致するか
  - どれを選ぶか、このリポジトリがどこまで検査しているか

## この付録の位置

章（01〜36）の外に置く、Notebook で学ぶための付録です。章の番号・字数の上限・型の検査・スライドには入りません。[掘り下げ資料](../../deep-dive/README.md)と同じ扱いです。

本文が正本で、Notebook は本文と同じ式を別の入れ物で動かすものです。本文の数値を Notebook に写さず、記録（CSV と章の数値）と照合します。Notebook の出力は本文の数値の根拠にしません。根拠は本文の記録と CI です。

所有者の指示（2026-12-16）は「Notebook での学習は付録や発展に置く」でした。調査（S121）が選択肢と依存を調べ、2026-12-17 に「依存を足す」と決まりました。すでにある marimo（章のノート 36 本、掘り下げ資料のノート 42 本、合わせて 78 本）に、OMNotebook と Jupyter（Julia）を足したのがこの付録です。

## 3 つを比べる

| 項目 | OMNotebook | Jupyter（Julia） | marimo |
| --- | --- | --- | --- |
| 何が動くか | Modelica の文をセルに書き、omc が評価・シミュレーションする。Modelica そのもの | Julia の文。同じ式を Julia で書いて数値を出す。このノートは Modelica を動かさない（OMJulia などは入れていない） | Python の文。図・スライダー・記録の表。ボタンを押したときだけ omc を呼ぶ |
| 入れ方 | OpenModelica に同梱（apt の `openmodelica` が `omnotebook` に依存）。GUI | Julia は mise、IJulia は `src/Jupyter` の Project と Manifest、Python 側は `requirements-jupyter.txt`。画面（JupyterLab など）は別に入れる | `requirements-marimo.txt`（Python 3.12 の venv） |
| ファイル | `.onb`（XML。出力も本文に入る） | `.ipynb`（JSON。この教材は出力を消してコミット） | `.py`（ふつうの Python。差分が読める） |
| 版の管理 | OpenModelica の版に従う（この教材は 1.27.2） | Julia 1.13.2（`mise.lock`）、IJulia 1.34.5 ほか Manifest、Python 側は `==` | marimo 0.26.0 ほか `==` |
| このリポジトリの検査 | 静的な試験（core）と、omc の対話 API での値の照合（手元）。GUI は未実行 | 静的な試験（core）と、カーネルを起動した全セル実行（手元）。CI では未実行 | `marimo check` と全セル実行（CI の `marimo` ジョブ）。部品の操作は手元のブラウザ |
| 向く人 | GUI で Modelica を 1 つずつ試したい人 | Julia で数値計算を自分で書いて確かめたい人 | 章の図と数値を、動かして読みたい人 |

## 再現性と版の管理

3 つとも「同じノートを、別の機械で同じ結果に動かせるか」が問われます。違いは、何が固定されているかです。

OMNotebook は OpenModelica の版が決めます。この教材が確かめた版は 1.27.2 で、ノートに版の記録は入りません。別の版の omc が評価すれば、数字の下の桁が変わる可能性があります。

Jupyter（Julia）は Julia 本体を `mise.toml` と `mise.lock` で、IJulia と間接の依存を `Manifest.toml` で、Python 側を `requirements-jupyter.txt` で固定しました。固定していないのは、画面（Jupyter Notebook・JupyterLab）です。

marimo は `requirements-marimo.txt` が marimo 本体と間接の依存を `==` で固定します。ノートは `.py` なので、版の違いは Git の差分で読めます。

## どれを選ぶか

Modelica を動かすことが目的なら OMNotebook です。式を書いて Shift+Enter を押すと、omc の結果がそのセルの下に出ます。入れるものは OpenModelica だけで、Python も Julia も要りません。ただし GUI なので、手順をコマンドで再現したり CI に載せたりするのには向きません。

数値計算の中身を自分の手で書いて確かめたいなら Jupyter（Julia）です。Euler を 10 行で書き、刻みを変えて誤差の次数を数えるような使い方です。Modelica の式を Julia で書き直すので、Modelica の実行とは別の計算になります。Modelica と同じ答えが出るかは、記録と照合して確かめます。

章の図やスライダーを動かして読むなら marimo です。36 章に 1 本ずつあり、ソルバー・最適化・空調・熱の掘り下げ資料にも 42 本あります。

迷ったら、まず marimo で章を読み、手を動かしたくなったら OMNotebook か Jupyter（Julia）へ進む順を勧めます。Julia を使わない人が Jupyter（Julia）を入れる必要はありません。

## 同じ数字で確かめる

3 つとも RC（`C*der(v) = (V-v)/R`、R = C = V = 1、v(0) = 0）を 5 s 動かすと、t = 5 s の電圧は 1 に近い値になります。入れ物が違っても、実行する計算が同じなら数字は同じになり、計算が違えば差が出ます。この付録はその差を隠さずに並べます。

- 解析解 `1 - exp(-5)` は 3 つで同じ値です。
- 陽 Euler（刻み 0.02 s）は Julia のノートが出し、Python の記録（`data/basics/basics.csv`）と全点が一致します。誤差は 0.0037 V ほどです。
- omc 1.27.2 の結果は OMNotebook の `val(v, 5.0)` と記録（`data/modelica-results/RC.csv`）が一致します。解析解との最大誤差は 2.72e-6 V で、Euler（0.0037 V）の約 1400 分の 1 です。

Euler と omc は計算の方法が違うので、数字は一致しません。差が方法と刻みで決まることは、[05 章](../../chapters/05-numerics.md)の主題です。

## 数値例（この教材で実行したもの）

次の表の値は手元（2026-12-17、OpenModelica 1.27.2、Julia 1.13.2、IJulia 1.34.5）で計算・実行して得ました。区分は「実行した（手元）」で、CI では回していません。ただし omc の最大誤差の行は、2026-12-09 に omc が出した CSV（`data/modelica-results/`）を Julia のノートが読んで計算した値で、2026-12-17 に omc を動かして得た値ではありません。`val(…)` の 2 行だけが、2026-12-17 に omc へ送って得た値です。

| 値 | 数字 | 一致した相手 |
| --- | --- | --- |
| 解析解 `1 - exp(-5)` | 0.9932620530009145 | `basics.csv` の `rc_exact`（最後の行）と 1e-15 以内 |
| Julia の Euler、t = 5 s | 0.9935950031112052 | `basics.csv` の `rc_numeric`（251 点すべて） |
| omc の `val(v, 5.0)` | 0.9932620931645695 | `RC.csv` の最後の行 |
| `HeatCapacity` の Euler（0.002 s）の最大誤差 | 3.67883e-05 K | `data/numerics/spring_heat_max_error.csv` |
| `HeatCapacity` の omc の最大誤差（`HeatCapacity.csv` から計算） | 3.58e-4 K | [08 章](../../chapters/08-basic-models.md)の記録 |

実行は次のとおりです。Jupyter（Julia）は先に環境を作ります（手順は[Jupyter（Julia）のページ](jupyter.md)）。

```bash
.venv-jupyter/bin/python scripts/notebook_check.py jupyter   # src/Jupyter/*.ipynb の全セルを実行して照合
.venv-jupyter/bin/python scripts/notebook_check.py onb       # OMNotebook の入力セルを omc に送って照合（omc が PATH に要る）
```

## よくある誤り

- 誤り: Notebook の出力を、本文の数値の根拠にする。確認: 根拠は本文の記録と CI です。Notebook は同じ式の別の実行で、手元の 1 回です。
- 誤り: OMNotebook の GUI で動かしたと書く。確認: GUI のセルの評価は未実行です。確かめたのは同じセルの文を omc に送った結果で、この区別を[OMNotebook のページ](omnotebook.md)に書いています。
- 誤り: `.ipynb` に出力を残してコミットする。確認: 出力には実行した場所の絶対パスや時刻が入ることがあり、差分も大きくなります。この教材は出力を消し、静的な試験が確かめます。
- 誤り: 画面（JupyterLab・notebook）の版も固定されていると思う。確認: 固定したのは実行に要るものだけです。画面は読み手が自分で入れます。

## もっと深く

- [OMNotebook で RC と熱容量を動かす](omnotebook.md)
- [Jupyter（Julia）で RC と熱容量を解く](jupyter.md)
- [marimo のノートブック](marimo.md)

## 出典

- 確認日: 2026-12-17。
- [870] [OMNotebook with DrModelica and DrControl（OpenModelica User's Guide）](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/omnotebook.html)（確認日 2026-12-17。OMNotebook の説明。本文を取得）
- [873] [IJulia.jl の README](https://raw.githubusercontent.com/JuliaLang/IJulia.jl/master/README.md)（確認日 2026-12-17。IJulia の説明。本文を取得）
- 手元の実行は 2026-12-17 に `scripts/notebook_check.py` で行った。調査の経緯は [ブラウザで動かす入口と Notebook での学習の調査（S121）](../../../doc/research/browser-notebook-2026-12-16.md) と [doc/adr/0010-notebook-appendix.md](../../../doc/adr/0010-notebook-appendix.md)。
- 【未確認】GUI の OMNotebook でセルを評価したときの画面と結果。画面（JupyterLab・notebook）でノートを開く操作。
