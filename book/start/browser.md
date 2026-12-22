# インストール無しで最初のモデルを動かす

読む時間は 15 分、前提はありません。ブラウザだけで、最初のモデル（RC 回路）を動かして結果を読みます。章（01〜36）の外にある入口で、ソフトを入れる前に「Modelica を動かすとはどういうことか」を先に見るためのページです。手元に入れる手順は [02 実行環境](../chapters/02-environment.md) にあります。

ここで動かすものは、本編の根拠とは別の実装です。本編の数値は OpenModelica 1.27.2（CI で実行）が根拠で、このページのブラウザ版は OpenModelica 1.28 の開発ビルド（Rust 版）です。結果の区分は「ブラウザ版で実行した（2026-12-16）」と書き、本編の「CI で実行」と混ぜません。

## 何が起きるか

OpenModelica の公式サイト（`playground.openmodelica.org`、以下 Playground）は、コンパイラとシミュレータを WebAssembly にして、読み手のブラウザの中で動かします。サーバが返すのは静的なファイルだけで、モデルも結果もサーバへは送られません [355]。

接続する先は次のとおりです [355]。

| 接続先 | いつ | 何のため |
| --- | --- | --- |
| `playground.openmodelica.org` | 開いたとき | ページと WebAssembly（約 80 MB、転送で約 23 MB）を受け取る |
| `libraries.openmodelica.org` | シミュレータの起動時 | Modelica Standard Library（MSL）を受け取る |

どちらも読み手の機械の外のサービスです。利用条件や、止まったときの約束は、手引き [355] と公式の README [929] に書かれていません。このサイト（Astro）の版では、下のボタンを押すまで、どこへも接続しません。

## 手順: RC を動かす

