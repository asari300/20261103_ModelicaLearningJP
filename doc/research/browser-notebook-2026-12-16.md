# ブラウザで動かす入口と Notebook での学習の調査と設計案（S121）

所有者の指示（2026-12-16）「最初期の導入ではソフトをインストールするのが大変だろうから、ブラウザ版で試せるような教材にしたい。Astro のアイランドアーキテクチャに埋め込んでもいい」「Notebook 形式での学習も Appendix か発展系かどこかでほしい。OMNotebook、marimo、Jupyter（Julia）など」に応えるための調査と設計案。確認日はすべて 2026-12-16。事実ごとの出典は `[n]` で、台帳は [sources-browser-notebook-2026-12-16.json](sources-browser-notebook-2026-12-16.json)（取得状態つき）。確かめられなかったことは【未確認】、記憶だけのことは【未確認（記憶）】。

結果の区分は教材の約束どおりに分ける。「実行した（手元、公開サイトを Chromium で操作）」「実行した（手元、Node で WASM を動かした）」「実行した（手元、公式の CLI）」「未実行」。製品の優劣は言わない。

## 要約

1. Rumoca のブラウザ版は、Rust 製コンパイラ全体を WASM にして動かす Web アプリ（Apache-2.0、最新 v0.11.1、2026-12-09）。WASM は npm パッケージ `@cognipilot/rumoca` として配布され、自分のサイトに同梱できる（核の WASM は 54.8 MB、gzip で約 15 MB）。URL でモデルを渡す仕組みは見つからない [1][4]。
2. OpenModelica Playground は、OpenModelica のコンパイラ（omc）を WASM にして、omc・OMEdit・OMNotebook・シミュレータなどのクライアントを全部ブラウザの中で動かす。サーバは静的ファイルだけを返す。ただし中身は 1.28 の開発ビルド（Rust 版、`v1.28.0-dev.beta.1.25+g240fd7004f.rust`）で、本編が根拠にする 1.27.2 とは別の実装 [11][14]。
3. 2 サイトとも、教材の最小モデル（RC・Decay など）をブラウザで実行できた。OpenModelica 側は 7 モデルすべて（MSL を使う 2 つを含む）。Rumoca 側は、エディタでの「方程式 1 本・未知数 1 個で balanced」の確認と、ユーザーガイドの実行ブロックでの Decay・RC の実行まで。エディタの Create Scenario からの実行は 80 秒待っても進まなかった（原因不明）。
4. 2 サイトとも `X-Frame-Options` も `frame-ancestors` も付けておらず、別オリジンの親ページの iframe の中で動いた。ただし親が cross-origin isolated でないので、OpenModelica 側は実行の取り消しなどが使えない。
5. OpenModelica のシミュレータは `?config=` で例の一覧を差し替えられる。`data:` URL に教材の `.mo` を入れて渡すと、そのモデルが読み込まれて動いた。公開サイトに置いた JSON を渡せるかは【未確認】（手元の loopback の確認は、ブラウザの制限で失敗した）。
6. 推奨は案 (b)「OpenModelica Playground を、クリックで読み込む iframe として Astro の薄い Web Component に埋め込み、常に外部リンクと手順を併記する」。Rumoca は 27 章でリンクにとどめ、自サイトへの同梱（案 c）は所有者の判断を待つ。
7. Notebook は、marimo（36 章分が既にある。「読む・触る」担当）を重複させず、付録 A「Notebook で学ぶ」に OMNotebook（ブラウザ版あり）・Jupyter + Julia・Jupyter + Python の 3 本だけ足す案を推奨する。
8. 新しい依存（Julia のパッケージ、Jupyter、Pyodide、npm の WASM など）は入れていない。一覧は「所有者の判断待ち」に書いた。
9. 公開サイトの記述や版は動いている（`1.28/` は毎日更新）。リンクと版は `v1.28.0-dev.beta.1/` のように固定したほうがよい。

## A. ブラウザで Modelica を動かす手段

### A1. Rumoca のブラウザ版

