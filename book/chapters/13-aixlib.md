# AixLib：低次の建物モデルと HVAC の部品、追加の依存の読み方

## 学習目標・前提・時間

- AixLib の開発元・中身・ライセンスを、配布元の記述を挙げて説明できる。
- 低次（ReducedOrder）と高次（HighOrder）の建物モデルを、三つの基準で比べて選べる。
- 追加の依存（SDF、Modelica_DeviceDrivers）と、OpenModelica で使えるかどうかを、「配布元の記述」「第三者の試験ページ」「自分で実行した結果」に分けて書ける。
- 配管の流量が下がると遅れが長くなり熱が減ることを、11 章の式で計算できる。

前提は [12](12-ibpsa.md) の IBPSA と派生、[11](11-buildings.md) の熱輸送と `uses`、[10](10-building-thermal.md) の 1R1C。時間は 75 分。次は [14](14-clara.md)。

## 対象と位置づけ

AixLib は RWTH Aachen University の E.ON Energy Research Center で開発されている。README は「建物の性能シミュレーションのための Modelica モデルライブラリ」と述べ、HVAC 系のモデルと、高次・低次の建物モデルを含むと書く [110]。[12](12-ibpsa.md) の表のとおり、IBPSA を核とする 4 つの派生の 1 つである。ただし AixLib の README に IBPSA の記述は無い。

最新のリリースは v3.0.1（2026-06-23 公開）で、main の `package.mo` も 3.0.1 を宣言する [111][113]。ライセンスは README が 3-clause BSD と書き [110]、`UsersGuide` の License は「修正した 3-clause BSD」で、著作権者を RWTH Aachen University と表記する [112]。気象ファイルを読む C 関数（`getTimeSpan.c`）だけは NetBSD 財団の別の BSD 系ライセンスが付く [112]。GitHub の API は license を `null` と返す [113]。再配布するときは License の全文を読む。

## 原理: AixLib の中身と、低次・高次の選び方

トップのパッケージは次のとおり [114]。

| パッケージ | 中身（ディレクトリ名からの読み取り） |
| --- | --- |
| `Fluid` | 機器と流体の部品。BoilerCHP・CHPs・Chillers・HeatPumps・Storage・Movers・DistrictHeatingCooling など |
| `Systems` | 機器を組んだ系。HydraulicModules・ModularAHU・ScalableGenerationModules・TABS |
| `ThermalZones` | 建物の室。HighOrder・ReducedOrder・ISO13790 |
| `BoundaryConditions`・`Controls`・`DataBase`・`Electrical`・`Airflow`・`Media`・`Utilities` | 気象・制御・データ・電気・換気・媒体・補助 |
| `Examples`・`Obsolete` | 例と旧版 |

これは名前を読んだだけで、各クラスの中身は読んでいない。IBPSA にも `Fluid`（Chillers・HeatPumps・Storage など）と `ThermalZones`（ISO13790・ReducedOrder）がある [118]。Buildings v12.1.0 の `ThermalZones` にも `ReducedOrder` がある [118]。したがって「AixLib 固有の部品」を名前だけで言うことはできず、IBPSA との差は【未確認】である。名前の上で AixLib にあって IBPSA の同じ階層に見えないのは、`Fluid` の BoilerCHP・DistrictHeatingCooling、`Systems` などだが、中身は比べていない。

`ThermalZones/ReducedOrder/RC` は、VDI 6007 Part 1 の構成に基づく [115]。壁の要素は外壁か内壁で、窓は熱容量を持たない要素として置く [115]。`OneElement` は外壁の RC 鎖だけ、`TwoElements` は内壁の RC 鎖を足す [115]。`HighOrder` は `Rooms`・`House` などを持つ [114]。

低次か高次かを選ぶ基準はこの教材の整理として次の三つとする（配布元の記述ではない）。

1. 計算時間。要素と状態が増えると増える。
2. 必要な時空間分解能。室の中の温度分布や 1 時間より細かい応答が要るか。
3. 同定に必要な測定値の量。R と C の数が増えるほど、同定する値と測定が増える。

## 式の導出と単位の確認

