# 教材が挙げる Modelica ライブラリのうち未実行のものの調査と、ClaRa・OMChemSim・VirtualFCS の実行（S117）

所有者の判断（2026-12-03）「扱うライブラリを増やす」「実行してよい」に従い、教材が名前を挙げているのに一度も実行していないライブラリを洗い出し、動かせる見込みのあるものを手元の OpenModelica 1.27.2 + MSL 4.1.0 で動かして、物理として言えることで照合した。確認日はすべて 2026-12-10。確かめられなかったものは【未確認】。取得したライブラリはリポジトリに入れず、worktree の外の専用の空ディレクトリに置いた。`HOME` を MSL 4.1.0（`Modelica`・`ModelicaServices`・`Complex`）だけの場所にして回した（手元に入っている他のライブラリを拾わないため）。

## 1. 教材が挙げるライブラリの一覧と区分

出どころは `catalog/libraries.json`（15 件。16 章の表と同じ）と 12 章（BuildingSystems・IDEAS）。

| ライブラリ | 載っている章 | 区分（S117 の前） | S117 の後 |
| --- | --- | --- | --- |
| MSL | 02〜17 章 | CI で実行済み（`openmodelica` ジョブの例 3 つ、ほか各ジョブの土台） | 同じ |
| Buildings | 10・12・16 章 | CI で実行済み（`buildings` ジョブ、SimpleHouse） | 同じ |
| IBPSA | 12・16 章 | CI で実行済み（`ibpsa-aixlib` ジョブ、S107） | 同じ |
| AixLib | 13・16 章 | CI で実行済み（同上、S107） | 同じ |
| Chemical | 16・17 章 | CI で実行済み（同上、S111） | 同じ |
| PowerSystems | 16・17 章 | CI で実行済み（同上、S111） | 同じ |
| VCLib（X-HD） | 15・16 章 | S111 で失敗（`package.order` が指すファイルが無く、読み込みの段階で止まった） | 同じ |
| ClaRa | 14・16 章 | 未実行 | **実行した**（2 節） |
| OMChemSim | 16〜18 章 | 未実行 | **実行した**（3 節） |
| VirtualFCS | 16・17 章 | 未実行 | **実行した**（4 節） |
| AircraftDynamics | 16・17 章 | 未実行 | 未実行（5 節） |
| VDCWorkbench | 16・17 章 | 未実行 | 未実行（5 節） |
| CEA HTSE | 16・17 章 | 未実行 | 未実行（5 節） |
| BuildingSystems | 12 章 | 未実行 | 未実行（5 節） |
| IDEAS | 12 章 | 未実行 | 未実行（5 節。次の候補） |
| VCLibPy | 16 章 | 未実行 | 対象外（Python のライブラリ。Modelica ではない） |
| ModelicaGym | 16・17 章 | 未実行 | 対象外（Python の強化学習の枠組み。Modelica ではない） |

## 2. ClaRa（14 章）

### 2.1 配布元で確かめたこと

