# L2-6 媒体の構造と選び方

- 段: L2（規則と、壊れ方・直し方）
- 前提: [09 配管と媒体](../../chapters/09-fluid-media.md)の `Medium` を差し替える説明（`09-fluid-media.md:47`）、[hvac L3-1 湿り空気](../hvac/l3-1-moistair-media.md)、[L2-4 inner・outer と置換](l2-4-inner-outer.md)（`replaceable` と `redeclare`）
- 読む時間: 約 35 分
- ここで分かること:
  - `Medium` の中身（定数・`ThermodynamicState`・`BaseProperties`・基本の関数）と、`BaseProperties` を使う書き方と、状態と関数だけで書く形の式の数の違い
  - 4 つの媒体（物性一定の水・表の不圧縮液・理想気体・IF97 の水）の違いを、同じ点の値と、圧力を変えたときの動きで読むこと
  - `Medium` を差し替え忘れる形と、範囲の外へ出る形が、どの段で止まるか

## Medium は定数と関数の束

`Medium` は `package` で、既定の `Modelica.Media.Interfaces.PartialMedium` [1331] を継いで作ります。09 章は `ConstantPropertyLiquidWater` を `redeclare` する使い方を書きました。ここでは中身を読みます。行番号は、手元の MSL 4.1.0 の写し（配布元の v4.1.0 と同じ中身。出典の節）のものです。

- 定数: 名前 `mediumName`（`Media/package.mo:3952`）、物質の数 `nX`（`:3984`）、`singleState`（`:3957`。真なら内部エネルギーと密度が圧力に依らない）、状態の選び方 `ThermoStates`（`:3951`）。
- `record ThermodynamicState`（`:3996`）: 関数が受け取る最小の変数の組。媒体が中身を決めます。物性一定の水と理想気体は `p` と `T`、IF97 の水は `T`・`d`・`h`・`p` と `phase` でした。
- `model BaseProperties`（`:4001`）: `p`・`Xi`・`h`・`d`・`T`・`X`・`u`・`R_s`・`MM`・`state` など 12 の宣言と、2 つの `parameter` を数えました。`preferredMediumStates`（`:4016`）は既定が偽です。
- 関数: `setState_pTX`（`:4128`）・`setState_phX`（`:4137`）が状態を作り、`density`（`:4271`）・`specificEnthalpy`（`:4277`）・`specificHeatCapacityCp`（`:4310`）・`dynamicViscosity`（`:4237`）などが値を返します。`PartialMedium` には、媒体が埋める `replaceable partial function` が 29 あります。

## 2 つの書き方

`BaseProperties` を使う書き方は、`Medium.BaseProperties medium;` と置き、`medium.p`・`medium.h` に式を与えます。`p`・`h`・`Xi` は `input` の宣言で、使う側が `2 + nXi` 本の式を足す約束です（`:4115`）。定圧で加熱される 1 kg は `medium.p = p0;` と `m*der(medium.h) = Q;` の 2 本で、`nXi` は 0 です。

状態と関数だけで書く形は、状態 `h` を置き、`Medium.setState_phX(p0, h, …)` の結果から `Medium.temperature` と `Medium.density` を読みます。同じ加熱を物性一定の水で書くと、式と変数は `BaseProperties` の形が 36 と 36、関数の形が 29 と 29 で、7 本少なくなりました。どちらも加熱の状態は `h` が 1 つで、`T` と `d` は代数変数です。

## 4 つの媒体を同じ点で読む

同じ `Heated` モデルに 4 つの媒体を入れ、3 つの点（3 MPa・300 K、80 MPa・300 K、3 MPa と別の温度）で `h`・`d`・`cp` を読みました。下は 3 MPa・300 K の値で、式・変数の数は 3 つのプローブを含みます（`h` の基準は媒体ごとに違い、物性一定の水は 273.15 K、`DryAirNasa` は 0 K（`Functions.mo:8`）なので、媒体の間で比べません）。

