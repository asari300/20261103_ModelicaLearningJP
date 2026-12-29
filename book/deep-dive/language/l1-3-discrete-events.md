# L1-3 離散事象の書き方（サーモスタットで when・pre・edge・reinit を書き分ける）

- 段: L1（もう少し詳しく）
- 前提: [03 文法と方程式](../../chapters/03-language.md)の離散変数の初期値（`03-language.md:74`）、[ソルバー L1-7](../solvers/l1-7-dae-events.md)（事象でソルバーが何をするか。事象の挙動はそちらに書いてあり、ここは書き方）
- 読む時間: 約 30 分
- ここで分かること:
  - サーモスタットを `when` で書く形と `if` と `pre` で書く形が同じ結果になること。`when` の中に書ける式の形
  - `pre`・`edge`・`change`・`initial()`・`reinit` の使いどころと、ヒステリシスの幅を狭めると事象が増える様子
  - 起動時に条件が真だと働かない、同じ変数を 2 つの `when` で定める、などの誤りと、診断の見え方

## 題材: 室、ヒーター、サーモスタット

室の熱容量 200000 J/K、外気へのコンダクタンス 50 W/K、外気 0 度、ヒーター 500 W（L1-5 の `Grow1` と同じ室）です。ヒーターが入だと室温は 10 度へ、切だと 0 度へ、時定数 4000 s の指数で向かいます。サーモスタットは、室温が 3 度を下回ったら入、6 度を超えたら切にします。0 度から始めると、最初に 6 度へ着くのは 4000 ln 2.5 = 3665.16 s です。以後は切の 2772.59 s と入の 2238.46 s が交互に続き、周期は 5011.05 s、デューティ（入の割合）は 0.4467 です。入切の時刻は閉じた式で決まるので、omc の結果と厳密に比べられます。

## when と if・pre は同じ動きを書く

```modelica
when initial() then
  heater = T < Tlow;
elsewhen T > Thigh then
  heater = false;
elsewhen T < Tlow then
  heater = true;
end when;
```

`when` の中の式は、条件が偽から真に変わった瞬間だけ働き、次の事象まで `heater` は前の値を保ちます。仕様はこれを、条件を `edge` で受ける if 式に `pre` を組み合わせた式と同じ意味だと説明します [1155]。この書き方（`ThermoWhen`）を `if` と `pre` で書いたのが次です（`ThermoIfPre`）。仕様の対応と違い、`edge` で受けず、条件が真の間は常に代入する形です（`edge` で受けると下の `ThermoNoInit` と同じ動きでした）。

```modelica
heater = if T < Tlow then true elseif T > Thigh then false else pre(heater);
```

どちらも式 3 本・変数 3 個で、20000 s までに 7 回入切し、厳密な折れ線の解との室温の最大誤差は 2.1e-8（全部の行）、積算時間（ヒーターが入だった時間）は 10380.55 s で一致しました。`pre(heater)` の最初の値は `start` で決まるので、`start = false, fixed = true` と書いて決めます。違いは読み方です。`when` は「事象のときだけ代入する」、`if` は「常に成り立つ式」で、帯の中の値は `pre` で保ちます。`when` の中に書けるのは、`v = 式`、関数呼び出し、`assert`・`terminate`・`reinit`、これらを含む `for`・`if` で、`when` の入れ子は書けません [1155]。omc の事象は 15 回でした。`-lv=LOG_EVENTS` で見ると、最初の上昇（1426.70 s）で `T < Tlow` の事象が 1 回、7 回の入切の時刻ごとに、入切を決めた関係式（`T > Thigh` か `T < Tlow`）の事象が同じ時刻に 2 回出て、2 × 7 + 1 です。

## pre・edge・change・initial()

`pre(x)` は事象の直前の値、`edge(b)` は `b and not pre(b)`、`change(v)` は `v <> pre(v)` と同じ意味です [1156]。`ThermoCount` は `when edge(heater)` で入の回数、`when change(heater)` で入切の回数を数え、3 回と 7 回でした（厳密な入切の回数と一致）。`initial()` は初期化のあいだだけ真で、離散変数の最初の値を `when initial()` で与える形は 03 章と同じです。

## reinit は状態を事象で書き換える

`reinit(x, 式)` は `when` の中だけで、状態 `x` に値を入れ直します。1 つの変数に `reinit` を書けるのは 1 つの `when` 方程式で（`elsewhen` の枝は数えません）[1155]、2 つの `when` に書いても omc は誤りにしませんでした。`ThermoReinit` は、ヒーターの積算エネルギー `E` が 2 MJ に達したら 0 に戻します。20000 s までに 2 回戻り、最後の `E` は 500 W × 10380.55 s − 2 × 2 MJ = 1190276 J で、全部の行で 2 MJ を超えませんでした。

