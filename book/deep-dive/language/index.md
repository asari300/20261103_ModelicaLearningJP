# Modelica 言語と道具の掘り下げ資料（入口）

Modelica の言語の部品と、診断・検証・結果の扱いといった道具の実務を、小さなモデルと壊れ方から少しずつ掘り下げる資料の入口です。章（[03](../../chapters/03-language.md)・[04](../../chapters/04-acausal.md)・[06](../../chapters/06-design.md)・[07](../../chapters/07-msl.md)・[09](../../chapters/09-fluid-media.md) ほか）は、RC 数個のモデルを `.mo` に 1 つずつ書く形で止まっています。この資料は、その先で読み手が詰まる所（配列と for で書く、エラーを読む、名前の出どころをたどる、結果を比べる）を、必要になったページだけ降りて読むためのものです。上から順に読む必要はありません。各ページの冒頭に、前提と「ここで分かること」を書きます。

資料の位置づけと、段（L0〜L3）・ページの型は [掘り下げ資料とは](../README.md) にあります。ここでの段の割り当ては、その README の定義にそろえています（後の「段とページの一覧」）。

**書いたページだけが読めます。** 下の一覧で「状態」が「準備中」のページは、まだ書いていません。題・内容・前提・確かめ方の計画だけで、リンクはありません。書いたページから「あり」に変え、リンクを付けます（骨格を作った S248 の時点では、28 ページすべてが準備中でした。S249 で L1-1、S255 で L1-2 と L2-1、S256 で L1-5 と L2-8、S257 で L2-3 と L2-4、S260 で L1-3 と L2-7、S263 で L2-2、S266 で L1-4 と L2-5、S270 で L2-9 と L3-2、S272 で L3-1、S273 で L3-4、S275 で L1-6 と L2-10、S280 で L1-7 と L2-11、S282 で L3-5 と L3-7、S283 で L2-12、S285 で L3-3、S286 で L3-8、S288 で L2-6、S291 で L2-13 を書き、書いたページは 28 で、計画の 28 ページがそろいました）。章は増やさず（36 章のまま）、この資料の決定は [ADR-0013](../../../doc/adr/0013-language-deep-dive-series.md) にあります。ページの計画の元は [`doc/plan/language-deep-dive.csv`](../../../doc/plan/language-deep-dive.csv)、候補の根拠は [教材全体の「欠けている主題」の監査](../../../doc/audit/2026-12-25-curriculum-gaps.md)（候補 B01〜B10）です。

## 知りたいことから降りる

書いたページから、「準備中」をリンクに替えます。

| 知りたいこと | 読むページ |
| --- | --- |
| 多層壁や分割した配管を、同じ式の繰り返しでなく `for` と配列で書くには | [L1-1](l1-1-arrays-for.md)・[L2-1](l2-1-array-rules.md) |
| パラメータの束・列挙型・型の別名を、どう定義して使うか。関数はどこまで書けるか | [L1-2](l1-2-record-enum.md)・[L2-2](l2-2-functions.md) |
| サーモスタットや運転の切り替えを `when` で書くには。滑らかに書き換えるには。状態機械は | [L1-3](l1-3-discrete-events.md)・[L2-7](l2-7-smooth-noevent.md)・[L3-1](l3-1-state-machines.md) |
| `checkModel` が通らない。式が足りない・多い・構造的に特異と言われた。初期化に失敗した | [L1-5](l1-5-read-diagnostics.md)・[L2-8](l2-8-singular-systems.md)・[L2-9](l2-9-init-failures.md)・[L3-2](l3-2-diag-flags.md) |
| 名前がどこから来たのか分からない。`inner` が見つからないと言われた。`redeclare` が通らない | [L2-3](l2-3-name-lookup.md)・[L2-4](l2-4-inner-outer.md) |
| `annotation` は何を決めるのか。単位の警告の意味は。`displayUnit` を替えると式は変わるか | [L1-4](l1-4-annotations.md)・[L2-5](l2-5-units-displayunit.md) |
| 媒体（`Medium`）を替えると何が変わるか | [L2-6](l2-6-media-structure.md)。湿り空気・冷媒・流れの正則化・公称値は、下の「既に書いたページ」から降りる |
| モデルを線形化して極を見るには。伝達関数にするには | [L1-6](l1-6-linearize.md)・[L2-10](l2-10-poles-tf.md) |
| 時系列（スケジュール・CSV）を入力にするには。C の関数を呼ぶには | [L2-11](l2-11-time-tables.md)・[L3-3](l3-3-external-functions.md) |
| 結果ファイルを開いて作図するには。2 つの結果を比べるには。更新で結果が変わったと気づくには | [L1-7](l1-7-result-files.md)・[L2-12](l2-12-compare-results.md)・[L3-6](l3-6-regression-tests.md) |
| 計算が遅い。どこに時間がかかっているか | [L2-13](l2-13-performance.md) |
| 人に渡すモデルに文書を付けるには。ライブラリの命名・版の上げ方は。OMEdit の使い方は。Blocks から部品を選ぶには | [L3-4](l3-4-documentation.md)・[L3-5](l3-5-library-conventions.md)・[L3-7](l3-7-omedit.md)・[L3-8](l3-8-blocks-complex.md) |

