# L3-1 OpenModelica の `-override` 掃引

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-1 パラメータスイープと実験計画](l1-1-sweep-and-doe.md)。`omc` でモデルをビルドして、できた実行体を動かした経験
- 読む時間: 約 25 分
- ここで分かること:
  - 一度ビルドした実行体に `-override` を渡し、再コンパイルせずにパラメータを振る手順と、1 回あたりの実行時間の桁
  - `-override` で変えられないパラメータと、変えられなかったときに何が起きるか
  - L1-1 の 42 点の格子を omc で再現し、Python の結果と合わせた確認
  - `-overrideFile` の書き方と、手引きの記述と 1.27.2 の挙動の違い

## 同じモデルかどうかを先に確かめる

L1-1 の掃引は、36 章の `hvac_capstone.simulate` を呼びました。部屋は 0.25 h（15 分）刻みの前進 Euler で温度を更新し、暖房は 1 ステップ MPC の閉形式を 0〜上限で切った値です。連続時間の微分方程式に書き直すと前進 Euler との差が出て、数字を比べられません。そこで [`RoomMPC`](../../../src/Modelica/optimization-experiments/OptimizationExperiments.mo) は、同じ収支を `when sample(0, 900)` で 900 s ごとに更新する離散のモデルに書きました。連続の状態を持たないので、確かめるのは積分器ではなく、パラメータを渡す仕組みです。

L1-1 の格子（R が 7 点、上限が 6 点）を動かした結果は、成功が 36 点、失敗が 6 点（R = 0）で、L1-1 と同じ点が失敗しました。成功した 36 点の電力量の最大差は 4.2e-4 kWh、逸脱の最大差は 4.9e-3 K h です。L1-1 の CSV は小数 3 桁と 2 桁に丸めてあり、丸めの幅 5e-4 と 5e-3 の内に収まります。つまり、Python 版と同じ計算です（実行した、手元、omc 1.27.2、2026-12-16）。

## 一度ビルドして、旗で振る

`buildModel` で実行体を作るのは 1 回です。生成される実行体は、モデルの設定を XML（`_init.xml`）から読みます。実行時の旗 `-override=名前=値,名前=値` は、その XML の値を上書きします [310]。パラメータの値はコードに焼き込まれていないので、再コンパイルは要りません。

```bash
./OptimizationExperiments.RoomMPC -override=R=3,cap=4 -r=run.csv -outputFormat=csv
```

結果は `-r` のファイルに出ます。CSV にすると、最後の行を読めば 1 日の合計（電力量 `energy`、逸脱 `dev`）です。R = 3、上限 4 kW の点は 31.92 kWh で、L1-1 の表と同じです。失敗した点は、モデルの `assert(R > 0, ...)` が初期化の途中で実行を止め、終了コードが 255 になります。掃引の側で終了コードを見て、1 行の記録（`status = error`）に残します。L1-1 の失敗の記録と同じ形です。

1 回の実行は、プロセスの起動を含めて 0.02 s の桁でした（42 点の中央値は十数 ms、最大でも 0.02 s ほど。手元の一例）。3 つのモデルのビルドは、1 回の `omc` の呼び出しで数秒です。L1-11 は SimpleHouse の 12 s を `t_run` に使いました。この部屋の実測は 0.02 s の桁です。モデルが違うので優劣は言えませんが、見積もりの式に入れる桁としては約 3 桁違います。10 の 6 乗回でも、直列で数時間です。実行のたびに値が変わるので、CSV と試験には入れていません。

## 何が変えられて、何が変えられないか

[`OverrideProbe`](../../../src/Modelica/optimization-experiments/OptimizationExperiments.mo) という小さなモデルで確かめました。パラメータは `a`（普通）、`b = 3a`（`a` に従属）、`f`（`final`）、`e`（`annotation(Evaluate=true)`）、`g = 2e`（`e` に従属）、`n`（配列の大きさ）、`useA`（if 方程式の条件の Boolean）です。表の値は、各パラメータの値（`d(y)/dt = パラメータ` を 1 s 積分した値）です。`useA` の列は、真なら 1、偽なら 2 になる量です。

