# ADR-0002 外部ツール連携の優先順位

- 状態: Accepted（2026-11-08、S006）

## 背景

ユーザーは MuJoCo・OpenFOAM・preCICE・FlowDesigner・Isaac Sim&Lab・ESP32 との連携の再考を求めた。監査（[doc/audit/2026-11-08-ponytail-audit.md](../audit/2026-11-08-ponytail-audit.md)）では、OpenFOAM の adapter と合成 fixture 以外は何も無かった。この機械には OpenFOAM・preCICE・GPU・シリアル機器が無い。事実と出典は [doc/research/integrations-2026-11-08.md](../research/integrations-2026-11-08.md)。

## 決定

教材の軸（建築設備・熱流体・冷凍空調）に近く、手元で検証できる順に進める。

1. **preCICE を連成の標準の道にする。** 最初の例は C 製の熱 FMU を `fmiprecice` で動かし、`pyprecice` の模擬ソルバ（壁の熱流束を返す）とつなぐ。preCICE 本体の導入はユーザーの判断（apt / deb）。入るまでは手順と設定 XML だけを置き、実行したとは書かない。
2. **OpenFOAM は既存の adapter を 1 本に統合して残す**（監査 8、S005）。実 CFD と preCICE の OpenFOAM adapter は、OpenFOAM の入った環境で別セッション。preCICE adapter は ESI 系 v2606 以前に対応なので、ケースの系統（Foundation 12）との差を先に決める。
3. **ESP32 は Modbus RTU の読み取り専用のスレーブ 1 例**（Rust、esp-hal）。既存の Modbus FC03 loopback と同じレジスタの配置にし、Python 側から読む。書き込みの機能は作らない。実機での確認はユーザーが基板を用意してから。
4. **FlowDesigner は保留。** 結果の出力ファイルの実物（またはその仕様）をユーザーからもらうまで adapter を書かない。
5. **MuJoCo と Isaac Sim / Lab は採らない（今は）。** 建築設備との具体的な使い道（ダンパの駆動、保守ロボットなど）が決まるまでコードを置かない。Isaac は GPU（RTX）が要り、この機械に無い。章の本文で位置づけを 1 段落ずつ書くのは可。

## 結果

- `src/` に足すのは preCICE の設定と模擬ソルバ（Python）、ESP32 の Rust の crate（`src/Rust/esp32-modbus`、ホストでの単体試験つき）の 2 つ。どちらも「未実行」と「実行した」を分けて報告する。
- `fmiprecice` は LGPL-3.0。pip で入れて別プロセスで使い、リポジトリには取り込まない。
- MuJoCo・Isaac・FlowDesigner は、ユーザーが使い道か資料を示したら ADR を Superseded にして見直す。
- ESP32 は S008 で `src/Rust/esp32-modbus` に中核だけを置いた（no_std、ホストの試験と riscv32imc のビルドを CI で回す）。esp-hal の `main` と実機は未実行。
- preCICE は S010 で `src/Python/precice/` に例を置いた。熱 FMU（fmiprecice）とヒーター（pyprecice）を serial-explicit でつなぎ、CI の `precice` ジョブ（libprecice 3.4.1 の deb）で実行して、最終の室温が解析的な定常値と 5.68e-14 K で一致した（run 42457940336）。手元の機械には preCICE を入れていない。
- OpenFOAM は S011 で `solid-slab` を CI の `openfoam` ジョブ（Foundation 12、apt）で実際に解いた。ケースのまま 100 秒で解析解との差 0.1124 K、定常で 0.001 K（run 42458286935）。adapter との連成と、preCICE の OpenFOAM adapter はまだ。
