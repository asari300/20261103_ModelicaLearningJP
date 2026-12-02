# S097 本編の読み取りレビュー A（前半の 10 章、2026-12-03）

対象: main 9bc0eec。S094 の全体レビューが本文を読めなかった章のうち、01・02・03・04・06・07・12・14・16・17 章の本文と演習、対応する図のモジュール・データ・ノートブック・図解のソース・章の試験・`catalog/libraries.json`。S098 のレビュー役（18・19・20・23・24・27・29・30・31・34・35 章）とは持ち分が重ならない。レビュー役は本文・コード・試験・設定を直していない（確かめるための一時変更は `git checkout` で戻し、`git status --porcelain` が空に戻ったことを毎回確かめた）。外部モデルのレビューは保留のまま、行っていない。

## 要約

| 重さ | 件数 | 確かめたもの | 論証だけのもの |
| --- | --- | --- | --- |
| 高 | 0 | 0 | 0 |
| 中 | 2 | 2（M1・M2） | 0 |
| 低 | 9 | 7（L2・L4〜L9） | 2（L1・L3） |
| 要確認 | 1 | - | - |

- 高は 0 件。10 章すべての本文と演習を最初から最後まで読み、式・数値・単位・符号の誤りは見つからなかった。数は、手元の `omc` 1.27.2 の `checkModel`（8 モデル、本文の「ground を外すと 21 と 21」を含む）、図のモジュールの出力、手計算、CI のログ（`gh run view --log`、読み取りだけ）で突き合わせ、すべて一致した（下の「確かめたこと」）。
- 中の 2 件はどちらも「守る仕組み」と「本文の内部の食い違い」。M1 は 12 章の許容差の基準が、本文の定義（時刻ごとの差の最大）と、数値例・演習・ノート・図解が使う値（t = tau の 1 点）で違い、演習 12 の解答 4 が定義どおりに読むと逆になる（実測の最大差は 0.285 で、t = tau の 0.072 の約 4 倍）。M2 は、「実在のファイルから」と書いたコードの抜粋（03・04・06・07 章の 8 ブロック）を `.mo` と突き合わせる試験が無く、`package.mo` の式を書き換えても試験が落ちない。
- 試験の改変は 20 件。落ちたもの 8、落ちなかったもの 12（K2・K4・K5・K6・K7・K11・K12・K15・K16・K18・K19・K20。下の「改変の結果」）。落ちなかった 12 件のうち、`CLAIMS` や試験が相手にしていない型は S094 の M2 と 12 章の既知（wave2）に当たる。
- 実行したもの（手元）: `omc` 2 回（`checkModel` 計 9 モデルと `getVersion`）、`build_figures.py --check`、章の試験、`basics.py`・`fig_rankine_balance.py`・`env_inventory.py`・`model_counts.py` ほか。`gh run view`（読み取り）4 回、GitHub の API 3 回と仕様のページ 2 枚の読み取り（配布元の事実の確かめ直し）。Actions は起動していない。
- 全体の数え方: ID は M（中）・L（低）・Q（要確認）、改変の ID は K。確かめた=再現の手順を動かした。論証=読んで考えただけ（CLAUDE.md 6 節により、直す前に失敗する試験で再現する）。

## 指摘

