# 他分野のライブラリ：カタログの分野の語で地図を作り、空白を数える

## 学習目標・前提・時間

- 周辺分野の 9 件を分野の語ごとに数え、主軸（熱・流体・制御）の語と同じ件にある語を読み取れる。
- 欄の空白を数え、空欄を「不支持」と読まずに、確かめる順を決められる。
- [16](16-library-comparison.md) の `N_runs × t_run` を別の分野に当てはめるとき、何の時間が分からないかを言える。

前提は [16](16-library-comparison.md) の表と空欄の読み方、[04](04-acausal.md) の potential と flow。時間は 45 分。次は [18](18-fossee.md)。

## 原理: 分野の語と、コネクタでの隣り合い

カタログの `category` 欄は分野の語を空白で区切って並べたものである。周辺分野の 9 件には 20 語が出る。語はカタログを作った側のラベルで、計算できることの保証ではない。語が無いことは、扱わない証拠にならない。

隣り合うかどうかを決めるのは語ではなくコネクタである。MSL v4.0.0 のコネクタのソースを全文で読んで確かめた（2026-12-02）。v4.1.0 の同じ 5 ファイルでもコネクタの宣言は同じ（2026-12-03）。

| 分野の語 | コネクタ | potential の変数 | flow の変数 | 出典 |
| --- | --- | --- | --- | --- |
| 熱 | HeatPort | T（温度、K） | Q_flow（熱流量、W） | [150] |
| 電気 | Pin | v（電位、V） | i（電流、A） | [151] |
| 機械（回転） | Flange_a | phi（角度、rad） | tau（トルク、N·m） | [152] |
| 流体 | FluidPort | p（圧力、Pa） | m_flow（質量流量、kg/s） | [153] |
| 制御 | RealInput / RealOutput | 信号の値 | なし | [154] |

単位は型の名前（`SI.Temperature` など）と、Flange_a の説明の `[rad]`・`[Nm]` から読んだ。電力・化学・水素・航空・車両の語をもつライブラリが、この 5 種と同じコネクタでつながるかは、カタログに欄が無く、README とソースで確かめるまで【未確認】である。

## 式の導出と単位の確認

分野が変わると、数える保存量が変わる。熱は J、電気は C、化学は mol である。化学の一次反応 A → B（定温・完全混合、副反応と流入出なし）で確かめる。

1. `dcA/dt = -k*cA`。cA は濃度（mol/m³）、k は 1/s で、両辺は mol/(m³·s)。
2. B は同じだけ増える。`dcB/dt = k*cA`。
3. 足すと `d(cA+cB)/dt = 0`。cA + cB は初期濃度 c0（mol/m³）のまま一定。
4. 解は `cA(t) = c0*exp(-k*t)`。`k*t` は無次元である。

Mateják の Chemical は反応・溶液・電気化学を扱う Modelica ライブラリである [6]。FOSSEE の OMChemSim は別の化学プロセス用コンポーネント群で、同一物ではない [7]。

## 数値例

**例 1: 件数と埋まり率（カタログの集計）。** 周辺分野 9 件 × 5 欄（ライセンス・MSL の版・ツール・依存・FMI の根拠）= 45 欄のうち、値が入っているのは 13 欄で、空白は 32 欄である。

- 欄ごと: ライセンス 5/9、MSL 3/9、ツール 2/9、依存 2/9、FMI の根拠 1/9。5 + 3 + 2 + 2 + 1 = 13。
- 主軸の語（熱・流体・制御）のどれかをもつのは 4 件（MSL、VDCWorkbench、ModelicaGym、CEA HTSE）で、埋まりは 4/20。残り 5 件は 9/25。
- 語ごと: 熱 0/10、流体 0/5、制御 4/15。

検算: [16](16-library-comparison.md) の 15 件の合計 22 欄（9 + 6 + 2 + 4 + 1）は、建物・プラント・冷凍の 6 件の 9/30 と、周辺分野の 13/45 の和に等しい。4/20 と 9/25 の差は 4 件と 5 件の比較で、傾向とは読まない。