| 指定 | a | b | g | e | f | n | useA（真なら 1） | omc の警告 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| （なし） | 2 | 6 | 14 | 7 | 5 | 2 | 1 | なし |
| `-override=a=5` | 5 | 15 | 14 | 7 | 5 | 2 | 1 | なし |
| `-override=b=9` | 2 | 6 | 14 | 7 | 5 | 2 | 1 | 変更できないと警告 |
| `-override=g=1` | 2 | 6 | 1 | 7 | 5 | 2 | 1 | なし |
| `-override=f=6` | 2 | 6 | 14 | 7 | 5 | 2 | 1 | 変更できないと警告 |
| `-override=e=8` | 2 | 6 | 14 | 7 | 5 | 2 | 1 | 変更できないと警告 |
| `-override=n=3` | 2 | 6 | 14 | 7 | 5 | 2 | 1 | 変更できないと警告 |
| `-override=useA=false` | 2 | 6 | 14 | 7 | 5 | 2 | 1 | 変更できないと警告 |
| `-override=nonsense=1` | 2 | 6 | 14 | 7 | 5 | 2 | 1 | 名前が無いと警告 |
| `-override=stopTime=0.5` | 2 | 6 | 14 | 7 | 5 | 2 | 1 | 名前が無いと警告 |
| `-override=a=abc` | 0 | 0 | 14 | 7 | 5 | 2 | 1 | 小さい値か 0 と警告 |
| `-override=a=5,a=6` | 6 | 18 | 14 | 7 | 5 | 2 | 1 | 同じ名前を 2 回指定したと警告 |
| `-overrideFile=ov.txt` | 4 | 12 | 3 | 7 | 5 | 2 | 1 | なし |
| `-override=a=5 -overrideFile=ov.txt` | 4 | 12 | 3 | 7 | 5 | 2 | 1 | 同じ名前を 2 回指定したと警告 |
| `-overrideFile=missing.txt` | （結果なし） | | | | | | | ファイルを開けず終了（終了コード 1） |

読み方は 5 つです。

- `a` を変えると、従属する `b` は追従します（`b = 15`）。`b` を直接指定すると、変更できないと警告が出て、既定値で走ります。
- `f`（`final`）、`e`（`Evaluate`）、`n`（配列の大きさ）、`useA`（条件）も、警告が出て既定値のままです。警告の文面は「構造に関わる、`final`、保護、評価済み、または定数でない束縛をもつようだ」と言い、実行体のソースの判定は `isValueChangeable` が `true` かどうかです [502]。
- `g = 2e` は変更できました。omc 1.28.0-dev.beta.2 の 17 通りでは、従属していても、束縛が変えられるパラメータを含まなければ変えられました。`2*e`・`2*7`・`sin(e)`・`2*f`（`final`）・`if` 式は変えられ、`2*a`・`a+e`・`3*g`（`g = 2*e`）のように変えられるパラメータを含む束縛は変えられませんでした。
- **警告が出ても、終了コードは 0 で、結果ファイルも出ます。** 値が効いていないことに、結果だけを見ても気づけません。掃引のスクリプトは、実行体のログに「not possible to override」や「not found in model」が出ていないかを必ず見てください。
- 名前の綴りを間違えても、同じ形の警告だけで走ります。数値でない `a=abc` は 0 になり、小さい値の警告だけが出ます。終了時刻のような実験の設定（`stopTime`）は変数ではないので、名前が無いと警告されます。終了時刻などは `-stopTime` など別の旗で与えます [310]。

## `-overrideFile`

変数が多いときは、`名前=値` を 1 行に 1 つ書いたファイルを、`-overrideFile=ファイル` で渡します [310]。上の表の `-overrideFile=ov.txt`（`a=4`、`g=3`）の行のとおり、`-override` と同じ結果になります。

手引きと、ソースの説明文（L1-1 が引いた [330]）は、「`-overrideFile` は `-override` と併用できない」と書きます。1.27.2 の実行体は、併用の指定を受け付けました。`-override=a=5` と `-overrideFile=ov.txt`（`a=4`）を一緒に渡すと、同じ名前の警告が出て、ファイルの値（4）が使われました。実行体のソースも、両方を 1 つの表に読み込み、あとから読むファイルが勝つ書き方です [502]。手引きの記述と実際の挙動が違う例ですが、不具合と断定せず、併用に頼らないでください。存在しないファイルを渡すと、実行体はファイルを開けないと言って終了コード 1 で止まります（この場合は結果ファイルもありません）。

## 掃引のスクリプト

この教材では、Python の標準ライブラリの `subprocess` で実行体を呼びました。点ごとに、旗を作る、実行する、終了コードとログの警告を見る、結果ファイルの最後の行を表にする、の 4 つだけです。並列の実行は、実行していません。OMPython などは [L3-5](l3-5-om-tools.md)。