## ヒステリシスの幅と事象の数

帯を狭めて、入切の数と事象の数を数えました。事象の数は omc の統計の行（`-lv=LOG_STATS`、[310]）から読んだ手元の値で、版・ソルバーで変わりえます。

| 帯（度） | 入切の数 | 事象 | 刻み | 周期 s | デューティ |
| --- | --- | --- | --- | --- | --- |
| 3〜6 | 7 | 15 | 661 | 5011.05 | 0.4467 |
| 4〜5 | 22 | 45 | 1370 | 1621.86 | 0.4497 |
| 4.4〜4.6 | 109 | 219 | 4806 | 323.28 | 0.4500 |
| 4.45〜4.55 | 218 | 437 | 8548 | 161.62 | 0.4500 |

幅を 3 から 0.1 へ 30 分の 1 にすると、入切は 31 倍、刻みは 13 倍です。デューティは 0.45（= 4.5 ÷ 10、帯の中心の室温を、入のときの到達温度で割った値）に近づきます。記録した 4 つの幅では、入切は幅にほぼ反比例して増えました。帯をなくす（幅を 0 にする）と事象は増え続け、止まりません。帯の無い `heater = T < Ts`（`NoBand`）を 3000 s まで動かすと、室温が `Ts` に着く 2043.30 s で事象が続き、30 s 待っても終わらず止めました。ログ付きの 16 s で事象は約 196 万回、時刻は 0.0003 s しか進みません。omc は `Chattering detected` と言うだけです。帯の幅は事象の数を決める設計の値です。

## よくある誤り