| 項目 | 調べたこと | 出典・取得状態 |
| --- | --- | --- |
| 何で動くか | 「Rumoca WASM + Monaco Editor」。コンパイラ全体を WASM にして Web Worker で動かし、エディタは Monaco。DAE への変換、シミュレーション、コード生成、パッケージ書庫の読み込みができる。サーバへ送らない（開いた間のネットワーク要求は `cognipilot.github.io` だけだった。218〜397 件） | [1] 本文を読んだ、[6] 本文を読んだ、手元で観測 |
| ソース | 公式リポジトリ `CogniPilot/rumoca`。Playground の静的アプリは `packages/playground`（`private`、`Apache-2.0` と宣言）、WASM の束縛は `crates/rumoca-bind-wasm`、npm の組み立ては `packages/rumoca` | [2][10] 一部（ディレクトリの一覧と package.json を読んだ） |
| 版 | v0.11.1（2026-12-09）。画面の出力欄にも `Rumoca v0.11.1 - Modelica Compiler` と出た。npm も 0.11.1。CI の `rumoca` ジョブが固定する v0.10.4 より新しい（v0.11.0 は 2026-11-30） | [3][4]、手元で観測 |
| ライセンス | Apache-2.0。バイナリは依存の静的リンクを含み、その告知は `THIRD_PARTY_NOTICES.md`（README は `option-ext` の MPL-2.0 のソース提供告知を挙げる）。商標の扱いは本文 27 章の既存の注意のまま | [2][3][10] 本文を読んだ |
| 自分のサイトに埋め込めるか | 可能な経路が 3 つ。(1) iframe: `X-Frame-Options`・`Content-Security-Policy` は無く、`access-control-allow-origin: *`（GitHub Pages）。別オリジンの親の iframe で読み込めた（実行した）。(2) npm `@cognipilot/rumoca` 0.11.1（Apache-2.0、解凍 83.7 MB・23 ファイル、tarball 25.2 MB）。核の `rumoca_bind_wasm_bg.wasm` は 54.8 MB（gzip -9 で 15.3 MB）。公式サイトは `.wasm.gz` 16.0 MB で配る。別に diffsol 8.6 MB・galec 19.9 MB の WASM。(3) 公式ユーザーガイドが使う「実行ブロック」と同じ仕組み（mdBook 用） | [1][4][6]、`curl -sI` と tarball の中身で確認 |
| 対応する Modelica | 「相当な部分集合」。`model`・`block`・`package`・`record`・`function`・`extends`・`connect`（potential/flow）、BLT と代数ループの tearing、ダミー微分による index 低下、`when`・`pre`・`edge`・`reinit`・`sample`、`assert`・`terminate`、配列、初期化、`experiment` の `StopTime`・`StartTime`・`Tolerance`・`Interval`・`Solver`。既知の制限: 高 index の一部（Cartesian pendulum など）は structurally singular で拒否、イベントの多いモデルで既定の `auto`（陰的）が止まることがある（`rk-like` に切り替える）、大きなライブラリは明示的な例とピン止めしたパッケージのほうがよい | [5] 本文を読んだ |
| MSL | ソースルートで渡す（`--source-root`、`MODELICAPATH`）。Playground は「Library ZIP」を読み込める。「Playground では MSL 規模のプロジェクトはブラウザの保管域とワーカのメモリが制約」と書かれ、大きいものはネイティブの CLI を勧める。手元の Node で OpenModelica 同梱の MSL 4.1.0（2553 ファイル）を渡すと構文解析は通ったが、`ModelicaServices` が OpenModelica 独自の関数（`OpenModelica.Internal.Architecture.integerMax`）を呼ぶので `RCComponents` は解決に失敗した。メッセージは「公式の同じ版の ModelicaServices に差し替えよ」と言う。差し替えれば通るかは【未確認】 | [6][7]、手元で観測（Node） |
| 積分法・結果 | 積分法の既定は `auto`（陰的）で、`rk-like`（陽的）・`experiment` の `Solver` を選べる。結果は Playground ではインタラクティブなプロット、ガイドの実行ブロックでは「solver auto · 501 points · t = 0…10 s · 202.0 ms」の表示つきのグラフ。CLI は HTML か CSV | [5][6]、手元で観測 |
| 共有 | URL でモデルを渡す文書上の仕組みは見つからなかった。ソースの中の URL 引数は試験用（`rumoca_smoke=1`、`smoke_source_url` など）で、公開の仕様かは【未確認】。共有は ZIP（Open ZIP / Save ZIP）か、公式ガイドの実行ブロック | [1][6]、`src/main.js` を読んだ（一部） |
| 公式の「ブラウザで試せる」入口 | ユーザーガイドの各所に `▶ Simulate` の実行ブロックがあり、同じ WASM で動く（編集可）。ブロックは「シナリオ」に結びつき、ブロックのモデル名と違う名前に書き換えると「SympyDecay is not defined」で失敗した | [9]、手元で観測 |
| 教材のモデルは通りそうか | 実行した結果（下の「試した結果」）。RC・Decay は通る。`RoomControl`（`when` と `discrete Boolean`）も Node の WASM で 9024 点が出た。MSL を使う `RCComponents` は上の理由で未達。`FluidCircuit` は MSL の流体で、Rumoca では試していない（未実行） | 手元で観測 |
| v0.10.4 から v0.11.1 | 手元で公式の v0.11.1 の CLI（SHA-256 がリリースの digest と一致）に、CI と同じ 3 コマンド（`compile --emit solve-json`、`sim --t-end 10 --dt 0.1`、`verify_decay.py`）を回すと、101 点・状態 1・パラメータ 1・最大差 1.99e-7 で通った（CI の v0.10.4 は 1.94e-7）。CI の固定を上げる判断は所有者に残す | [3]、手元で実行 |

Rumoca は Python の `pip install rumoca`（0.11.1、Apache-2.0）も出していて、Notebook 用の `%%modelica` マジックがあると書かれている [8]。Notebook の節で扱う。

### A2. OpenModelica Playground（1.28）

| 項目 | 調べたこと | 出典・取得状態 |
| --- | --- | --- |
| 誰が運営し何で動くか | OpenModelica プロジェクトの公開サイト（`playground.openmodelica.org`）。ビルドは OpenModelica の CI が上げる（README に `uploadRustNightlyWeb in .CI/common.groovy`）。運営主体を明記する文書は見つからず、ドメインと CI から OpenModelica プロジェクトと読める【未確認】。「コンパイラとクライアントが WebAssembly にコンパイルされ、ブラウザの中で自分のコンピュータ上で動く」。サーバは静的ファイルだけを返し、「OpenModelica のコードを動かさず、モデルも結果も受け取らない」 | [12][14] 本文を読んだ |
| 中身 | `omc/OpenModelicaCompiler_bg.wasm`（80.8 MB、gzip 転送 23.2 MB）。サイドバーは Home・OMShell（Terminal・egui・Qt）・Simulator・FMI・OMPlot・OMNotebook・OMEdit・Files・Storage。シミュレーションは `wasm-jit` の目標。ホームの版は `v1.28.0-dev.beta.1.25+g240fd7004f.rust`（`1.28/` の場合）、`v1.28.0-dev.beta.1/` は `v1.28.0-dev.beta.1+rust`。つまり Rust 版のコンパイラで、本編が根拠にする 1.27.2（CI）とは別の実装 | [11][14][15]、手元で観測 |
| ソースとライセンス | 本体は `OpenModelica/OpenModelica`。ライセンスは AGPL v3 か OSMC-PL v1.8 のどちらかを受け取り手が選ぶ（`OSMC-License.txt` の冒頭）。GitHub の API の判定は NOASSERTION。zip（`OpenModelicaCompiler-web-1.28.zip`、91.3 MB、261 ファイル、解凍 295.5 MB）が配られ、README が自前ホストの手順を書く。zip に同梱する個々の部品（KaTeX、WASM の部品など）のライセンスは【未確認】 | [13][17]、zip を取得して README を読んだ |
| MSL | 持っていない。シミュレータは MSL を使うモデルのとき `libraries.openmodelica.org` から取って入れる（ターミナルは起動時に `installPackage(Modelica)`）。ブラウザが入れられるのは `libraries.openmodelica.org` に置かれたライブラリだけ。入れた物はブラウザの保管域に残り、次回は再取得しない | [14][16] 本文とソースを読んだ、手元で観測（MSL を使う 2 モデルが動いた） |
| URL でモデルを渡せるか | 文書には無い [14]。シミュレータのソースに `?class=Lib.Sub.Model&package=&version=&action=simulate\|check&embed=1`（ライブラリ文書からの直リンク用）、`?config=URL`（例の一覧 JSON を差し替え。相対パスは JSON からの相対）、`?id=`、`?package=`、`?version=` がある [15]。`?config=` に `data:` URL（`source` に `.mo` の全文）を渡すと、タイトルが差し替わり、その例が実行できた（実行した）。ハッシュは画面の切り替え（`#simulator`、`#omnotebook` など）で、モデルは運ばない | [14][15] 本文を読んだ、手元で観測 |
| 埋め込み（iframe） | `X-Frame-Options`・`frame-ancestors` は無い。`Cross-Origin-Opener-Policy: same-origin` と `Cross-Origin-Embedder-Policy: require-corp` を全ファイルに付ける。別オリジン（`127.0.0.1` の親ページ）の iframe の中で、シミュレータは動いた（実行した）。親が isolated でないので `crossOriginIsolated` は false・`SharedArrayBuffer` は無い。README によれば「isolation が無くても動くが、実行中のコマンドの取り消し、長いコマンドの進捗、ネイティブ向け FMU の書き出しが使えない」 | [13]、`curl -sI` と手元で観測 |
| 制限 | 「新しく、デスクトップの一部機能が無い」。開いたファイルはページのメモリにあり、再読み込みで消える。保管域の消去でも消える。AI アシスタント（OMEdit）は、使う場合に利用者が設定した LLM のサーバへ送る | [14] 本文を読んだ |
| 安定した URL か | 版がパスに入る。`1.28/` は今日（2026-12-16）07:43 UTC にも更新され、`1.28` は beta.1 より 25 コミット先。`latest/` は master。`v1.28.0-dev.beta.1/` は 2026-12-04 のビルドで、今日も 200 を返す。1.28 は正式リリース前（GitHub のリリースは `v1.28.0-dev.beta.1` が pre-release、最新の正式版は `v1.27.2`、2026-10-30）。古い版のディレクトリが残るかは【未確認】 | [12][18]、手元で観測 |
| 利用条件 | 利用規約・負荷の上限・サービスの継続の約束は見つからなかった【未確認】。同じ README に「自分のコピーを置くには zip」とある | [12][13] |