**例 2: `t_run` が分からない。** 16 章の 12 s は Buildings の SimpleHouse の値で、周辺分野のどれでもない。周辺分野の 9 件中、`t_run` の記録があるのは 0 件で、`50 × t_run` は計算できない。分からないのは、読み込み・コンパイル・積分のそれぞれの時間である。12 s を借りれば 600 s と書けるが、別のモデルの値なので書かない。1 回測ってから見積もる。結果の区分は、例 1 がカタログの集計（手元で実行）、例 2 は記録が無いこと（未実行）。

## 構成図

```mermaid
flowchart LR
  subgraph Axis["主軸の語"]
    Heat["熱"]
    Fluid["流体"]
    Ctrl["制御"]
  end
  Heat -->|MSL| MSL["電気 電力 機械"]
  Fluid -->|MSL| MSL
  Ctrl -->|MSL| MSL
  Heat -->|HTSE| H2["水素 電解 電気"]
  Ctrl -->|VDCWorkbench| Veh["車両 蓄電池 機械 電気"]
  Ctrl -->|ModelicaGym| RL["最適化 強化学習 FMI"]
  subgraph None["主軸の語が無い 5 件"]
    Chem["Chemical・OMChemSim"]
    Pow["PowerSystems"]
    Fcs["VirtualFCS"]
    Air["AircraftDynamics"]
  end
```

主軸の語から、同じ件にある語へ、ライブラリ名つきの矢印を引いた。矢印は同じ件に並ぶことを示し、変数がつながることは示さない。下の枠の 5 件は主軸の語がカタログに無く、この地図では孤立する。

## 実行

```bash
python3 src/Python/figures/fig_catalog_matrix.py
python3 scripts/build_figures.py --check
python3 scripts/build_catalog.py search 化学
```

1 本目は `data/catalog-matrix/` に、語ごとの表（`domain_map.csv`）、主軸の語との隣り合い（`domain_neighbors.csv`）、図（`domain_map.svg`）を作る。2 本目は全図のモジュールの出力と本文の数値の一致を確かめる。3 本目は全 JSON の欄への部分一致の検索で、Chemical と OMChemSim を並べて見る。手元でできるのは Python の計算だけで、ライブラリの取得と実行はしない。

## 期待結果と図の読み方

![周辺分野 9 件の分野の語 20 語ごとの件数と、5 つの欄の埋まり具合](../../data/catalog-matrix/domain_map.svg)

行は分野の語（英字の名前。先頭が熱 heat、流体 fluid、制御 control）、列は件数 n と 5 欄で、各セルは「埋まっている件数 / n」である。塗りの四角は全件が埋まり、薄い四角は一部、破線の空の四角は 1 件も埋まっていない。右端の塗りの丸が主軸の語である。

熱と流体は、どの欄も破線で、0/10 と 0/5 になる。制御だけが 4/15 で、ライセンス・ツール・依存・FMI の根拠に 1 件ずつ入る。語ごとの数の合計は 49 で、9 件の 13 欄とは一致しない。結果の区分はカタログの集計（手元で実行）。CI 欄は MSL 以外が未実行（未更新）。

## 空白の読み方: 5 欄とも空の 3 件

5 欄がすべて空なのは、OMChemSim、MSL、CEA HTSE の 3 件である。[16](16-library-comparison.md) が配布元を取り直した結果を並べる。

| ライブラリ | 取り直した結果（要旨のみ） | 空白の理由 |
| --- | --- | --- |
| OMChemSim | ライセンス・版・ツール・MSL の記述なし | 配布元に記述が無い |
| MSL | 3-Clause BSD、最新は v4.1.0 と書く | カタログがまだ確かめていない |
| CEA HTSE | modified BSD 3-clause と書く | カタログがまだ確かめていない |

