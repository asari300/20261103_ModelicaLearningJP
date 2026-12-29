# L3-1 状態機械（when・StateGraph・仕様 17 章で同じ切り替えを書く）

- 段: L3（実装・仕様・ツール別）
- 前提: [07 MSL](../../chapters/07-msl.md)の部品の表（`07-msl.md:23` の `StateGraph` は 1 行だけ）、[L1-3 離散事象の書き方](l1-3-discrete-events.md)の `when`・`pre`
- 読む時間: 約 35 分
- ここで分かること:
  - L1-3 のサーモスタットを、`when` と Integer、MSL の `Modelica.StateGraph`、仕様 17 章の状態機械の 3 通りで書く形。式と変数の数が 3・57・35 と違うこと
  - 前の 2 つは切り替えの時刻が連続の入切と一致し、17 章の状態機械は時計の刻みに載って遅れること。遅れの大きさが閉じた式で決まること
  - 初期ステップや時計を書き落としたとき、omc が何も言わずに動くこと

## 題材: 暖房と休止の 2 状態

L1-3 と同じ室とサーモスタットです（熱容量 200000 J/K、コンダクタンス 50 W/K、ヒーター 500 W。3 度を下回ったら暖房、6 度を超えたら休止）。0 度から始めると、暖房 → 休止 → … と 7 回切り替わります。時刻は 3665.16 s、6437.75 s、8676.21 s、…、18698.32 s で、20000 s までの暖房の時間は 10380.55 s です。どの書き方もこの厳密な入切と比べます。

## 1. when と Integer

```modelica
when {T > Thigh and pre(mode) == 2, T < Tlow and pre(mode) == 1} then
  mode = 3 - pre(mode);
end when;
```

状態は Integer の `mode`（1 は休止、2 は暖房）です。条件を配列にした 1 つの `when` が2 つの切り替えを持ちます。式 3 本・変数 3 個で、入切は厳密な時刻と 1.3e-5 s 以内、室温の最大誤差は 2.2e-8 でした。状態が増えても `mode` の値を増やし、`when` の条件を足せば書けますが、状態ごとの式の切り替えは自分で書きます。

## 2. MSL の StateGraph

```modelica
inner Modelica.StateGraph.StateGraphRoot stateGraphRoot;
Modelica.StateGraph.InitialStep heating(nIn = 1, nOut = 1);
Modelica.StateGraph.Step idle(nIn = 1, nOut = 1);
Modelica.StateGraph.Transition toIdle(condition = T > Thigh);
Modelica.StateGraph.Transition toHeating(condition = T < Tlow);
equation
  connect(heating.outPort[1], toIdle.inPort);
  connect(toIdle.outPort, idle.inPort[1]);
  connect(idle.outPort[1], toHeating.inPort);
  connect(toHeating.outPort, heating.inPort[1]);
```

ステップとトランジションのブロックを `connect` でつなぎ、状態は `heating.active` で読みます。MSL のソースではステップの `localActive` は `pre(newActive)` です [1243]。遷移が発火した事象の、次の反復でステップが入れ替わるので、時計は要らず、時刻は連続の入切のままです。式 57 本・変数 57 個と大きいのは、部品の内部の式を展開するからです。入切は厳密な時刻と 1.3e-5 s 以内、室温の最大誤差は 2.1e-8 でした。`inner StateGraphRoot` は 1 つ要ります。

## 3. 仕様 17 章の状態機械

仕様 17 章の状態機械は**クロックつき**です。状態はブロックのインスタンスで、`initialState` で初期の状態を 1 つ決め、`transition(from, to, condition)` でつなぎます。同じ状態から出る遷移の優先度は違わなければならず、遅延遷移（`immediate = false`）は条件に暗黙の `previous` をかけます [1242]。連続の室温を条件にするには、時計で標本化し、結果を `hold` で連続へ戻します。

```modelica
Clock tick = Clock(dt);
Real Ts = sample(T, tick);
Real hc = if activeState(heating) then 1.0 else 0.0;
Real h = hold(hc);
equation
  initialState(heating);
  transition(heating, idle, Ts > Thigh);
  transition(idle, heating, Ts < Tlow);
```

切り替えは、条件が成り立ってから最初の tick（`dt` の倍数の時刻）で起きます。`dt` = 1 s で、切り替えは 3666、6440、8679、11452、13691、16464、18703 s でした。連続の入切からの遅れは 0.84 s に始まり、4.68 s まで 7 回とも増えました。遅れた分だけ室温が行き過ぎ、次の境界への到達も遅れるからです。この時刻はtick で切り替える折れ線の解（各区間は閉じた式）を組むと、omc の時刻と 0 s の差で一致しました。室温の最大誤差はその解に対して 9.8e-9、暖房の時間は 10383 s で、連続の厳密な値より 2.45 s 長くなります。`dt` = 10 s では遅れが 4.84 s から 51.68 s になり、暖房の時間は 10410 s でした。

## 比べる

| 書き方 | 式・変数 | 切り替えの時刻 | 状態の読み方 |
| --- | --- | --- | --- |
| `when` と Integer | 3・3 | 連続の入切 | `mode` |
| `StateGraph` | 57・57 | 連続の入切 | `heating.active` |
| 17 章の状態機械 | 35・35 | 時計の刻みで遅れる | `activeState(heating)` |