### A3. ほかの選択肢

| 選択肢 | 現状の事実 | 出典・取得状態 |
| --- | --- | --- |
| OpenModelica の FMU を WASM に（OpenModelica Playground の FMI クライアントと Simulator の FMU 書き出し） | Simulator の「Export an FMI 3.0 wasm FMU」ボタンと、`FMI` クライアント（WASM の FMU を読む）がある。FMU の書き出しは isolation が要る場合がある（README）。今回は試していない（未実行） | [13][14][15] |
| FMI の layered standard「FMI-LS-WASM」 | 「FMI 3.0 API の WebAssembly Component Model（WIT）への対応づけ」の草案。リポジトリは 2026-11-12 まで更新。「現在は規範ではなく、Modelica Association の公式な承認前」と README が書く。FMI のサイトは他の layered standard と並べて載せ、版は載せていない | [42][43] 本文を読んだ |
| Bodylight.js | Modelica を FMU にして Emscripten で WASM にし、Web コンポーネントでブラウザに載せる。`Bodylight-Scenarios`（MIT）は 2026-11-09 に更新、`Bodylight.js-Components` は 2026-05-07。OpenModelica の FMU（Euler）と Dymola の FMU（CVODE）を扱ったと README が書くが、OpenModelica の CVODE の書き出しは当時の未解決の課題。現在の対応の範囲は【未確認】 | [44] 要旨だけ（検索結果の要約と GitHub の API） |
| Rumoca を自サイトに同梱（案 c） | A1 の npm。JS から `simulate_model(source, model, t_end, dt, solver, overrides_json)` を呼ぶと JSON（`names`・`allData`・`metrics`）が返る。Node では初期化 268 ms、Decay の最初の実行 527 ms、RC 33 ms。ブラウザでの同梱は未実行 | [4]、手元で実行（Node） |
| OpenModelica の web ビルドを自前ホスト | zip 91.3 MB、解凍 295.5 MB。COOP/COEP を付けるサーバが要る（GitHub Pages では付けられず、Rumoca は `coi-serviceworker.js` で補う【未確認（記憶）：GitHub Pages が任意のヘッダを付けられないこと。Rumoca がその回避を同梱しているのは確認した】）。AGPL v3 / OSMC-PL の扱いが加わる | [1][13] |
| JS で書いた小さな ODE 積分器（自作） | 教材の RC・Decay・ばね質点・熱容量は 1〜2 状態で、JS の数十行で解ける。教材は既に Python の陽 Euler で同じ式を計算して解析解と比べている。**Modelica の式は読まない**ので、「同じ式の別実装」であって、Modelica の実行ではない。区分は「JS の計算」で、試験は同じ入力での Python との値の一致で足りる。初学者の手間は最小、オフラインで動き、外部依存は無い | 設計上の整理（未実装、未実行） |
| marimo の WASM 出力 | `marimo export html-wasm` は Pyodide で動く自己完結の HTML。公式ガイド: 純 Python の wheel と NumPy などは使え、メモリは 2 GB まで、スレッドとプロセスは協調的な代用で、「プロセス分離や CPU 負荷の高い作業は通常の marimo へ」。`omc` は外部プロセスなので Pyodide の中では動かない。現在の 36 本のノートブックは `_common` と図のモジュール、リポジトリのファイルを読み、`omc` を呼ぶので、そのままは書き出せない（実際に書き出す試験は未実行。`.venv-marimo` を作っていない）。S101 の記録: 通常の `export html` は 251 件を `cdn.jsdelivr.net` から読む | [36][37]（S101 の記録を引用） |
| JupyterLite | ブラウザだけで動く JupyterLab（静的ホスティング、GitHub Pages に置ける）。0.9.0（2026-12-14、BSD-3-Clause）、Pyodide カーネル 0.9.0。Python は Pyodide（または Xeus）の中で動く。Rumoca の PyPI の wheel はネイティブ用のみ（Pyodide 用は無い）、`omc` も動かないので、Modelica の実行は直接はできない。Pyodide から npm の WASM を JS の相互呼び出しで使えるかは【未確認】 | [33][34]、[8] |
| Binder（mybinder.org） | リポジトリから環境を組んで Jupyter を開く。ボランティア運営、メモリ 1〜2 GB、10 分無操作で停止、「セッションが続く保証は無い」。環境の組み立てに OpenModelica の apt が要る【未確認】。アカウント不要 | [39] 本文を読んだ |
| Google Colab | Google アカウントが要る（実質）。最大 12 時間（混み具合による）、無操作で切れる、資源は保証されない。Python 中心。`apt` の可否は FAQ に無い【未確認】 | [40] 本文を読んだ |
| GitHub Codespaces | VS Code がブラウザで開き、手元と同じ道具（mise など）を入れられる。無料枠は個人アカウントで月 120 コンピュート時間・15 GB 月の保管（ページの記述）。GitHub のアカウントが要る | [41] 本文を読んだ |
| そのほか（WASM 系） | `modelscript/modelscript`（AGPL-3.0-or-later と README、2026-12-15 更新、ブラウザのエディタと CLI。Modelica 方言の範囲は【未確認】）、`EthanJamesLew/omc-web`（作業中、2026-05-26）、`ArchivalEra/OpenModelica-Full-Wasm`（第三者、星 0）、`tshort/openmodelica-javascript`（2014、更新停止）。いずれも教材の入口には勧めない（出どころと保守が弱い、または範囲が未確認） | [45][49] 要旨だけ（GitHub の API と README の冒頭） |
| Modelica Playground（Tiller ほか） | 論文は存在する（Modelica Conference）が、いま動いているサイトかは【未確認】 | [50] 検索結果のタイトルだけ |