1. 1R1C（10 章）は `C*dT/dt = G*(Tout-T) + Q`。熱抵抗 `R = 1/G` [K/W] とすると、時定数は `tau = R*C`。単位は `(K/W)*(J/K) = J/W = s`。
2. RC の鎖は蓄熱の要素（C）の数だけ状態を持つ。`OneElement` の宣言は外壁の `CExt[nExt]`（nExt 個）、`RExt[nExt]` と `RExtRem`（nExt + 1 個）、窓の `RWin`（1 個）である [115]。室内空気の容量は、実行の結果で効いていた（下の収支）。
3. 配管は 11 章の式をそのまま使う。熱流は `Q = m_dot*cp*dT`（単位は `kg/s * J/(kg K) * K = W`）、遅れは `tau = rho*A*L/m_dot`（`(kg/m3)*m2*m/(kg/s) = s`）。

## 数値例

**1. 配管の部分負荷。** 11 章の表（09 章の配管、L = 10 m、D = 0.05 m、cp = 4184）の 2 行を使う。流量 1 kg/s、dT = 10 K で熱は 41.84 kW、遅れは 19.55 s。流量を 0.1 kg/s に下げると、熱は 4.184 kW に減り、遅れは 195.5 s に伸びる。流量が 1/10 になると、熱は 1/10、遅れは 10 倍である。旧版の演習が 42 kW と書いたのは cp = 4200 を使った値で、4184 との差は 0.38 % である。遅れは配管の長さに比例し、10 m の配管の値を地区の配管の長さに読み替えてはならない。

**2. 次数と時定数。** 10 章の C = 1e6 J/K、G = 100 W/K では `R = 1/100 = 0.01 K/W`、`tau = R*C = 10000 s`。時定数は 1 つで、C が 1 つ、R が 1 つである。`OneElement` を nExt = 3 にすると、外壁の C は 3 つ、R は 4 つ、窓の R が別に 1 つになる。壁の蓄熱だけで状態が 3 つあるので、時定数は最大 3 つで、1R1C の 1 つの値 10000 s には畳めない。R と C の値を AixLib の実際のパラメータで決めた計算は、していない。

**結果の区分。** 配管の値と 10 章の値は 11 章・10 章と同じ Python の計算（手元で実行）。`OneElement` の応答が 1R1C とどれだけ違うかは、パラメータを揃えた比較をしていないので書けない。

## 依存を読む: uses と OpenModelica

AixLib 3.0.1 の `uses` は Modelica 4.0.0、SDF 0.4.4、Modelica_DeviceDrivers 2.1.1 である [111]。Modelica 4.0.0 は 11 章・12 章と同じ読み方で MSL の版を合わせる。SDF と Modelica_DeviceDrivers は MSL ではない追加の依存で、中身は確かめていない【未確認】。

「OpenModelica で使えるか」は、次の三つに分けて書く。

| 区分 | 読み取った内容 |
| --- | --- |
| 配布元の記述 | `package.mo` と `UsersGuide` が「Dymola でしか試験していない」と書く [111][112]。README は OpenModelica の準備状況のバッジに libraries.openmodelica.org へのリンクを置くが、対応を述べる文は無い [110] |
| 第三者の試験ページ | OpenModelica の試験ページ [116] は、AixLib 3.0.1 を OMCompiler v1.27.2（実行日時 2026-12-01 22:40:42）で試した行を載せる。全 1172 モデル、フロントエンドを通ったのが 1131、コンパイルが 1122、シミュレーションが 1025、検証（Verification）が 0。無効なモデルは 13 件 |
| この教材 | v3.0.1 の例 1 つ（`SimpleRoomOneElement`）を手元で実行した（OpenModelica 1.27.2、2026-12-03）。SDF と Modelica_DeviceDrivers は入れず、`checkModel` と 1 年の `simulate` が通った。CI の `ibpsa-aixlib` ジョブが同じ検査を回す |

試験ページの「シミュレーション 1025」は、シミュレーションの段階まで終わったモデルの数で、結果が正しいことを示さない。「検証 0」の理由はページに書かれていなかった【未確認】。このページの値は OpenModelica 側が回した結果で、手元でも CI でも再現していない。したがって、書けるのは「1 例が手元で通った」までで、AixLib が動くとは書かない。

## SimpleRoomOneElement を実行した結果

AixLib 自身の例を実行した。