## 既に書いたページ（重複を作らない）

次の主題は、すでにほかの資料が書いています。この資料にはページを作らず、書いたページへ降ります。この資料に置くのは、**書き方と直し方**の側だけです。

| 主題 | 既に書いたページ | この資料に置くもの |
| --- | --- | --- |
| 事象の挙動（ゼロ交差・`when` の実行順・サンプルの周期） | [ソルバー L1-7](../solvers/l1-7-dae-events.md)・[ソルバー L1-10](../solvers/l1-10-clocks.md) | 書き方（[L1-3](l1-3-discrete-events.md)・[L2-7](l2-7-smooth-noevent.md)・[L3-1](l3-1-state-machines.md)） |
| 初期化（整合初期値・Newton・ホモトピー） | [ソルバー L1-9](../solvers/l1-9-initialization.md) | 失敗したログの読み方と直し方（L2-9） |
| 構造的特異（Rumoca の拒否の例） | [ソルバー L3-4](../solvers/l3-4-rumoca-solvers.md) | omc の診断から原因の式を絞って直す手順（L2-8） |
| 外部のソルバーを借りる（`external` の文脈） | [ソルバー L3-9](../solvers/l3-9-borrowing-solvers.md) | `external` を書く側（L3-3） |
| `-override` の掃引・FMI の旗 | [最適化 L3-1](../optimization/l3-1-omc-override-sweep.md)・[最適化 L3-2](../optimization/l3-2-fmi-flags.md) | 診断の旗と文面（L3-2） |
| `.mos`・OMPython による自動化 | [最適化 L3-1](../optimization/l3-1-omc-override-sweep.md)・[最適化 L3-5](../optimization/l3-5-om-tools.md) | 置かない |
| 湿り空気の媒体（`MoistAir`） | [hvac L3-1](../hvac/l3-1-moistair-media.md) | 置かない（L2-6 は媒体の構造と選び方だけ） |
| 冷媒の物性（R134a） | [hvac L3-4](../hvac/l3-4-r134a-media.md) | 置かない |
| 気象ファイルの読み込み（`ReaderTMY3`） | [hvac L3-6](../hvac/l3-6-weather-reader.md) | 汎用の時系列入力（L2-11）だけ |
| 流れの正則化・ゼロ流量 | [hvac L2-7](../hvac/l2-7-flow-regularization.md) | 置かない |
| 公称値（`m_flow_nominal`） | [hvac L2-6](../hvac/l2-6-nominal-values.md) | 置かない |
| 単位（SI 型・単位の確認） | [03 章](../../chapters/03-language.md) の式の導出と単位の確認の節 | `displayUnit`・`quantity`・単位の検査（[L2-5](l2-5-units-displayunit.md)） |
| 継承・置換（`extends`・`replaceable`） | [06 章](../../chapters/06-design.md) の継承と置換の節 | 失敗する形と診断（L2-4） |

## 話題の地図

10 の話題に分けた計画です。番号は監査の候補の番号（B01〜B10）です。監査の見積もりは 23 ページで、この計画は 28 ページです。増減の理由は右の列に書きます。

