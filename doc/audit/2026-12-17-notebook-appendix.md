# 付録 A「Notebook で学ぶ」の監査 2026-12-17（S168）

監査: Sonnet 5.5 のワーカー / 日付 2026-12-17 / 対象 S162 が足した付録（`book/appendix/notebooks/` の 4 ページ、`src/Jupyter/` の `.ipynb` 2 本と `Project.toml`・`Manifest.toml`、`src/OMNotebook/rc_heat.onb`、`requirements-jupyter.txt`、`scripts/notebook_check.py`、`tests/test_notebook_appendix.py`、`doc/adr/0010-notebook-appendix.md`）。`main` dcf5bb5 から切った `feature/s168-notebook-appendix-audit` で、書き手とは別の立場から読み、直せるものは直した。位置の `path:line` は、直す前の `main` dcf5bb5 の行番号。

読んで論証しただけの指摘は、実行・ソースの読み・壊したコピーで確かめてから直した。区分は「実行した（手元）」「公式の記述（取得して読んだ）」「ソースの読み」「未実行」を分けて書く。

## 先頭に: 重い誤り 2 件

### 1. `rc_heat.onb` は、OMNotebook の読み込みの規則に合っていなかった（高）

- 位置: `src/OMNotebook/rc_heat.onb:3,14,56`（`<Notebook>` の直下に `GroupCell` が 3 つ）、`:21` ほか（入力セルが `InputCell`）。
- 公式のソース（OpenModelica v1.27.2 の `xmlparser.cpp`、[884]。本文を取得）: `parseNormal` は `Notebook` の**最初の子の `GroupCell` を外し、その子だけを辿る**（229〜241 行）。2 つ目以降の直下の `GroupCell` は辿らない。このノートは、題・著者・導入を 1 つ目の `GroupCell` に、RC の節と熱容量の節（入力セルがあるのは、ここ）を 2 つ目と 3 つ目の `GroupCell` に置いていたので、画面では**入力セルが 1 つも出ない**はずだった。同梱の DrModelica と DrControl の `.onb` は、数えられた 245 本すべてが直下に `GroupCell` を 1 つだけ持つ（実行した、手元の `dpkg -L` と grep）。
- 入力セルのタグは、いまの OMNotebook が保存する `GraphCell`（`style="Graph"`）が主流（DrModelica の 227 本のうち 192 本）。`InputCell` は読み込むときに `GraphCell` へ読み替えられる（`xmlparser.cpp:149-176`）ので、これ自体は読める。ページ（`omnotebook.md:44`）は `InputCell` を現在の形のように書いていた。
- 見逃した理由: S162 の試験は `Notebook` の根の名前と `InputCell` の数しか見ていない。画面なしの起動（15 秒）は、`<Foo>` だけの壊れたファイルでも同じ結果（実行した、手元。`omnotebook.md:50` の証拠にならない）。
- 再現: `tests/test_notebook_appendix.py` の `OmNotebookShape`（根の直下は `GroupCell` 1 つ。要素名がパーサの語彙に入る）。直す前のファイルでは失敗する（直下に `GroupCell` を足した壊したコピーで失敗を確認）。
- 直し: 全体を 1 つの `GroupCell` で包み、入力セルを `GraphCell` にした。ページに規則と出典 [884] を書いた。ただし、**画面でどう見えるかは、まだ見ていない**（ソースの読みと形の照合まで）。

### 2. 「`JUPYTER` を決めずに入れると IJulia が Conda を入れる」は誤りだった（高）

- 位置: `book/appendix/notebooks/jupyter.md:16`、`:84`、`:107`（【未確認】の欄）、`doc/adr/0010-notebook-appendix.md:24`。
- 公式の記述（[873]。本文を取得）: Conda.jl で Jupyter を入れるのは、`IJulia.notebook()` を呼んで、聞かれたときに許したとき。`Pkg.add` の途中では入れない。
- ソースの読み（IJulia v1.34.5 の `deps/build.jl`、[885]。本文を取得し、手元の depot の同じファイルと一致を確認）: build は kernelspec を入れ、`JUPYTER` が無ければ Linux では `jupyter` を PATH から探し、無ければ警告だけを出す。Conda は「必要になったら入れる」だけで、build では入れない。
- 実行した（手元）: `JUPYTER` を決めず、PATH にも `jupyter` が無い状態で、depot を写して `prefs/IJulia` を消し、`Pkg.build("IJulia")` を回した。警告 `JUPYTER=jupyter not found in PATH` が出て、kernelspec は入り、depot は 186 MB のまま増えなかった（29 秒）。
- 直し: 条件を `IJulia.notebook()` に直し、`JUPYTER` を決める理由を「あとで `notebook()` を呼んでも Conda に流れないための備え」に直した。ページ・ADR・【未確認】の欄。

