# L3-6 気象ファイルの読み込み

- 段: L3（ツールとライブラリ）
- 前提: [L1-8 気象データの読み方](l1-8-weather-data.md)（TMY・EPW の時刻の約束）。[L1-7 日射と太陽位置](l1-7-solar-position.md)（赤緯・均時差・高度）
- 読む時間: 約 40 分
- ここで分かること:
  - Buildings の `ReaderTMY3` が気象ファイルの表を気温と日射でどう読み分けるか
  - 日射を 30 分ずらして読む理由を、合成の 1 年で誤差の数字にして確かめる
  - ファイルより長く走らせたとき、何が起きるか
  - 太陽位置と空の温度が、L1-7 の式とどれだけ違うか

## 何を読むか

`ReaderTMY3` は、拡張子 `.mos` の表（`tab1(8760,30)`、8760 行 30 列）を読み、母線 `weaBus` に外気温・露点・相対湿度・日射・風・雲量・太陽位置などの信号を出します [1103]。表は 2 つの `CombiTable1Ds` で読みます。日射（全天・直達・散乱の 3 列）以外の列は時刻そのもので、日射の 3 列は 1800 秒先の時刻で読みます。補間は `ContinuousDerivative`（MSL 4.1.0 では Akima 補間）で、行の間を滑らかにつなぎます [1103]。ヘッダーの `#LOCATION` の行から緯度・経度・標準時の時差・標高を取るので、場所を別に与える必要はありません [1103]。ドキュメントは TMY3 のデータにだけ使うように書いています [1103]。

行は 1 時間おきです。Buildings に同梱のファイルは `modelica://Buildings/Resources/weatherdata/…` の形で名前を指せます。変換のプログラムが、1 月 1 日 0 時の行（時刻 0 秒）に 1 時の行を複製し、12 月 31 日 24 時の記録を捨てています [1103]。Denver の 0 時の行は 1 時の行と全列で一致し、合成のファイルも同じ形です。この教材は同梱ファイルも含め第三者のデータを写さず、年の合計などの要約の数字だけを載せます。同梱データの利用条件は説明書を取得できなかったので【未確認】です。

## 日射を 30 分ずらす理由

TMY3 の日射は刻印の時刻で終わる 60 分間の量です。気温は刻印の時刻の値です [1103]、[1011]。刻印 12:00 の日射 600 W/m² は 11 時から 12 時の平均です。そのまま 12:00 の値として補間すると、平均の中心 11:30 の値が時計の 12:00 に現れ、30 分遅れます。時計の 12:00 の読みは刻印 12:00 と 13:00 の行（平均の中心は 11:30 と 12:30）の中点で、2 つの平均の中心の間の 12:00 に当たります。

確かめるために、東京（北緯 35.68°、東経 139.77°、時差 9 時間）の合成の 1 年を作りました。日射は、日ごとに一定の雲の係数（0.15〜1、1 が晴天）を晴天の式にかけ、1 時間の平均にして刻印の時刻に付けました。気温は刻印の時刻の値です。10 分刻みの 1 年（52,555 点、夜を含む）で、読んだ値を元の式の瞬間値と比べました。

| 読み方 | 二乗平均平方根 W/m² | 最大誤差 W/m² |
| --- | --- | --- |
| `ReaderTMY3`（30 分ずらす、`ContinuousDerivative`） | 1.8 | 10.7 |
| 線形補間、30 分ずらす | 5.1 | 32.1 |
| `ContinuousDerivative`、ずらさない | 36.8 | 109.2 |
| 線形補間、ずらさない | 36.7 | 109.4 |

ずらさない読みは、誤差が 20 倍になりました。補間の方法を線形に変えた誤差は 2.8 倍で、ずらす影響の方が大きい結果でした。6 月 21 日（雲の係数 0.48）では、日射のピークの時刻が元の式と `ReaderTMY3` で 11.67 時、ずらさない読みで 12.17 時でした。

![合成の 6 月 21 日の全天日射。30 分ずらす読みは元の式に重なり、ずらさない読みは 30 分遅れる](../../../data/hvac-tmyvav/reader_shift.svg)