- 「条件が最初から真でも `when` は働く」: 仕様は `when` の条件から作る内部の Boolean の最初の値を、条件を `start` 属性で評価した値にそろえるので、開始時に条件が真でも `edge` にならず、`when` は働きません [1155]。`ThermoNoInit` は `T(start = 0, fixed = true)` で、`start` 属性と初期値が同じです。条件 `T < Tlow` が最初から真なので、`heater` は偽のままで、室温は 0 のまま、事象は 0 回でした。`start` 属性と初期値が違う形（`T(start = 10)` に初期方程式 `T = 0`）では、仕様の式の読みと omc が食い違いました。`when initial()` を足すか、`heater` の `start` を真にします（`ThermoStartOn` は `ThermoWhen` と同じ結果）。
- 「同じ変数を 2 つの `when` で定めてよい」: `BrokenTwoWhens` は式 3 本・変数 2 個で、`Too many equations, over-determined system.` と言います。仕様は 2 つの `when` が同じ変数を定めることを禁じ、`elsewhen` で優先順位を付けるよう勧めます [1155]。
- 「`when` の中に微分方程式を書ける」: `BrokenDerInWhen` は `Invalid left-hand side of when-equation: C*der(T).` と言います。連続の式の切り替えは式の右辺の `if` に書きます。
- 「切替の条件が自分の結果を読んでも、事象で収まる」: `BrokenLoop` はセンサーの値が `heater` に依り、`heater` がセンサーの値に依る形で、矛盾のない値がありません。omc は 20 回の事象の反復で止め（`-mei` の既定値、[310]）、結果は 600 s の行まで（手元の 1.28.0-dev。1.27.2 は 500 s の行まで）しか出ませんでした。矛盾が始まる 421.44 s より先は、最後の行も式を満たしません。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/events/`](../../../src/Modelica/language-experiments/events/ThermoWhen.mo)、記録は [`data/language-events/`](../../../data/language-events/switching.csv)（手元の omc 1.28.0-dev.beta.2、method は `dassl`）です。1.27.2 は CI（run 52464546783）で動かし、室温・積算時間・`E` の厳密解との差の照合が通りました。許容は温度 1e-6 度、積算時間 0.01 s で、Tolerance の 1000 倍より緩めました（事象の時刻は二分法で決まり、測定では 1 回の入切で 1e-6 s ずれました）。`heater`・`nOn`・`nSwitch`・`nReset` の列も 1.27.2 の csv にあり、値が合いました。事象・刻みは下の表です。ノートは `src/marimo/dd_language_events.py` です。

```bash
python3 src/Modelica/language-experiments/events/refresh_language_events.py
.venv/bin/python -m unittest tests.test_language_events
```

1 本目は手元の omc で記録を書き直し、2 本目は記録と本文の数字を照合します（omc は動かしません）。

2 つの版の `-lv=LOG_STATS` の行です（状態事象・時間事象・刻み・棄却。1.27.2 は CI のログ）。

| モデル | 手元の 1.28.0-dev.beta.2 | 1.27.2 |
| --- | --- | --- |
| `ThermoWhen`・`ThermoIfPre`・`ThermoStartOn`・`ThermoCount` | 15・0・661・9 | 同じ |
| `ThermoWhen`（帯 4〜5 度） | 45・0・1370・14 | 同じ |
| `ThermoReinit` | 17・0・838・0 | 同じ |
| `ThermoNoInit` | 0・0・18・0 | 同じ |
| `BrokenLoop` | 統計の行なし（実行が止まる） | 同じ |

壊した例と警告で見つかった違いです。

| 項目 | 手元の 1.28.0-dev.beta.2 | 1.27.2 |
| --- | --- | --- |
| 壊した 3 本（`BrokenTwoWhens`・`BrokenDerInWhen`・`BrokenNoEventWhen`） | 結果なし | 結果なし。鍵の語は同じ |
| `BrokenDerInWhen` の文 | `C*der(T)` | `C * der(T)` |
| `BrokenTwoWhens` の検査 | 数のあとに `Error: The model has 1 equation(s) too many.` | `completed successfully` と数（式 3・変数 2）だけ |
| `BrokenLoop` | 検査が通り、結果の列がある | 同じ |
| `BrokenLoop` の結果の最後の行 | 600 s（最後の室温 1.39 度のとき） | 500 s（8 行目、最後の室温 1.175 度） |
| `ThermoNoInit` | 室温は 0 のまま、事象 0 回 | 同じ（最高温度 0、20000 s の行まで、202 行） |
| `ThermoCount` | 警告『初期条件が足りない』（`heater` に `start` が無い。`start = false, fixed = true` を足しても入の数は 3） | 同じ警告 |

## もっと深く

- 滑らかに書き換える・`noEvent`・`smooth`: [L2-7](l2-7-smooth-noevent.md)
- 状態機械: [L3-1](l3-1-state-machines.md)
- 事象でソルバーが止まる仕組み、サンプル周期: [ソルバー L1-7](../solvers/l1-7-dae-events.md)・[ソルバー L1-10](../solvers/l1-10-clocks.md)
- 初期化の失敗: L2-9（準備中）。診断の読み方: [L1-5](l1-5-read-diagnostics.md)
- 確かめる問い: [exercises/events.md](exercises/events.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は CI の run 52464546783（`openmodelica` ジョブ。ジョブ全体は、別のノートの 1 件で失敗。この 2 ページのモデルを動かすノートは通った）のログで確かめた。写しは `data/language-ci-1272/diag_run52464546783.csv`。
- 1.27.2 の `BrokenLoop`・`ThermoNoInit` の最後の行（`LANG-DIAG|BrokenLoop|rows: 8, last time: 500.0, last T: 1.175030973484919`、`LANG-DIAG|ThermoNoInit|rows: 202, last time: 20000.0, T max: 0.0`）は、CI の run 52487171643・52490696887（`openmodelica` ジョブ。どちらも 15 ジョブとも success）のログで読んだ。
- 監査の実験（手元の 1.28.0-dev）: 帯の無い切替 `NoBand`、`start` 属性が初期値と違う形、2 つの `when` の `reinit`、`edge` で受ける `IfEdge` は `data/language-events-audit-2026-12/`（`probes/`・`omc_probes.json`・`omc_noband.json`）。
- [1155] [Modelica Language Specification 3.6 の第 8 章 Equations](https://specification.modelica.org/maint/3.6/equations.html)（確認日 2026-12-29。8.3.5 の when、8.3.5.1（when と if・edge・pre の対応、条件の start 値）、8.3.5.3（when の中の式の形）、8.3.5.4（二重の when と elsewhen）、8.3.6 の reinit を読んだ）。
- [1156] [Modelica Language Specification 3.6 の第 3 章 Operators and Expressions](https://specification.modelica.org/maint/3.6/operators-and-expressions.html)（確認日 2026-12-29。3.7.5 の initial・pre・edge・change・reinit を読んだ）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-29。`-lv=LOG_STATS`、`-mei`、`-noEventEmit` の説明を読んだ）。
- 【未確認】`-lv=LOG_STATS` の事象の数え方の定義。1 回の入切で同じ関係式の事象が 2 回出る理由。帯の無い切替の 1.27.2 での挙動（動かしていない）。
