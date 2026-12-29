# L2-11 時系列を入力にする（CombiTimeTable の補間・外挿・ファイル）

- 段: L2（規則と、壊れ方・直し方）
- 前提: [hvac L3-6](../hvac/l3-6-weather-reader.md)（気象ファイルを表として読む。ここは汎用の表）、[L1-3](l1-3-discrete-events.md)と[L2-2](l2-2-functions.md)の室、[L1-7](l1-7-result-files.md)の結果の読み方
- 読む時間: 約 40 分
- ここで分かること:
  - スケジュール・測定値の表を `CombiTimeTable` で入力にする書き方と、補間（線形・一定・滑らか）で結果と事象の数がどう変わるか
  - 表の外（外挿の 4 通り）、時刻の単位と開始時刻、表をファイルから読む 2 つの形式
  - 壊れた表（時刻が単調でない・列が範囲の外・ファイルが無い）は、検査が通り、実行の初期化で止まること

## 題材: 外気温とヒーターを表で与える室

熱容量 200000 J/K、壁 50 W/K の室（時定数 4000 s、L1-3 と同じ値）を、10 度から始めます。外気温 `Tout` とヒーターの出力 `Q` は 5 時間の表（6 行、時間・度・W の 3 列）で与えます。表は自作の合成データで、第三者の気象データではありません。

```modelica
Modelica.Blocks.Sources.CombiTimeTable tab(table = [0, 10, 0; 1, 4, 600; 2, 8, 600; 3, 8, 0; 4, 0, 0; 5, 6, 300],
  columns = {2, 3}, timeScale = 3600);
equation
  C * der(T) = tab.y[2] + G * (tab.y[1] - T);
```

`columns` が出力にする列、`timeScale` が 1 列目の単位（3600 で時間）です [1268]。表の各区間で `u = Tout + Q/G` は直線 `u0 + s (t - t0)` で、`T` の厳密解は区間ごとの 1 次系の解 `T = u - s/K + (T(t0) - u0 + s/K) exp(-K (t - t0))`（`K = G/C`）をつないだものです。以下の誤差は全部の行の `T` と、この解との最大誤差です。出力 `Tout`・`Q` も滑らかな補間を除いて、表から読んだ値と全部の行で合いました（最大 5e-13）。

## 補間: 線形・一定・滑らか

`smoothness` の選択肢と既定は、MSL の列挙型に書かれています [1269]。既定は線形（`LinearSegments`）で、`T` の最大誤差は 4.4e-9 でした。一定（`ConstantSegments`、行の値が次の行まで続く）は 6.0e-9 で、`Q` は階段になります。**スケジュールは一定で書く**のが素直です。線形のままでは、入切が 1 時間かけた傾きになります。滑らか（`ContinuousDerivative`、Akima の補間）は節点で表の値を通り（差 0）、線形との差は同じ時刻の行で `Tout` が最大 2.0 度、`T` が 1.2 度でした。滑らかな補間には厳密解を書いていません。

節点が事象を作るかは、補間で違います。手元の omc では、線形と一定は内側の節点 4 つで時間事象が 4 回、滑らかは 0 回です [1268]。**CI の 1.27.2 は、同じ線形・一定・ファイルの読み方を、状態事象 4 回・時間事象 0 回と数えました**（既定の外挿で 28800 s まで動かすと 5 回、周期は 7 回。手元は時間事象で同じ回数）。節点で事象が起きる回数は同じで、数える種類が版で違います。事象を止める `timeEvents = NoTimeEvents` では 0 回になり、誤差は 1.3e-8（3 倍）、誤差の検定の失敗は 11 から 57 に増えました（許容 1e-10）。

## 1.27.2 の最初の run で落ちた照合

一定の補間の `Tout`・`Q` の表との最大差が、CI の 1.27.2 の最初の run（52545461330）で 8 と 600（表の節点での跳びの大きさ）になり、許容 1e-9 の照合が落ちました。次の run（52555870175）のログで読めました。**1.27.2 は、事象の行を節点の時刻そのものでなく、約 1e-10 s 後（+8.2e-11〜+1.9e-10 s）に 2 行、左の値・右の値の順で書きます**。節点の時刻そのものの行は 1 行で、左の値です。手元は節点の時刻そのものに 2 行（ずれ 0）です。節点より後の時刻に左の値の行があるので、その行を表の右の値と比べると、跳びの大きさだけ外れます（代役で再現）。なぜ 1.27.2 が節点を状態事象として探すのかは【未確認】です。照合は、跳びのある節点から 1e-3 s 以内の行を、表の左の値と右の値のどちらとも合えば通す形に直しました。この規則が見た行は、1.27.2 で `Tout` 11 行・`Q` 8 行、手元で 8 行・6 行（186 行のうち）でした。区間の中の行は、今までどおり 1e-9 で比べます。

## 外挿: 表の外

8 時間まで動かすと、5 時間（18000 s）の先が外挿です。既定の `LastTwoPoints` は最後の 2 行の直線で、8 時間で `Tout` は 24 度、`Q` は 1200 W でした。`HoldLastPoint` は最後の行を保ち（6 度・300 W）、`Periodic` は表を繰り返します（8 度・0 W）。誤差は 1.1e-8、5.5e-9、4.4e-9 です。`NoExtrapolation` は表の外を誤りにします。**検査（式 8・変数 8）も実行の開始も通り**、`Extrapolation error: Time must be less or equal than the shifted maximum abscissa value defined in the table.` で 18000 s に止まります。

`startTime` は表の最初の行を置く時刻でもあり（`shiftTime` の既定）、それより前の出力は `offset`（0）です。7200 s にすると、外気 0 度の 7200 s のあと表が始まります（誤差 5.6e-9）。