## 手順をなぞった結果（実行した、手元。一時の環境は `/var/tmp` に作り、終わって消した）

付録に書かれた 4 行を、空の `.venv-jupyter` と空の `JULIA_DEPOT_PATH` から、書いてあるとおりに回した（`JULIA_NUM_PRECOMPILE_TASKS=1`、`JUPYTER_DATA_DIR` だけ環境の外に書かないよう一時の場所にした）。

| 手順 | 結果 |
| --- | --- |
| `uv venv -p 3.12 .venv-jupyter` と `uv pip install -r requirements-jupyter.txt` | 17 パッケージ、約 0.4 秒（キャッシュ済み）、13 MB。`uv pip check` は互換 |
| `Pkg.instantiate`（空の depot） | **5 分 22 秒**（322 秒。ページは 4 分 20 秒、ADR は「5 分に収まる」）、depot 186 MB（ページは 185 MB）。General レジストリの取得を含む。IJulia の build が kernelspec `julia-1.13` を `JUPYTER_DATA_DIR` に入れた |
| `notebook_check.py jupyter` | `rc_euler` 18/18（4.4 秒）、`heat_capacity` 7/7（5.5 秒）（ページは約 3 秒） |
| `notebook_check.py onb`（omc 1.27.2） | 4/4、model・simulate も一致、約 4 秒 |
| 画面の道: `uv pip install notebook` → `jupyter notebook src/Jupyter` | 解決は 90 パッケージ（73 を追加、`notebook` 7.7.0）。`.venv-jupyter` は 13 MB から 203 MB。サーバーの API で、ノートの一覧、カーネル「Julia 1.13」の一覧、セッションの起動が通り、**カーネルの作業ディレクトリは `src/Jupyter`**（ページは「未確認」だった）。ブラウザは使っていない |
| IJulia が入れた kernelspec で全セルを実行（nbclient、作業ディレクトリ `src/Jupyter`） | 18 行の `CHECK` が出た。作業ディレクトリが `src/Jupyter` でないとノートの最初のセルの `@assert` で止まる（ページの記述どおり） |

つまずいた所（付録の書き方）: (a) 1 行目の `mise install` は `mise.toml` の**全ツール**（Rust・Zig・Go・Erlang・Elixir・Gleam・Node ほか）を入れる。コメントは「Julia 1.13.2」だけ。(b) `uv` が前提だが、手順は入れ方を書いていない。(c) どのディレクトリで回すか書いていない。(d) kernelspec が環境の外（ホームの `.local/share/jupyter/kernels`）に書かれることを書いていない。

## 指摘（重さ順）