| 媒体 | `nX` | `singleState` | `ThermoStates` | 式・変数 | `h`（J/kg） | `d`（kg/m3） | `cp`（J/(kg K)） | 80 MPa で変わる量 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `Water.ConstantPropertyLiquidWater` | 1 | 真 | `pT` | 36 | 112340 | 995.586 | 4184 | なし |
| `Incompressible.Examples.Glycol47` | 1 | 真 | `T` | 37 | 96691 | 1038.50 | 3646.5 | なし |
| `Air.DryAirNasa` | 1 | 偽 | `pT` | 36 | 300469 | 34.837 | 1004.82 | `d` だけ（80/3 倍） |
| `Water.StandardWater`（IF97） | 1 | 偽 | `ph` | 51 | 115331 | 997.853 | 4173.01 | `h`・`d`・`cp` |

`singleState` が真の 2 つは、圧力を上げても `d` も `h` も動きません。理想気体は `d = p/(R_s T)` で圧力に比例し、`h` は温度だけで決まります。IF97 は両方が動き、80 MPa で `d` は 1029.67 kg/m3、`h` は 184143 J/kg でした。`StandardWater` の `ThermoStates` は `ph` なので、`BaseProperties` は `p` と `h` から `T` と `d` を計算します（`Water/package.mo:97`）[1332]。

表の不圧縮液 `Glycol47` は、表の値をそのまま返しません。`TableBased` は表に 2 次の多項式を最小二乗で当てはめ（`npol = 2`、`Incompressible.mo:148`）[1333]、その多項式を評価します。9 つの節点から、密度は最大 1.43 kg/m3、`cp` は最大 4.40 J/(kg K) ずれます。

## 何と照合したか

媒体に厳密解はないので、版に依らない値と照合しました。物性一定の水は、ライブラリの定数 `cp_const = 4184`・`d_const = 995.586`・`T0 = 273.15` から `h = cp_const (T - T0)` を手で計算した値で、相対の差は 1e-15 以下です。IF97 は、IAPWS が計算機プログラムの検証のために載せた値 [1330] の、領域 1 の 3 点（3 MPa・300 K、80 MPa・300 K、3 MPa・500 K）と合わせました。`h` と `d` は 9 桁の表の値と 3e-9 以内で、許容は最後の桁 1 つ分の 1e-8 です。`cp` は 2.3e-5 以内でした。`StandardWater` の `cp` は `p` と `h` から `tph1` で `T` を逆算して出し（`Water/IF97_Utilities.mo:6596`）、その式は基本式と 25 mK まで違うことを IAPWS は許すので [1330]、`cp` の許容だけ 1e-4 にしました。理想気体は `d = p/(R_s T)` と NASA 係数の `cp`、`Glycol47` は同じ 2 次の多項式を手で当てはめた値で、どちらも 1e-15 の桁で合いました。加熱の `h` は `h0 + Q t / m` と全部の行で 1.2e-10 J/kg 以内、物性一定の水の `T` は 5.7e-14 K 以内でした。

## 止まる 3 つの形

| モデル | 誤り | 止まった段 | 手元の結果 |
| --- | --- | --- | --- |
| `NoRedeclare` | `Medium` を `redeclare` しない | 実行のビルド | 検査は通る（式 23・変数 28 と、置換の要る部品があるという注記）。`Medium is partial, name lookup is not allowed in partial classes.` で結果なし |
| `WrongXSize` | 2 物質の `CombustionAir` に質量分率を 3 つ渡す | 止まらない | 診断なし。`state.X` は先頭の 2 つ（0.5 と 0.3）で、和も検査されない |
| `OutOfRange` | `StandardWater` を 2500 K で読む | 実行の初期化 | 検査は通る（式 11・変数 11）。`g5: input temperature (= 2500 K) is higher than limit of 2273.15K in region 5` |