| 候補 | 話題 | ページ | 見積もりとの差 |
| --- | --- | --- | --- |
| B01 | 言語の部品（配列・`for` 方程式・`record`・列挙型・関数・条件付き宣言） | L1-1・L1-2・L2-1・L2-2 | +1: 関数の規則（L2-2）を、配列の規則と条件付き宣言（L2-1）とは別の L2 のページに |
| B02 | 名前の解決・`import`・`inner`/`outer`・`redeclare` | L2-3・L2-4 | 0 |
| B03 | `annotation`・`Documentation`・単位・`displayUnit` | L1-4・L2-5・L3-4 | +1: `Documentation` と UsersGuide を L3 の 1 ページに（coverage の L12 が独立の行） |
| B04 | `Modelica.Media` の使い方 | L2-6 | -1: 湿り空気は hvac L3-1、冷媒は hvac L3-4 が書いた。残りの媒体の構造と選び方だけ |
| B05 | 離散事象の書き方・`noEvent`・`smooth`・状態機械 | L1-3・L2-7・L3-1 | +1: 状態機械（L10）を L3 の 1 ページに |
| B06 | 診断の実践（過不足・構造的特異・初期化・フラグ・最小例） | L1-5・L2-8・L2-9・L3-2 | +1: 初期化の失敗のログの読み方（solvers L1-9 が「まだ扱っていません」と書いた部分）を L2 の 1 ページに |
| B07 | モデルの回帰試験 | L2-12・L3-6 | 0 |
| B08 | 線形化・状態空間・伝達関数・固有値 | L1-6・L2-10 | 0 |
| B09 | 外部データと外部関数 | L2-11・L3-3 | 0（気象の読み込みは hvac L3-6 に降りる） |
| B10 | 道具と設計の実務（`.mat`・性能・規約・OMEdit・部品の選び方） | L1-7・L2-13・L3-5・L3-7・L3-8 | +2: OMEdit（L27）と、Blocks・Complex の部品選び（L31・L21）を独立の行として |

## L0: 章のどこから降りるか

L0 は章そのものです（章の本文は変えません）。章が簡略化している所から、この資料へ降ります。

| 章 | 章が置いている前提 | 降りるページ |
| --- | --- | --- |
| [02 環境](../../chapters/02-environment.md) | OMEdit は入手先の 1 文だけ | L3-7 |
| [03 文法と方程式](../../chapters/03-language.md) | 4 つのモデルを 1 つずつ書く。`record` は使わず、関数は 1 例、`annotation` は `experiment` と `uses`、`when` はサーモスタットの 1 つ。式の数は数えるが、足りないときの直し方は無い | L1-1〜L1-5・L2-1・L2-2・L2-5・L2-8・L3-4 |
| [04 非因果モデリング](../../chapters/04-acausal.md) | `connect` が足す式の数え方。`stream` は名前と 1 つの式 | L2-8（式の数の釣り合い） |
| [06 設計](../../chapters/06-design.md) | `extends`・`replaceable`・`redeclare` は成功する形だけ。`block` の例は `Continuous` だけ | L2-3・L2-4・L3-5・L3-8 |
| [07 MSL](../../chapters/07-msl.md) | 部品の表の 1 行（`StateGraph`・`ComplexBlocks`）。版は `uses` と `loadModel` で要求 | L3-1・L3-5・L3-8 |
| [09 配管と媒体](../../chapters/09-fluid-media.md) | 媒体は一定物性の水 1 種。`inner Modelica.Fluid.System` は 1 行 | L2-4・L2-6 |
| [28 制御](../../chapters/28-controls.md) | PID の調整を時間応答だけで評価する | L1-6・L2-10 |
| [33 検証](../../chapters/33-validation.md)・[35 FMU の流通](../../chapters/35-fmu-distribution.md) | 結果の照合は教材自身の Python 側。モデルの回帰試験の仕組みは無い | L2-12・L3-6 |

## 既存の章の棚卸し

何を簡略化しているかを、行の位置つきで挙げます（2026-12-26 に確かめた行）。