| 項目 | 内容 |
| --- | --- |
| 例と版 | `AixLib.ThermalZones.ReducedOrder.Examples.SimpleRoomOneElement`、v3.0.1（commit `e5df9a8`） |
| 条件 | 外壁を 1 つの RC 要素（`nExt = 1`、CExt = 5.26e6 J/K）にした空気 52.5 m3 の 1 室。冷暖房も換気も無い。San Francisco の TMY3、内部発熱は毎日 7〜17 時の表。SDF と Modelica_DeviceDrivers は入れず、読み込みを飛ばす通知が出たが、`checkModel` は成功した |
| 実行 | 手元の OpenModelica 1.27.2、2026-12-03。816 式・816 変数。1 年を、シミュレーション 6.8 秒、全体 10.2 秒で実行。手元の 1 回で、CI の `ibpsa-aixlib` ジョブが同じ検査を回す。手順は `src/Modelica/external/README.md`、基準は `src/Modelica/external/verify_aixlib.py` の冒頭 |
| 外気温 | 2.2〜33.2 ℃、年平均 13.8 ℃（基準 12〜16 ℃。気象ファイルが読めている） |
| 内部発熱の積分 | 放射 1.0512e9 J、対流 3.6792e9 J（表から 80 W × 10 h × 365 日 = 1.0512e9 J など、0.1 % 以内） |
| 壁の熱容量の収支 | C ΔT = 3.30e7 J、∫Q = 3.41e7 J（流れた量 2.7e10 J の 0.1 % 以内。差は 0.004 %） |
| 部屋全体の収支 | 蓄熱の変化 3.28e7 J、流入の積分 3.44e7 J（同じく 0.1 % 以内。差は 0.006 %）。空気の収支 dU = ∫Q も同じ幅で成り立ち、空気の容量は効いている |
| 外壁・窓から出る熱 | −4.9e9 J、−3.0e10 J（どちらも負で、熱は外へ出る） |
| 室温 | 10.3〜79.2 ℃、年平均 35.5 ℃（基準は年平均が外気より高く、0〜100 ℃）。夏に 79 ℃になるのは日射を遮らず冷房も無い例だからで、実建物の性能ではない |

## 地区配管をどちらのモデルが持つか

住宅一棟の室温制御なら、建物と端末だけを先に検証する。地区では熱源から各建物への往復の配管が入り、その遅れと熱損失を、どのモデルが持つかを先に決める。建物側のモデル、熱源側のモデル、配管の専用のモデルのどれかである。AixLib には `Fluid/DistrictHeatingCooling` があり、Demands・Pipes・Supplies・BaseClasses を持つ [117]。ただし中身は読んでいない【未確認】。同じ `PlugFlowPipe` は `AixLib.Fluid.FixedResistances` にもあり、12 章で扱った。

どれを選んでも、検証は両端で行う。熱源の出口と需要家の入口で流量と温度を比べ、供給と還りの温度差だけで配管の損失を無視しない。

## 構成図

```mermaid
flowchart LR
  W["BoundaryConditions（気象）"] --> Z["ThermalZones（低次・高次）"]
  P["Fluid・Systems（熱源・配管・端末）"] <--> Z
  C["Controls（制御）"] --> P
  D["uses: MSL 4.0.0・SDF・Modelica_DeviceDrivers"] -.-> A["AixLib 3.0.1"]
  Z --> A
  P --> A
```

パッケージ名から整理した役割の関係を表す図で、特定のモデルの接続ではない。破線は `uses` による依存の宣言である。矢印の向きは役割の関係で、`<-->` は熱と流量のやり取り、ほかは情報の流れを表す。

## 実行

```bash
python3 src/Python/figures/fig_pipe_heat_transport.py
python3 scripts/build_figures.py --check
python3 -m unittest tests.test_book_figures -v
```

1 本目は 11 章の CSV と SVG を作り直す。この章の配管の数値は 11 章のモジュールの出力と同じである。

## 期待結果と図の読み方

![配管の輸送遅れと質量流量の関係。双曲線で、14.62 kg/s と 1 kg/s の点](../../data/pipe-heat-transport/delay_vs_flow.svg)

11 章の図の再掲である。横軸は質量流量 kg/s、縦軸は遅れ s。1 kg/s の点が 19.55 s、流量が小さいほど遅れは急に長くなる。数値例 1 の「流量が 1/10 になると遅れが 10 倍」を、この曲線の上で確かめる。

結果の区分: 配布元の読み取り（取得して要約を経由して読んだ。要旨のみ）、OpenModelica の試験ページ（ページを取得して表を読んだ。第三者の結果で、未再現）、Python の計算（手元で実行）、AixLib の例の実行（手元で実行）。

## よくある誤りと切り分け