| # | 重さ | 場所 | 内容と証拠 | 扱い |
| --- | --- | --- | --- | --- |
| 1 | 高 | `rc_heat.onb:3,14,56`、`omnotebook.md:44` | 上の 1。直下の `GroupCell` が 3 つで、入力セルがあるはずの 2・3 つ目は読まれない。入力セルは古い `InputCell` | 直した。試験で再現 |
| 2 | 高 | `jupyter.md:16,84,107`、ADR:24 | 上の 2。Conda の道の条件が誤り | 直した（ページ・ADR）。手元で再現 |
| 3 | 中 | `jupyter.md:80` | 本文に壊れた行（`...（5 分 41 秒）、=>- 手元の測定: ...` が 1 行に 2 回）が残っていた。出典の節と重複 | 消した |
| 4 | 中 | `src/Jupyter/rc_euler.ipynb:12` | 1 つ目のノートの案内のリンクが `jupyter-julia.md`（存在しない）。読み手がノートから押すと切れる。`check_docs` は `.ipynb` を見ない | 直した（`jupyter.md`）。試験 `NotebookText` |
| 5 | 中 | `omnotebook.md:26` | 「DrModelica と DrControl の `.onb` は、このパッケージの一覧にありません。どの配布が含むかは【未確認】」。実際は apt の `openmodelica` が `omnotebook`・`drmodelica`（227 本）・`drcontrol`（19 本）に依存する（実行した、手元の `apt-cache depends` と `dpkg -L`）。読み手が「付いていない」と誤読する | 直した。【未確認】は Windows・macOS に絞った。入口の表の「apt の `omnotebook`」も直した |
| 6 | 中 | `index.md:16,45`、`marimo.md:20-26,71`、ADR:7 | marimo の本数が 49 本（掘り下げ 13 本）のまま。S166・S167 で 62 本（掘り下げ 26 本）になった。ソルバー 12・最適化 14 | 直した。試験 `test_marimo_counts_are_the_real_ones`（数が変わると落ちる） |
| 7 | 中 | `jupyter.md:38`（コマンド）、`:31`（「すでに入っています」） | 上の「つまずいた所」(a)〜(c) | `mise install julia uv` に直し、リポジトリの直下・`mise activate` か `mise exec --` を書いた |
| 8 | 中 | `jupyter.md:74,79`、ADR:17 | `Pkg.instantiate` は 4 分 20 秒で「5 分に収まる」。再測定は 5 分 22 秒。CI の判断材料（条件は 5 分以内）が、測るたびに変わる値だった | 両方を書き、「測るたびに変わる」とした（ADR は事実の訂正だけ。CI の判断は変えない） |
| 9 | 中 | `marimo.md:48` | 「05 章のノートは RC を実行して、CI の記録（2.72e-6 V）と照合します」。実際は、ボタンを押すと最大誤差を記録の隣に並べ、基準 1e-4 V 以内かを判定するだけ（`src/marimo/ch05_euler_stability.py:195-236`）。記録の値との一致は見ない。「付録 A の他の 2 つと同じ数字」も、OMNotebook の表は `val(v, 5.0)` で、2.72e-6 は出さない | 直した |
| 10 | 中 | `index.md:61-69` | 表の見出しが「手元で実行して得ました」。omc の最大誤差の 2 行（2.72e-6、3.58e-4）は、2026-12-09 の omc の CSV から Julia が計算した値で、2026-12-17 に omc を動かした値ではない | 区分を書き分けた（omc へ送って得たのは `val(…)` の 2 行だけ） |
| 11 | 中 | `omnotebook.md:50` | 「`rc_heat.onb` を渡すと 15 秒間止まらずに動いた」を読み込みの根拠に近い書き方。壊れたファイルでも同じ結果（実行した、手元） | 証拠にならないと書き、形の確認は [884] と試験に置いた |
| 12 | 中 | `tests/test_notebook_appendix.py` | 壊したコピーで確かめた 16 件のうち、ページとノートの数字・リンク、marimo の本数、版、区分の文、`.onb` の構造の変更で試験が落ちなかった（下の表） | 試験 10 件を足し、穴を塞いだ |
| 13 | 低 | `omnotebook.md:20` | 「保守の状況」が「ビルドの変更を含む可能性がある」で止まる。1 年のコミットを数えると 99 件（取得の上限は 100）で、`[OMNotebook]` と題する機能・修正（拡大縮小、セルのコピーと貼り付け、http リンク）が 2026-10 にある（実行した、API）。単独のリポジトリの「最後の更新」は `pushed_at`（push）。`updated_at` は 2023-01-28 | 直した。出典 [872] を過去 1 年の取得に差し替え |
| 14 | 低 | `omnotebook.md:40`、`rc_heat.onb:49` | 「`plot(v)`（グラフ。GUI の窓が要る）」「OMPlot の窓が開きます」。同梱の DrModelica の `.onb` は、グラフをセルの中の `OMCPlot` に持つ。窓かセルの中かは、画面を見ていないので言えない | 「GUI が要る」「（画面では見ていません）」に弱めた |
| 15 | 低 | ページ 3 つ、`.ipynb` 2 本（地の文と出力の文字） | S158 の決まり「厳密解との差は最大誤差」に反して「最大差」が 7 か所（ページ）と 10 か所（ノート）。S158 はソルバーの資料を直し、付録は S162 が書いたので漏れていた | 直した（CSV の列名 `max_error_*` と `CHECK` の名前は変えない） |
| 16 | 低 | `index.md:22` | Jupyter（Julia）の列が「Modelica は動かさない」。このノートの話だが、Jupyter 一般の制約に読める。比較の公平さ | 「このノートは Modelica を動かさない（OMJulia などは入れていない）」に直した |
| 17 | 低 | `jupyter.md:18` | 「画面で開いたときの作業ディレクトリは未確認」。サーバーの API で確かめられる | 確かめて書いた（実行した、手元。ブラウザは未実行） |
| 18 | 低 | `jupyter.md:68` | 「1 本あたり約 3 秒」。再実行は 4.4 秒と 5.5 秒 | 範囲に直した |
| 19 | 低 | `jupyter.md:16` | kernelspec が環境の外（ホームの `.local/share/jupyter/kernels/julia-1.13`）に書かれることを書いていない。公開リポジトリの利用者が、片付けの対象を知らない | 書いた |
| 20 | 低 | `scripts/notebook_check.py:160` | omc の返答を待つ `recv_string` に時間切れが無い。omc が返さないと無限に待つ | `RCVTIMEO` を 180 秒に |
| 21 | 低 | `tests/test_notebook_appendix.py:47` | ページの字数の範囲が 2000〜4500（ADR の決定は 2500〜4000） | 2500〜4000 にそろえた（4 ページとも内。omnotebook が 3914 で上限に近い） |
| 22 | 残 | `site/src/layouts/Base.astro:19`（ナビ） | サイトのナビに「付録」が無い（「掘り下げ」はある）。入口へは目次（`book/index.md`）からだけ行ける。試験もそれを守っている | 直さず（`site/` はリンクの誤りの修正に限る。判断待ち） |
| 23 | 残 | `marimo.md:52` | `marimo export html-wasm` の記述は、S121 の調査にあるが番号つきの出典が無い（公式のガイド `https://docs.marimo.io/guides/wasm/` は 200 で、「Export to WASM HTML」「Pyodide」を含むことを確認した） | 直さず（出典を足すと件数の表が動く。本文の主張は変わらない） |
| 24 | 残 | ノートのコードセル | 全セルの実行を回すのは手元だけ（CI に無い）。コードの計算を壊す変更（例: Euler の式を 2 倍の刻みにする）は、core の試験では落ちない（壊したコピーで確認）。ノートの Markdown の数字の照合は 8 個だけ | 直さず。`jupyter` ジョブを足すかは所有者の判断（ADR-0010 の決定 7。既定: 足さない） |
| 25 | 残 | GUI の OMNotebook、ブラウザの JupyterLab | 画面でのセルの評価、直した `.onb` の見え方、ブラウザでノートを開く操作は未実行 | 直さず（画面の環境がない。判断待ち） |
| 26 | 残 | `omnotebook.md:44`（Windows・macOS） | DrModelica・DrControl が Windows・macOS の配布に入るかは未確認 | 直さず（【未確認】に絞って残した） |