これは 1 つの合成の年での結果で、雲のある実データの誤差ではありません。雲の係数は 1 日の中で一定で、行の間の雲の変動がありません。10 分（30 分）ごとに独立な係数（0.4〜1）をかけた別の合成では、線形補間でずらさない誤差とずらす誤差の比が 7.1 倍から 1.2 倍（1.4 倍）に下がりました（種 10 通り）。実データでの倍率は【未確認】です。反例も見つかりました。3 日分の 10 分刻みの昼間の 246 点のうち、9 点では線形補間の方が元の式に近くなりました。`ContinuousDerivative` の補間は、負の値を出す点がありました。52,555 点のうち 221 点で、最小は -2.34 W/m² です。`ReaderTMY3` は読んだ値と 0 の大きい方（`max(0, …)`）を出し、全点で、負の値を 0 にした値との差が 0 でした。

## ファイルより長く走らせる

表は 8760 行で、最後の行は 8759 時間目です。ファイルの終わりの時刻は「最後の刻印の時刻 + 平均の刻み」で、ファイルの長さが 365 日の倍数（0.01 秒の許容）なら、年を繰り返せるとみなします [1104]、[1105]。Denver の同梱ファイルで 367 日を走らせると、1 年後の最初の 48 時間は、気温が 8.0e-13 K 以内で 1 年前と一致し、日射は 0 の差でした。

繰り返せないファイルでは停止します。合成の 3 日分（73 行、終わりの時刻 262,800 秒）のファイルで 4 日間を走らせると、266,400 秒で assert が出て、実行が止まりました。この時刻は出力の間隔 3600 秒の最初の判定の点で、間隔を 1800 秒にすると 264,600 秒で止まりました。メッセージは次のとおりです。

```text
In WeaShort.weaDat.conTimMin: Insufficient weather data provided for the desired simulation period. The simulation time 266400 exceeds the end time 262800 of the weather data file.
```

## 太陽位置と空の温度

太陽位置は Buildings の式で毎時刻に計算されます。赤緯は `asin(-sin 23.45°·cos((t/86400+10)·2π/365.25))`、均時差は 9.87・-7.53・-1.5 の係数の三角関数の和で、現地の太陽時 `solTim` は標準時に経度の補正と均時差を足したものです [1106]、[1107]。この式を Python に写して omc の出力と比べると、高度の最大差は 3.7e-13 rad、太陽時は 5.6e-9 秒でした。式を写したので、これは実装の照合で、独立の検証ではありません。

L1-7 の位置の計算を基準にすると、合成の 1 年の高度の最大差は 0.93°（10 分刻み）でした。赤緯だけ基準の値に替えると 0.31°、均時差だけ替えても 0.92° なので、差の大半は赤緯の近似です。この数字は東京の緯度の 1 点の結果で、緯度が違えば変わります。

![ReaderTMY3 の太陽高度と L1-7 の基準の位置の差。3 日で 1° 以内](../../../data/hvac-tmyvav/altitude_diff.svg)

空の温度（放射の計算に使う見かけの温度）には 2 つの選び方があります [1108]。雲量と露点から計算する方（既定）と、地平面の赤外放射 `HHorIR` から `(H/σ)^¼` で出す方です。Denver で 1 年を走らせた年平均は、前者が -2.02 °C、後者が -2.03 °C で、差は 0.01 K でした。前者を Python に写すと最大差は 1.7e-13 K でした。後者は赤外放射を日射と違いずらさずに読みます。ずらして読む Python と比べると最大で 6.0 K 食い違い、日射と同じ列だと思ってずらすと空の温度がずれます。

## 数値例（この教材で実行したもの）

手元の omc 1.28.0-dev.beta.2（MSL 4.1.0、Buildings 12.1.2。CI は 12.1.0。1.27.2 では未実行）と、Python の標準ライブラリで実行しました。コードは [`tmyvav.py`](../../../src/Python/hvac/tmyvav.py)、モデルは [`TmyVavExperiments.mo`](../../../src/Modelica/hvac-experiments/tmyvav/TmyVavExperiments.mo)、記録は [`data/hvac-tmyvav-omc/`](../../../data/hvac-tmyvav-omc/den_year.csv)、図は [`data/hvac-tmyvav/`](../../../data/hvac-tmyvav/reader_errors.csv) です。合成のファイル（947,123 バイト、SHA-256 の先頭 299c4a9aa870）は一時フォルダにだけ作り、記録には要約と 10 分刻みの 3 日分の標本だけを残しました。