3 件のうち 2 件は、配布元に記述があった。空白の数は「カタログが確かめた量」の少なさで、ライブラリの能力ではない。確かめる順は目的で決める。商用ならライセンス、版を揃えるなら MSL の版、動かすならツールと依存である。

## 分野ごとの候補: 何を扱い、何に注意するか

README の宣言は動作の実証ではない。

- 電力: PowerSystems は AC/DC と可変周波数の系統モデルで、v2.0.0 は MSL 4.0.0 を宣言する [23]。
- 水素: VirtualFCS は燃料電池・電解槽・蓄電池を扱う。実行環境の制約を確認する [26]。
- 航空: AircraftDynamics の README は、6 自由度剛体部品を未完成とする [25]。
- 車両: VDCWorkbench は CC BY-NC-ND 4.0 なので、商用・改変物の条件に注意する [24]。
- 強化学習: ModelicaGym は Python の FMU/Gym 接続ツールで、Modelica ライブラリとは区別する [27]。

| 候補（配布元の版） | 手元で実行（OpenModelica 1.27.2、行に日付がなければ 2026-12-09。OMChemSim・VirtualFCS・Chemical・PowerSystems は CI の `ibpsa-aixlib` ジョブが同じ検査を回して成功（run 48416949005）。ClaRa は CI 未実行。カタログと表の「CI での実行」の欄は S118 時点で未更新。[手順と結果](../../src/Modelica/external/README.md)） |
| --- | --- |
| Chemical v2.0.0（BSD 3-Clause） | `Examples.HeatingOfWater`（水 1 kg に 4180 W を 1 s）。264 式・264 変数で `checkModel` と `simulate` が通り、1 s の上昇は 1.0000 K、暗黙の比熱は 4179.8 J/(kg K)（MSL の 4184 の 0.5 % 以内）。初期化で t = 0 に範囲外の assertion 警告が 2 件出る |
| PowerSystems v2.0.0（Modelica License 2.0） | `Examples.Introductory.Units`（408 V・20 Ω の三相抵抗負荷を SI と pu で 2 つ）。208 式・208 変数で通り、P = V²/R = 8323.2 W、I = 20.4 A、pu と SI の一致、50 Hz の回転が許容幅内 |
| VCLib（X-HD の開発ブランチ） | 動かなかった。`package.order` が挙げる `HPS_model/Components` に `package.mo` が無く、読み込みの段階で失敗した。CI には足していない |
| OMChemSim（`master` の commit `26451297`、BSD 3-Clause。2026-12-10。CI に追加） | `Simulator.Examples.Heater.HeaterSimulation`（メタノール・エタノール・水の液 100 mol/s を 2 MW で加熱）。347 式・347 変数で `checkModel` と `simulate` が通り、モル収支・F (H_out - H_in) = Q = 2 MW・気液平衡の式が成り立ち、水の K P は IAPWS-IF97 の飽和圧力と 4.4e-4 の差。v0.9.0 のタグには `Heater` の例が無く使えない |
| VirtualFCS v3.0.1（MIT。2026-12-10。CI に追加） | `Examples.ElectrochemicalComponents.CycleBatteryCell`（Li-ion セルに ±2.6 A を 3600 s ずつ）。253 式・253 変数で通り、SOC はクーロン計数（∫i dt / 9360 C）と 5.2e-6 以内で一致し、熱収支 m cp ΔT = 1181.5 J は積分した熱量 1181.3 J と合う。Modelica_DeviceDrivers は入れていない（実時間の例だけが使う） |
| ClaRa 1.9.0（ソースの頭書きは BSD 3-Clause、配布元のサイトは Modelica License 2.0。2026-12-10） | `StaticCycles.Check.TestStacy1`（再熱つき Rankine サイクルの静的な 5 部品）。57 式・57 変数で通り、各点の h は IAPWS-IF97 と 1.7e-3 以内、熱効率 0.4689 は IF97 の 0.4690 と合い Carnot の 0.637 より小さい。TILMedia ClaRa 1.9.0 の**ソースの無い共有ライブラリ**を呼ぶ。SMArtInt は使わない例だけを回した。CI では未実行（判断待ち） |