| | ClaRa | TILMedia ClaRa（ClaRa が呼ぶ物性ライブラリ） |
| --- | --- | --- |
| リポジトリ | https://github.com/ClaRaLibrary/ClaRa | https://github.com/TLK-Thermo/TILMediaClaRa |
| ライセンス | リポジトリに `LICENSE` と `README` のファイルは無く、GitHub の API の `license` も空。ソースの頭書き（`UsersGuide/Licence/package.mo`）が「ClaRa development team の 3-clause BSD License、Copyright 2013-2024」と書く。配布元のサイト（https://www.claralib.com）は「ClaRa+ と demo 版の ClaRa は Modelica license version 2.0 で入手できる」と書き、14 章の記述と同じ。**サイトとソースの頭書きが食い違う**（どちらが 1.9.0 に当たるかは【未確認】） | `LICENSE.txt` は BSD 3-Clause（Copyright © 2025 TLK-Thermo GmbH。本文を読んだ）。README は「一部の物性モデルは自由に使え、残りは商用ライセンスの購入が要る」と書く |
| 最新のタグ・Release | タグ無し、Release 無し（API が空配列と 404） | タグ `1.9.0`（commit `1845376fb70a32e51c8bbf75ae999c27662b376e`、2025-08-05）。Release は無い（404） |
| 固定した commit | `573a02b1194e3eb2fb289e560b717f66de4b0f65`（`master`、2026-03-04 の「Add ClaRa 1.9.0」。履歴は浅い clone で 1 件しか見ていない） | `1845376fb70a32e51c8bbf75ae999c27662b376e`（タグ 1.9.0）。OpenModelica の索引が指す `e7aa67b78ec5ea3ec229dcb2d064b10db17d96cd`（2026-01-16、実験の注釈を足しただけ）とは、リンクされる Linux の共有ライブラリのバイトが同じ（SHA-256 が一致） |
| `uses` | Modelica 4.0.0、TILMedia 1.9.0 ClaRa、SMArtInt 0.5.1（`ClaRa/package.mo`）。版は 1.9.0 | Modelica 4.0.0。版は `1.9.0 ClaRa` |
| 配布の中身 | ルートがそのままライブラリ（`package.mo` がルートにある）。**ディレクトリ名が `ClaRa` でないと `omc` が `Expected the package to have name src, but got ClaRa` で読み込みに失敗する** | `TILMedia/Resources/Library/linux64/libTILMedia190ClaRa.so`（SHA-256 `4078e6ab8840936f3b0df76fa412ccecd6184b9a56caa85d0649cf7a02912718`）などの**コンパイル済みの共有ライブラリだけ**で、C/C++ のソースは無い。`ldd` で libc・libstdc++・libm・libdl・libgcc_s だけに依存 |
| OpenModelica の索引の区分 | 1.9.0 は `support` | 1.9.0-ClaRa は `noSupport` |
| SMArtInt | https://github.com/xrg-simulation/SMArtInt（BSD-3-Clause、XRG Simulation）。`LICENSE` を読んだ | |

### 2.2 可否の判定

**動かせた。** 14 章が「実行できる `.mo` が無い」と書いていた前提とは違い、ClaRa は MSL だけでは動かないが、TILMedia ClaRa（BSD、同梱のコンパイル済み共有ライブラリ）を足せば動く。

- `ClaRa.Examples.SteamCycle_01`（全体の蒸気サイクル、1400 行）は、TILMedia と SMArtInt を読み込んだ状態で `checkModel` が成功した（14182 式・14182 変数）。単位の不整合の警告（`H_flow_*` の単位が J/kg と W で食い違う、58 件）が出る。`simulate` は回していない（大きく、RAM 8 GB の手元で重いため）【未実行】。
- SMArtInt（TensorFlow Lite と ONNX Runtime の共有ライブラリを持つ ML 補間）が要るのは、ClaRa の一部のモデル（`Components/Mills/HardCoalMills/VerticalMill_L3`、`PipeFlowVLE_L1_TML`、`SlidingMean`、`Basics/Functions/ClaRaDelay`）だけで、`StaticCycles` の例は使わない。SMArtInt を取得しなくても読み込みは通り、通知（`Skipped loading package SMArtInt (0.5.1)`）が出るだけ。そのため CI は SMArtInt（約 170 MB）を取得しない。
- 実行した例は `ClaRa.StaticCycles.Check.TestStacy1`（5 部品の静的な Rankine サイクル）。結果は次の 2.3 節。
- 実行には、TILMedia の**ソースの無いコンパイル済みの共有ライブラリ**を、シミュレーションの実行ファイルが読み込む。この点は所有者の判断事項（解説書の「次回」）。**CI には足していない**（TILMedia はソースの無い物性ライブラリで、`doc/plan/book.md` 8 節の既定は新しい物性ライブラリを入れないこと）。手元の記録は、上の SHA と `.so` の SHA-256 で再現できる。
- 読み込みで、ファイル名とクラス名の大文字・小文字の食い違いの警告（`Proceeding since only the case of the names are different`）が多数出る。ClaRa 側の綴りの不統一で、結果には影響しない。