| 場所 | 簡略化している内容 | 扱うページ |
| --- | --- | --- |
| `03-language.md:22` | `record` は「この章では使わない」 | L1-2 |
| `03-language.md:53` | `annotation(...)` の説明は `experiment` と `uses` だけ | L1-4・L3-4 |
| `03-language.md:60` | 関数は `twice` の 1 例だけ | L2-2 |
| `03-language.md:74` | 離散の初期値は `when` の `initial()` だけ。`initial equation` は名前だけ | L1-3・L2-9 |
| `03-language.md:76` | 未知数と式の数え方の節。数え方はあるが、合わないときの直し方は無い | L1-5・L2-8 |
| `03-language.md:151` | よくある誤りと切り分けの節。診断を読む手順は 1 行ずつ | L1-5 |
| `06-design.md:29` | `replaceable`・`redeclare` は動く形だけ。失敗する形は無い | L2-4 |
| `06-design.md:84` | `Blocks` の例は `Continuous.PI` だけ | L3-8 |
| `07-msl.md:21` | `ComplexBlocks` は表の 1 行 | L3-8 |
| `07-msl.md:23` | `StateGraph` は表の 1 行 | L3-1 |
| `09-fluid-media.md:47` | 媒体は一定物性の水 1 種。`inner` は 1 行 | L2-4・L2-6 |
| `02-environment.md:102` | OMEdit は入手先の 1 文だけ | L3-7 |
| `book/deep-dive/solvers/l1-7-dae-events.md:116` | `smooth`・`noEvent` の使い分けは「まだ扱っていません」 | L2-7 |
| `book/deep-dive/solvers/l1-9-initialization.md:115` | `-lv=LOG_INIT` ほかのログの詳しい読み方は「まだ扱っていません」 | L2-9 |

## 段とページの一覧

段は読み手の前提で分けています。L1 は 1 つのモデルで確かめる（初めて書く人。微積分の初歩）、L2 は規則と、壊れ方・直し方（モデルを書いて動かした人）、L3 は道具とライブラリを書く側の作法（omc・MSL・ライブラリの規約）です。全部で 28 ページを計画しています。「確かめ方」の列は omc で実行（MSL 4.1.0 だけで書いたモデル）、壊したモデルを omc に掛けて診断を読む、Python（標準ライブラリだけ）、読むだけ、のどれか（組み合わせもあります）です。

### L1 1 つのモデルで確かめる（7 ページ）

| ページ | 題 | 内容 | 前提 | 確かめ方 | 状態 |
| --- | --- | --- | --- | --- | --- |
| L1-1 | [配列と for 方程式](l1-1-arrays-for.md) | 多層壁や分割した配管を 1 つの for 方程式で書く。配列の宣言・size・fill・sum と、要素ごとの式の数え方（MSL だけのモデルを omc で実行する） | `03-language.md:55`・10 章 | omc で実行（MSL だけ） | あり |
| L1-2 | [record・enumeration・型の別名](l1-2-record-enum.md) | パラメータの束を record にする。列挙型と type の定義を 1 つのモデルで使う。operator record は名前まで | `03-language.md:22` | omc で実行（MSL だけ） | あり |
| L1-3 | [離散事象の書き方](l1-3-discrete-events.md) | when・pre・edge・sample・reinit を 1 つのサーモスタットで書き分ける。事象の挙動そのものは solvers L1-7・L1-10 へ降りる | `03-language.md:74`・solvers L1-7 | omc で実行（MSL だけ） | あり |
| L1-4 | [annotation の読み方](l1-4-annotations.md) | experiment・Icon・Dialog・choices・uses が何を決めるか。式ではなくツールへの指示であることを omc の結果で確かめる | `03-language.md:53` | omc で実行（MSL だけ）・読むだけ | あり |
| L1-5 | [エラーと警告の読み方と最小例への縮小](l1-5-read-diagnostics.md) | 壊したモデルを omc に掛けて診断を読む。最小例への縮小と段階的に足す手順（診断の文面は版で違う） | `03-language.md:151` | 壊したモデルを omc に掛ける | あり |
| L1-6 | [linearize と状態空間の入口](l1-6-linearize.md) | 1 室・2 室と、式で書いた PID の閉ループ（MSL の PID は使わない）を omc の linearize で A・B・C・D にし、手計算の行列と照合する。非線形の室は線形化する点で A が変わる | `28-controls.md:1`・`03-language.md:55` | omc で実行（MSL だけ）・Python | あり |
| L1-7 | [結果ファイルの読み方と作図](l1-7-result-files.md) | omc の結果（CSV と MATv4 の .mat）の形。標準ライブラリだけで .mat を読み、時系列を作図する | `03-language.md:125` | omc で実行（MSL だけ）・Python | あり |

