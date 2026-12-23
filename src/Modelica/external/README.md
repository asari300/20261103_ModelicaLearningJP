# 外部 Modelica ライブラリの例（Buildings の SimpleHouse は CI で実行。IBPSA・AixLib・Chemical・PowerSystems・OMChemSim・VirtualFCS は `ibpsa-aixlib` ジョブで実行。ClaRa は手元だけ）

外部ライブラリは同梱しない。Buildings の公式 `Buildings.Examples.SimpleHouse`（水放熱器、空気ゾーン、壁熱容量、気象読込）を、CI の OpenModelica 1.27.2 でロード・検査・1 日積分している（S025）。

## 版の選択と理由

| | |
| --- | --- |
| 版 | Buildings **v12.1.0**（2025-05-29）、commit `560c8e4337169b95d6570716784ff0bff5d7ad4e` |
| MSL | `uses` は 4.0.0（`Buildings/package.mo` の `uses(Modelica(version="4.0.0"))`）。OpenModelica 1.27.2 は 4.1.0 を読み込み（CI のログの通知、run 46892562086）、教材の他のモデルと同じ MSL 4.1.0 を使う。どちらも `omlibrary` に入っている |
| OpenModelica との相性 | OpenModelica のパッケージ索引で `fullSupport`（12.0.0・12.1.0・12.1.2・13.0.1・14.0.0 などが `fullSupport`。12.1.1 以降は MSL 4.1.0 を使う） |
| 取得 | `git clone --depth 1 --branch v12.1.0` して、`git rev-parse HEAD` が上の commit と一致するかを確かめる。リリースの zip（255 MB）ではなく git にした理由: GitHub のリリース資産の直リンクが 504 を返し続けることがあり（この回の run 42466173046 の Rumoca の取得と、手元での Buildings の zip の取得で確認）、git の commit は内容で決まるので SHA-256 の固定と同じ強さになる。`actions/cache`（キー = commit）で 2 回目以降は取得しない |
| ライセンス | 3-clause BSD（[Buildings README](https://github.com/lbl-srg/modelica-buildings/blob/v12.1.0/README.md)、[legal.html](https://github.com/lbl-srg/modelica-buildings/blob/v12.1.0/Buildings/legal.html)）。リポジトリには取り込まない |

出典: [Buildings v12.1.0](https://github.com/lbl-srg/modelica-buildings/releases/tag/v12.1.0)、[SimpleHouse.mo](https://github.com/lbl-srg/modelica-buildings/blob/v12.1.0/Buildings/Examples/SimpleHouse.mo)、[OpenModelica のパッケージ索引](https://libraries.openmodelica.org/index/v1/index.json)（確認 2026-11-08）。

## 実行（CI の `buildings` ジョブ）

```sh
git clone --depth 1 --branch v12.1.0 https://github.com/lbl-srg/modelica-buildings.git /tmp/modelica-buildings
export BUILDINGS_ROOT=/tmp/modelica-buildings OUTDIR=/tmp/buildings-out
omc src/Modelica/external/verify-buildings.mos | tee /tmp/buildings.log   # リポジトリの根で
python3 src/Modelica/external/verify_buildings.py /tmp/buildings.log /tmp/buildings-out
```

[verify-buildings.mos](verify-buildings.mos) が `loadModel(Modelica, {"4.0.0"})`、Buildings の `loadFile`、`checkModel`、1 日（86400 s、1440 区間、許容差 1e-6、`dassl`）の `simulate` を行う。[verify_buildings.py](verify_buildings.py) が、結果を見る前に決めた基準で確かめる。

## 結果（run 42466555449、2026-11-08）

- `checkModel` 成功（1247 式・1247 変数）、初期化とシミュレーションが成功。実行時間は run 42465933711（S025 の最初の run で、物理の検査は落ちたが omc の step は成功）のログで、全体で 12 秒（`time` の real 12.122 s）、コンパイル 3.4 s（timeCompile 3.378 s）、積分 0.12 s（timeSimulation 0.124 s）、omc の合計 5.14 s（timeTotal）。run 42466555449 のログは real 16.301 s、timeCompile 7.62 s、timeSimulation 0.153 s。6 つの run の real は 11.7〜21.6 s（`data/simplehouse-run-time-2026-12/`）。
- 室温 19.84〜22.00 ℃（基準は 15〜25 ℃）。外気は −12.3〜−1.1 ℃（Chicago の 1 月 1 日。気象ファイルが読めている）。
- 暖房は 20〜22 ℃のヒステリシスどおり（オン 85 %、切り替え 4 回。22 ℃を 0.3 K 超えてオン・20 ℃を 0.3 K 下回ってオフの標本は 0 個）。ダンパは 0.25〜1。
- エネルギー: 壁の熱容量 C ΔT = 1.403e7 J、ポートの熱流の積分 1.405e7 J、各部品の熱流の和 1.405e7 J（基準は流れた量の 2 %）。放熱器が出した熱 5.10e7 J、加熱器が入れた熱 5.17e7 J（1.2 % の差。基準は 10 %）。

**符号の約束（最初の run の訂正）**: Buildings の放熱器の `Q_flow` は、出した熱の符号を反転したもの（暖房中は −700 W）。基準を決めたときの私の想定は逆で、最初の run（42465933711）で 3 つの基準が落ちた。符号の解釈だけを直し、閾値は変えていない（log/work/2026-11-08-s025-buildings-rumoca.md）。

## 制限

- 1 日（1 月 1 日）だけ。年間（SimpleHouse の既定は 3.1536e7 s）は回していない。
- 結果の絶対値（暖房 5.2e7 J など）は、この気象とモデルの設定での値で、実建物の性能ではない。参照結果（Buildings 付属の `Resources/ReferenceResults`）との比較はしていない。
- 他の Buildings のクラス（`Buildings.Examples.Tutorial` など）と、Buildings 以外で CI が回すのは下の節のライブラリの例で、BuildingSystems、IDEAS などは未実行。
- [buildings-simplehouse.mos](buildings-simplehouse.mos) は、手元に Buildings を `Buildings/` に展開した人向けの元のスクリプトで、CI では使わない。


# IBPSA と AixLib の例（CI の `ibpsa-aixlib` ジョブ、S107）

Buildings と同じ形（commit を固定して取得し、取得後に commit を照合し、`actions/cache` に置き、`checkModel` と `simulate` と物理の照合）で、ライブラリ自身が配布する `Examples` を 1 つずつ回す。コードはこのリポジトリに取り込まない。

| | IBPSA | AixLib |
| --- | --- | --- |
| 版 | master の `version="4.0.0"`、commit `7d578c0f5296cbea426f033d03a5d1993cdfc100`（2026-11-30）。GitHub のタグは v3.0.0（2018）が最後で、4.0.0 のタグは無いので commit で固定する | v3.0.1、commit `e5df9a8da27833ee391c2f7a0adbcd80278f47d2`（タグ。13 章の版） |
| `uses` | Modelica 4.1.0 | Modelica 4.0.0・SDF 0.4.4・Modelica_DeviceDrivers 2.1.1 |
| 例 | `IBPSA.Fluid.FixedResistances.Examples.PlugFlowPipe`（12 章の `PlugFlowPipe`。配管壁と出口の混合体積がある管と無い管に、50 ℃→70 ℃の階段を入れる。1000 s） | `AixLib.ThermalZones.ReducedOrder.Examples.SimpleRoomOneElement`（13 章の `OneElement`。外壁 1 要素、冷暖房なし、San Francisco の TMY3。1 年） |
| ライセンス | 3-clause BSD（[README](https://github.com/ibpsa/modelica-ibpsa/blob/7d578c0f5296cbea426f033d03a5d1993cdfc100/README.md)、`IBPSA/legal.html`。2026-12-03 に取得して読んだ） | 3 節の BSD に「改良を非独占・無償で許諾する」段落を足したもの（`AixLib/UsersGuide/License.mo`。`getTimeSpan.c` だけ NetBSD 財団の BSD 系ライセンス）。2026-12-03 に取得して読んだ |
| OpenModelica | 手元の 1.27.2 で checkModel・simulate が通った（下） | 同じ。SDF・Modelica_DeviceDrivers は入れず、読み込みを飛ばした通知が出るが、この例は使わない |
| 取得 | `git init` → `git fetch --depth 1 origin <commit>` → `git checkout`（タグの無い commit を固定）。約 131 MB（展開後） | `git clone --depth 1 --branch v3.0.1`。約 277 MB（展開後。Resources が 182 MB） |
| キャッシュの鍵 | `ibpsa-<commit>` | `aixlib-<commit>` |

実行（リポジトリの根で。手元で試すなら `HOME` を SDF などの入っていないものにすると CI と同じ条件になる）:

```sh
export IBPSA_ROOT=/tmp/modelica-ibpsa AIXLIB_ROOT=/tmp/modelica-aixlib OUTDIR=/tmp/ibpsa-out
omc src/Modelica/external/verify-ibpsa.mos | tee /tmp/ibpsa.log
python3 src/Modelica/external/verify_ibpsa.py /tmp/ibpsa.log /tmp/ibpsa-out
OUTDIR=/tmp/aixlib-out omc src/Modelica/external/verify-aixlib.mos | tee /tmp/aixlib.log
python3 src/Modelica/external/verify_aixlib.py /tmp/aixlib.log /tmp/aixlib-out
```

## 手元の結果（OpenModelica 1.27.2、2026-12-03。CI は run 47007480352 以降で成功）

- IBPSA `PlugFlowPipe`: `checkModel` 成功（343 式・343 変数）。1000 s を全体 2.9 秒で実行。配管壁と混合体積の無い管の出口が 333.15 K を超えた時刻は 360.6438 s で、`100 + rho A L / m_flow` = 100 + 995.586 × (π × 0.1² / 4) × 100 / 3 = 360.6438 s と一致（許容は 2 s）。混合体積のある管は 390 s で、遅れて立ち上がる。終わりの状態で `m_flow cp (入口 - 出口)` = 1615 W、周囲へ失う熱 1591 W（差 1.5 %、基準は 5 %）。
- AixLib `SimpleRoomOneElement`: `checkModel` 成功（816 式・816 変数）。1 年（35040 区間）を、シミュレーション 6.8 秒（全体 10.2 秒）で実行。外気温は 2.2〜33.2 ℃、年平均 13.8 ℃（San Francisco）。内部発熱の積分は放射 1.0512e9 J・対流 3.6792e9 J で、表の計算値と一致。壁の熱容量の収支は C ΔT = 3.301e7 J と ∫Q = 3.415e7 J（流れた量 2.7e10 J の 0.004 %）、部屋全体の収支は 3.285e7 J と 3.442e7 J（0.006 %）。外壁ポート・窓ポートからの積分は −4.87e9 J・−3.02e10 J（熱は外へ出る）。室温は 10.3〜79.2 ℃、年平均 35.5 ℃（冷房も遮光も無い例で、実建物の性能ではない）。

## 制限

- 手元で通った 1 回に加え、CI の `ibpsa-aixlib` ジョブでも通った。IBPSA・AixLib は run 47007480352（main f9d8fc2、2026-12-03。14/14 成功）が最初で、run 48416949005（main 69c378a、2026-12-09 22:08 UTC 開始）でも IBPSA 343 式・AixLib 816 式の検査と物理の照合が通った。この run 全体は `precice` ジョブが GitHub の課金側の理由で開始されず failure（ほかの 13 ジョブは成功）。
- IBPSA は master の commit。タグ付きのリリース（v3.0.0、2018）は MSL 3.2 系で、この教材の MSL 4.1.0 とは別の版。
- 2 つとも 1 つの `Examples` だけ。他のクラス、ライブラリ付属の参照結果（`Resources/ReferenceResults`）との比較はしていない。
- 検査の閾値は、手元の試し運転を見てから、式で説明できる幅に置いた（`verify_ibpsa.py`・`verify_aixlib.py` の冒頭）。

## Chemical と PowerSystems の例（S111。VCLib は動かなかった）

同じ `ibpsa-aixlib` ジョブが、commit を固定して取得した 2 つのライブラリの例を 1 つずつ回す。調査（ライセンス・版・`uses`・出典・確認日）は [doc/research/libraries-2026-12-09.md](../../../doc/research/libraries-2026-12-09.md)。

| | Chemical | PowerSystems |
| --- | --- | --- |
| 版 | v2.0.0、commit `2da36279db8adf3effa142a8dfa270c40b0e517d`（BSD 3-Clause。`uses` は Modelica 4.0.0 で、4.1.0 が読み込まれる） | v2.0.0、commit `1ecfd2648d7cd54ed88926594455b713186529de`（Modelica License 2.0。`uses` は Modelica 4.0.0 で、4.1.0 が読み込まれる） |
| 例 | `Chemical.Examples.HeatingOfWater`（水 1 kg に 4180 W、1 s） | `PowerSystems.Examples.Introductory.Units`（三相 408 V・20 Ω の抵抗負荷を SI と pu で 2 つ、0.1 s） |
| 検査 | 264 式・264 変数。質量保存、1 s の上昇 1.0000 K、暗黙の比熱 4179.8 J/(kg K)（MSL の 4184 の 0.5 % 以内） | 208 式・208 変数。P = V²/R = 8323.2 W、I = 20.4 A、pu と SI の一致、50 Hz の回転 |
| 照合 | `verify-chemical.mos`・`verify_chemical.py` | `verify-powersystems.mos`・`verify_powersystems.py` |

```sh
export CHEMICAL_ROOT=/tmp/modelica-chemical POWERSYSTEMS_ROOT=/tmp/modelica-powersystems   # 各 commit を git fetch --depth 1 して checkout
OUTDIR=/tmp/chemical-out omc src/Modelica/external/verify-chemical.mos | tee /tmp/chemical.log
python3 src/Modelica/external/verify_chemical.py /tmp/chemical.log /tmp/chemical-out
OUTDIR=/tmp/powersystems-out omc src/Modelica/external/verify-powersystems.mos | tee /tmp/powersystems.log
python3 src/Modelica/external/verify_powersystems.py /tmp/powersystems.log /tmp/powersystems-out
```

手元の結果（OpenModelica 1.27.2、2026-12-09）は上の表のとおりで、全項目が許容幅内だった。CI でも `ibpsa-aixlib` ジョブで通った（run 48304977822、14/14 成功。run 48416949005 のジョブも成功。Chemical 264 式、PowerSystems 208 式）。Chemical の `HeatingOfWater` は、初期化で t = 0 に範囲外の assertion 警告が 2 件出る（初期化もシミュレーションも成功する。`verify_chemical.py` は件数を出すだけ）。

新しい版（Chemical の `master`・2.0.2、PowerSystems の `master`）でも、同じ `.mos` と `verify_*.py` が無改造で通った（S114、手元で実行。[doc/research/library-upgrade-check-2026-12-09.md](../../../doc/research/library-upgrade-check-2026-12-09.md)）。CI の固定は v2.0.0 のまま。

VCLib（X-HD の `issue01_VCLibDev`）は、`HeatPumpFlowSheets/HPS_model/Components/` に `package.mo` が無く、`omc` が `Expected file .../HPS_model/Components.mo to exist` で読み込みに失敗した。CI には足していない。


# ClaRa・OMChemSim・VirtualFCS の例（S117）

OMChemSim と VirtualFCS は、同じ `ibpsa-aixlib` ジョブが commit を固定して取得して回す。**ClaRa は手元で実行しただけで、CI では未実行**（TILMedia がソースの無いコンパイル済みの共有ライブラリで、CI で動かすかは所有者の判断待ち。S117）。調査（ライセンス・版・`uses`・出典・確認日・実行しなかったもの）は [doc/research/libraries-2026-12-10.md](../../../doc/research/libraries-2026-12-10.md)。

| | ClaRa（手元のみ） | OMChemSim（CI） | VirtualFCS（CI） |
| --- | --- | --- | --- |
| 版 | commit `573a02b1194e3eb2fb289e560b717f66de4b0f65`（タグ無し、1.9.0）と、TILMedia ClaRa のタグ 1.9.0（commit `1845376fb70a32e51c8bbf75ae999c27662b376e`） | `master` の commit `264512978659af5120530be307d371735224743b`（v0.9.0 には `Heater` の例が無い） | v3.0.1、commit `9830f03d094c5ebb7aa6edfd51ba8887e32d6f60` |
| ライセンス | ソースの頭書きは BSD 3-Clause（リポジトリに `LICENSE` は無く、配布元のサイトは Modelica License 2.0）。TILMedia ClaRa は BSD 3-Clause | BSD 3-Clause | MIT |
| 例 | `ClaRa.StaticCycles.Check.TestStacy1`（再熱つき Rankine サイクルの静的な 5 部品） | `Simulator.Examples.Heater.HeaterSimulation`（3 成分の液を 2 MW で加熱） | `VirtualFCS.Examples.ElectrochemicalComponents.CycleBatteryCell`（Li-ion セルの 2 時間の充放電） |
| 検査 | 57 式・57 変数。h が IAPWS-IF97（MSL）と一致、等エントロピー膨張、圧力・流量、熱効率、第 1・第 2 法則 | 347 式・347 変数。モル収支、質量流量、エネルギー収支、相、気液平衡、水の飽和蒸気圧 | 253 式・253 変数。クーロン計数、充放電の 1 周期、熱収支、対流と放射の法則 |
| 照合 | `verify-clara.mos`・`verify_clara.py` | `verify-omchemsim.mos`・`verify_omchemsim.py` | `verify-virtualfcs.mos`・`verify_virtualfcs.py` |

ClaRa は TILMedia ClaRa の**ソースの無いコンパイル済みの共有ライブラリ**（`libTILMedia190ClaRa.so`）を呼ぶ。ClaRa のディレクトリ名が `ClaRa` でないと `omc` が読み込めない。ClaRa の SMArtInt と VirtualFCS の Modelica_DeviceDrivers は、この 2 つの例が使わないので取得しない（読み込みを飛ばした通知が出る）。

```sh
export CLARA_ROOT=/tmp/modelica-clara TILMEDIA_ROOT=/tmp/modelica-tilmedia   # CLARA_ROOT の中に ClaRa/（ClaRa の clone）。TILMEDIA_ROOT は TILMedia ClaRa の clone
export OMCHEMSIM_ROOT=/tmp/modelica-omchemsim VIRTUALFCS_ROOT=/tmp/modelica-virtualfcs
OUTDIR=/tmp/clara-out omc src/Modelica/external/verify-clara.mos | tee /tmp/clara.log
python3 src/Modelica/external/verify_clara.py /tmp/clara.log /tmp/clara-out
OUTDIR=/tmp/omchemsim-out omc src/Modelica/external/verify-omchemsim.mos | tee /tmp/omchemsim.log
python3 src/Modelica/external/verify_omchemsim.py /tmp/omchemsim.log /tmp/omchemsim-out
OUTDIR=/tmp/virtualfcs-out omc src/Modelica/external/verify-virtualfcs.mos | tee /tmp/virtualfcs.log
python3 src/Modelica/external/verify_virtualfcs.py /tmp/virtualfcs.log /tmp/virtualfcs-out
```

手元の結果（OpenModelica 1.27.2、2026-12-10）は全項目が許容幅内だった。OMChemSim（347 式）・VirtualFCS（253 式）は CI の `ibpsa-aixlib` ジョブ（run 48416949005）でも通った。数値と許容誤差の根拠は調査ファイルの 2〜4 節と各 `verify_*.py` の冒頭。

## 制限

- ClaRa は手元で通った 1 回だけで、CI に無い。OMChemSim・VirtualFCS は手元と CI（run 48416949005 の `ibpsa-aixlib` ジョブ）で通った。
- ClaRa は `StaticCycles` の 1 例だけ。全体の蒸気サイクル（`Examples.SteamCycle_01`）は `checkModel` だけで、`simulate` は未実行。SMArtInt を使うモデルは未実行。
- TILMedia の共有ライブラリはソースが無く、中身を確かめていない（commit の固定で内容は決まる）。