## 数値例（この教材で実行したもの）

実行した（手元、omc 1.27.2、MSL 4.1.0、2026-12-16）。omc を呼ぶのは [`refresh_optimization_om.py`](../../../src/Modelica/optimization-experiments/refresh_optimization_om.py) だけで、結果は [`sweep_grid.csv`](../../../data/optimization-om/sweep_grid.csv) と [`override_probe.csv`](../../../data/optimization-om/override_probe.csv) に残しました。42 点の電力量（kWh、omc の実行体の値）です。

| R K/kW | 上限 2 kW | 3 kW | 4 kW | 5 kW | 6 kW | 8 kW |
| --- | --- | --- | --- | --- | --- | --- |
| 0.0 | 誤り | 誤り | 誤り | 誤り | 誤り | 誤り |
| 1.0 | 16.00 | 24.00 | 32.00 | 40.00 | 48.00 | 64.00 |
| 2.0 | 16.00 | 24.00 | 32.00 | 40.00 | 47.86 | 56.35 |
| 3.0 | 16.00 | 24.00 | 31.92 | 36.03 | 38.21 | 39.20 |
| 4.0 | 16.00 | 23.85 | 27.20 | 28.38 | 28.71 | 28.86 |
| 5.0 | 16.00 | 20.89 | 22.13 | 22.44 | 22.53 | 22.59 |
| 6.0 | 15.59 | 17.75 | 18.20 | 18.31 | 18.36 | 18.39 |

```bash
python3 src/Modelica/optimization-experiments/refresh_optimization_om.py   # omc を呼ぶ（手元だけ）
python3 src/Python/figures/fig_optimization_om.py                          # CSV から照合と図を作る（omc は呼ばない）
python3 -m unittest tests/test_optimization_om_results.py                  # CSV と本文の数字の一致
```

試験は omc を呼びません。CSV で、成功 36・失敗 6 の点が L1-1 と同じであること、Python との差が丸めの幅の内であること、変更できなかった指定が既定値のままであることを見ます。

## よくある誤り

- 警告を見ずに、掃引が効いていると思う。確認: ログに「not possible to override」「not found in model」が無いこと、結果が点ごとに変わること
- 従属するパラメータを直接指定する: 束縛に変えられるパラメータ（`b = 3a` の `a`）を含むと変えられない（1.27.2 の `b` と、1.28.0-dev.beta.2 の 17 通り）。確認: `a` を指定する
- `-override` と `-overrideFile` を併用して、値の優先を取り違える: 同じ名前はファイルが勝つ。確認: 併用しない、または警告を見る

## もっと深く

- 前のページ: [L1-1 パラメータスイープと実験計画](l1-1-sweep-and-doe.md)（掃引の考え方と L1-1 の表）
- 関連: [L1-11](l1-11-cost-reproducibility.md)（`t_run` の実測は、このページが 0.02 s の桁）、[L3-3](l3-3-omc-forward-sensitivity.md)（差分による感度に `-override` を使う）
- [L3-2](l3-2-fmi-flags.md)、[L3-5](l3-5-om-tools.md)
- 入口: [最適化・スイープ・同定の掘り下げ資料](index.md)

## 出典

- 確認日: 2026-12-16。omc 1.27.2、MSL 4.1.0、Python 3.14.7 で実行（手元）。
- 原因の切り分け（S194、2026-12-23）: 手元の再計算と omc 1.28.0-dev.beta.2 の実行。結果の表・条件・棄却した説明は `data/open-causes-2026-12b/`（README.md）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-16。`-override`・`-overrideFile`・`-stopTime`・`-tolerance`。本文を取得）。
- [330] [OpenModelica v1.27.2 `simulation_options.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/util/simulation_options.c)（確認日 2026-12-16。`-overrideFile` の「併用できない」の説明文。本文を取得）。
- [502] [OpenModelica v1.27.2 `simulation_input_xml.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/simulation_input_xml.c)（確認日 2026-12-16。上書きの実装、`isValueChangeable`、警告の文面、2 つの旗を 1 つの表に読む処理。`curl` で原文を取得）。
- 【未確認】`isValueChangeable` のソースでの条件の網羅は未（17 通りの束縛の実験の範囲だけ）。並列実行の結果。OMPython の `ModelicaSystemDoE`。100 点を超える掃引と、`mat` 形式の結果ファイルでの時間。