### L2 規則と、壊れ方・直し方（13 ページ）

| ページ | 題 | 内容 | 前提 | 確かめ方 | 状態 |
| --- | --- | --- | --- | --- | --- |
| L2-1 | [配列の規則と条件付き宣言](l2-1-array-rules.md) | 配列の大きさが決まる規則・スライス・パラメータ依存の大きさ。条件付き宣言と if 方程式の釣り合いと、壊れたときの診断 | L1-1 | omc で実行（MSL だけ）・壊したモデルを omc に掛ける | あり |
| L2-2 | [関数の規則](l2-2-functions.md) | 入力・出力・配列を返す関数・純粋な関数・derivative 注釈・record の生成関数。algorithm の代入の規則 | `03-language.md:60`・L1-2 | omc で実行（MSL だけ）・壊したモデルを omc に掛ける | あり |
| L2-3 | [名前の解決と import](l2-3-name-lookup.md) | 名前がどこから来たかを静的な探索の順に追う。import の 4 つの形と、同じ名前が衝突したときの診断 | `06-design.md:11` | 壊したモデルを omc に掛ける・omc で実行（MSL だけ） | あり |
| L2-4 | [inner・outer と置換の落とし穴](l2-4-inner-outer.md) | inner と outer の探索の規則と、inner が無いときの診断。redeclare と constrainedby が失敗する形 | `09-fluid-media.md:47`・`06-design.md:29` | 壊したモデルを omc に掛ける・omc で実行（MSL だけ） | あり |
| L2-5 | [単位と displayUnit](l2-5-units-displayunit.md) | SI 型・unit・displayUnit・quantity の関係と、単位が合わないときの検査。表示の単位を替えても式は変わらないこと | `03-language.md:34` | 壊したモデルを omc に掛ける・omc で実行（MSL だけ） | あり |
| L2-6 | [媒体の構造と選び方](l2-6-media-structure.md) | Medium の中身（状態・基本関数・変数）と、水・不圧縮・理想気体・IF97 の違い。湿り空気は hvac L3-1・冷媒は hvac L3-4 へ降りる | `09-fluid-media.md:47`・hvac L3-1 | omc で実行（MSL だけ） | あり |
| L2-7 | [不連続の滑らかな置き換え](l2-7-smooth-noevent.md) | noEvent・smooth・事象を避ける書き方。切り替えの式を滑らかにしたとき、事象の数と結果がどう変わるか | L1-3・solvers L1-7 | omc で実行（MSL だけ） | あり |
| L2-8 | [式の過不足と構造的特異](l2-8-singular-systems.md) | 方程式が足りない・多い・構造的に特異な形を作り、診断から原因の式を絞って直す。Rumoca の構造的特異は solvers L3-4 へ降りる | `03-language.md:76`・L1-5 | 壊したモデルを omc に掛ける | あり |
| L2-9 | [初期化の失敗を読む](l2-9-init-failures.md) | 初期化が失敗したログの読み方と、start・fixed を足して直す手順。初期化の理論は solvers L1-9 へ降りる | solvers L1-9・L1-5 | 壊したモデルを omc に掛ける・omc で実行（MSL だけ） | あり |
| L2-10 | [極・固有値・伝達関数](l2-10-poles-tf.md) | 線形化した A から極と安定を見る。伝達関数への変換と、ステップ応答の標準ライブラリだけの計算 | L1-6 | Python・omc で実行（MSL だけ） | あり |
| L2-11 | [時系列を入力にする](l2-11-time-tables.md) | CombiTimeTable の補間と外挿・スケジュールの与え方・CSV からの読み込み。気象ファイルは hvac L3-6 へ降りる | hvac L3-6 | omc で実行（MSL だけ） | あり |
| L2-12 | [結果の比較の作法](l2-12-compare-results.md) | 参照結果と許容差。時間軸の違う 2 つの結果を補間して全部の行で最大差を測る。版が替わったときの差の読み方 | L1-7 | Python | あり |
| L2-13 | [性能の測り方](l2-13-performance.md) | 翻訳・コンパイル・実行の時間を分けて測る。モデルの大きさと時間の関係と、プロファイラの読み方 | L1-7 | omc で実行（MSL だけ）・Python | あり |