`WrongXSize` が通るのは、混合気体の `setState_pTX` が大きさ 0・`nX`・`nX - 1` を受け付け、それ以外を検査しないためと読めます（`IdealGases/Common/package.mo:637`）[1334]。物性一定の水と単一気体の `setState_pTX` は `X` を読みません（`Media/package.mo:5954`、`IdealGases/Common/package.mo:101`）。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/names/MediaLab.mo`](../../../src/Modelica/language-experiments/names/MediaLab.mo)、記録は [`data/language-names/media/`](../../../data/language-names/media/points.csv) です。1 kg を 3 MPa で 1000 W、100 s 加熱し、3 つのプローブ（`Probe`）が `h`・`d`・`cp` の 100 s の積分を状態にして、100 で割って読みました（版の csv に出ない列を避けるため）。100 s 後の温度は 323.90 K（物性一定）、327.09 K（`Glycol47`）、399.16 K（空気）、323.98 K（IF97）です。手元の omc は 1.28.0-dev.beta.2（`dassl`、許容 1e-10）で、実行は 9 回、1 回の経過は 2.1〜5.0 秒でした（この機械のこの時点だけ。ほかの負荷で変わる）。**1.27.2 では未実行**です。

```bash
python3 src/Modelica/language-experiments/names/refresh_media.py --only WaterIF97
python3 src/Modelica/language-experiments/names/refresh_media.py --assemble
.venv/bin/python -m unittest tests.test_language_media
```

## よくある誤り

- 「`checkModel` が通れば `Medium` は決まっている」: `NoRedeclare` は通り、実行のビルドで止まります。
- 「`StandardWater` の `cp` は IAPWS の表と同じ桁まで合う」: `h` と `d` は合いますが、`cp` は逆算を通るので 1e-5 の桁で違います。
- 「どの媒体も `h` の零点は同じ」: 物性一定の水は 273.15 K、`DryAirNasa` は 0 K が基準で、値を直接比べられません。
- 「表の媒体は節点を通る」: 2 次の多項式の最小二乗で、節点とは 1.43 kg/m3 ほど違います。

## もっと深く

- 湿り空気の媒体: [hvac L3-1](../hvac/l3-1-moistair-media.md)。冷媒の媒体: [hvac L3-4](../hvac/l3-4-r134a-media.md)
- `replaceable` と `redeclare`: [L2-4](l2-4-inner-outer.md)
- 確かめる問い: [exercises/names.md](exercises/names.md)

## 出典

- 確認日: 2026-12-30。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は未実行。
- [1330] [IAPWS R7-97(2012) Revised Release on the IAPWS Industrial Formulation 1997](https://iapws.org/public/documents/UWTF-/IF97-Rev.pdf)（確認日 2026-12-30。2007 年 8 月版の PDF。5.1 の Table 5（領域 1 の検証値）と 5.2 の式 (12)（逆算の式 T(p,h) の許容 25 mK）を読んだ。ページ番号は控えていない）。
- [1331] [Modelica Standard Library v4.1.0 の Media/package.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/package.mo)（確認日 2026-12-30。`PartialMedium`・`PartialSimpleMedium` を読んだ。手元の写しと全行が同じ）。
- [1332] [Modelica Standard Library v4.1.0 の Media/Water/package.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/Water/package.mo)（確認日 2026-12-30。`ConstantPropertyLiquidWater`・`WaterIF97_ph`・`BaseProperties` を読んだ。写しと同じ）。
- [1333] [Modelica Standard Library v4.1.0 の Media/Incompressible.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/Incompressible.mo)（確認日 2026-12-30。`Glycol47`・`TableBased` を読んだ。写しと同じ）。
- [1334] [Modelica Standard Library v4.1.0 の Media/IdealGases/Common/package.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/IdealGases/Common/package.mo)（確認日 2026-12-30。`SingleGasNasa`・`MixtureGasNasa` を読んだ。写しと同じ）。
- 行番号の写しは、omc に同梱の `Modelica 4.1.0+maint.om`。上の 4 つのファイルは配布元の v4.1.0 と全行が同じで、`Water/IF97_Utilities.mo`・`Air/DryAirNasa.mo`・`IdealGases/Common/SingleGasesData.mo`・`Functions.mo`・`MixtureGases.mo` は写しだけを読んだ（配布元は未取得）。
- 【未確認】1.27.2 での 8 モデルの結果と文面。`Modelica.Fluid` の部品が `Medium` をどう使うか。`BaseProperties` を使う書き方が、`preferredMediumStates` を真にしたとき状態の選び方をどう変えるか。仕様 3.6 の `replaceable package` の節。IF97 の領域 2・3・5 の値。湿り空気と冷媒（hvac へ）。
