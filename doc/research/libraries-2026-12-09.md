# カタログにあって章に実行の無いライブラリ 3 件の調査（Chemical・PowerSystems・VCLib）

S111。所有者の判断（2026-12-03）「扱うライブラリを増やす」「実行してよい」に従い、カタログ（`catalog/libraries.json`）に載っていて実行の記録が無い 3 件を、配布元で確かめ、手元の OpenModelica 1.27.2 + MSL 4.1.0 で動かした。確認日はすべて 2026-12-09。確かめられなかったものは【未確認】。取得したライブラリはリポジトリに入れず、worktree の外の専用の空ディレクトリに置いた。

## 1. 配布元で確かめたこと

| | Chemical | PowerSystems | VCLib（X-HD） |
| --- | --- | --- | --- |
| リポジトリ | https://github.com/modelica-3rdparty/Chemical | https://github.com/modelica-3rdparty/PowerSystems | https://github.com/RWTH-EBC/X-HD |
| ライセンス | BSD 3-Clause（`LICENSE` の本文を読んだ。著作権者の表記は 2008-2025、個人名義） | Modelica License 2.0（`PowerSystems/package.mo` の `Documentation` が「Modelica license, version 2.0」と書く）。リポジトリに `LICENSE` ファイルは無く、GitHub の API の `license` も空 | `main` の `LICENSE` は BSD 3-Clause（2021、大学名義）。VCLib の本体がある `issue01_VCLibDev` ブランチには `LICENSE` が無い。本体にも `main` のライセンスが及ぶかは【未確認】 |
| 取得の分類 | BSD 系。取得して実行する | BSD / MIT / Apache 系ではない。取得して実行するだけでコードは取り込まない（下の注） | BSD 系だが、上の【未確認】がある。取得して実行を試みただけ |
| 最新のタグ | `v2.0.0`（2025-09-06）。GitHub の Releases は空（API が 404）で、タグだけがある | `v2.0.0`（Release、2024-05-07） | タグも Release も無い |
| 固定した commit | `2da36279db8adf3effa142a8dfa270c40b0e517d`（`v2.0.0` の注釈なしタグが指す commit） | `1ecfd2648d7cd54ed88926594455b713186529de`（`v2.0.0`） | `19d8e313628941ce1d1b26f31a585256cfff91aa`（ブランチ `issue01_VCLibDev`、2021-05-23）。`main`（`38573863926c4b23170015f6173d89870f97b0e5`、2022-05-25）の `VCLib/` は `README.md` だけで、「開発は `issue01_VCLibDev`」と書く |
| 要求する MSL（`uses`） | Modelica 4.0.0 | Modelica 4.0.0 | Modelica 3.2.3、ModelicaServices 4.0.0、AixLib 0.7.3 |
| 版の最新との差 | `master` は 2026-05-01 の commit `33474b4f` で、`v2.0.0` より新しい（タグは付いていない） | `master` は 2026-10-02 の commit `a6ec86f7` で、`v2.0.0` より新しい | `main` が最後に動いたのは 2022-05-25 |
| OpenModelica の索引（`libraries.openmodelica.org`）の区分 | 2.0.0 は `support` | 2.0.0 は `support` | 索引に項目なし |

注: Modelica License 2.0 は、Modelica Association が MSL 3.2.x まで使っていたライセンスで、改変物の再配布に条件を付ける。この調査は取得して実行するだけでコードを取り込まず、再配布もしないので問題ない。ライセンスの法的な解釈はしていない【未確認】。

出典（すべて確認 2026-12-09）:

- Chemical: https://github.com/modelica-3rdparty/Chemical（`LICENSE`、`Chemical/package.mo` の `uses`、タグ `v2.0.0`）
- PowerSystems: https://github.com/modelica-3rdparty/PowerSystems（`PowerSystems/package.mo`、`README.md`、Release `v2.0.0`）
- VCLib: https://github.com/RWTH-EBC/X-HD（`LICENSE`、`README.md`、ブランチ `issue01_VCLibDev` の `VCLib/package.mo`）
- OpenModelica の索引: https://libraries.openmodelica.org/index/v1/index.json

## 2. 手元で実行した結果（OpenModelica 1.27.2、2026-12-09）

`HOME` を MSL 4.1.0（`Modelica`・`ModelicaServices`・`Complex`）だけのディレクトリにして `omc` を回した。手元に入っている他のライブラリ（Chemical 2.0.0 など）を拾わないため。MSL は 4.0.0 を要求されて 4.1.0 を読み込む（通知は「変換スクリプトなしで互換」）。

| | Chemical | PowerSystems | VCLib |
| --- | --- | --- | --- |
| 実行した例 | `Chemical.Examples.HeatingOfWater`（1 s） | `PowerSystems.Examples.Introductory.Units`（0.1 s） | 動かなかった |
| `checkModel` | 成功。264 式・264 変数 | 成功。208 式・208 変数 | 読み込みに失敗 |
| `simulate` | 成功 | 成功 | 未到達 |
| 物理の照合 | 下の 3 節 | 下の 4 節 | なし |
| 検証スクリプト | `src/Modelica/external/verify_chemical.py` | `src/Modelica/external/verify_powersystems.py` | なし |

## 3. Chemical: HeatingOfWater

水 1 kg の溶液に `FixedHeatFlow` で 4180 W を入れて 1 s 走らせる、反応の無い例。ライブラリ自身の説明は「溶液を 1 度温める」。選んだ理由は、10 章の熱収支 `m cp dT/dt = Q` で全部を照合でき、速いこと（全体 3.3 s）。照合した量（手元の試し運転を見てから、式で説明できる幅に置いた。閾値は `verify_chemical.py` の定数）:

| 量 | 値 | 基準 |
| --- | --- | --- |
| 質量の変化 | 相対 2.2e-16 | 質量保存（反応なし）。許容 1e-9 |
| 熱流 | 4180 W で一定 | 固定の熱源 |
| 1 s の温度上昇 | 1.0000466 K（298.15 → 299.15 K） | 4180 J / (1 kg × cp) |
| 暗黙の比熱 `Q t / (m dT)` | 4179.8 J/(kg K) | MSL の水（`ConstantPropertyLiquidWater`、4184 J/(kg K)）の 0.5 % 以内（差は 0.1 %） |
| 中間（0.5 s）の上昇の偏差 | 1.3e-6 K | 一様な上昇。許容 1e-4 K |

正直に残す点: `simulate` の初期化で、`liquidWater.X`（1.00733 で、範囲は 0〜1）と `SelfClustering_K`（53.6963 で、範囲は 0〜1）の assertion 警告が 2 件、t = 0 に出る。初期化は成功し、シミュレーションも成功する。検証スクリプトは件数を出すだけで、判定には使わない。`checkModel` は単位の不整合の警告（`der(A.n_flow_rear) * A.L` と `r_rear_port - r_rear_intern` の単位が違う）と、`inner` の自動生成の警告を多数出す。結果の値は上のとおり熱収支と合う。

## 4. PowerSystems: Introductory.Units

三相の電圧源 408 V（50 Hz）が抵抗 20 Ω につながる回路を、SI の入力と pu の入力（1.02 pu と 1.25 pu、V_nom = 400 V、S_nom = 10 kVA）で 2 つ並べた例。選んだ理由は、代数の式（オームの法則、P = V²/R）で全部を照合でき、速いこと（全体 1.5 s）。ライブラリ自身の説明に、有効電力 8323.2 W と 0.83232 pu の値がある。

| 量 | 値 | 基準 |
| --- | --- | --- |
| 有効電力（SI） | 8323.2 W | V²/R = 408²/20。相対 1e-9 |
| 電流の大きさ | 20.4 A | V/R。相対 1e-9 |
| 無効電力・力率 | 0・1 | 抵抗負荷 |
| pu と SI | P_pu × S_nom = P_SI、I_pu × I_base = I_SI（I_base = S_nom/V_nom = 25 A）、V_pu × V_nom = V_SI | 同じ回路。相対 1e-9 |
| 瞬時値 | i = v/R。v1 = 408 cos(2π · 50 t)、\|v2\| = 408 \|sin(2π · 50 t)\| | 誤差 1.4e-12 V（許容 1e-3 V） |

## 5. VCLib: 動かなかった

`issue01_VCLibDev` の `VCLib/package.mo`（version 1.0.4）を、AixLib v3.0.1（commit `e5df9a8da27833ee391c2f7a0adbcd80278f47d2`、AixLib が要求する SDF と Modelica_DeviceDrivers は入れていない）の後に `loadFile` すると、モデルに到達する前に次のエラーで読み込みに失敗した（原文）:

```text
[.../OMCompiler/Compiler/FrontEnd/ClassLoader.mo:415:13-415:88:writable] Error: Internal error Expected file .../VCLib/HeatPumpFlowSheets/HPS_model/Components.mo to exist
Error: Failed to load package VCLib () using MODELICAPATH ....
```

原因は VCLib 側の構造で、`VCLib/HeatPumpFlowSheets/HPS_model/package.order` が `Components` を挙げているのに、`HPS_model/Components/` ディレクトリに `package.mo` が無い（`package.order` だけがある）。ライブラリの構造としてそのままでは読めない。後続の `checkModel` は `Class VCLib.Media.Refrigerants.Examples.RefrigerantProperties not found in scope <top>` で失敗した。

無理に通さなかった（ディレクトリを手で直す、`package.order` を書き換える、部分だけを読み込む、などはしていない）。副次の確認: `VCLib.Components.HeatPumps.SimpleHeatPumpMSL`（`experiment` を持つ全体の例）は、冷媒に `ExternalMedia.Examples.R410aCoolProp`（CoolProp の外部呼び出し）を使い、CI の環境に無い。AixLib 0.7.3（索引の区分は `obsolete`）を要求する点も、現行の v3.0.1 との差の原因になりうる【未確認。読み込みの前で止まったため、API の差は見ていない】。

以上から、VCLib は CI に足さない。カタログの「動作未検証」は、「`issue01_VCLibDev` の `package.order` の不整合で読み込みに失敗（2026-12-09）」と書き換えられる（`catalog/` は所有者が判断する。この調査では編集していない）。

## 6. CI

`ibpsa-aixlib` ジョブ（20 分）に、取得・commit の照合・実行・検証の step を Chemical と PowerSystems の分だけ足した。取得は commit で固定し、`actions/cache` のキーに commit を入れる（IBPSA と同じ）。VCLib は足さない。

## 7. 追記（S114、2026-12-09）: 新しい版に上げられるか

Chemical・PowerSystems とも、v2.0.0 より新しい候補（Chemical は `master` の 2.0.1 と `Branch_21818556` の 2.0.2、PowerSystems は `master` の 2.1.0）で、上の同じ例・同じ検証が手元でそのまま通った。assertion 警告 2 件は Chemical の新版でも消えない。CI の固定は変えていない。候補・変更点・比較表・適用するならの差分は [library-upgrade-check-2026-12-09.md](library-upgrade-check-2026-12-09.md)。
