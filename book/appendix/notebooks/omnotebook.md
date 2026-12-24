# 付録 A-1 OMNotebook で RC と熱容量を動かす

- 前提: [付録 A の入口](index.md)と、[05 章](../../chapters/05-numerics.md)の RC、[08 章](../../chapters/08-basic-models.md)の熱容量
- 読む時間: 約 25 分
- ここで分かること:
  - OMNotebook とは何か、保守の状況と、`.onb` の形
  - この教材の `rc_heat.onb` で、何を実行した（GUI は未実行）か
  - 同じセルの文を omc に送って、記録と照合する方法

## OMNotebook とは

OMNotebook は OpenModelica に同梱されている電子ノートです。OpenModelica の User's Guide は、ノートを「セルの木」だと説明します。セルにはテキスト・入力・LaTeX・グループがあり、入力セルは構文の色づけと評価ができます。入力セルでシフトキーを押しながらエンターキー（Shift+Enter）を押すと、セルの文字が omc に送られ、結果がセルの下に出ます [870]。

Mathematica のノートに似た作りですが、互換ではありません。ガイドは、OMNotebook が保存できるのは XML 形式だけで、保存したファイルは Mathematica と互換でないと書きます。ファイルの拡張子は `.onb` です [870]。

OMNotebook の上に作られた教材が 2 つあります。Modelica を教える DrModelica と、制御を教える DrControl です。どちらも本文・式・実行を同じ文書に置く文芸的プログラミングの形を取ります [870]。この付録の `.onb` は、その形に倣って RC と熱容量を動かす小さなノートです。

## 保守の状況

OMNotebook の単独のリポジトリ（`OpenModelica/OMNotebook`）は、最後の push が 2019-03-20 で、アーカイブされています [871]。いまのソースは OpenModelica の本体のリポジトリの `OMNotebook/` にあり、2025-12-17 から 2026-12-17 の 1 年に、そのディレクトリに触れるコミットが 99 件あります（最新は 2026-12-10。取得の上限は 100 件）[872]。多くはビルドや依存の整理ですが、題に `[OMNotebook]` を持つものに、拡大縮小、セルのコピーと貼り付けの修正、http・https リンクの対応（いずれも 2026-10）があります [872]。単独のリポジトリは止まり、本体の中で続いている、というのが確かめた範囲です。

ガイドのこの章は v2.0.0-dev の表記で、プロットを Ptplot で描くなど、古い記述が残る可能性があります [870]。1.27.2 のソースでは、グラフのセルは Qt の OMPlot の `PlotWindow` を使います [925]。見え方は GUI 未実行で【未確認】です。

## 入れ方

Linux（Debian・Ubuntu 系）では、apt の `openmodelica` が `omnotebook`・`drmodelica`・`drcontrol` に依存し、2026-12-17 の手元はどれも 1.27.2-1 でした（`apt-cache depends` と `dpkg -s` で確認）。`omnotebook` の中身は 22 ファイルで、実行ファイル `/usr/bin/OMNotebook`、ヘルプの `OMNotebookHelp.onb`、`commands.xml`、`stylesheet.xml` などです。DrModelica の `.onb`（227 本）と DrControl の `.onb`（19 本）は、別の `drmodelica`・`drcontrol` パッケージが `/usr/share/omnotebook/` に置きます（手元で `dpkg -L`）。ガイドは DrControl が `share/omnotebook/drcontrol` にあると書きます [870]。Windows と macOS の配布に何が入るかは【未確認】です。

入れるのに管理者権限（sudo）が要る操作は、この付録では実行していません。手元はすでに OpenModelica が入っていました。入れ方は [02 実行環境](../../chapters/02-environment.md) の OpenModelica の項にあります。

インストールを避けたいときは、OpenModelica Playground のサイドバーに OMNotebook のクライアントがあります。調査（S121）では、DrModelica が開くところまで確かめました。セルの評価は試していません。

## この教材のノート `rc_heat.onb`