| ID | 重さ | 観点 | 場所 | 何が起きるか | 確かめ | 再現の手順 | 直すなら |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M1 | 中 | 1 | `book/chapters/12-ibpsa.md:48`・`:55`・`:113`、`book/exercises/12-ibpsa.md:51`、`src/marimo/ch12_ibpsa_core_and_derivatives.py:240`、`book/figures/explainers/ch12-ibpsa-core-and-derivatives.src.html:65` | `:48` は波形の検査の許容差を「時刻 t の割合の差の最大値」と定義する。ところが数値例（`:55`）・演習 12 の解答 4（`:51`）・ノート（`:240`）・図解（`:65`）が使う違いの大きさは t = tau の 1 点（0.632 − 0.560 = 0.072）。完全混合 1 個と 5 個の差の最大は 0.285（t = 0.477 tau）で、`:113` の「5 個は赤との差が小さい」は図（最大 0.285）と合わない。定義どおり最大値で検査すれば許容差 0.1 でも検出でき、解答 4 の「0.1 では見逃す」は逆になる。 | 確かめた（実行） | 下のコード 1 を一時ファイルにして `python3` で実行。出力は `0.28536... 0.477 ...` | `:48` を「検査する時刻（ここでは t = tau）の割合の差」にそろえ、`:113` の文を「t = tau では差が小さい」に。最大値を使うなら 0.285 に直し、解答 4 の許容差の 0.05・0.1 の判定も直す |
| M2 | 中 | 3 | `book/chapters/03-language.md:36`・`:114`、`04-acausal.md:56`・`:89`、`06-design.md:33`・`:86`、`07-msl.md:68`（コードの抜粋 8 ブロック）と `tests/test_modelica_model_counts.py`・`test_ch04_*.py`・`test_ch06_*.py`・`test_ch07_*.py` | 本文は「`RC` の全文です（実在のファイルから）」のように `package.mo` と `ThermalPlant.mo` の抜粋を載せる。今は 8 ブロックのうち 7 ブロックが 1 文字ずつ一致し、残る 1 つ（06 章 `:33`）は 54・56・58 行目の抜粋（L7）。しかし試験は式と接続集合の「数」だけを見て、本文の抜粋と `.mo` の突き合わせは無い。`package.mo` の式を変えても試験は落ちず、本文の「実在のファイルから」の保証が切れる。 | 確かめた（改変 K6・K7） | `package.mo:10` の `C*der(v)=(V-v)/R;` を `(V-v)*R` に替え、`python3 -m unittest tests.test_ch02_environment tests.test_ch04_connection_equations tests.test_ch06_package_structure tests.test_ch07_msl_usage tests.test_modelica_model_counts` は 56 件 OK。`package.mo:60` の `pipe.port_a` を `port_b` にしても OK | 各章の ```` ```modelica ```` ブロックが `package.mo`・`ThermalPlant.mo` の連続した行か（抜粋なら本文に「抜粋」とある）を見る試験を 1 つ |
| L1 | 低 | 2 | `book/chapters/02-environment.md:26`・`:59`、`mise.toml:21`〜`:27`、`.github/workflows/ci.yml:36`〜`:37` | 「`mise run check` が core の試験で、CI の `core` ジョブと同じ検査」。CI の `core` ジョブは 4 つの step（伏せ字の規則・core の試験・静的検査・`check_docs.py`）だが、`mise run check` は初めの 3 つだけ（`check_docs.py` は別のタスク `docs:check`）。`mise run check` が通っても CI の `core` が通るとは限らない。`mise.toml:22` の説明文も同じ書き方。 | 論証（2 ファイルの照合） | `ci.yml:36`〜`:37` と `mise.toml:23`〜`:27` を並べる | 「CI の `core` ジョブの 4 つのうち 3 つ。`check_docs.py` は `mise run docs:check`」 |
| L2 | 低 | 2 | `book/chapters/04-acausal.md:170` | 「MSL v4.0.0 の 14 ファイルは手元の 4.0.0+maint.om・4.1.0+maint.om と同じ内容でした」。S080 の作業記録は「4.1.0+maint.om とは 13 ファイルが `cmp` で同一」と書き、1 ファイルは違う。手元で確かめると違うのは `Fluid/Interfaces.mo` の 1 行（`:476`、`SI.Temperature[n] Ts` が `Medium.Temperature[n] Ts`）で、`FluidPort` と本文の式の数には響かない。 | 確かめた | `diff "Modelica 4.0.0+maint.om/Fluid/Interfaces.mo" "Modelica 4.1.0+maint.om/Fluid/Interfaces.mo"`（`~/.openmodelica/libraries/` の下）。電気・熱の 8 ファイル（`Resistor.mo`・`Capacitor.mo`・`Ground.mo`・`ConstantVoltage.mo`・`OnePort.mo`・`HeatCapacitor.mo`・`ThermalConductor.mo`・`FixedTemperature.mo`）は `cmp` で同一（13 の残りは未照合。S080 の記録が 13 と書く） | 「13 ファイルが同じで、`Fluid/Interfaces.mo` だけ 1 行違う（4.1.0）」 |
| L3 | 低 | 2 | `book/chapters/17-other-domains.md:141`、`src/marimo/ch17_domain_map.py:6`、`book/figures/explainers/ch17-domain-map.src.html`（「9 件のライブラリの動作 未実行」） | 「周辺分野の 9 件は取得も実行もしていない（未実行）」。しかし 9 件の 1 つの MSL は、16 章の表 2（`16-library-comparison.md:74`・`:82`）で「CI 実行（教材のモデル）」の 1 件で、CI の `openmodelica` ジョブが `omlibrary` ごと読み込んでいる。ノートの `:6` は同じ文の中で「9 件はどれも…CI にも無い（CI で動かしたのは MSL を読む教材のモデルだけ）」と自分と食い違う。 | 論証（本文どうし） | 16 章 `:74` と 17 章 `:141` を並べる | 「9 件のうち MSL は CI が読み込む（16 章）。残る 8 件は取得も実行もしていない」 |
| L4 | 低 | 5 | `book/chapters/01-learning-path.md:49`〜`:51`、`book/index.md:5`〜`:7` | 3 つのコースのどれにも 17・18・19 章が入らない（実務は 11〜16 と 20〜22 と 28〜33、研究は 23〜27 と 34〜36）。01 章の地図には 17・18・19 章の行（`:87`〜`:89`）があり、図解とノートもあるが、学習経路の案内には現れない。計画（`doc/plan/book.md:21`）も同じ。意図なら説明が要る。 | 確かめた（列挙） | `book/index.md:5`〜`:7` の章番号を全部書き出すと、17・18・19 が無い | 17〜19 章を実務に足すか、「どの経路にも入らない補足の章」と 01 章に 1 文（ユーザーの判断） |
| L5 | 低 | 3 | `book/chapters/01-learning-path.md:67`〜`:116`（地図のノート列） | 地図の「ノート」列（35 個）は、バッククォートで書いたパスで、リンクではないので、`validate_repository.py` の切れ検査に掛からない。`tests/test_marimo_notebooks.py` も、地図のパスと実在は見ない。今は 35 行すべて実在する（確認済み）が、1 文字の打ち間違いは通る。 | 確かめた（改変 K15） | `01-learning-path.md:70` の `ch05_euler_stability.py` を `ch05_euler_stabilty.py` に替え、`python3 -m unittest tests.test_marimo_notebooks tests.test_book_shape tests.test_book_figures tests.test_book_commands`（42 件）と `scripts/validate_repository.py`（0 errors）が通る | ノート列を相対リンクにする（`validate_repository.py` が見る）。または地図のパスの実在を見る試験 |
| L6 | 低 | 1 | `book/chapters/01-learning-path.md:41`、`book/exercises/01.md:45` | 「`basics.csv` の 2 行目・3 行目と同じ」。`basics.csv` の 1 行目は見出し、2 行目は t = 0 で、0.02 V と 0.0396 V の行はファイルの 3 行目・4 行目。データの行として数えるなら合う（1 行目 t = 0）。どちらで数えるか書いていない。 | 確かめた | `head -4 data/basics/basics.csv` | 「データの 2 行目・3 行目（t = 0 を 1 行目とする）」または「3 行目・4 行目」 |
| L7 | 低 | 2 | `book/chapters/06-design.md:33`〜`:37`、`:39` | `FluidCircuit` の抜粋は `package.mo` の 54・56・58 行目だけで、55 行目の `inner ...`、57 行目の `sink` を略すが、略したと書かない。直後の `:39` は「3 つの部品へ `redeclare` します」と書くが、抜粋の `redeclare` は 2 つ（`source`・`pipe`）。読者が数えると合わない。 | 確かめた | `sed -n 34,36p 06-design.md` の 3 行を `grep -nxF` で `package.mo` に当てると 54・56・58 行目 | 抜粋に `...` の行を足す、または `:39` に「`sink` も同じ」と書く |
| L8 | 低 | 1 | `book/chapters/16-library-comparison.md:131`、`book/exercises/16-library-comparison.md:19`・`:42` | 「表の Buildings の版（14.0.0、MSL 4.1.0 の宣言）」。本文の表 1（`:57`）に 14.0.0 は無い（列は MSL 宣言の「開発版15.0.0宣言」）。14.0.0 は `catalog/libraries.json` の `version_checked`（README release）で、`catalog/libraries.md` の列にしか無い。表だけ見る読者は 14.0.0 を探せず、15.0.0 と混ざる。 | 確かめた | `grep -n "14.0.0" book/chapters/16-library-comparison.md`（`:131` だけ） | 「カタログの確認版 14.0.0（`libraries.json`）、MSL 宣言は開発版 15.0.0」と書く |
| L9 | 低 | 5 | `book/chapters/11-buildings.md:48`、`12-ibpsa.md:53`・`:55`、`13-aixlib.md`（cp の 0.38 %） | 「cp 4200 と 4184 の 0.38 %（700 W と 697.3 W）」が 11・12・13 章の 3 章、「完全混合 1 個と 5 個が t = tau で 0.632 と 0.560」が 11・12 章に出る。12 章は 11 章の値の再掲と書いている（出典の明記あり）ので害は小さいが、改めるなら 1 か所に。 | 確かめた（grep） | `grep -l "0.38 %" book/chapters/*.md` | 12・13 章は 11 章へのリンクと 1 文にする（字数の超過も減る） |

コード 1（M1 の再現。リポジトリの外の一時ファイルにして、リポジトリの直下から実行）:

```python
import sys
sys.path.insert(0, 'src/Python/figures')
import fig_pipe_heat_transport as f
tau = f.delay(f.pipe.solve())
print(max((abs(f.mixed_step(i * tau / 1000, tau, 1) - f.mixed_step(i * tau / 1000, tau, 5)), i * tau / 1000 / tau) for i in range(1, 6000)))
print(f.mixed_step(tau, tau, 1), f.mixed_step(tau, tau, 5))
```

出力は `(0.28536058471303183, 0.477)` と `0.6321205588285577 0.5595067149347877`。

## 要確認（確信が持てないもの）

| ID | 何を疑うか | 何を見れば決まるか |
| --- | --- | --- |
| Q1 | `RoomControl` の `heater` は `discrete Boolean heater(start=false, fixed=true)`（`package.mo:43`）で、さらに `when` の `initial()` で最初の値を与える。03 章 `:74`・表（`:108`）は初期条件を 1（`T` だけ）と数え、演習 03 のヒント 4（`:55`）は「`fixed=true` の数が初期条件の数」と書く。ヒントの規則で `RoomControl` を数えると 2 になり、表の 1 と食い違う（演習が問うのは `SpringMass` だけなので、読者が `RoomControl` に当てはめたときだけ）。`heater` の `fixed=true` と `initial()` の二重の指定が仕様どおりか、OpenModelica がどう扱うかは確かめていない。 | 仕様 3.6 の 8.6 節（初期化）の離散変数の扱い。`omc` で `RoomControl` の `heater` の `fixed` を外した `checkModel` と初期化の出力 |

## 改変の結果（試験の実効性）

「守っているはずの値や文」を 1 か所変え、指定の試験・検査を動かし、`git checkout -- <file>` で戻した。20 件、毎回 `git status --porcelain` は空に戻った。

「5 本」は `tests.test_ch02_environment tests.test_ch04_connection_equations tests.test_ch06_package_structure tests.test_ch07_msl_usage tests.test_modelica_model_counts`（56 件）。

| # | 変えた場所 | 動かしたもの | 結果 |
| --- | --- | --- | --- |
| K1 | `mise.toml:11` の `go` の `1.27.2` を `1.27.3` | `tests.test_ch02_environment` | 落ちた（表と `mise.toml` の照合） |
| K2 | `02-environment.md:15` の「CI の Python は 3.12」を 3.11 | 同上 | 落ちない（試験は `ci.yml` の 3.12 を見るが、本文の同じ文は見ない） |
| K3 | `03-language.md:108` の `RoomControl` の初期条件 1 を 2 | `tests.test_modelica_model_counts` | 落ちた |
| K4 | `03-language.md:143` の表の「23 と 23」を「24 と 24」 | 5 本 | 落ちない（試験は `:123` の別の文の「23 の式と 23 の変数」だけを見る） |
| K5 | `04-acausal.md:108` の `0.1 K/s` を `0.2 K/s` | 5 本 | 落ちない（試験は演習側の `0.1 K/s` だけを見る） |
| K6 | `package.mo:10` の `C*der(v)=(V-v)/R;` を `(V-v)*R;` | 5 本 | 落ちない（M2。03 章 `:36` の「全文」と食い違う） |
| K7 | `package.mo:60` の `pipe.port_a` を `pipe.port_b` | 5 本 | 落ちない（接続集合の大きさが変わらない） |
| K8 | `package.mo:57` の `sink` の `redeclare package Medium=Medium, ` を外す | 5 本 | 落ちた（2 件。`redeclare` の数 1 と 3） |
| K9 | `04-acausal.md:77` の `source` の式 4 を 5 | 5 本 | 落ちた（1 件） |
| K10 | `07-msl.md:82` の「72 と 72」を「73 と 73」 | 5 本 | 落ちた（文字列の存在） |
| K11 | `12-ibpsa.md:55` の `0.560` を `0.570` | `build_figures.py --check` | 落ちない（12 章は `CHAPTERS` に無い。既知: wave2 `:128`） |
| K12 | `14-clara.md:74` の表の `6135` を `6125` | 同上 | 落ちない（M2 の型。`:76` に同じ `6135` がある） |
| K13 | `16-library-comparison.md:62` の VCLibPy の `BSD-3-Clause（README記載）` を `MIT（README記載）` | 同上 | 落ちた（表の全体を `CLAIMS` にしている） |
| K14 | `17-other-domains.md:42` の `ライセンス 5/9` を `6/9` | 同上 | 落ちた（`CLAIMS not found: '5/9'`） |
| K15 | `01-learning-path.md:70` の地図のノートのパスを 1 文字誤記 | `test_marimo_notebooks`・`test_book_shape`・`test_book_figures`・`test_book_commands`（42 件）、`validate_repository.py` | 落ちない（0 errors。L5） |
| K16 | `01-learning-path.md:67` の「道具 9」を「道具 8」 | 同じ 4 本 | 落ちない（地図の説明文は守る相手が無い） |
| K17 | `requirements-fmi.txt:3` の `==` を `>=` | `tests.test_ch02_environment` | 落ちた（2 件。固定した数 19） |
| K18 | `06-design.md:18` の表の `8 行` を `7 行` | 5 本 | 落ちない（試験は `:102` の数値例 1 の表を見る） |
| K19 | `01-learning-path.md:41` の `0.0396` を `0.0386` | `build_figures.py --check` | 落ちない（数値例の手計算の途中の値は `CLAIMS` に無い） |
| K20 | `exercises/12-ibpsa.md:51` の解答の 0.05 と 0.1 を入れ替え | 同上 | 落ちない（12 章の演習は `CHAPTERS` に無い。既知: wave2 `:128`） |

落ちた 8（K1・K3・K8・K9・K10・K13・K14・K17）、落ちなかった 12（K2・K4・K5・K6・K7・K11・K12・K15・K16・K18・K19・K20）。落ちなかった 12 件の内訳:

- S094 の M2 の型（別の場所に同じ数字がある、数でなく文字を見ない）: K4・K5・K12・K18・K19（5 件）。
- 12 章を守る `CLAIMS` が無い（既知）: K11・K20（2 件）。
- 本文の説明文・パスと相手のファイルの突き合わせが無い: K2・K15・K16（3 件）。
- `.mo` の式・配線と、本文の抜粋の突き合わせが無い（M2）: K6・K7（2 件）。

落ちた 8 件は、表と設定ファイル・`.mo` の数の突き合わせ（K1・K3・K8・K9・K17）、固有の文字列（K10）、表の全体や固有の数字を `CLAIMS` にしたもの（K13・K14）。

## 章をまたぐ食い違い

10 章の中と、S094 が読んだ主軸の章（05・08・09・10・25・26・28・32・33・36）との間で、同じ量を突き合わせた。

| 量 | 10 章の側 | 主軸の側 | 食い違い |
| --- | --- | --- | --- |
| RC（R=C=V=1、dt=0.02）の最大誤差 | 01 章 0.00371 V、251 行 | 05 章の表の 0.00371（`basics.py` と同じ値） | なし |
| 熱容量モデル（C=1000、G=10、293.15 K、283.15 K） | 03・04 章（100 W、0.1 K/s） | 08 章（1000 J/K、10 W/K、293.15 K、283.15 K） | なし（`package.mo` の同じ `HeatCapacity`） |
| `RCComponents`・`HeatCapacityComponents` の式 | 03・04・07 章（23/23、12/12、`SpringMassComponents` 23/23、`FluidCircuit` 72/72） | 08 章の判定（ばね 1e-3 m、熱 1e-3 K）は 07 章 `:82` の許容差（`verify_results.py` の 1e-4・1e-3）と一致 | なし。run は 03・04 章が 46891730483、07 章が 46892562086（どちらも 13 ジョブ成功） |
| 配管 14.62 kg/s、1.337 s、cp 4184/4200 | 12 章（0.38 %、697.3 W、0.632、0.560） | 09・11 章（同じ値） | なし（再掲。L9） |
| `t_run` 12 s と内訳 | 16・17 章（3.4 s と 0.12 s、残り 8.48 s） | `doc/reports/STATUS.md:14`、`src/Modelica/external/README.md:30`（12 秒、3.4 s、0.12 s） | なし |
| カタログの件数 9/15 など | 16・17 章（ライセンス 9、MSL 6、ツール 2、依存 4、FMI 1、CI 2） | 34 章（ライセンスの欄 9/15） | なし |
| CI のジョブ数 | 02 章（13）、01 章の行 | 30・31 章ほか本文に「12 ジョブ」は無い | なし（`CLAUDE.md` 3 節も 13） |
| MSL の版 | 03・04・07 章（要求 4.0.0、読み込み 4.1.0 と明記） | 09・10 章（手元で 4.0.0 と書く） | 既知（wave2 群 j）。16 章 `:23`・`:74`・`:154` の「4.0.0 を読む」も同じ型 |
| OpenModelica 1.27.2 | 02・03・04・07 章 | 19 章（1.27.2、2026-10-30） | なし（GitHub の API で 2026-10-30 を確認） |
| 学習経路 | 01 章（初級・実務・研究） | `book/index.md:5`〜`:7`（同じ） | 17〜19 章がどこにも入らない（L4） |
| 「9 件は未実行」 | 17 章 `:141` | 16 章 `:74`（MSL は CI 実行） | L3 |

同じ量で値が違い、読者を誤らせるもの: 見つからなかった（上の「なし」以外の 3 行は、表現の揺れか方針で、数値の食い違いではない）。

## 既知として済ませた点（新しい指摘に数えない）

1. MSL の版 4.0.0 と 4.1.0 の書き分け（03 `:171`、04 `:170`、07 `:154`、12 `:75` の表、16 `:23`・`:74`・`:154`）: wave2 群 j。
2. 一次情報が要旨のみ（06 [203]、12 [2][20][70]〜[77]、14 [57][58][59]、16 [120]〜[123]、17 [6][7][23]〜[27]。14 の [59] は Wikipedia）: wave1b 群 c、wave2 群 c。
3. `.mo` の無い章（12・14・16・17）と、説明用スニペットの未実行（03 の `twice`・`Tank`・`Bad`、04 の 3 端子・`Bad` コネクタ、06 の `Source`・`Consumer`）: wave2 群 a（U05・U07・U09）。本文は未実行と明記している（03 `:57`、04 `:34`・`:144`、06 `:49`・`:140`）。
4. 12 章（と 13 章）の数値を守る `CLAIMS` が無い（K11・K20）: wave2 `:128`。
5. CI の `checkModel` の印字がリポジトリに無い（03・04・07 の run ID の文字列）: wave2 `:135`。今回、`gh run view 46892562086 --log` で `openmodelica` ジョブの印字（1/1、2/2、1/1、2/2、72/72、23/23、23/23、12/12）と「4.1.0 is used instead」の通知が本文どおりと確かめた。
6. 字数の超過（01・12・14・16・17 章ほか）: wave2 群 k、wave3 `:211`。
7. S094 の M2（`CLAIMS` が連結した文字列を見る。S095 が 05・34・36 章だけ行ごと）の同じ型: K4・K5・K12・K18・K19。
8. `model_counts.py` が `output` を数えない（`test_ch06_package_structure.py` が迂回している）: S094 の既知 13。
9. Windows・macOS で動くか、OpenModelica 1.27.1 と 1.27.2、`mise install --locked` の bun・pnpm（02 章）: wave2 U01〜U03。
10. 03 章の `fixed` の既定と注釈、04 章の内訳が 1 本ずつ対応するか・階層をまたぐ接続の符号、06 章の `inner`・`outer`、07 章の `Examples` の質と `getLoadedLibraries`: wave2 U04・U06〜U08・U10・U11。
11. 12 章の取り込みの手順・他のクラス・許容差の下限、16 章の `t_run` の内訳 8.48 s、17 章の他のライブラリのコネクタ: wave2 U18〜U20・U27・U28。
12. 01 章の仕様 1 章の本文が未取得、14 章の ClaRa の最新の版と OpenModelica での動作: wave1b U01・U09。
13. ClaRa・VCLib のカタログの空欄、MSL・HTSE・ModelicaGym の欄を埋めるか（16 章 `:95`・`:153`）: wave2 群 d（U26）。
14. 02 章・ノートの `omc --version` が開いただけで走る例外: S094 の L8（S095 が README に明記）。

14 件。

## 確かめたこと（問題の無かったもの）

- `scripts/build_figures.py --check`: 23 モジュール・120 ファイル・差分 0・誤り 0（実行した、手元）。
- 手元の `omc` 1.27.2 を 2 回（`checkModel`）。`ModelicaLearningJP` の `RC` 1/1、`SpringMass` 2/2、`HeatCapacity` 1/1、`RoomControl` 2/2、`RCComponents` 23/23、`SpringMassComponents` 23/23、`HeatCapacityComponents` 12/12、`FluidCircuit` 72/72。04 章 `:152` の「`ground` を外すと 21 変数と 21 本」（本文は説明用で未実行と書く）は、実際に 21/21 で `completed successfully` だった（解けるかは別の問題。演習 04 の問題 3 と合う）。`getVersion(Modelica)` は `loadModel(Modelica, {"4.0.0"})` の後で `"4.1.0"`、通知の文も本文のとおり。
- CI の記録（`gh run view`、読み取り）: run 46892562086 の `openmodelica` ジョブのログに、上の 8 つの印字、通知の文、`omlibrary` の Modelica 3.2.3・4.0.0+maint.om・4.1.0+maint.om があった。run 46897821491（02 章）と 46891730483（03・04 章）は 13 ジョブすべて成功、run 42466555449（16 章）は 12 ジョブ成功。
- 01 章: `basics.py --output` の実行は `rows=251 max_error=0.00370976`、`cmp` で `data/basics/basics.svg` と同一（実行した）。`1-0.98^50 = 0.63583`、解析解 0.63212、差 0.00371、縦 0.7 px。地図の 35 行は、章・図解・ノートのファイルが全部実在し、章番号と題が合う。
- 02 章: `env_inventory.py` の出力が本文のとおり（道具 9、lock 9 名・10 項、タスク 11、ジョブ 13 は 6・1・3・3、固定 2・1・19・24）。
- 03・04 章: 接続集合 `[2, 2, 3]` と 7、`[2, 2]` と 4、`SpringMassComponents` `[3, 3]` と 6。部品の式の合計は `omc` の 23/23・12/12 と合う（1 本ずつの内訳は本文も【未確認】）。仕様 3.6 の 4.6 節は特殊クラスを record・type・model・block・package・function・connector の 7 つと書き（03 章の「7 つの種類」は正しい）、9.3.1 節は「Balancing Restriction and Size of Connectors」、9.2 節は flow の符号を「inside が +1、outside が -1」と書く（04 章のとおり）。`Units.mo` の `Temperature`・`HeatCapacity`、`Pin`・`HeatPort` の宣言も本文のとおり。
- 06 章: `package.order` は 8 行で `package.mo` と同じ並び、`grep` は 4 行、`replaceable` 1・`redeclare` 3。`extends` の連なり（`StaticPipe` → `PartialStraightPipe` → `PartialTwoPort`、`PI` → `SISO` → `Icons.Block`、`PartialTwoPortTransport` の `final`）は、手元の MSL 4.0.0+maint.om を読んで合った。
- 07 章: 17 のパッケージは 4.0.0 と 4.1.0 の `package.order` で同じ（手元）。引くクラス 15・使用 16・最上位ごとに 4・4・3・3・1。端子の型の表 15 行は、手元の MSL 4.1.0 の宣言と一致。配布元の現行版 v4.1.0（2025-05-23）は GitHub の API で確認。
- 12 章: 612 kW（14.62×4184×10）、700 W と 697.3 W、0.38 %、1.337 s、0.632 と 0.5595（0.560）、dT 10 K で 0.72 K。IBPSA の最新リリース v3.0.0（2018-09-27）は GitHub の API で確認（M1 を除く）。
- 14 章: 本文・演習の全数値（6180・2000・20・4200・1980 kW、32.04 %・32.36 %、抽気の 1800・15・1200・3150・6135・1785 kW、演習の 1800/1780/4400/28.80 %、9270 kW、1600/2400/6090/2100/1590 kW、比 6、2365 kJ/kg・29.94 %）が `fig_rankine_balance.py`（実行した）と手計算で一致。
- 16・17 章: カタログ 15 件の欄の件数（ライセンス 9、MSL 6、ツール 2、依存 4、FMI 1、CI 2）、周辺分野 13/45、4/20、9/25、熱 0/10、流体 0/5、制御 4/15、20 語、語ごとの合計 49、22 欄の検算が `catalog/libraries.json` と `data/catalog-matrix/domain_map.csv` に合う。
- ノートブックと図解のソース: 10 章分の数字を本文・演習と grep で突き合わせ、本文に無い数字は、スライダーの範囲（ch12・14・16 の既定値）、`marimo` の版 0.26、他章の 16・1000 の言及だけ。言い回しの矛盾は L3 だけ。
- コマンド: 本文の `python3 ...` の実在は `tests.test_book_commands` が見て OK（42 件の中）。

## 読めなかった範囲・実行しなかったもの

- 10 章の本文と演習は、すべて最初から最後まで読んだ。読めなかった章は無い。
- ノートブックは 01・02・03 を全文、12 は対話の節（`:196`〜`:290`）、04・06・07・14・16・17 は grep と数字の突き合わせだけ（全文は読んでいない）。図解のソースは、タグを外した本文の先頭 45〜70 行（04・06・07・14・03 は 45 行まで）を読んだ。図解の目視・描画はしていない。
- `fig_catalog_matrix.py`・`fig_numerics.py`・`msl_usage.py`（先頭 48 行）・`fig_pipe_heat_transport.py`（先頭 200 行）は全文ではない。`svgplot.py` は読んでいない。
- 配布元（IBPSA・派生ライブラリ・ClaRa・周辺分野のリポジトリ）の内容は、要旨のみのまま。今回取り直したのは、仕様 3.6 の 2 ページ、GitHub の API 3 回（MSL・IBPSA・OpenModelica のリリース）だけ。
- 実行しなかった: `mise run check`・`lang:test`・`rust:test`・`fmi:test`・`browser:test`・`explainers:check`・全ノートブックの `marimo_check.sh`。`omc` は 2 回（`checkModel` と `getVersion`）で、`simulate` は動かしていない。03 章の `twice`・04 章の 3 端子・06 章の `Source` の説明用スニペットは、今回も未実行。
- 手元の CPU が高い間は待った。待ちで下がらず「未実行（CPU）」にしたものは無い。

## 対応（S099）

指摘の本文は書き換えていない。対応は [S099](../../doc/sessions/S099-review-fixes-2/解説書.md)（`feature/s099-review-fixes-2`）。

| ID | 対応 |
| --- | --- |
| M1 | 12 章の基準を「t = tau の差」にそろえた（全時刻の最大差 0.285 を 1 文で添えた）。演習の数値と答えは変えない。`fig_pipe_heat_transport.py` が 0.072・0.285 を `assert` し、文ごとに `CLAIMS` で守る。全時刻の最大を基準にする案は判断待ち |
| M2 | `tests/test_book_excerpts.py` を足した（core）。06 章 `:33` の抜粋に `// ...` と `sink` の行を足し、本文の「3 つ」と合わせた（L7 を含む） |
| L1 | `02-environment.md:26` と `mise.toml:22` を「CI の `core` の 4 step の 3 つ、残りは `docs:check`」に。「6 ジョブは同じ検査」の他の箇所は判断待ち |
| L2 | `04-acausal.md` を「`Fluid/Interfaces.mo` だけ 1 行違う」に |
| L3 | 17 章・ノート・図解を「CI が動かすのは MSL の 1 件、残る 8 件が未実行」に |
| L5 | `tests/test_book_shape.py` に、地図の図解とノートの実在と章番号を見る試験 |
| L6 | 01 章・演習 01 を「データの 2・3 行目（見出しの行を除く）」に |
| L8 | 16 章 `:131` を「カタログの `version_checked` の 14.0.0」に |
| L4・Q1・L9 | 直さない（ユーザーの判断待ち） |
| L1（続き、S102） | 02 章の残りの「同じ検査」（表の行名・構成図・まとめ・演習 02・図解・ノート・README）を「対応」に直し、`core` と `rust` が一部であることを本文に書いた。`test_ch02_environment` が `ci.yml` と `mise.toml` の step の数と本文を照合する。`mise.toml:34` の `rust:test` の説明は触っていない |