### 2.3 実行した結果（`StaticCycles.Check.TestStacy1`）

モデルは、再熱つきの静的な Rankine サイクル（ボイラ、高圧タービン、低圧タービン、復水器、給水ポンプ。タービンとポンプの効率は 1 で等エントロピー）。生蒸気 25.02 MPa・823 K、再熱蒸気 5.1 MPa・833 K、復水器 4 kPa、給水 417 kg/s。`checkModel` は 57 式・57 変数（自明な式 45）で成功し、`simulate`（2 s）も成功（全体 1.4 秒）。静的なサイクルなので全変数が時間によらない。

物理の参照は、MSL の IAPWS-IF97（`Modelica.Media.Water.IF97_Utilities`）で、TILMedia とは独立な Modelica の実装。`verify-clara.mos` が同じ状態の h を計算して `IF97_reference.csv` に書き、`verify_clara.py` が比べる。

| 量 | モデルの値 | 参照（IF97）と差 | 基準 |
| --- | --- | --- | --- |
| 生蒸気 h（25.02 MPa、823 K） | 3 338 484 J/kg | 2.4e-5（相対） | 5e-4 |
| 再熱蒸気 h（5.1 MPa、833 K） | 3 572 787 J/kg | 2.6e-5 | 5e-4 |
| 高圧タービンの出口 h（等エントロピー、5.6 MPa） | 2 933 792 J/kg | 9.4e-6 | 5e-4 |
| 低圧タービンの出口 h（等エントロピー、4 kPa） | 2 151 251 J/kg | 2.8e-5 | 5e-4 |
| 復水器の出口 h（4 kPa の飽和水） | 121 388 J/kg | 1.2e-4 | 5e-4 |
| ポンプの出口 h（33.92 MPa、等エントロピー） | 155 444 J/kg | 1.7e-3 | 2.5e-3 |
| 圧力 | 25.02、5.6、33.92 MPa と 4 kPa | パラメータの足し引き（5.1 + 0.5、25.02 + 8.9）と一致 | 相対 1e-9 |
| 質量流量 | 417 kg/s（閉じたループの全部品） | 一致 | 相対 1e-9 |
| 熱効率 | 0.46891 | IF97 で組んだ 0.46896 と 5.0e-5 の差 | 5e-4 |
| 正味の出力 | 747.3 MW（417 kg/s × 1792 kJ/kg） | | |
| 第 1 法則 | 正味の仕事 = 吸熱 - 放熱（残差 2e-10 J/kg）。h の取り方からの恒等式で、h の取り違えを見つける役 | | 1e-6 × 吸熱 |
| 第 2 法則 | 効率 0.469 < Carnot の 1 - 302.1 K / 833 K = 0.637 | | |

許容誤差の根拠: TILMedia の水はスプライン近似で、IF97 との差は観測で 1.2e-4 以下（ポンプの出口を除く）。基準 5e-4 はその約 4 倍。ポンプの出口（34 MPa の圧縮水）は近似の差が大きく、観測 1.7e-3 に対して 2.5e-3。ポンプ仕事（出口と入口の h の差、34 055 J/kg）は IF97 の 33 783 J/kg と 0.8 % ずれる。

## 3. OMChemSim（17・18 章）

### 3.1 配布元で確かめたこと