### L3 道具とライブラリを書く側の作法（8 ページ）

| ページ | 題 | 内容 | 前提 | 確かめ方 | 状態 |
| --- | --- | --- | --- | --- | --- |
| L3-1 | [状態機械](l3-1-state-machines.md) | StateGraph と Modelica の状態機械の文法。同じ切り替えを when・StateGraph・state machine で書き比べる | `07-msl.md:23`・L1-3 | omc で実行（MSL だけ） | あり |
| L3-2 | [診断のフラグと版ごとの文面](l3-2-diag-flags.md) | -d=・-lv=・getErrorString の使い方と、版で変わる診断の文面。鍵になる語で照合する。FMI の旗は optimization L3-2 へ降りる | L1-5・optimization L3-2 | 壊したモデルを omc に掛ける | あり |
| L3-3 | [外部関数](l3-3-external-functions.md) | external の C の関数を Modelica から呼ぶ書き方。引数の渡し方・配列・ExternalObject。ソルバーの借用は solvers L3-9 へ降りる | solvers L3-9・L2-2 | omc で実行（MSL を使わない）・読むだけ | あり |
| L3-4 | [Documentation 注釈](l3-4-documentation.md) | info・revisions・UsersGuide の書き方と、他人が読める形にする作法。ドキュメントの取り出し方 | L1-4 | omc で実行（MSL だけ）・読むだけ | あり |
| L3-5 | [ライブラリの規約](l3-5-library-conventions.md) | 命名規則・Style Guide・conversion・package.order。ライブラリの版を上げるときの約束 | `06-design.md:11`・`07-msl.md:84` | 読むだけ | あり |
| L3-6 | [回帰試験の仕組み](l3-6-regression-tests.md) | ModelicaTest・参照結果・BuildingsPy の考え方と、この教材の CI が結果を照合する方法の読み方（記録とページ・STRICT・観察の 3 つの層、許容の種類、run の読み方） | L2-12・35 章 | 読むだけ・Python | あり |
| L3-7 | [OMEdit の使い方](l3-7-omedit.md) | 図の作成・接続・結果の表示の手順。GUI は手元で確かめないので、公式の手引きを読むだけにする | `02-environment.md:102` | 読むだけ | あり |
| L3-8 | [Blocks と Complex の部品選び](l3-8-blocks-complex.md) | Modelica.Blocks の Logical・Nonlinear・Math・Sources の選び方と、operator record の Complex の入口 | `07-msl.md:21`・`06-design.md:84` | omc で実行（MSL だけ） | あり |

## 実行の区分と版の書き方

数値と診断は、区分を分けて書きます。

| 区分 | 意味 |
| --- | --- |
| 実行した（手元） | この教材のモデルを手元の omc で動かした。コマンドと結果の記録を載せる |
| 実行した（CI） | GitHub Actions の `openmodelica` ジョブ（omc 1.27.2）で動かした。run の番号を書く |
| 合成 | 式から作った数値や、合成データ。実機・実測ではない |
| 未実行 | 動かしていない。仕様や手引きの記述を読んだだけ |
| 未取得 | 出典を取得できなかった。該当の主張は【未確認】 |