### A4. 試した結果（2 つの公開サイト）

道具は、リポジトリが固定する `playwright-core` 1.64.1（`npm ci --ignore-scripts` でスキル配下の `node_modules`（`.gitignore` 済み）に入れた。固定どおり）と、キャッシュ済みの Chromium 156.0.8078.4（ヘッドレス、1400×900）。ページは 1 つずつ開き、自分が起動したブラウザは `browser.close()` で閉じた。ログインや同意が要る画面は無かった。入力したのは公開リポジトリにある教材の `.mo` だけ。スクリーンショットは作業ツリーの外の一時ディレクトリに置き、コミットしない。

| 対象 | 操作 | 結果（実行した／できなかった） |
| --- | --- | --- |
| Rumoca Playground（[1]） | 開く | 2.6 秒で load。「Runtime: Ready」まで、15 秒以内の回と 80〜97 秒の回があった（初回は Service Worker の登録と再読み込みを挟む）。`crossOriginIsolated` は true |
| 同上 | `Decay.mo` を貼る | エディタに「[✓] Decay: 1 eqs / 1 unknowns (balanced)」、状態欄に「Compile: Balanced (254 ms)」（3 回で 254・239・199 ms）。アウトラインに k・x が出た。実行した |
| 同上 | Create Scenario でシミュレーション | 3 回とも「Compile: Discovering models...」のまま進まなかった（最長 80 秒待った）。原因不明（ヘッドレスの制約か操作の誤りか）。**エディタからの実行は確認できていない（未達）** |
| Rumoca ユーザーガイドの実行ブロック（[9]） | そのままの SympyDecay を実行 | 「solver auto · 501 points · t = 0…10 s · 302.0 ms」と指数減衰のグラフ。実行した |
| 同上 | ブロックのコードを教材の Decay（k = 0.1、モデル名だけ `SympyDecay` に変更）に置き換えて実行 | 501 点・t = 0…10 s・202.0 ms。実行した。値はグラフの目視（数値は読み出していない）。RC（モデル名だけ変更、`experiment(StopTime=5)` は無視されて t = 0…10 s）は 501 点・5.0 ms で、0 から 1 V へ上がる曲線。実行した |
| 同上 | モデル名を変えずに貼る | 「SympyDecay is not defined, so it cannot be compiled as the model」で失敗（ブロックがシナリオに結びつくため）。実行できなかった |
| OpenModelica Playground のシミュレータ（[11]、`1.28/simulator/index.html`） | 開く | 3.2 秒で load、既定の BouncingBall が約 12 秒で実行済み（build 0.8 s + sim 0.1 s）。`crossOriginIsolated` は true |
| 同上 | 教材の 7 モデルを順に貼って Run（結果は CSV でも書き出して確認） | 下の表。7 つとも実行できた |
| 同上 | 親ページ（別オリジン）の iframe の中で開く | 動いた（BouncingBall の結果が出た）。`crossOriginIsolated` は false、`SharedArrayBuffer` は無し |
| 同上 | `?config=` に `data:` URL（RC の `.mo` 入り）を渡す | タイトルが「OpenModelica — JP course」になり、RC が 502 点・build 965 ms + sim 83 ms で動いた。実行した |
| 同上 | `?config=http://127.0.0.1:…/config.json` | ブラウザの CORS/loopback の制限（公開サイトから loopback への要求の拒否）で取れず、既定の Demo に戻った。公開 URL の JSON が取れるかは未確認。**未達（検証の方法の限界）** |
| OMNotebook クライアント（[11]、`1.28/OMNotebook-qt/OMNotebook-qt.html`） | 開く | 32 秒で DrModelica（Version 2017-01-31）が表示された。メニューに DrModelica・DrControl。セルの評価（Shift+Enter）は試していない（未実行） |
| ネットワーク | 観測 | OpenModelica は `playground.openmodelica.org` と `libraries.openmodelica.org`（MSL の取得、3〜4 件）だけ。Rumoca は `cognipilot.github.io` だけ |
| ホームの版 | 観測 | `1.28/` は `v1.28.0-dev.beta.1.25+g240fd7004f.rust`、`v1.28.0-dev.beta.1/` は `v1.28.0-dev.beta.1+rust` |

OpenModelica Playground の 7 モデルの結果（Playground の状態欄、CSV の最終行）と、解析解または別の実行との比。**CI の記録ではなく手元のブラウザの 1 回の実行**で、本編の数値の根拠にはしない。

| モデル | 点数・区間 | build / sim | 最終値 | 比べた相手と差 |
| --- | --- | --- | --- | --- |
| RC | 502 点、t ∈ [0, 5] | 20 ms / 49 ms | v(5) = 0.993262093 V | 解析解 1 − e⁻⁵ = 0.993262053 との差 4.0e-8 V |
| Decay（`experiment` 無し） | 502 点、t ∈ [0, 1]（既定の区間） | 10 ms / 29 ms | x(1) = 0.904834294 | exp(−0.1) との差 3.1e-6 |
| SpringMass | 502 点、t ∈ [0, 20] | 65 ms / 65 ms | x(20) = 0.175106958 m | 解析解 0.175099223 との差 7.7e-6 m |
| HeatCapacity | 502 点、t ∈ [0, 600] | 10 ms / 24 ms | T(600) = 293.125316 K | 解析解 293.125212 との差 1.0e-4 K |
| RoomControl | 1012 点、t ∈ [0, 86400] | 19 ms / 38 ms | T(86400) = 293.3210 K、イベント 255 回 | （解析解なし。振動の範囲は別に見ていない） |
| RCComponents（MSL） | 502 点、t ∈ [0, 5] | 35 ms / 26 ms（MSL の取得を含め約 5 秒） | v(5) = 0.993262093 V | RC と同じ値 |
| FluidCircuit（MSL の流体） | 502 点、t ∈ [0, 10] | 191 ms / 54 ms | （値は読んでいない） | 実行できた |

Rumoca v0.11.1 の WASM（npm 版、手元の Node、`node --permission` で読み出しだけ許した）の結果。表のモデルを `simulate_model` に渡した。

| モデル | 結果 |
| --- | --- |
| Decay（`--t-end 10 --dt 0.1` 相当） | 101 点、x(10) = 0.36787964、解析解 exp(−1) との差 1.96e-7、全点の最大差 5.0e-7（CI の v0.10.4 の記録は最大差 1.94e-7。同じ手順の CLI v0.11.1 は 1.99e-7。WASM の `auto` との差の理由は【未確認】） |
| RC（dt 0.01、t = 5） | 501 点、v(5) = 0.99326178、最大差 3.5e-7 V（dt 0.5 でも 2.7e-7 V。`auto` と `rk-like` で同じ値） |
| SpringMass（t = 20） | x(20) = 0.1750968 m（解析解 0.1750992 との差 2.4e-6 m） |
| HeatCapacity（t = 600） | T(600) = 293.125161 K（解析解との差 5.1e-5 K） |
| RoomControl（t = 86400、dt 10） | 9024 点、T は 290.15〜293.65 K、ヒータの切替 127 回 |
| RCComponents（MSL なし） | 解決に失敗（`source.p` が未定義）。MSL を渡すと上の ModelicaServices の問題 |