`src/OMNotebook/rc_heat.onb` は、RC と熱容量を動かす 2 つの節で、入力セルが 10 個あります。

1. `model RC ... end RC;`（モデルの読み込み。応答は `{RC}`）
2. `simulate(RC)`（5 s の実行）
3. `val(v, 5.0)`（5 s の電圧を読む）
4. `1 - exp(-5.0)`（解析解）
5. `plot(v)`（グラフ。GUI が要る）

熱容量の節も同じ並びで、`val(T, 600.0)` と解析解 `293.15 - 10*exp(-6.0)` を置きました。モデルの文は `src/Modelica/ModelicaLearningJP/package.mo` の `model` と同じで、一致を core の試験が見ます。

`.onb` の形は XML です。先頭が `<!DOCTYPE OMNotebook>`、次が `<Notebook>` で、その直下には `GroupCell` を **1 つだけ**置きます。OMNotebook は読み込むとき、この最初の `GroupCell` を外して中身だけを読むので、直下に 2 つ目の `GroupCell` を置くとそちらは読まれないはずです（ソースの読みで、画面では未確認）[884]。同梱の DrModelica と DrControl の `.onb` のうち数えられた 245 本（ファイル名に空白がある 2 本は数えていない）は、すべて直下が 1 つです（手元で数えた）。その中に `GroupCell` が入れ子になり、`TextCell` は `style` 属性（Title・Section・Text など）と HTML の本文を、入力セルは `Input` と `Output` を持ちます。入力セルのタグは、いまの OMNotebook が保存する `GraphCell`（`style="Graph"`）です。古い `InputCell` は、読み込むときに `GraphCell` へ読み替えられます [884]。この教材は `Output` を空でコミットします。評価した結果が入ると、差分に実行の跡が混ざるからです。

## 何を実行したか（区分）

GUI の OMNotebook でセルを評価することは、していません。確かめたのは次の 3 つです。

- GUI の起動と読み込み: 画面を出さない設定（`QT_QPA_PLATFORM=offscreen`）で、`OMNotebook` に `rc_heat.onb` の絶対パスを渡すと 15 秒間止まらずに動きました（15 秒で自分から止めた）。相対パスでは「File not found」になりました。ただし、中身が `<Foo>` だけの壊れたファイルを渡しても同じ 15 秒の生存になるので、これは読み込みの成功の証拠にはなりません。形の正しさは、パーサのソース [884] と同梱の `.onb` との照合（core の試験）で確かめています。画面でどう見えるかは未確認です。
- 入力セルの文の評価: omc を `--interactive=zmq` で起動し、入力セルの文を上から順に送りました。OMPython はこの経路を使います [883]。OMNotebook は ZeroMQ を使わず、omc を同じプロセスに組み込んで `omc_Main_handleCommand` を呼びます [924]。`plot` のセルは窓が要るので送っていません。
- 数字の照合: 返ってきた値を記録と比べました。

これは「同じ式の文を omc が評価した」であって、「OMNotebook のセルが動いた」ではありません。この 2 つを混ぜないでください。

## 数値例（この教材で実行したもの）

手元（2026-12-17、OpenModelica 1.27.2）で `scripts/notebook_check.py onb` を実行しました。区分は「実行した（手元、omc の対話 API）」です。

| セルの文 | 返った値 | 照合した相手 |
| --- | --- | --- |
| `val(v, 5.0)` | 0.9932620931645695 | `data/modelica-results/RC.csv` の最後の行（差 1e-12 以内） |
| `1 - exp(-5.0)` | 0.9932620530009145 | `data/basics/basics.csv` の `rc_exact` |
| `val(T, 600.0)` | 293.1253162227942 | `data/modelica-results/HeatCapacity.csv` の最後の行 |
| `293.15 - 10*exp(-6.0)` | 293.1252124782333 | Python の計算 |

4 つとも一致しました。`model` の 2 セルは `{RC}`・`{HeatCapacity}`、`simulate` の 2 セルは成功の記録（`The simulation finished successfully`）を確かめています。

