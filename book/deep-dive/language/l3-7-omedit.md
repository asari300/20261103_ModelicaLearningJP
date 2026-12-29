# L3-7 OMEdit の使い方（手引き 1.27 を読む）

- 段: L3（実装・仕様・ツール別）
- 前提: [02 環境](../../chapters/02-environment.md)の OpenModelica の入れ方（`02-environment.md:102`）、[L1-4](l1-4-annotations.md)（`Placement`・`experiment`・`uses`）、[L1-5](l1-5-read-diagnostics.md)（診断の読み方）
- 読む時間: 約 35 分
- ここで分かること:
  - OMEdit で、クラスを作る・部品を置く・つなぐ・検査する・実行する・作図する手順の、手引きの記述
  - 図の操作とテキストの関係のうち、仕様が決める部分と、手引きに無い部分
  - 手引きの見出しにあるが、この教材が降りない欄の名前

## 先に断ること

OMEdit の画面をこの教材は動かしていません。このページは、OpenModelica 利用者の手引きの OMEdit の章（ページの題は v1.27.2 の表示）を、2026-12-29 に取得して読んだ記録です [1283]。画面の写しは作らず、手引きの図は写さず、リンクだけにします。手引きに書いてあることだけを書き、書いていないことは【未確認】とします。手元の omc は 1.28.0-dev.beta.2 で、この版の OMEdit が手引きと違うかも【未確認】です。入れ方は [02 章](../../chapters/02-environment.md)にあり、ここは使い方です。

## 画面の作り

手引きは OMEdit を Qt で作った GUI と書き、画面を 2 つの面で説明します。1 つは、ドッキングできる 4 つのブラウザ（Libraries・Documentation・Variables・Messages）です。もう 1 つは、4 つの perspective（Welcome・Modeling・Plotting・Debugging）です。Plotting は実行が成功すると自動で開き、Debugging は algorithmic debugger つきで実行したときに開きます。

クラスごとに Model Widget が 1 つあり、icon・diagram・text の 3 つの層を見せます。Libraries Browser でクラスを開くとき、`preferredView` の注記が無ければ、Options の Default View（Icon・Diagram・Modelica Text・Documentation）で開きます。`DocumentationClass = true` のクラスは `preferredView = "info"` とみなされます（L3-4）。

## 手順（手引きの順に）

| 手順 | 手引きの操作 | テキストとの関係 | 降りる先 |
| --- | --- | --- | --- |
| クラスを作る | File > New > New Modelica Class（ツールバー、Ctrl+N） | 手引きは、できる `.mo` の中身を書かない【未確認】 | なし |
| ファイルを開く | File > Open Model/Library File(s)（Ctrl+O）。MSL のようなシステムのライブラリは読み取り専用で、編集は勧めない | なし | なし |
| 部品を置く | Libraries Browser から、Diagram View か Icon View へドラッグする | 仕様は部品の置き場を `Placement` 注記で持つ（18.6.2）。手引きは書き込みを述べない【未確認】 | [L1-4](l1-4-annotations.md) |
| つなぐ | ツールバーの connect モードを入れ、コネクタの上でボタンを押し、相手のコネクタまで動かして離す | 仕様は `connect(…)` の方程式と、線の `Line` 注記（18.6.4）。手引きは書き込みを述べない【未確認】 | [06 設計](../../chapters/06-design.md) |
| パラメータを入れる | この章に、部品のパラメータを入れる手順は無い。実行後に Variables Browser で変えて再実行する | 手引きの `Evaluate all parameters` を入れると、変えるのに再コンパイルが要る | [L1-4](l1-4-annotations.md) |
| 検査する | Simulation > Check Model・Check All Models・Instantiate Model。誤りは Messages Browser に出る | 誤りの種類は 6 つ（構文・文法・翻訳・記号処理・実行・スクリプト） | [L1-5](l1-5-read-diagnostics.md) |
| 実行する | Simulation > Simulation Setup（開始・終了時刻、区間数か刻み、Method、Tolerance）から Simulate | 設定は、既定 → モデルの注記（`experiment`・`__OpenModelica_commandLineOptions`・`__OpenModelica_simulationFlags`）→ Setup の変更の順 | [L1-4](l1-4-annotations.md) |
| 結果を作図する | 成功すると Plotting へ。Variables Browser の変数のチェックで時間プロット | Output の Variable Filter は、変数名の全体一致の正規表現。`HideResult` は章に出てこない【未確認】 | [L1-4](l1-4-annotations.md) |
| ライブラリを読む | File > Load Library（`package.mo` を含む道）、Install Library、Tools > Options > Libraries（MODELICAPATH ほか） | 右クリックの「新しい版への変換」は、`uses` を読んで変換を出す | [L3-5](l3-5-library-conventions.md)・[07 MSL](../../chapters/07-msl.md) |