重大度: 高 2、中 10、低 9、残 5（合計 26。直した 21、残した 5）。

## 壊したコピーで確かめた、試験の穴

`tests/test_notebook_appendix.py`、`scripts/notebook_check.py`、ページ、ノート、記録の一式を一時のディレクトリに写し、1 か所ずつ壊して、直す前の試験が落ちるかを見た（実行した、手元）。直したあとの試験では、同じ壊し方のうち下の表の「直す前」が通ったものがすべて落ちる。

| 壊し方 | 直す前 | 直した後 |
| --- | --- | --- |
| ノートの Markdown の数字（0.0037 V → 0.0099 V） | 通った（穴） | 落ちる |
| ページの数字（`omnotebook.md` の `val` の値） | 通った（穴） | 落ちる（長い数は記録の値と照合） |
| ページの短い数字（`jupyter.md` の `1.031`） | 通った（穴） | 落ちる |
| `index.md` の「誤差は 0.0037 V ほど」だけを 0.0099 に | 通った | 通る（同じ文字が別の所にもあるため。残す） |
| ノートの Markdown の切れたリンク | 通った（穴） | 落ちる |
| marimo の本数（36 → 40、13 本 → 26 本の食い違い） | 通った（穴） | 落ちる |
| ページの版（Julia 1.13.2 → 1.12.0）、Manifest の項数 | 通った（穴） | 落ちる |
| 「GUI でセルを評価することは、していません」を「評価しました」に | 通った（穴） | 落ちる |
| `.ipynb` の絶対パス（`/Users/…`） | 通った（穴。`/home/` しか見なかった） | 落ちる |
| コードのブロックの存在しないファイル名 | 通った（穴） | 落ちる |
| `.onb` の直下に `GroupCell` を足す、`InputCell` に戻す | 通った（穴） | 落ちる |
| コードセルの Euler の式を壊す | 通った | 通る（実行でしか見えない。残 24） |
| 出力を足す、`val(v, 5.0)` を変える、出典の URL を変える | 落ちた | 落ちる |

## 数字の照合