状態が少なく、時計が要らないなら `when` が短く書けます。階層（`CompositeStep`）・並列（`Parallel`）・待ち時間（`waitTime`）を使うなら `StateGraph` です。17 章は同期した離散制御（制御器をクロックで回す形）をそのまま書けますが、連続の量とのつなぎ（`sample`・`hold`）と時計の周期を自分で決めます。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/events/sm/`](../../../src/Modelica/language-experiments/events/sm/SmWhen.mo)、記録は [`data/language-events/`](../../../data/language-events/sm_runs.csv)（`sm_*`。手元の omc 1.28.0-dev.beta.2、method は `dassl`）です。CI の omc 1.27.2 でも 8 モデルとも動きました。`StateGraph` と 17 章の 3 本の値は手元と同じで、壊した 5 本で違ったのは警告の数（`BrokenSmNoRoot`）と結果の長さ（`BrokenSmNoClock`）です（出典の節）。ノートの STRICT は `SmWhen`・`StateGraph`・17 章（`dt` = 1 s と 10 s）の式と変数の数、室温の最大誤差、暖房の時間、切り替えの回数を必須にしました。壊した 5 本は起きたことを記録するだけです。

```bash
python3 src/Modelica/language-experiments/events/sm/refresh_language_sm.py
.venv/bin/python -m unittest tests.test_language_events_sm
```

1 本目は手元の omc で記録を書き直し、2 本目は記録と本文の数字を照合します（omc は動かしません）。事象の数は `SmWhen` が 7、`StateGraph` が 15（L1-3 の `ThermoWhen` も 15）でした。7 になる理由は調べていません。

## よくある誤り

- 「`inner StateGraphRoot` を忘れると止まる」: `BrokenSmNoRoot` は、omc が `inner` を自動で作り、警告を出すだけ（手元は 1 件、1.27.2 は同じ文が 3 件）で、結果は `StateGraph` と同じでした。
- 「初期ステップを書かなくても始まる」: `BrokenSmNoInitial` は `InitialStep` を `Step` に替えた形です。診断は空で、どのステップも活性にならず、室温は 0 度、暖房の時間は 0 のままでした（1.27.2 も同じ）。
- 「17 章の状態機械に連続の条件を直接書ける」: `BrokenSmNoClock` は `sample`・`hold` を書かない形で、手元の omc は `Inferred clock` と警告するだけで動きます。手元は暖房の時間が 20000 s まで進むのに室温は 0 度のまま、1.27.2 は結果が 3 行で終わり、暖房の時間も 0 でした（原因は調べていません）。
- 「17 章の決まりは omc が見張る」: `BrokenSmSamePriority`（同じ状態から同じ優先度の遷移を 2 本）は診断なしで動きました。`BrokenSmNoInitialState`（`initialState` が無い）は検査が通り、C のコンパイルで止まって結果が出ませんでした（1.27.2 も同じ）。

## もっと深く

- `when`・`pre`・事象の書き方: [L1-3](l1-3-discrete-events.md)。滑らかに書き換える: [L2-7](l2-7-smooth-noevent.md)
- 事象とクロックでソルバーが何をするか: [ソルバー L1-7](../solvers/l1-7-dae-events.md)・[ソルバー L1-10](../solvers/l1-10-clocks.md)
- 診断の読み方: [L1-5](l1-5-read-diagnostics.md)。確かめる問い: [exercises/events.md](exercises/events.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は CI の run 52516679096（main の 6b4dac1、15 ジョブ成功）の `openmodelica` ジョブのログで読みました。写しは `data/language-ci-1272/diag_run52516679096.csv`、出どころは同じフォルダの `provenance.md`。
- 1.27.2 の値（手元と同じ）: `SmWhen` は式 3・変数 3、状態事象 7、切り替え 7 回。`StateGraph` は式 57・変数 57、232 行、室温の最大誤差 2.14e-8、暖房の時間 10380.6 s、切り替え 7 回、時刻の最大誤差 1.28e-5 s。17 章は式 35・変数 35 で、`dt` = 1 s は 60005 行・9.81e-9・10383 s、`dt` = 10 s は 6005 行・1.33e-7・10410 s。どちらも切り替え 7 回で、tick の解との時刻の差は 0 でした。
- 1.27.2 の壊した 5 本: `BrokenSmNoRoot` は式 56、`inner` を自動で足した警告が同じ文で 3 件（手元は 1 件）、結果は 10380.55 s。`BrokenSmNoInitial` は式 57、警告 0、室温の最高 0・暖房の時間 0。`BrokenSmSamePriority` は式 37、警告 0、暖房の時間 10383 s。`BrokenSmNoInitialState` は検査が通って式 6、C のビルドが `use of undeclared identifier 'BrokenSmNoInitialState_Heating'` などで止まり、結果なし。`BrokenSmNoClock` は式 31、結果 3 行（手元は 40004 行）、室温の最高 0、暖房の時間 0、ステップ 2 で、ログの `Warning:` は 0 件。
- [1242] [Modelica Language Specification 3.6 の第 17 章 State Machines](https://specification.modelica.org/maint/3.6/state-machines.html)（確認日 2026-12-29。冒頭、17.1 の transition・initialState・activeState、17.3 の意味を読んだ。章の本文）。
- [1243] [Modelica Standard Library 4.1.0 の StateGraph.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/StateGraph.mo)（確認日 2026-12-29。`PartialStep`・`PartialTransition`・`Transition` を読んだ。手元の omc が読み込む MSL 4.1.0 の同じファイルと内容が同じ）。
- 【未確認】`sample`・`hold` と時計の規則（仕様 16 章）は読んでいない。遅延遷移（`immediate = false`）・`reset`・`synchronize`・階層と並列の状態機械は動かしていない。`when` の条件を配列にしたときの事象の数が 7 になる理由。`BrokenSmNoClock` で室温が動かない原因と、1.27.2 で `BrokenSmNoClock` が 3 行で終わった理由。1.27.2 の `BrokenSmNoClock` に `Inferred clock` の警告が出たか（ノートは結果が出たモデルの simulate の messages を出さないので、ログから分からない）。