| | OMChemSim |
| --- | --- |
| リポジトリ | https://github.com/FOSSEE/OMChemSim |
| ライセンス | BSD 3-Clause（`LICENSE` の本文を読んだ。Copyright (c) 2020, FOSSEE） |
| 最新のタグ・Release | `v0.9.0`（Release 2019-06-06、commit `a8957fa0bac99987cc4fe664b33a46cae29948cb`、commit 日 2020-03-26）。タグ `v0.9` もある |
| 固定した commit | `264512978659af5120530be307d371735224743b`（`master`、2026-07-15）。**v0.9.0 は使えない**: v0.9.0 の `Simulator/Examples` に `Heater` が無く（`Class Simulator.Examples.Heater.HeaterSimulation not found in scope <top>`）、`Modelica.SIunits` を使う（MSL 4 以降は `Modelica.Units.SI`）。`master` は `Modelica.Units.SI` を使い、`Heater` の例がある |
| `uses` | なし（`package.mo` に `uses` 注釈が無い）。`Modelica.Units.SI`・`Modelica.Icons` だけを使い、外部関数・外部ライブラリは無い |
| OpenModelica の索引 | 項目なし（`libraries.openmodelica.org` の索引に OMChemSim は無い） |

### 3.2 実行した結果（`Simulator.Examples.Heater.HeaterSimulation`）

メタノール・エタノール・水（モル分率 0.33・0.33・0.34）の液 100 mol/s（320 K、202 650 Pa）を、ヒーター（Eff = 1、圧力損失 101 325 Pa）で Q = 2e6 W 加熱する。熱力学は Raoult の法則。`checkModel` は 347 式・347 変数で成功し、`simulate` も成功（全体 2.8 秒）。初期化で `B1.Tbg is inf or nan` の LOG_NLS の記録が出るが、初期化は成功して続く。`checkModel` と `simulate` に「コネクタが釣り合っていない」（flow 変数が無い）警告と、実数の `<>`・`==` の非推奨警告が出る。

| 量 | 値 | 基準 |
| --- | --- | --- |
| モル流量 | 入口・出口とも 100 mol/s。成分ごと 33・33・34 mol/s のまま。気液の和も一致 | 相対 1e-9 |
| 質量流量 | 3190.17 g/s | Σ（モル流量 × 文献のモル質量 32.04・46.07・18.015）= 3190.14 g/s と 1e-3 以内 |
| エネルギー収支 | F (H_out - H_in) = 2.0000000e6 W | Q = 2e6 W（相対 1e-9）。混合物の H は相ごとの H の平均と一致（2e-16） |
| 圧力・相 | 出口 101 325 Pa。入口は過冷却の液（泡点圧 27.8 kPa < 202.65 kPa）、出口は 2 相（露点圧 85.1 kPa < 101.3 kPa < 泡点圧 113.9 kPa）、気相のモル分率 0.4345。温度は 320 K から 353.88 K へ | 不等式 |
| 気液平衡 | y_c = K_c x_c、z_c = (1 - V) x_c + V y_c が成分ごとに成り立つ | 1e-6 |
| 水の飽和蒸気圧 | K_水 × P = 48 857 Pa（353.88 K） | IAPWS-IF97 の領域 4 の 48 835 Pa と 4.4e-4 の差。基準 1e-2 |

許容誤差の根拠: 保存則と、モデルが自分で持つ平衡の式は丸めだけの差なので 1e-9〜1e-6。水の蒸気圧は純水どうしの相関式（DIPPR 形式）と IF97 の比較で、観測 4.4e-4 に対し 1 % を置いた。IF97 の式は `verify_omchemsim.py` の `psat_water` に実装し、表 35 の検算値（300 K・500 K・600 K）を試験で確かめている。

## 4. VirtualFCS（16・17 章）

### 4.1 配布元で確かめたこと