- **モデルは MSL 4.1.0 だけで書く**（Buildings・AixLib は要りません）。新しい依存も入れません。モデルは `src/Modelica/language-experiments/<持ち分>/`、記録は `data/language-<持ち分>/`（omc の結果は `provenance.json` に版を書く）に置きます。
- **omc の版**: 手元の omc は 1.28.0-dev.beta.2 で（2026-12-23 から。`omc --version` は `v1.28.0-dev.beta.2+cmake`）、教材と CI が固定するのは 1.27.2 です。手元でだけ回した結果は「1.27.2 では未実行」と書き、1.28.0-dev の結果を 1.27.2 のふるまいとして書きません。
- **CI の 1.27.2 でも回す**: 言語の系列のモデルは marimo のノート `src/marimo/dd_language_<持ち分>.py` の omc のセルとして、既存の `openmodelica` ジョブの marimo の step が 1.27.2 で回し、記録した値と照合します（`.github/` は変えません）。ノートはページと同じセッションで書きます。手順は `doc/sessions/S248-language-deep-dive-skeleton/解説書.md` の「ページを書く人へ」にあります。
- **診断の文面は版で違います**。診断を引用するページは版を併記し、1.27.2 の文面は CI の記録から取ります（取れるまでは「1.27.2 の文面は未確認」）。試験は文面の全文でなく、鍵になる語を見ます。
- **仕様と手引きの出どころ**: Modelica Language Specification 3.6（章立てを 2026-12-26 に取得）と、OpenModelica User's Guide の 1.27 版・開発版（目次を 2026-12-26 に取得）です。ページは読んだ範囲を出典の節に書き、読んでいないものは【未確認】とします。
- **OMEdit（GUI）は手元で確かめません**。L3-7 は公式の手引きを読むだけにします。

## 表記

| 言葉 | 意味 |
| --- | --- |
| 診断 | omc が `checkModel`・`simulate` で返す、エラー・警告・通知の文面 |
| 最小例 | 同じ診断を出す、最も小さいモデル（元のモデルから縮めたもの） |
| 釣り合い | 方程式の数と未知数の数が等しいこと（03 章の数え方） |

## 動かして学ぶ・確かめる問い

どちらもページを書いたあとに足します（既存のソルバー・最適化・hvac の資料と同じ型。`tests/test_deep_dive_shape.py` が型を、各ページの試験が数値を見ます）。書いたページの分だけ、下の表にあります。

### 動かして学ぶノート

値を動かして確かめるノート（marimo）です。起動の仕方は [`src/marimo/README.md`](../../../src/marimo/README.md) にあります。サイトには載せません。omc のセルを持ち、CI の 1.27.2 でも回します。

| 主題 | 対応ページ | ノート |
| --- | --- | --- |
| 壁を N 個のセルに分けたときの式と変数の数、誤差の次数、壊したモデルの診断 | [L1-1](l1-1-arrays-for.md) | `src/marimo/dd_language_arrays.py` |
| 3 つの層を record の表と列挙型で書く式と変数の数、スライスと条件付き宣言の式の数、壊したモデルの診断 | [L1-2](l1-2-record-enum.md)・[L2-1](l2-1-array-rules.md) | `src/marimo/dd_language_arrays.py`（L1-1 と同じノート） |
| 層の数を替えた壁のコンダクタンスと時定数（関数 wallG）、関数を微分させる 6 つの形、関数の中に書けない形の診断 | [L2-2](l2-2-functions.md) | `src/marimo/dd_language_arrays.py`（L1-1 と同じノート） |
| 誤りの種類ごとの診断の段、縮小の各段の式と変数の数、式と未知数の対応（最大マッチング）、接続の誤りの結果 | [L1-5](l1-5-read-diagnostics.md)・[L2-8](l2-8-singular-systems.md) | `src/marimo/dd_language_diag.py` |
| 名前を 5 か所に宣言したときの探索の順・import の 4 つの形・壊れた名前の診断、近い inner を読む部屋の温度・置換の落とし穴、4 つの媒体の同じ点の `h`・`d`・`cp` と圧力を上げたときの動き | [L2-3](l2-3-name-lookup.md)・[L2-4](l2-4-inner-outer.md)・[L2-6](l2-6-media-structure.md) | `src/marimo/dd_language_names.py` |
| サーモスタットの帯と入切・事象の数、`pre`・`edge`・`reinit` の結果、事象を作らない書き方の事象・刻み・棄却の数、`when`・`StateGraph`・17 章の状態機械の入切の時刻、`Hysteresis`・`OnOffController`・`Limiter` と式で書いた形の結果と式の数、`Complex` のゲインと位相 | [L1-3](l1-3-discrete-events.md)・[L2-7](l2-7-smooth-noevent.md)・[L3-1](l3-1-state-machines.md)・[L3-8](l3-8-blocks-complex.md) | `src/marimo/dd_language_events.py` |
| 注釈だけを替えた同じ式の部屋の結果・`experiment` の既定・`Evaluate` と `-override`、単位の型の部屋と度 C の罠、単位の検査の警告、`Documentation` を付けた部屋の結果と取り出した `info` | [L1-4](l1-4-annotations.md)・[L2-5](l2-5-units-displayunit.md)・[L3-4](l3-4-documentation.md) | `src/marimo/dd_language_units.py` |
| 手で書いた A・B・C・D と omc の線形化の差、状態の並び、線形化する点で変わる A、P・PI の極とステップ応答、2 つの結果（行も時刻も違う）を補間して比べる許容・補間・比べる量 | [L1-6](l1-6-linearize.md)・[L2-10](l2-10-poles-tf.md)・[L2-12](l2-12-compare-results.md) | `src/marimo/dd_language_analysis.py` |
| MSL 4.1.0 の写しを数えた記録、この教材のライブラリが約束を守る表、名前・`package.order`・変換の規則の判定、OMEdit の手引きを数えた記録（読むだけのページで、omc のセルは無い）、壁の大きさごとの段の時間（記録を読む。測り直さない）・設定ごとの時間・繰り返しの開き | [L3-5](l3-5-library-conventions.md)・[L3-7](l3-7-omedit.md)・[L2-13](l2-13-performance.md) | `src/marimo/dd_language_tools.py` |
| omc の結果ファイル（csv と MATv4 の `.mat`）の列・`dataInfo`・同じ時刻の行・`variableFilter`、表を入力にする室の補間・外挿・開始時刻・ファイルの形式・壊した表の診断 | [L1-7](l1-7-result-files.md)・[L2-11](l2-11-time-tables.md) | `src/marimo/dd_language_data.py` |

