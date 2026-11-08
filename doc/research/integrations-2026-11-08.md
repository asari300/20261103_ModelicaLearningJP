# 外部ツール連携の調査（2026-11-08、S006）

確認日はすべて 2026-11-08。確認できなかったものは【未確認】。この機械（WSL、RAM 8 GB）での可否は `command -v` 等で確かめた。

## 1. この機械で使えるもの

| 道具 | 状態 |
| --- | --- |
| OpenFOAM（`foamRun`・`blockMesh`） | 未導入 |
| preCICE（`libprecice`、`precice-cli`） | 未導入（`pkg-config` も無い） |
| NVIDIA GPU（`nvidia-smi`） | 無し |
| USB シリアル（`/dev/ttyUSB*`・`/dev/ttyACM*`） | 無し |
| Julia 1.13.2 / Zig 0.14.1 / Elixir 1.18.3（OTP 27）/ Rust / C | 使える |
| Go 1.27.2 / Gleam 1.19.2 | mise に入っているが版が未設定（`mise use` か `mise exec` が要る） |

## 2. ツールごとの事実

### preCICE

- 本体の最新は v3.4。バグ修正を含む v3.4.1 の導入が勧められている（[v3.4 の告知](https://precice.discourse.group/t/highlights-of-the-new-precice-release-v3-4/2932)）。v3.3 で CLI が `precice-cli` 1 本にまとまった（[v3.3 の告知](https://precice.discourse.group/t/highlights-of-the-new-precice-release-v3-3/2636)）。
- Python バインディング `pyprecice` は 3.4.0、Python 3.10 以上（[PyPI JSON](https://pypi.org/pypi/pyprecice/json)）。ライセンスの欄は空【未確認】。
- FMI runner `fmiprecice` は Co-Simulation の FMU だけを扱い、FMI 1・2・3 に対応。`pip install fmiprecice`、v0.2 系は preCICE v3 が要る（[FMI runner の文書](https://precice.org/docs/tooling/fmi-runner/)）。PyPI の最新は 0.2.1、ライセンスは LGPL-3.0（[PyPI JSON](https://pypi.org/pypi/fmiprecice/json)）。
- OpenFOAM adapter の最新は v1.4.0 で、主に OpenFOAM v2606 以前（ESI 系）に対応。他の系統は保守されていないと告知されている（[newreleases の v1.4.0](https://newreleases.io/project/github/precice/openfoam-adapter/release/v1.4.0)）。このリポジトリのケースは Foundation 12 向けなので、そのままでは合わない【未確認: Foundation 系での動作】。

### MuJoCo

- PyPI の `mujoco` は 4.0.0（[PyPI JSON](https://pypi.org/pypi/mujoco/json)）。Python バインディングは C API に近い低水準のもので、Apache-2.0（[PyPI](https://pypi.org/project/mujoco/)）。
- FMI・Modelica との公式の連成は見つからなかった【未確認】。

### FlowDesigner

- アドバンスドナレッジ研究所（AKL）の国産の熱流体解析ソフトで、建築の設計者向け。BIM・設備 CAD・3 次元モデラーとの形状のやり取りを強みにしている（[AKL 建設 IT ガイド 2026](https://www2.akl.co.jp/wp_system/wp-content/uploads/2026/02/kensetsuitguide_2026.pdf)、[建築設備士の記事](https://faq.akl.co.jp/casestudy/inbooklist/case12/images/kenchikusetsubishi_fd.pdf)）。
- 結果の出力形式（CSV の列など）と外部 API は公開資料で確認できなかった【未確認】。商用ソフトで、この機械には無い。

### Isaac Sim / Isaac Lab

- 二次情報では、Isaac Lab は Isaac Sim の上の強化学習の枠組みで、ハードウェア要件は同じ。Isaac Sim は NVIDIA Omniverse License、Isaac Lab は BSD-3-Clause とされる（[比較記事](https://www.roboticscenter.ai/rl-environments/compare/isaac-sim-vs-isaac-lab/)。一次情報で【未確認】）。
- NVIDIA のフォーラムでは最低 RTX 3070（8 GB）、推奨 RTX 4080（16 GB）、RT コアの無い A100・H100 は非対応（[フォーラム](https://forums.developer.nvidia.com/t/gpu-requirement/305727/2)。日付が古い可能性）。Isaac ROS の文書は GPU メモリ 25 GB 以上と Isaac Sim 6.0 を挙げる（[Isaac ROS の要件](https://nvidia-isaac-ros.github.io/manipulation/getting_started/requirements.html)）。

### ESP32

- `esp-hal` は Espressif の no_std の HAL で、1.x 系（docs.rs に 1.1.2）。ESP32・C2・C3・C6・H2・S2・S3 に対応し、UART は全チップで使える（[docs.rs](https://docs.rs/crate/esp-hal/latest)）。UART + RS-485 の送受信器で Modbus RTU と BACnet MS/TP の物理層は作れる。KNX は別の送受信 IC が要る。
- no_std の Modbus・BACnet・KNX の crate は今回の検索では見つからなかった【未確認】。

## 3. このリポジトリとの接点

| ツール | 既存の資産 | つなぐ先 |
| --- | --- | --- |
| preCICE | C 製 1R1C 熱 FMU（FMI 2 CS）、OpenFOAM の adapter（自前の ASCII 形式） | `fmiprecice` で熱 FMU を、`pyprecice` の模擬ソルバとつなぐ。OpenFOAM とは本物の adapter で |
| OpenFOAM | `solid-slab` ケース（Foundation 12）、合成 fixture | 実 CFD は OpenFOAM の入った環境で。preCICE adapter を使うなら ESI 系 v2606 に合わせる |
| MuJoCo | 無し | 建築設備との接点が薄い |
| FlowDesigner | 無し | 結果ファイルの実物が無いと adapter を書けない |
| Isaac Sim / Lab | 無し | GPU が無い |
| ESP32 | Modbus FC03・BACnet・KNX の loopback（Python） | Modbus RTU の読み取り専用のスレーブを Rust（esp-hal）で。実設備への書き込みは禁止のまま |

判断は [ADR-0002](../adr/0002-external-integrations.md)。