```bash
.venv-jupyter/bin/python scripts/notebook_check.py onb
```

## よくある誤り

- 誤り: `Shift+Enter` を押さずにセルを実行したつもりになる。確認: セルの下に結果の行が出ているかを見ます。
- 誤り: モデルのセルより前に `simulate(RC)` を評価する。確認: 先に `model RC` のセルを評価して `{RC}` が返ることを見ます。
- 誤り: GUI のグラフを数値の根拠にする。確認: グラフは形を見るもので、数値は `val` で読みます。
- 誤り: `.onb` を Mathematica で開けると思う。確認: ガイドは互換でないと書きます [870]。

## もっと深く

- [Jupyter（Julia）で RC と熱容量を解く](jupyter.md)（同じ式を Julia で書く）
- [05 章](../../chapters/05-numerics.md) と [08 章](../../chapters/08-basic-models.md)（式と記録）
- [入口: ブラウザで最初のモデルを動かす](../../start/browser.md)（Playground で `RC` を動かす）

## 出典

- 確認日: 2026-12-17。
- [870] [OMNotebook with DrModelica and DrControl（OpenModelica User's Guide）](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/omnotebook.html)（確認日 2026-12-17。セルの種類、Shift+Enter、`.onb`、Mathematica と非互換。本文を取得）
- [871] [GitHub API: OpenModelica/OMNotebook](https://api.github.com/repos/OpenModelica/OMNotebook)（確認日 2026-12-17。`archived: true`、`pushed_at: 2019-03-20`。本文を取得）
- [872] [GitHub API: OpenModelica の OMNotebook ディレクトリのコミット（過去 1 年）](https://api.github.com/repos/OpenModelica/OpenModelica/commits?path=OMNotebook&since=2025-12-17T00:00:00Z&per_page=100)（確認日 2026-12-17。99 件、最新は 2026-12-10。題の `[OMNotebook]` の例は 2026-10。本文を取得）
- [884] [OpenModelica v1.27.2 の `xmlparser.cpp`（OMNotebook の `.onb` を読むソース）](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMNotebook/OMNotebook/OMNotebookGUI/xmlparser.cpp)（確認日 2026-12-17。最初の `GroupCell` を外す、`InputCell` を `GraphCell` に読み替える。本文を取得）
- [924] [OpenModelica v1.27.2 の `omcinteractiveenvironment.cpp`（OMNotebook が omc を呼ぶソース）](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMNotebook/OMNotebook/OMNotebookGUI/omcinteractiveenvironment.cpp)（確認日 2026-12-23。`omc_Main_init`（89 行）で omc を組み込み、`omc_Main_handleCommand`（158 行）で文を評価し、続けて `getErrorString()`（165 行）を呼ぶ。起動時に `setCommandLineOptions("+d=initialization")` を送る（94 行）。ZeroMQ・CORBA は出てこない。本文を取得）
- [925] [OpenModelica v1.27.2 の `graphcell.cpp`（OMNotebook のグラフのセル）](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMNotebook/OMNotebook/OMNotebookGUI/graphcell.cpp)（確認日 2026-12-23。`OMPlot.h` を読み込み（61 行）、`PlotWindow` を作り（846 行）、`plotCB` に `GraphCell::PlotCallbackFunction` を渡す（1589 行）。本文を取得）
- [883] [OMPython（OpenModelica User's Guide）](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/ompython.html)（確認日 2026-12-17。`omc --interactive=zmq`、ZeroMQ。本文を取得）
- 手元の観測: `dpkg -L omnotebook`（22 ファイル）、`dpkg -L drmodelica drcontrol`（`.onb` 227 本と 19 本）、`apt-cache depends openmodelica`、`omc --help`、`scripts/notebook_check.py onb`。
- 【未確認】GUI の OMNotebook でのセルの評価とプロット。Windows・macOS の配布に含まれるもの。OMNotebook の評価結果が OMPython の経路と一致するか（ソースでは別の経路）。