### 確かめる問い

| 持ち分 | ファイル | 種類 | 問いの数 |
| --- | --- | --- | --- |
| 配列と for 方程式・record と列挙型・配列の規則・関数の規則（L1-1・L1-2・L2-1・L2-2） | [exercises/arrays.md](exercises/arrays.md) | 手計算・実行・誤り | 12 |
| 診断の読み方・式の過不足と構造的特異（L1-5・L2-8） | [exercises/diag.md](exercises/diag.md) | 手計算・実行・誤り | 6 |
| 名前の解決と import・inner・outer と置換・媒体の構造（L2-3・L2-4・L2-6） | [exercises/names.md](exercises/names.md) | 手計算・実行・誤り | 9 |
| 離散事象の書き方・不連続の滑らかな置き換え・状態機械・Blocks と Complex（L1-3・L2-7・L3-1・L3-8） | [exercises/events.md](exercises/events.md) | 手計算・実行・誤り | 11 |
| annotation の読み方・単位と displayUnit・Documentation 注釈（L1-4・L2-5・L3-4） | [exercises/annot.md](exercises/annot.md) | 手計算・実行・誤り | 9 |
| linearize と状態空間の入口・極・固有値・伝達関数・結果の比較の作法（L1-6・L2-10・L2-12） | [exercises/analysis.md](exercises/analysis.md) | 手計算・実行・誤り | 9 |
| ライブラリの規約・OMEdit の使い方（L3-5・L3-7） | [exercises/tools.md](exercises/tools.md) | 手計算・実行・誤り | 6 |
| 結果ファイルの読み方と作図・時系列を入力にする（L1-7・L2-11） | [exercises/data.md](exercises/data.md) | 手計算・実行・誤り | 6 |

## この資料の数値

数値例はこの教材で実行したモデルの出力です。モデルは `src/Modelica/language-experiments/`、結果は `data/language-<名前>/` にあり、MSL 4.1.0 だけで動きます。Python を使うときは標準ライブラリだけで、`src/Python/language/<名前>.py` に置きます。omc の結果は版と実行のコマンドを添えて記録に残します。公式の記述（仕様・手引き）は出典の番号と確認日をつけて、実行した結果と分けて書きます。確かめていないことは【未確認】と書きます。