## B. Notebook での学習

### B1. 環境ごとの事実

| 環境 | 版・最後のリリース（確認日 2026-12-16） | 保守 | 入れる手間 | Modelica の実行 | ブラウザだけで | ライセンス |
| --- | --- | --- | --- | --- | --- | --- |
| OMNotebook（OpenModelica 同梱、DrModelica・DrControl） | 本体は OpenModelica に同梱（正式版の最新は 1.27.2、2026-10-30、1.28.0-dev.beta.1 は pre-release）。単独リポジトリは 2019-03-20 から更新が無く archived、いまは本体の `OMNotebook/` にある | 本体の中で続いている（ガイドは v2.0.0-dev の表記）。ガイドに「Shift+Enter で omc に送る」「`.onb`（XML）」「Mathematica とは互換でない」など | Linux は `apt install openmodelica`（全部入り。OMNotebook を含むかはページに無い【未確認】）、Windows は `openmodelicaup`（ページは OMEdit だけ挙げる） | セルの内容を omc に送り、結果をセルの下に出す。プロットは Ptplot など（ガイドの記述） | **ある**。OpenModelica Playground の OMNotebook クライアント（Qt の WASM）で、DrModelica が開いた（実行した） | OSMC-PL か AGPL v3 |
| marimo | 0.26.1（2026-12-03。リポジトリ固定は 0.26.0）、Python 3.11 以上 | 活発（今日も更新） | 既に `requirements-marimo.txt` と `mise run marimo:check` がある | `omc` を `subprocess` で呼ぶ（ボタンを押したときだけ）。この教材のノートの現状 | `export html-wasm`（Pyodide）。`omc` は動かない | Apache-2.0 |
| Jupyter + Julia: IJulia | IJulia v1.34.5（2026-12-03）、Julia は `mise.toml` に 1.13.2 が既にある（`src/Julia` は標準ライブラリだけの RC の例） | 活発 | Julia のパッケージの取得が要る（新しい依存） | OMJulia.jl 経由で omc、または ModelingToolkit.jl など Julia 側の道具 | 不可 | MIT |
| Pluto.jl | v1.1.1（2026-12-13） | 活発 | 同上 | 同上（リアクティブ。marimo に近い） | 不可 | MIT |
| OMJulia.jl | v1.1.0（2026-11-19、リポジトリは 2026-12-07 に更新） | 活発 | 同上、`omc` も要る | `sendExpression` で omc へ（ZeroMQ） | 不可 | BSD-3-Clause |
| ModelingToolkit.jl | v11.48.0（2026-12-03） | 活発 | 同上（大きい） | **Modelica ではなく** Julia の非因果モデリング。同じ式の別の道具として比べられる | 不可 | MIT（LICENSE を読んだ。API の判定は NOASSERTION） |
| Modia.jl | v0.12.3（2026-02-16） | リリースは 10 か月前。以降のコミットはあるが更新は緩やか【未確認】 | 同上 | Modelica に似た Julia の DSL | 不可 | MIT |
| Jupyter + Python: OMPython | 4.1.0（2026-09-01、PyPI） | 活発（2026-11-18 に更新） | `pip`、`omc` も要る | `OMCSessionZMQ` で omc に送る | 不可 | LICENSE の冒頭は OpenModelica の Run-Time System Public License 系（条件の全文は【未確認】） |
| jupyter-openmodelica（カーネル） | 最後の更新 2020-10-16。リリースなし | 事実上止まっている（2020 年以降の更新なし） | `setup.py install`（古い） | OMPython 経由で omc | 不可 | リポジトリに LICENSE が見つからない【未確認】 |
| FMPy | v0.3.32（2026-09-09） | 活発 | `pip`（`requirements-fmi.txt` に既にある） | FMU を動かす（Modelica は動かさない） | 不可 | BSD-2-Clause |
| PyFMI | 2.24.0（2026-11-23。PyPI の 2.5 は古い。入れ方は conda 系【未確認（記憶）】） | 活発 | 重い（C 拡張） | FMU を動かす | 不可 | LGPL-3.0 |
| Rumoca の Python | 0.11.1（2026-12-09） | 活発 | `pip install rumoca[all]`（wheel は Linux・macOS・Windows。`omc` は不要） | 自前のコンパイラで `.mo` を解く。`%%modelica` マジックがある（[8]） | 不可（wheel はネイティブ） | Apache-2.0 |
| JupyterLite | 0.9.0（2026-12-14）、pyodide-kernel 0.9.0 | 活発 | 静的サイトとして作る（`jupyterlite-core` を使う新しい依存） | Pyodide の Python。Modelica は直接動かない | **ある** | BSD-3-Clause |
| Quarto | v1.11.9（2026-10-30） | 活発 | CLI の導入 | 実行は Jupyter などの環境に任せる出版用の道具。Modelica を直接は実行しない | HTML の書き出しは可（実行は別） | MIT（LICENSE を読んだ） |

### B2. この教材でどこに置くか（2 案と推奨）

既存の marimo は 36 章すべてに 1 本ずつあり、役割は「読む・触る」（スライド、図、スライダー、記録した値の表、ボタンを押したときだけ `omc`）。本文が正本で、ノートは本文を写さない。この分担は変えない。

| | 案 1: 付録 A「Notebook で学ぶ」 | 案 2: 発展編として章を足す（37〜39 章） |
| --- | --- | --- |
| 形 | 36 章の外に付録を 1 つ。環境の地図（どれをいつ使うか）と、ノートを 3 本 | 「研究」コースの後ろに、環境ごとの章 |
| 章数の影響 | 36 章のまま。CLAUDE.md・試験・目次が 36 を前提にしているので影響が小さい | 36 を数える試験と目次の数字を広く直す必要がある |
| 重複 | 少ない。marimo のノートに足りない「実行する」側だけを足す | 章が増え、marimo の 36 本と題材が重なりやすい |
| 向く人 | 入口で止まった初学者から、Julia・Jupyter の利用者まで | 環境ごとに深く学ぶ人 |

**推奨: 案 1。** 付録は次の分担にする。