## よくある誤りと切り分け

- 症状: 語に「熱」が無いライブラリを、熱を扱わないと読む。原因: 語はラベルで、能力の一覧ではない。確認: 配布元の README とソース。
- 症状: 16 章の 12 s を他分野の見積もりに使う。原因: SimpleHouse の 1 日分だけの値。確認: `grep -n "T_RUN =" src/Python/figures/fig_catalog_matrix.py`。
- 症状: 語ごとの埋まりを足して全体の埋まりにする。原因: 複数の語をもつ件を重ねて数える。確認: `domain_map.csv` の `filled` 列の合計（49）と 13 欄を比べる。
- 症状: Chemical と OMChemSim を同じものと読む。原因: 名前と分野の語が近い。確認: `search 化学` で提供主体とリポジトリの欄を比べる。

## 演習

[演習 17](../exercises/17-other-domains.md) の「語の数え方」「空白の数」「`t_run` の扱い」「コネクタの読み方」「一次反応」の 5 問と、発展 1 問。

仕組みの図解は [ch17-domain-map.html](../figures/explainers/ch17-domain-map.html)。スライド・分野の選択・語ごとの空欄をまとめたノートは `src/marimo/ch17_domain_map.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- 周辺分野の 45 欄のうち、埋まっているのは 13 欄。熱は 0/10、流体は 0/5。
- 語はカタログのラベルで、つながるかはコネクタで決まる。他のライブラリのコネクタは【未確認】。
- 他分野の `t_run` は記録が無い（9 件中 0 件）。

次は [18](18-fossee.md) で、FOSSEE の公開資料と、この教材との併用を読む。

## 制約と出典

- 確認日: [150]〜[154] は 2026-12-02 UTC に MSL v4.0.0 のファイルの全文を取得した（v4.1.0 の同じファイルは 2026-12-03 UTC に比べた。差は `Fluid/Interfaces.mo` の別のクラスの 1 行と、`Blocks/Interfaces.mo` の文書の URL の 1 行だけ）。[6]・[7]・[23]〜[27] とカタログの欄の確認日は 2026-11-05 UTC（読み取りは要旨のみ）。
- コネクタを書く欄はカタログに無い。
- 【未確認】: PowerSystems・VirtualFCS・Chemical などのコネクタが MSL と同じ形か。周辺分野の 9 件の `t_run`。5 欄すべて空の 3 件以外の空白の理由。広い分野（電力・水素・航空・車両）の網羅性と、各候補の版と、例以外の実行。
- 実行したのはカタログの集計だけ。この表の CI 欄は MSL の 1 件だけが実行済みで、8 件は未実行。Chemical・PowerSystems・OMChemSim・VirtualFCS の例は `ibpsa-aixlib` ジョブが実行して成功した（run 48416949005）。
- [6] https://raw.githubusercontent.com/modelica-3rdparty/Chemical/master/README.md
- [7] https://raw.githubusercontent.com/FOSSEE/OMChemSim/master/README.md
- [23] https://raw.githubusercontent.com/modelica-3rdparty/PowerSystems/master/README.md
- [24] https://raw.githubusercontent.com/DLR-VSDC/VDCWorkbench/main/README.md
- [25] https://raw.githubusercontent.com/zeta-plusplus/AircraftDynamics/master/README.md
- [26] https://raw.githubusercontent.com/Virtual-FCS/VirtualFCS/master/README.md
- [27] https://raw.githubusercontent.com/ucuapps/modelicagym/master/README.md
- [150] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Thermal/HeatTransfer/Interfaces/HeatPort.mo
- [151] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Electrical/Analog/Interfaces/Pin.mo
- [152] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Mechanics/Rotational/Interfaces/Flange_a.mo
- [153] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Fluid/Interfaces.mo
- [154] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Blocks/Interfaces.mo

[//]: # (chapter-type: v2)