- `scripts/notebook_check.py` が照合するもの: ノートの `CHECK` 25 項目と、`.onb` の 4 つの値。ノートの Markdown のセルとページの地の文は照合の外だった。これを目で全部読み、実行結果と突き合わせた。ノートの解説文（`rc-07`「刻みを半分にすると誤差も約半分」、`hc-05`「5 分の 1」、`hc-07`「差は丸め誤差」、`rc-09`「3 桁小さい」、`hc-09`「約 9.7 倍」）はすべて実行結果と一致した（S167 のような食い違いは無い）。ページの表の数字は、`data/` の CSV と章の本文に一致した（0.9935950031112052、0.9932620530009145、0.9932620931645695、293.1253162227942、3.67883e-5、3.58e-4、2.72e-6、9.7 倍、約 1400 分の 1）。
- 実行結果の食い違いは 0 件。誤りは数字ではなく、手順・区分・構造・最新の事実にあった。

## 出典 [870]〜[883] の確認（実行した、手元。既定の `curl -sL`、GET、1 件 1 回）

- 応答: 14 件すべて 200。403 は 0 件。
- 該当の記述: [870]（Shift+Enter、XML だけで保存し Mathematica と非互換、`share/omnotebook/drcontrol`、Ptplot、v2.0.0-dev）、[871]（`archived: true`、`pushed_at: 2019-03-20`）、[872]（2026-12-10）、[873]（kernelspec、Conda は `notebook()` で）、[874]（v1.34.5、2026-12-03）、[875]（`JUPYTER_DATA_DIR`、`ENV["JUPYTER"]`、`--project=@.`）、[876]（`execution_count`、4.5 の `id`）、[878]（`kernel.json`、`argv`、`JUPYTER_PATH`）、[879]（Manifest は絶対の記録）、[880]（`instantiate`）、[881]（MIT、`archived: false`）、[882]（reactive、pure Python、Git）、[883]（`omc --interactive=zmq`、ZeroMQ）は、本文に該当の記述があった。[877] は目次・見出しの確認と記載された「一部」のまま（今回、`resources` の `path` が実行するフォルダを指す記述を読んだ）。
- 公式でないホストを公式として引いているものは無い（`ijulia.org` は IJulia の README が案内する文書、他は openmodelica.org・GitHub の API と raw・各プロジェクトの文書）。
- 食い違い: [873] は、ページが「JUPYTER を決めないと Conda に入る」の根拠にしていたが、実際は `notebook()` の話（指摘 2）。[871] の「最後の更新」は `pushed_at`（指摘 13）。
- 足した出典: [884]（`xmlparser.cpp`、v1.27.2）、[885]（IJulia `deps/build.jl`、v1.34.5）。[872] は過去 1 年の取得に差し替えた。`book/references.md` の件数は本文 326 → 328、合計 572 → 574。

## 先頭に出した「ページとして」の確認

- 字数（地の文、`inventory.py` 相当）: index 2749、omnotebook 3914、jupyter 3874、marimo 2606（すべて 2500〜4000）。
- 導線: `README.md`・`book/index.md`・サイトの目次から入口へ、入口から 3 ページへ、各ページから掘り下げ資料・章へ。切れ 0。サイトのナビには無い（残 22）。
- 用語（S158）: 「刻み幅」「硬い」「ステップ」「Jacobian」は付録に無い。「最大差」を直した（指摘 15）。
- 初学者向け: 各ページに前提と読む時間が書いてある。`.ipynb`・kernelspec・IJulia の説明があるが、「Manifest」「depot」は初出の説明が薄い（直さず。ページの「このリポジトリの構成」の表に役割がある）。
- `.ipynb` に出力・実パス・ホスト名・カーネルの絶対パスは無い（`outputs` は空、`execution_count` は null、`/home/` などは無い）。
- `requirements-jupyter.txt`: 17 個すべて `==`。空の venv に入る（`uv pip check` は互換）。`notebook` を足すと 90 パッケージで解決する（今も解決できる）。ハッシュは求めない。

## 判断待ち（既定つき）

- ナビに「付録」を足すか（既定: 足さない。目次から行ける。`site/` は触らなかった）。
- 直した `.onb` を、手元の画面で人が開いて確かめるか（既定: 未実行のまま）。
- `jupyter` ジョブを CI に足すか（ADR-0010 の決定 7。再測定が 5 分 22 秒だった。既定: 足さない。S169 が `.github/workflows/ci.yml` を触るので、並行して変えなかった）。