1. Playground の Simulator を開きます。サイトの版では下のボタンを押します。Markdown だけで読んでいるなら [Simulator（版を固定）](https://playground.openmodelica.org/v1.28.0-dev.beta.1/simulator/index.html) を新しいタブで開きます。
2. 画面の左のエディタにモデルを入れます。サイトのボタンから開いた場合は、すでに入っています。リンクから開いた場合は、中身を消して次の `RC` を貼ります。
3. `Run` ボタンを押します（サイトのボタンから開いた場合は、開いた直後に自動で実行されます）。ステータスに点数と build・sim の時間が出て、グラフに結果が出ます。
4. 結果を読みます。次の節の数値と比べます。

```modelica
model RC
  parameter Real R(unit="Ohm")=1;
  parameter Real C(unit="F")=1;
  parameter Real V(unit="V")=1;
  Real v(unit="V", start=0, fixed=true);
equation
  C*der(v)=(V-v)/R;
  annotation(experiment(StopTime=5));
end RC;
```

このモデルは [01](../chapters/01-learning-path.md) と [05](../chapters/05-numerics.md) の RC と同じで、正本は `src/Modelica/ModelicaLearningJP/package.mo` です。式は `C*der(v)=(V-v)/R`、R = C = V = 1 なら `der(v)=1-v`、`v(0)=0`、解析解は `v(t)=1-exp(-t)` V です。

<!-- modelica-try-it: RC -->

## 期待する数値

| 見るもの | 値 | 区分 |
| --- | --- | --- |
| 区間と点数 | t = 0〜5 s、502 点 | ブラウザ版で実行した（2026-12-16、Playground v1.28.0-dev.beta.1） |
| t = 5 s の電圧 `v(5)` | 0.993262093 V | 同上 |
| 解析解 `1-exp(-5)` | 0.993262053 V | 計算 |
| 差 | 約 4.0e-8 V | 同上と計算の差 |
| グラフの形 | 0 V から上がり、1 V に近づく。上に凸 | 同上 |

画面のグラフから読めるのは、おもに形です。上の `v(5)` は、結果を CSV にして読んだ値です（手元で 1 回の実行）。本編の `RC` の記録（OpenModelica 1.27.2、CI）は [05](../chapters/05-numerics.md) の数値例にあり、Python の陽 Euler と解析解の比較は [01](../chapters/01-learning-path.md) にあります。3 つは実装が違うので、一致を前提にせず、差を見て比べます。上の差は解析解との差で、版の違いを示すものではありません。
## ブラウザ版でできること・できないこと

| できる | できない、または向かない |
| --- | --- |
| 小さなモデルの翻訳・シミュレーション・グラフ（教材の 7 モデルを実行した） | 再現できる環境の固定（版は Playground が決め、`mise` や CI とは別） |
| MSL を使うモデル（読み込みに数秒かかる） | 実 FMU を使う実験、CI で回す検査（22 章など） |
| 式を書き換えて、すぐ結果を見る | オフラインでの利用（MSL は `libraries.openmodelica.org` から取る） |
| インストールの手間なし | 大きなライブラリ（Buildings など）の取得と実行（試していない） |

開いたファイルはページのメモリにあり、再読み込みで消えます。残したいモデルは、ブラウザからダウンロードして保存します [355]。

## 手元に入れる分かれ目

次のどれかが必要になったら、手元に入れます。入れ方は [02 実行環境](../chapters/02-environment.md) です。

- 教材の本編の数値（OpenModelica 1.27.2）を自分の機械で再現する。
- FMU を書き出して、Python や Rust から動かす（[20](../chapters/20-fmi.md) 以降）。
- 試験や CI と同じ手順で確かめる。

そうでなければ、ブラウザ版で [03 Modelica の文法と方程式](../chapters/03-language.md)、[05 ODE・DAE と数値計算](../chapters/05-numerics.md) まで進めます（`Run` の隣の method で `dassl` と `euler` を替えられますが、試していません）。

## 外部のサイトが変わる・止まったとき

Playground は教材の外のサービスです。版をパスに入れて固定しています（`v1.28.0-dev.beta.1/`。`1.28/` は 2026-12-16 にも更新されていて、`latest/` は master のビルドです [354]）。古い版のディレクトリの保存期間は書かれていません。公式の README は、各ディレクトリが 1 版で、zip を落とせば自分の機械に置けると書きます [929]。1.28 は正式リリースの前で、リリースされたら版を替えます。

動かなくなったときの代わりは次のとおりです。

1. 上の手順 1〜3 のとおり、リンクを新しいタブで開いて `RC` を貼る。
2. それも動かなければ、[02 実行環境](../chapters/02-environment.md) の手順で OpenModelica を手元に入れる。
3. 手元にも入れないなら、[01](../chapters/01-learning-path.md) の Python の図（陽 Euler と解析解）で、結果の読み方だけ先に確かめる。

## Rumoca のブラウザ版

Rust 製のコンパイラ Rumoca にも、公式のブラウザ版があります（[Rumoca Playground](https://cognipilot.github.io/rumoca/) [357]）。使い方は [27 Rumoca](../chapters/27-rumoca.md) の続きとして読んでください。2026-12-16 の確認では、エディタにモデルを貼ると「方程式 1 本・未知数 1 個で balanced」と表示されるところまでは動きましたが、エディタからのシミュレーション（Create Scenario）は、80 秒待っても進みませんでした（原因は【未確認】）。公式ガイドの実行ブロックでは、`Decay` と `RC` が動きました。このページの入口にはしていません。

## この部品のしくみ（サイト版）

サイトのボタンは、押したときにだけ、版を固定した Playground の Simulator を iframe として読み込みます。モデルは URL の `?config=` に入れて渡します（`data:` URL。手引きにはなく、Simulator のソースのコメントにある仕組みです [356]。最新のビルドにも同じ記述があります [930]。将来の約束ではありません）。URL は `src/Modelica/ModelicaLearningJP/package.mo` からビルド時に作ります。iframe は `sandbox="allow-scripts allow-same-origin"` と `referrerpolicy="no-referrer"` だけで動かしています [358]。経緯と代わりの手段は [ADR-0009](../../doc/adr/0009-browser-entry-island.md) にあります。

## 制約と出典

- 確認日: 2026-12-16。数値は手元のブラウザ（Chromium、ヘッドレス）で Playground を操作した 1 回の結果で、CI の記録ではありません。
- 【未確認】: 負荷の上限（手引き [355] と README [929] に数字はない）、Create Scenario が進まない原因（GUI の操作が要り、外部のサイトを自動で操作しない方針で調べていない）、Safari・Firefox での動作（試していません）。解決: 利用条件と保存期間は、公式の記述が無いことを 2026-12-23 に README で確かめた。`?config=` は最新のビルドのソースにもある（約束ではない）。
- [354] [playground.openmodelica.org のルート（版ごとのディレクトリの一覧）](https://playground.openmodelica.org/)（確認日 2026-12-16。`1.28/`・`latest/`・`v1.28.0-dev.beta.1/`（2026-12-04 のビルド）の一覧と、`latest/` が master のビルドであること。固定した版のページ自体は HTTP 200 を確認しただけで、中身は JavaScript が作るので本文は読んでいない。原文を取得して読んだ）。
- [355] [OpenModelica in the Web Browser（User's Guide）](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/webbrowser.html)（確認日 2026-12-16。接続先、ファイルの扱い、機能の制限。原文を取得して読んだ）。
- [356] [Playground の Simulator のソース](https://playground.openmodelica.org/v1.28.0-dev.beta.1/simulator/index.html)（確認日 2026-12-16。`?config=`・`?id=` と設定の形。原文を取得して読んだ）。
- [929] [playground.openmodelica.org の README.html（ルートの一覧に添えられる断片）](https://playground.openmodelica.org/README.html)（確認日 2026-12-23。「各ディレクトリが Web ビルドの 1 版」「`latest/` は master のビルド」「`OpenModelicaCompiler-web-<version>.zip` を落とせば自分で置ける」。利用条件・保存期間・負荷の記述はない。ルートの一覧は 3 版（`1.28/`・`latest/`・`v1.28.0-dev.beta.1/`）と zip 3 つ。原文を取得して読んだ）。
- [930] [Playground の Simulator のソース（latest）](https://playground.openmodelica.org/latest/simulator/index.html)（確認日 2026-12-23。`?config=URL` が `./config.json` を置き換える記述（427〜430 行）。固定した版（[356]）の 422〜425 行と同じ。`1.28/` の中身は固定した版と一致した。原文を取得して読んだ）。
- [357] [Rumoca Playground](https://cognipilot.github.io/rumoca/)（確認日 2026-12-16。タイトル「Rumoca WASM + Monaco Editor」。操作は S121 の記録）。
- [358] [iframe 要素（MDN）](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/iframe)（確認日 2026-12-16。`sandbox`・`loading`・`referrerpolicy` の記述。原文を取得して読んだ）。