| 役割 | 環境 | 何をするか |
| --- | --- | --- |
| 読む・触る（既存） | marimo（36 本） | 変えない。ブラウザ版（WASM）は、`omc` と図のモジュールの依存があるので当面は作らない |
| 実行する（ブラウザ、入れずに） | OMNotebook（OpenModelica Playground） | 付録の最初。`.onb` を配る（OMNotebook の形式。ブラウザ版へどう読み込むかは Files / Storage の使い方を試してから【未確認】）。DrModelica との関係を書く |
| 実行する（手元、Julia） | Jupyter または Pluto + OMJulia.jl | 同じモデルを omc で動かし、ModelingToolkit.jl で同じ式を別の道具として動かして値を比べる |
| 実行する（手元、Python） | Jupyter + OMPython・FMPy | FMU を実際に動かす（marimo の 22 章は FMU も FMPy も動かさない） |
| 公開 | Quarto または JupyterLite | 当面は載せない（実行できる Modelica が無い） |

最初に作るノートの候補（どれも手元の実行で検証してから載せる）:

1. 05 章の RC を OMNotebook で動かす（`.onb`）: 式 `C*der(v) = (V-v)/R`、`simulate`、`plot`、解析解との比較。入口の「インストール無し」と同じモデルで、ブラウザ版でも手元でも同じ手順。
2. 05 章・08 章の RC と SpringMass を Julia で: OMJulia.jl で omc を動かし、同じ式を ModelingToolkit.jl で書いて、解析解との差を並べる。Julia 本体は `mise.toml` にあるが、パッケージが新しい依存。
3. 22 章の熱 FMU を Jupyter + FMPy で: `modelDescription.xml` を読み、入力を書いて `doStep` を呼ぶ。実 FMU は CI（`fmi` ジョブ）の対象と同じものを使い、「実行した」を CI の記録で言う。

### B3. 新しい依存の一覧（入れていない。判断待ち）

| 依存 | 版（確認日 2026-12-16） | 用途 |
| --- | --- | --- |
| IJulia | 1.34.5 | Julia の Jupyter カーネル（Jupyter 本体も別に要る） |
| Pluto.jl | 1.1.1 | リアクティブな Julia ノート（IJulia の代わり） |
| OMJulia.jl | 1.1.0 | Julia から omc |
| ModelingToolkit.jl | 11.48.0 | 同じ式の Julia 側の道具（大きい） |
| Modia.jl | 0.12.3 | 任意。保守が緩やかなので勧めない |
| Jupyter（`jupyterlab` / `notebook`） | 版は未確認 | Python 側の Notebook |
| OMPython | 4.1.0 | Python から omc |
| FMPy | 0.3.32 | 既に `requirements-fmi.txt` にある（追加なし） |
| `rumoca`（PyPI） | 0.11.1 | `omc` 無しで `.mo` を解く（任意） |
| `@cognipilot/rumoca`（npm） | 0.11.1、解凍 83.7 MB | 案 (c) のブラウザ内 WASM |
| `jupyterlite-core`・`jupyterlite-pyodide-kernel` | 0.9.0 | ブラウザだけの Jupyter（当面は不要） |
| Quarto | 1.11.9 | 出版（当面は不要） |

## 比較表（入口のブラウザ案）

初学者の手間は、教材の読者が最初の 1 回で何をするかで見た。オフラインは「一度読み込んだあと」。

| 選択肢 | 初学者の手間 | オフライン | 外部サービスへの依存 | ライセンス | サイズ | 検証の約束との相性 |
| --- | --- | --- | --- | --- | --- | --- |
| Rumoca Playground（リンク） | 貼って Create Scenario（未達の場合あり）。初回の読み込みに 15〜97 秒 | 初回後は可（Service Worker とキャッシュ。未確認） | `cognipilot.github.io` | Apache-2.0 | WASM.gz 16 MB | 「ブラウザ版で実行した」と CI を別区分。CLI は v0.10.4 のまま |
| OpenModelica Playground（リンク） | 貼って Run だけ。初回約 12 秒（MSL は約 5 秒追加） | 不可（MSL は `libraries.openmodelica.org` から） | `playground.openmodelica.org`、`libraries.openmodelica.org` | AGPL v3 / OSMC-PL | wasm 23 MB（gzip） | 本編の omc 1.27.2（C 版）と別実装（1.28 Rust 版）。区分を分ける |
| 同上を iframe（案 b） | 読者は読み込みボタンを押すだけ。モデルは `?config=` で入る | 不可 | 同上。サイトの停止時はリンクで代替 | 同上（再配布しない） | 自サイトは +数 KB | 同上。CI では config の内容の一致だけ検査 |
| Rumoca WASM を同梱（案 c） | 読者は何もしない（ページ内に実行器） | 可（同梱） | 無し（ビルド時に npm） | Apache-2.0 | 16 MB（gzip）〜83.7 MB | CI で同じ WASM を Node で動かせる（実行した）。MSL は未解決 |
| OpenModelica web ビルドを自前ホスト | 同上 | 可 | 無し（MSL のみ外） | AGPL v3 / OSMC-PL（再配布） | 解凍 295.5 MB | COOP/COEP の問題、大きい |
| JS の自作積分器 | 何も要らない | 可 | 無し | 自前 | 数 KB | 「JS の計算」。Modelica の実行とは書かない |
| marimo の WASM | 何も要らない | 可 | CDN か同梱 | Apache-2.0 | 大きい（Pyodide） | `omc` が動かない。記録の表示だけ |
| JupyterLite | 何も要らない | 可 | 無し（静的） | BSD-3-Clause | 大きい | Modelica が動かない |
| Binder | 数十秒〜数分待つ | 不可 | mybinder.org（ボランティア） | - | - | 環境を組む。保証なし |
| Colab | Google アカウントが必要 | 不可 | Google | - | - | Python 中心。保証なし |
| Codespaces | GitHub アカウントが必要。起動に数分 | 不可 | GitHub | - | - | 手元と同じ道具で「実行した」が言える。無料枠あり |

## 設計案: 導入（01〜03 章）の「インストール無しの入口」を Astro で作る

前提: S120 が `site/` に作っている Astro の骨格（静的出力、正本は `book/` の Markdown、UI フレームワーク無し）。Astro の `client:*` の指示子はフレームワークのコンポーネント向けで、フレームワーク無しでは、`.astro` の `<script>`（Astro がバンドルし、属性なしなら `type="module"` にする）とカスタム要素で「島」を作るのが公式の道筋【[46][47] は `client:*` が UI フレームワークのコンポーネントに結びつくと読める。フレームワーク無しの `client:*` の可否は文書に無い】。

### 3 案の比較