- 症状: 「試験ページで 1025 モデルがシミュレーションまで進んだので、AixLib の結果は正しい」と書く。原因: 段階の通過と、結果の検証を混ぜた。確認: 同じ行の Verification の列（0）。
- 症状: 「配布元が Dymola だけと書くので、OpenModelica では動かない」と書く。原因: 試験した範囲の記述を、動かない保証と読んだ。確認: 配布元の文は「試験した」と述べるだけで、動かないとは述べない。
- 症状: MSL の版だけをそろえて、SDF と Modelica_DeviceDrivers の解決を見ない。原因: 追加の依存を見落とした。確認: 取得版の `package.mo` の `grep -n 'uses(' package.mo` と、翻訳ログの読み込みの行。
- 症状: `OneElement` を 10 章の 1R1C の置き換えとして扱う。原因: C と R の数が違う。確認: 宣言の `nExt`、`CExt`、`RExt`、`RExtRem`、`RWin`。

## 演習

[演習 13](../exercises/13-aixlib.md) の「比較基準」「配布元の記述」「部分負荷の配管」「次数と時定数」「uses と試験ページ」「誤りの指摘」の 6 問と、発展 1 問。

仕組みの図解は [ch13-aixlib-order-and-uses.html](../figures/explainers/ch13-aixlib-order-and-uses.html)。スライド・低次モデルの次数・流量のスライダーをまとめたノートは `src/marimo/ch13_aixlib_order_and_uses.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- AixLib は RWTH Aachen の E.ON ERC が開発する IBPSA の派生の 1 つで、`ThermalZones`（低次・高次）と `Fluid`・`Systems`（HVAC の部品）を持つ。低次と高次は、計算時間・分解能・同定の測定値の三つで選ぶ。
- 依存は取得版の `uses`（MSL 4.0.0、SDF 0.4.4、Modelica_DeviceDrivers 2.1.1）で読む。OpenModelica で使えるかは、配布元の記述、第三者の試験ページ、自分の実行を分ける。この教材の実行は 1 例だけ。
- 配管の流量が下がると、熱は流量に比例して減り、遅れは反比例して伸びる。

次は [14](14-clara.md) で、蒸気サイクルの ClaRa を扱う。

## 制約と出典

- 確認日: 2026-12-02 UTC。[116] は表を直接取得して読んだ。そのほかは取得して要約モデルを経由して読んだ（要旨のみ）。全文は読んでいない。
- 取得・実行したのは AixLib v3.0.1 の `SimpleRoomOneElement` だけ（手元。CI の `ibpsa-aixlib` ジョブが同じ検査を回す）。SDF・Modelica_DeviceDrivers は入れていない。
- 【未確認】: IBPSA と AixLib の部品の差、SDF と Modelica_DeviceDrivers の中身、`DistrictHeatingCooling` の中身、試験ページで検証が 0 の理由、README が案内する submodule の扱い（main のルートの一覧に `.gitmodules` は見えなかった）。
- 版: AixLib 3.0.1（main、リリース v3.0.1）。MSL 4.0.0。
- [110] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/README.md
- [111] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/package.mo
- [112] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/UsersGuide/package.mo、https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/UsersGuide/License.mo
- [113] https://api.github.com/repos/RWTH-EBC/AixLib、https://api.github.com/repos/RWTH-EBC/AixLib/releases/latest
- [114] https://api.github.com/repos/RWTH-EBC/AixLib/contents/AixLib、同 `/AixLib/Fluid`、`/AixLib/Systems`、`/AixLib/ThermalZones`、`/AixLib/ThermalZones/HighOrder`、`/AixLib/ThermalZones/ReducedOrder/RC`
- [115] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/ThermalZones/ReducedOrder/RC/package.mo、同 `OneElement.mo`、`TwoElements.mo`
- [116] https://libraries.openmodelica.org/branches/overview-combined.html（AixLib の節、v1.27 の行）
- [117] https://api.github.com/repos/RWTH-EBC/AixLib/contents/AixLib/Fluid/DistrictHeatingCooling、https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/Fluid/DistrictHeatingCooling/package.mo
- [118] https://api.github.com/repos/ibpsa/modelica-ibpsa/contents/IBPSA、同 `/IBPSA/Fluid`、`/IBPSA/ThermalZones`、https://api.github.com/repos/lbl-srg/modelica-buildings/contents/Buildings/ThermalZones?ref=v12.1.0
- AixLib の `PlugFlowPipe` と IBPSA の関係の出典は [12](12-ibpsa.md)。11 章の `uses` の読み方は [11](11-buildings.md)。

[//]: # (chapter-type: v2)