omc の 1 年の実行（手元の既定の cvode で 28,424 歩、誤差テスト失敗 2,468）で、気温の年平均は積分から 10.875 °C、表の平均は 10.876 °C、時別の最高は 40.0 °C、最低は -18.3 °C でした。全天日射の年積算は 1670.5 kWh/m²（表の合計 1670.2、差 0.016 %）、直達 1978.2（1977.6）、散乱 556.7（556.5）でした。差の約半分（+0.26 のうち +0.14）は、Akima 補間の負の値を 0 にする処理で説明できました（同じ表を Python で積分すると、切らなければ表の合計と一致し、切ると 1670.36）。残りは【未確認】です。

```bash
python3 src/Python/figures/fig_hvac_tmyvav.py
python3 src/Modelica/hvac-experiments/tmyvav/refresh_hvac_tmyvav.py
```

## よくある誤り

- 「気象ファイルの時刻は全部同じ意味」: 気温は刻印の瞬間、日射は刻印で終わる 1 時間の平均です。ずらさずに読むと日射のピークが 30 分遅れます。
- 「`ReaderTMY3` は EPW も読める」: ドキュメントは TMY3 の表だけを想定しています。EPW は表の形に変えてから使います。
- 「短いファイルでも年が繰り返される」: 繰り返すのは 365 日の長さのファイルだけです。3 日のファイルでは 266,400 秒で止まりました。

## もっと深く

- [L1-8 気象データの読み方](l1-8-weather-data.md): 形式と時刻の約束
- [L1-7 日射と太陽位置](l1-7-solar-position.md): 赤緯・均時差・高度の式
- [L3-7 空調機と VAV の組立](l3-7-ahu-vav-assembly.md): 気象を入力にする系統

## 出典

- 確認日: 2026-12-25。Python 3.14.7 で実行（手元）。omc は 1.28.0-dev.beta.2（MSL 4.1.0、Buildings 12.1.2）。
- [1011] [EnergyPlus Weather File (EPW) Data Dictionary](https://bigladdersoftware.com/epx/docs/24-2/auxiliary-programs/energyplus-weather-file-epw-data-dictionary.html)（確認日 2026-12-25。時の刻印と日射の積算の約束）。
- [1103] [Buildings v12.1.2: `BoundaryConditions/WeatherData/ReaderTMY3.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/BoundaryConditions/WeatherData/ReaderTMY3.mo)（確認日 2026-12-25。表の読み方、30 分のずれ、母線の信号。本文を取得し、手元の 12.1.2 と差が無いことを確かめた）。
- [1104] [Buildings v12.1.2: `BoundaryConditions/WeatherData/BaseClasses/ConvertTime.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/BoundaryConditions/WeatherData/BaseClasses/ConvertTime.mo)（確認日 2026-12-25。時刻の変換と年の繰り返し。本文を取得）。
- [1105] [Buildings v12.1.2: `BoundaryConditions/WeatherData/BaseClasses/PartialConvertTime.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/BoundaryConditions/WeatherData/BaseClasses/PartialConvertTime.mo)（確認日 2026-12-25。ファイルの終わりの時刻と assert。本文を取得）。
- [1106] [Buildings v12.1.2: `BoundaryConditions/WeatherData/BaseClasses/EquationOfTime.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/BoundaryConditions/WeatherData/BaseClasses/EquationOfTime.mo)（確認日 2026-12-25。均時差の式。本文を取得）。
- [1107] [Buildings v12.1.2: `BoundaryConditions/SolarGeometry/BaseClasses/Declination.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/BoundaryConditions/SolarGeometry/BaseClasses/Declination.mo)（確認日 2026-12-25。赤緯の式。本文を取得）。
- [1108] [Buildings v12.1.2: `BoundaryConditions/SkyTemperature/BlackBody.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/BoundaryConditions/SkyTemperature/BlackBody.mo)（確認日 2026-12-25。空の温度の 2 つの式。本文を取得）。
- 【未確認】Buildings 同梱の気象データの利用条件（説明書の URL は 404 で取得できなかった）。日射の積分と表の合計の差の残り（+0.26 のうち約 +0.12 kWh/m²）の原因。EPW の変換の手順。1.27.2 と Buildings 12.1.0 での再現。実データ（雲のある年）での誤差。