| | 案 (a) 外部リンク + 手順 | 案 (b) iframe 埋め込み（クリックで読み込む） | 案 (c) WASM を自サイトに同梱 |
| --- | --- | --- | --- |
| 内容 | 新しいタブで Playground を開く。モデルはコピーして貼る手順と、画面の説明 | カスタム要素 `<modelica-try-it>` が、`?config=data:…&id=rc` つきの iframe をクリックで作る。リンクと手順を併記 | npm の Rumoca WASM を `site/` の依存に入れ、島の中でモデルを実行して SVG に描く |
| 手間（作る側） | 最小 | 小（Astro のコンポーネント 1 つと数十行の script） | 大（Worker、結果の描画、モデル選択、WASM の配置とキャッシュ） |
| 手間（読む側） | 貼って押す。画面が変わると手順が古くなる | 押すだけ。初回の読み込みは約 12 秒 | 押すだけ。初回は 16 MB（gzip）の取得 |
| 依存・壊れやすさ | 外部サービスの画面の変更に弱い | 外部サービスの URL・`?config=` の仕様変更に弱い（文書に無い使い方）。版はパスに入るので固定できる | 版を固定でき、外部に依存しない。一方でビルドの依存（npm、83.7 MB）と WASM の取り扱いが増える |
| ライセンス | 再配布なし | 再配布なし（AGPL v3 / OSMC-PL を負わない） | Apache-2.0。告知（NOTICES）の同梱が要る |
| CI での検査 | リンクの切れだけ | 生成した config が `.mo` と一致することを core の試験で見られる。実サイトの実行は外部なので、スケジュール実行か手元の記録に限る | Node で同じ WASM を動かして値を照合できる（実行した）。ブラウザでの描画は `browser` ジョブに足せる |
| 範囲 | OpenModelica・Rumoca 両方 | OpenModelica（MSL も可）。Rumoca は URL でモデルを渡せないので不向き | Rumoca の範囲（MSL は未解決） |

### 推奨: 案 (b) を基本に、(a) を常に併記する。(c) は 27 章用の後の段階として所有者の判断を待つ

理由は 3 つ。(1) 教材の中心の OpenModelica で MSL を使うモデルまで動く（試した）。(2) 実装が小さく、依存は増えず、サイトが落ちてもリンクで代替できる。(3) 3 案の中でライセンスの負担が最も小さい。弱点は、`?config=` が文書に無い使い方であることと、版が 1.28 の開発ビルド（Rust 版）で本編の 1.27.2 と別実装なこと。これは次で受ける。

- 版は `v1.28.0-dev.beta.1/` に固定してリンクする（`1.28/` は毎日動く）。1.28 の正式版が出たら切り替える。
- 画面の近くに「OpenModelica 1.28 のブラウザ版（Rust 版の開発ビルド）で実行する。本編の数値の根拠（OpenModelica 1.27.2、CI）とは別」と書き、結果の区分を分ける（「ブラウザ版で実行した（日付）」「CI」）。
- 島は、読み込みボタンを押すまで iframe を作らない（`<modelica-try-it>`、フレームワーク無し）。ボタンの隣に、外部へ接続する旨（`playground.openmodelica.org` と `libraries.openmodelica.org`。教材のモデルはサーバへ送られない）、新しいタブで開くリンク、`.mo` の全文と「コピー」を置く。
- 設定の JSON は、ビルド時に `src/Modelica/ModelicaLearningJP/package.mo` から model を切り出して作る（手で複製しない）。`data:` URL の長さ（1 モデル 1 KB 前後で、1〜2 KB）は問題にならなかった。`experiment(StopTime=…)` が無いと区間は 1 秒になる（Decay で確認）ので、入れる。
- 試験: 生成した config の `source` が `.mo` と一致すること、JSON の鍵（`id`・`label`・`source`）、リンクの固定版を core で見る。実サイトの実行は、手元の Playwright の記録（今回のスクリプトと同様）か、失敗を許す定期ジョブ。「実行した」は日付つきの手元の記録だけで言う。
- iframe の `allow` に `cross-origin-isolated` を付ける（OpenModelica 自身のラッパーも付ける）。親が isolated でないと取り消しなどが使えないが、教材の最小モデルには影響しない。

### 段階の順序（最初の 1 歩で何を見せるか）

| 段階 | 章 | 見せること | 手段 |
| --- | --- | --- | --- |
| 0 | 01 | 何も入れずに RC を動かし、0 から 1 V へ上がる曲線（t = 5 s で 0.99326 V）を見る。章の Python の図（陽 Euler と解析解）と同じ形 | 島で RC（OpenModelica） |
| 1 | 02 | ブラウザ版でできること（モデルの実行、MSL）とできないこと（`mise`・CI・実 FMU・オフライン・大きなライブラリ）。手元に入れる段階の分かれ目 | 本文と表。島は使わない |
| 2 | 03 | 方程式と未知数の数え方。RC を触る（R・C・V を変える）。Rumoca の編集画面の「1 eqs / 1 unknowns (balanced)」を、03 章の「未知数と方程式の同数」と並べる | 島（OpenModelica）＋ Rumoca Playground へのリンク |
| 3 | 05・08 | 同じモデルで解析解との差、SpringMass・HeatCapacity。MSL 版（`RCComponents`）を動かして、手書きの式の版と同じ 0.99326 V を見る | 島 |
| 4 | 27 | Rumoca を、リンクとガイドの実行ブロックで試す。自サイトへの同梱は判断待ち | リンク |

## 試した結果の区分（まとめ）

| 内容 | 区分 |
| --- | --- |
| 公開サイト 2 つへの接続、ヘッダ、iframe の中での動作 | 実行した（手元、公開サイトを Chromium で操作） |
| OpenModelica Playground での 7 モデルの実行と値、`?config=data:` | 実行した（同上） |
| Rumoca Playground でのモデルの貼り付けと balanced の表示、ガイドの実行ブロックでの Decay・RC | 実行した（同上） |
| Rumoca Playground のエディタからのシミュレーション（Create Scenario） | 実行したが完了せず（未達） |
| OMNotebook クライアントの表示 | 実行した（表示だけ。セルの評価は未実行） |
| `@cognipilot/rumoca` 0.11.1 を Node で動かした結果 | 実行した（手元、Node、WASM） |
| Rumoca v0.11.1 の CLI で CI と同じ 3 コマンド | 実行した（手元、公式のバイナリ） |
| 公開 URL の JSON を `?config=` に渡す | 未実行（loopback はブラウザの制限で失敗。公開ホストが無い） |
| marimo の WASM 出力、JupyterLite、Binder、Colab、Codespaces、FMI-LS-WASM、OMNotebook のセルの評価、Julia・Jupyter のパッケージ | 未実行（調査のみ。依存を入れない約束） |

## 【未確認】の一覧