| | VirtualFCS |
| --- | --- |
| リポジトリ | https://github.com/Virtual-FCS/VirtualFCS |
| ライセンス | MIT（`LICENSE` の本文を読んだ。Copyright (c) SINTEF and the Contributors） |
| 最新のタグ・Release | `v3.0.1`（Release 2026-10-28、commit `9830f03d094c5ebb7aa6edfd51ba8887e32d6f60`） |
| 固定した commit | 上と同じ（タグ `v3.0.1`） |
| `uses` | Modelica 4.1.0、Modelica_DeviceDrivers 2.1.0（`VirtualFCS/package.mo`）。DeviceDrivers は実時間の例（キー入力・ジョイスティック）だけが使う。取得しない（`Skipped loading package Modelica_DeviceDrivers (2.1.0)` の通知が出るだけ） |
| OpenModelica の索引 | 項目なし |

### 4.2 実行した結果（`Examples.ElectrochemicalComponents.CycleBatteryCell`）

Li-ion セル 1 個（容量 2.6 Ah、質量 0.08 kg、比熱 1000 J/(kg K)、冷却面積 0.00143 m²、初期 SOC 0）に、対称なパルス電流 +2.6 A を 3600 s、-2.6 A を 3600 s 流す 2 時間の例。熱は対流と放射で 298.15 K の周囲へ逃げる。`checkModel` は 253 式・253 変数（自明な式 174）で成功し、`simulate`（7200 s、720 区間）も成功（全体 1.4 秒）。「初期条件が完全には指定されていない」と、別名変数の警告が出る。

選んだ理由: 小さく速く、保存則（電気量、熱）で全部を照合できる。燃料電池のスタックの例（`PolarizeFuelCellStack`）は流体・熱のサブシステムが多く、今回は試していない。

| 量 | 値 | 基準 |
| --- | --- | --- |
| クーロン計数 | SOC(t) - SOC(0) = ∫i dt / 9360 C との差が 5.2e-6 以下（7200 s の最後の行を除く） | 1e-4（約 0.9 C） |
| 充放電の 1 周期 | SOC のピークは 3600 s の 0.9998、7200 s で 4.0e-4 | 0.998 以上、2e-3 以下 |
| セルと BMS の SOC | 一致 | 1e-9 |
| 熱収支 | m cp ΔT = 1181.5 J、∫(発熱 3860 - 対流 2381 - 放射 298) dt = 1181.3 J（発熱の 5.8e-5） | 1e-2 |
| 対流の法則 | Gc (T - 298.15) と一致（Gc = 7.8 × 10^0.78 × 面積 = 0.0672 W/K） | 1e-9 |
| 放射の法則 | Gr σ (T⁴ - 298.15⁴) と一致（Gr = 0.95 × 面積、σ = 5.670374419e-8） | 1e-9 |

セルの温度は 293.15 K から 307.9 K まで上がる。許容誤差の根拠: 保存則と式は丸めだけの差。熱収支の 1e-2 は、10 s の出力の台形則で脈動の切り替えに追従しきれない分の余裕（観測は 5.8e-5）。最後の行（7200 s）は、パルスが切り替わる瞬間の電流（-0.44 A。直前は -2.6 A）が入るので、クーロン計数の比較から外した（含めると差は 1.5e-4）。

## 5. 実行しなかったもの