## 表をファイルから読む

`tableOnFile = true` で、表をモデルから外に出せます。テキストの形式は、先頭が `#1`、次に `double tab(6,3)` のような宣言、あとは数を行の順に並べたもので、`#` から行末は注釈です。`tableName` で表を選びます。CSV の形式は拡張子 `.csv` で選ばれ、`tableName` は要りません。`delimiter`（既定はコンマ）と、読み飛ばす行の数 `nHeaderLines` を指定します。数字でない行は読めません [1268]。相対の `fileName` は、手元の実行では omc の作業フォルダの下でした。結果は 2 つの形式とも、表をモデルに書いた結果と全部の行で同じです（最大差 0）。

## 自分で書いた折れ線との比較

[L2-2](l2-2-functions.md) の補間の関数 `interp` で同じ表を読む `TableByHand` は、式 3・変数 3（表の部品は式 8・変数 8）で、誤差は 1.3e-8 でした。**時間事象は 0 回**で、関数の中の `if` は事象を作りません。刻みは 559（表で `HoldLastPoint` は 584）、誤差の検定の失敗は 55 回（表は 3 回）でした。折れ線の節点を事象にするかが、`NoTimeEvents` と同じ差を生みます。

## 壊した形

次の 4 つは `checkModel` が通り（式 8・変数 8）、実行の初期化で `The constructor of external object Modelica.Blocks.Types.ExternalCombiTimeTable failed.` と言って止まりました。原因はその前の文です。

| 壊した形 | 原因の文（抜粋） |
| --- | --- |
| 時刻が単調でない | `not monotonically increasing because NoName(2,1) (=2.000000) > NoName(3,1) (=1.000000)` |
| 列が範囲の外（`columns = {2, 5}`） | `The column index 5 is out of range for table matrix "NoName(6,3)"` |
| ファイルが無い | `Not possible to open file "nofile.txt": No such file or directory` |
| 滑らかな補間で同じ時刻が 2 行 | `not strictly increasing because NoName(2,1) (=1.000000) >= NoName(3,1) (=1.000000)` |

`NoExtrapolation` は上のとおり、実行が途中で止まります。同じ時刻を 2 行書くと、線形と一定では**ジャンプ**になり（`[0,10,0; 1,4,0; 1,4,600; 3,8,600; 3,8,0; 5,6,0]` は手元で時間事象 2 回、誤差 5.8e-9）、滑らかな補間では誤りです。

## よくある誤り

- 「表の外は、端の値か 0」: 既定の `LastTwoPoints` は直線で延ばします。8 時間で `Tout` は 24 度、`Q` は 1200 W になりました。端の値を保つなら `HoldLastPoint` を選びます。
- 「検査が通れば、表は読める」: 列の番号・ファイル名・時刻の順序の誤りは、検査では見つからず、実行の初期化で止まります。
- 「`NoExtrapolation` で結果が出たから、全部走った」: 結果の最後の時刻を、頼んだ終わりの時刻と比べます。

## 気象ファイルは hvac L3-6 へ

気象の `.mos` を読む `ReaderTMY3` は [hvac L3-6](../hvac/l3-6-weather-reader.md) です。ここでは書き直さず、第三者の気象データも置きません。

## 数値例（この教材で実行したもの）

モデルは [`TableRoom.mo`](../../../src/Modelica/language-experiments/data/TableRoom.mo)・`TableByHand.mo`、表のファイルは `tout_q.txt`・`tout_q.csv`、記録は [`data/language-data/`](../../../data/language-data/tables.csv)（手元の omc 1.28.0-dev.beta.2、method は `dassl`、許容 1e-10。事象の数は `-lv=LOG_STATS` の値で、版・ソルバーで変わります）です。1.27.2 は run 52545461330・52555870175 のログの行だけを読みました。`Modelica.` の名前を書く `TableRoom.mo` は 07 章の見張りが名前で許す 1 ファイルに入っています。

![同じ表を 3 通りに読んだ室温。破線は線形の外気温](../../../data/language-data-fig/l211_tables.svg)

## もっと深く

- 事象の書き方: [L1-3](l1-3-discrete-events.md)。事象とソルバー: [ソルバー L1-7](../solvers/l1-7-dae-events.md)
- 結果の比べ方: [L2-12](l2-12-compare-results.md)
- 確かめる問い: [exercises/data.md](exercises/data.md)

## 出典

- 確認日: 2026-12-30。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は CI の run 52545461330・52555870175 のログの行だけ（写しは `data/language-ci-1272/diag_run52545461330.csv`・`diag_run52555870175.csv`）。
- [1268] [MSL 4.1.0 `Blocks/Sources.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Blocks/Sources.mo)（確認日 2026-12-29。`CombiTimeTable` の宣言・式・説明の節を読んだ。手元の 4.1.0+maint.om の同じブロックと差が無い）。
- [1269] [MSL 4.1.0 `Blocks/Types.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Blocks/Types.mo)（確認日 2026-12-29。`Smoothness`・`Extrapolation`・`TimeEvents` の列挙を読んだ）。
- 【未確認】相対の `fileName` の解決の規則（作業フォルダの下だったのは手元の 1 例）。`ConstantSegments` と `LastTwoPoints` の組の表の外の値。`timeEvents = AtDiscontinuities`。滑らかな補間の厳密な式。CSV で数字でない行を読んだときの診断。1.27.2 が一定の補間の節点を状態事象として探す理由。節点の行の並びは 1 つの run のログの行で、版の一般のふるまいではない。