1. OpenModelica Playground の運営主体を明記した文書（ドメインと CI から OpenModelica プロジェクトと読める）。
2. OpenModelica Playground の利用規約、負荷の上限、サービス継続の約束。
3. `?config=` に公開サイトの JSON の URL を渡せるか（CORS は GitHub Pages が `access-control-allow-origin: *` を返すことまで確認。実際の取得は未実行）。`data:` URL の使い方が将来も通るか。
4. `1.28/` の古い版のディレクトリ（`v1.28.0-dev.beta.1/` など）がいつまで残るか。
5. web ビルドの zip に同梱する個々の部品のライセンス。
6. Rumoca Playground で Create Scenario から実行できない原因（ヘッドレス Chromium の制約か、操作の誤りか）。
7. Rumoca のブラウザ版・WASM の `auto`（Decay の最大差 5.0e-7）と、CLI（1.99e-7）・CI の v0.10.4（1.94e-7）の差の理由。
8. 公式の ModelicaServices 4.1.0 に差し替えたときに、Rumoca が MSL の `RCComponents` を解くか。
9. Rumoca Playground の URL 引数（`smoke_source_url` など）が公開の仕様か。モデルを URL で渡す方法があるか。
10. Rumoca Playground の「Assistant」パネルの通信先（使っていない）。
11. GitHub Pages が任意のヘッダを付けられないことの一次の記述【未確認（記憶）】（Rumoca が `coi-serviceworker.js` を同梱している事実は確認した）。
12. Pyodide の中から npm の Rumoca WASM を使えるか。marimo の WASM 出力で教材のノートを動かせるか（書き出しの試験は未実行）。
13. Linux の `apt install openmodelica` と Windows の `openmodelicaup` が OMNotebook を含むか。ブラウザ版の OMNotebook へ `.onb` を読み込む手順。
14. Modia.jl の 2026-02 以降の更新の実態。jupyter-openmodelica のライセンス。OMPython の LICENSE の条件の全文。
15. PyFMI の導入方法（conda か pip か）【未確認（記憶）】。Jupyter の版。
16. OpenModelica のダウンロードページは正式版の最新を 1.27.1 と書くが、GitHub には `v1.27.2`（2026-10-30）がある。どちらが現状かの確認。
17. Binder・Colab で OpenModelica の apt が使えるか。
18. `modelscript` の Modelica 方言の範囲。Bodylight.js の現在の OpenModelica 対応の範囲。Modelica Playground（Tiller ほか）が今も動くか。
19. 本文 27 章が引く Rumoca の README と今回の README の差（本文の確認日は 2026-12-03。v0.11.1 での変更点は読んでいない）。

## 所有者の判断待ち

1. 入口に OpenModelica Playground（外部サービス）を使ってよいか（既定: 使う。リンクを常に併記し、版は `v1.28.0-dev.beta.1/` に固定）。
2. 入口の実行が「OpenModelica 1.28 の Rust 版の開発ビルド」であることを、本編の 1.27.2（CI）と別区分として表記する方針でよいか（既定: 別区分）。
3. 案 (c)（npm `@cognipilot/rumoca` 0.11.1、解凍 83.7 MB を `site/` の依存に入れる）を進めるか（既定: 進めない。27 章はリンクだけ）。
4. CI の `rumoca` ジョブを v0.10.4 から v0.11.1 に上げるか（手元の CLI では同じ検証が通った。既定: 上げない）。
5. OpenModelica の web ビルドの zip（91.3 MB、AGPL v3 / OSMC-PL）を自前ホストするか（既定: しない）。
6. 付録 A「Notebook で学ぶ」案（案 1。36 章は変えない）でよいか。章を足す案 2 にするか。
7. Notebook の新しい依存（B3 の一覧）のうち、どれを入れてよいか。Julia のパッケージ（IJulia・Pluto・OMJulia・ModelingToolkit）、Jupyter、OMPython を最小に入れる提案。
8. 入口のページに「外部サービスへ接続する」旨を明示してから読み込む形（クリックで読み込む）でよいか。
9. Binder・Colab・Codespaces は最初は載せない（アカウント・保証・揮発）でよいか。Codespaces は「手元と同じ道具で試す」案内として後で足すか。
10. 公開サイトへの定期的な動作確認（失敗を許す定期ジョブ）を CI に足してよいか（今は無い。CI の設定は触っていない）。

## 網羅性の点検: 初学者の入口と学習環境で、ほかに要る話題

| 話題 | 今回の調査での扱い | 次に要る確認 |
| --- | --- | --- |
| ブラウザの対応 | Chrome を勧める（marimo の WASM ガイド）。OpenModelica は COOP/COEP の対応が要る。Safari・Firefox は試していない | 対応するブラウザと版の表を作る |
| スマートフォン・タブレット | OpenModelica は狭い画面用のドロワーを持つ。実機では試していない | 操作できるか |
| 日本語 | 2 サイトとも英語の画面。教材は日本語。画面の用語の対応表が要る | 用語集に画面の語を足す |
| 保存と共有 | OpenModelica は再読み込みでファイルが消える。Rumoca は ZIP。`.mo` をダウンロードする手順が要る | 保存の手順と、課題の提出方法 |
| 企業・学校のネットワーク | `libraries.openmodelica.org`（MSL）への接続が要る。プロキシや遮断で動かない場合のリンク切れ時の代替（既存の SVG の図） | 遮断時の表示を設計する |
| プライバシー | モデルはサーバへ送られないと公式が書く。OMEdit の AI アシスタントは利用者が設定した LLM へ送る。Rumoca の Assistant の通信先は未確認 | 教材から AI アシスタントを勧めない |
| アクセシビリティ | iframe の中の操作性（キーボード、スクリーンリーダー）は見ていない | 島の外側にテキストで同じ内容を置く |
| 版の差 | 1.28 の Rust 版と 1.27.2 の C 版の差（式の数、警告、積分の許容誤差）は 7 モデルでは大きくなかったが、網羅していない | 本編の記録のモデルを同じ手順で並べて比べる |
| 手元に入れる段階への橋渡し | 02 章は WSL・Linux・mise を前提にする。Windows のネイティブ（`openmodelicaup`）と macOS は教材が扱っていない | 入れる環境ごとの案内と、つまずきの一覧 |
| 教室での運用 | 大人数が同時に外部サービスを使う負荷と、サービス停止の影響 | 自前ホスト（案 c、zip）の判断材料 |
| エラーの読み方 | 初学者は `checkModel` や警告の文を読めない。ブラウザ版で出るエラーは 2 サイトで文言が違う | 代表的なエラーの対応表 |
| 数式の表示 | Astro 側で KaTeX などが要るか（S120 の範囲） | S120 と調整 |
| 自動採点・課題 | 入力の `.mo` と結果の値の検査を機械化する案（CI の FMU・Node の WASM と相性がよい） | 演習の形を決める |
| GUI（OMEdit） | 04 章の接続を図で見せたい場合の OMEdit のブラウザ版（Qt WASM）は、今回は開いていない | 試す |
| 学習の道筋 | 01 章の 3 コース（初級・実務・研究）のどこで Notebook を使うか | 付録 A の案内を 01 章に足す |