| ライブラリ | 配布元（確認 2026-12-10） | 実行しなかった理由 |
| --- | --- | --- |
| AircraftDynamics | https://github.com/zeta-plusplus/AircraftDynamics。GPL-3.0（`LICENSE` の本文）。`master` は 2023-08-13、Release は `Release`（2022-10-22） | README が、同じ作者の PropulsionSystem と FluidSystemComponents に依存すると書く（取得して読み込む必要がある）。GPL-3.0 は 3 節の BSD・MIT 系と取り扱いが違う。【未確認: 2 つの依存が MSL 4.1.0 で読めるか】 |
| VDCWorkbench | https://github.com/DLR-VSDC/VDCWorkbench。GitHub の API の `license` は NOASSERTION。カタログは CC BY-NC-ND 4.0（非商用・改変物制限）と書く。Release `v0.3.1`（2026-09-02） | 非商用・改変物の制限があり、依存（Credibility・PlanarMechanics・SMArtInt・VehicleInterfaces。カタログの記載）も多い。CI に足す判断は所有者にある |
| CEA HTSE | https://github.com/CEA-Liten/HTSE。`LICENSE.txt` は BSD 3-Clause の本文で、README が「modified BSD 3-clause」と書く（Copyright © 2024 CEA）。タグ・Release 無し、`main` は 2024-09-09 | `uses`・依存を読んでいない【未確認】。次の候補 |
| BuildingSystems | https://github.com/UdK-VPT/BuildingSystems。GitHub の API は BSD-3-Clause。`master`（2026-07-21）は版 2.0.0-beta で、タグは `v2.0.0-beta`・`v2.0.0-beta2` | `uses` が NcDataReader2 2.5.1（C の外部ライブラリ）と Modelica 4.0.0。OpenModelica の索引の区分は `obsolete`。外部のバイナリが要る |
| IDEAS | https://github.com/open-ideas/IDEAS。最新のタグ `v4.0.0`（版 4.0.0、2025-09-03）。ルートに `LICENSE` のファイルは無く、GitHub の API の `license` も空【ライセンスは未確認】 | `uses` は Modelica 4.0.0 だけ（`IDEAS/package.mo`）で、動かせる見込みがある。ただし約 160 MB で、ライセンスを確かめていない。OpenModelica の索引の区分は `experimental`。**次の候補** |

## 6. CI

`ibpsa-aixlib` ジョブ（20 分。ジョブ数は 14 のまま）に、OMChemSim と VirtualFCS の取得・commit の照合・実行・検証の step を足した。取得は commit で固定し、`actions/cache` のキーに commit を入れる。ジョブの step は 19 から 27 になった。直前の CI の run（48304977822）の同ジョブは 73 秒だった。

**ClaRa は CI に足していない**（手元で実行した。CI では未実行で、判断待ち）。理由は 2.2 節のとおり、TILMedia がソースの無いコンパイル済みの共有ライブラリだから。外した step は `doc/sessions/S117-remaining-libraries/解説書.md` の 7 節にある。

## 出典（確認日 2026-12-10）

- ClaRa: https://github.com/ClaRaLibrary/ClaRa（`ClaRa/package.mo`、`UsersGuide/Licence/package.mo`）、https://www.claralib.com
- TILMedia ClaRa: https://github.com/TLK-Thermo/TILMediaClaRa（`LICENSE.txt`、`README.md`、タグ 1.9.0）
- SMArtInt: https://github.com/xrg-simulation/SMArtInt（`LICENSE`、タグ）
- OMChemSim: https://github.com/FOSSEE/OMChemSim（`LICENSE`、`Simulator/package.mo`、タグ・Release）
- VirtualFCS: https://github.com/Virtual-FCS/VirtualFCS（`LICENSE`、`VirtualFCS/package.mo`、Release `v3.0.1`）
- AircraftDynamics: https://github.com/zeta-plusplus/AircraftDynamics（`LICENSE`、`README.md`）
- HTSE: https://github.com/CEA-Liten/HTSE（`LICENSE.txt`、`README.md`）
- VDCWorkbench: https://github.com/DLR-VSDC/VDCWorkbench（API のメタデータとタグ・Release）
- BuildingSystems: https://github.com/UdK-VPT/BuildingSystems（`BuildingSystems/package.mo`）
- IDEAS: https://github.com/open-ideas/IDEAS（`IDEAS/package.mo`、タグ）
- OpenModelica の索引: https://libraries.openmodelica.org/index/v1/index.json
- IAPWS-IF97 の領域 4 の式と検算値: IAPWS, Revised Release on the IAPWS Industrial Formulation 1997（式 (30)、表 35）。この回は式を実装して検算値と照合した（本文は取得していない）