## 迷うところ

**図とテキスト。** 仕様は部品の置き場を `Placement` で、接続線を `connect` 文の `Line` 注記で持つと決めます [1212]。図の操作の結果はテキストに残るはずですが、手引きの章はどの操作がどの注記を書き換えるかを述べません【未確認】。この教材の `ModelicaLearningJP` は、`connect` を 12 個手で書き（`package.mo:70`〜`73` など）、`Placement` も `Line` も 0 個です。この状態の図が OMEdit でどう並ぶかは、確かめていません。

**実行の設定。** 手引きは実行を翻訳・コンパイル・実行の 3 段に分けます。Setup で変えた値は、保存しなければ OMEdit を閉じると消えます。次の起動でも使うなら、`Save translation flags inside model` と `Save simulation flags inside model` で注記に保存します。L1-4 のとおり、注記は実行の旗に化けて数値を動かします。

**結果の変数。** Variables Browser は全変数を並べますが、チェックが付くのは結果に保存した変数だけです。パラメータを変えて再実行すると、3 段のうち実行だけをやり直します。

**作図とライブラリ。** 作図は、時間プロットのほか、パラメトリック・配列・配列のパラメトリックと、読み取り専用の Diagram Window があり、図は png・svg・bmp に保存できます。ライブラリは、MSL を既定でシステムのライブラリとして読みます。`Load latest Modelica version on startup` を入れると、最新の MSL を依存つきで読みます。`uses` が要求する版と読み込まれる版は別で、07 章の数値例 2 の通知がそのずれを出します。

**誤り。** Messages Browser の 6 種のうち、どれが出たかを、L1-5 の読み方で見ます。

## 名前だけの欄

手引きには Debug メニューと、Simulate with Transformational Debugger・Algorithmic Debugger（診断の旗は [L3-2](l3-2-diag-flags.md)）、Data Reconciliation、SSP、アニメーション、状態機械（[L3-1](l3-1-state-machines.md)）の欄があります。この教材は降りません。

## 数値例（この教材で数えたもの）

手引きの取得した本文から、見出しと項目を数えました（記録は `data/language-tools/omedit_counts.csv`）。

| 数えたもの | 値 |
| --- | --- |
| ドッキングできるブラウザ・perspective | 4・4 |
| メニューの節・Simulation メニューの項目 | 9・9 |
| Messages Browser の誤りの種類 | 6 |
| 作図の種類（Time Plot・Plot Parametric・Array Plot・Array Parametric Plot・Diagram Window） | 5 |
| Options の節 | 23 |

```bash
.venv/bin/python -m unittest tests.test_language_tools
```

試験は記録とページの数字を照合します。OMEdit も omc も動かしません。数えた値は、手引きの取得時の本文のもので、手元の OMEdit の画面を数えたものではありません。

## よくある誤り

- 「手引きに、図を動かすと注記が書き換わると書いてある」: この章には書いてありません。仕様が決めるのは、注記の形です。
- 「Simulation Setup で変えた値は、次の起動でも残る」: 保存しなければ残りません。
- 「MSL を OMEdit でそのまま直してよい」: 手引きは勧めません。システムのライブラリは読み取り専用で、直すには設定を替えます。
- 「手引きの手順で、この教材の結果と同じ絵が出る」: 画面の操作は確かめていません。

## もっと深く

- 注記の働き: [L1-4](l1-4-annotations.md)。診断の読み方: [L1-5](l1-5-read-diagnostics.md)。文書の置き場: [L3-4](l3-4-documentation.md)
- ライブラリの版と変換: [L3-5](l3-5-library-conventions.md)
- 確かめる問い: [exercises/tools.md](exercises/tools.md)

## 出典

- 確認日: 2026-12-29。読むだけのページで、OMEdit・omc は動かしていない。
- [1283] [OpenModelica 利用者の手引き 1.27: OMEdit](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/omedit.html)（確認日 2026-12-29。本文を取得し、MainWindow・Perspectives・メニュー・Modeling a Model・Simulating a Model・2D Plotting・Re-simulating・Options の Libraries と Graphical Views と Simulation・Convert Libraries を読んだ。3D 可視化・Animation・Interactive Simulation・アイコンの作り方・状態機械・Data Reconciliation の本文は読んでいない）
- [1212] [Modelica Language Specification 3.6 の第 18 章 Annotations](https://specification.modelica.org/maint/3.6/annotations.html)（確認日 2026-12-29。18.6.2 の Component Instance と 18.6.4 の Connections を読んだ）
- 【未確認】手元の omc 1.28.0-dev の OMEdit が手引きと違うか。図の操作が書き換える注記の組。`HideResult` と OMEdit の関係。部品のパラメータを入れる画面の手順。画面は動かしていないので、手引きの記述が実際の画面と合うかも未確認。
