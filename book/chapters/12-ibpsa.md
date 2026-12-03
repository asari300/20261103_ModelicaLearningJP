# IBPSA：共通の核と、派生ライブラリでの読み方

## 学習目標・前提・時間

- IBPSA が 4 つの派生ライブラリ（Buildings・AixLib・BuildingSystems・IDEAS）の共通の核であり、単体より派生を通して使うものだと、配布元の記述を挙げて説明できる。
- 同じ部品が派生ごとに別のパッケージ名で現れることを、`within` と `extends` の行から読み取れる。
- 11 章の `uses` の読み方を IBPSA と派生に当てはめ、版の対応の表を、確認日つきで作れる。
- 「同じ部品は同じ結果を出すはずだ」という検査の許容差を、区別したい違いから決められる。

前提は [11](11-buildings.md) の熱輸送・輸送遅れ・`uses` の読み方。時間は 75 分。次は [13](13-aixlib.md)。

## 対象と位置づけ

Modelica IBPSA Library は建物と地域エネルギー・制御系のモデルの実装の基本形を集めた無償のオープンソースのライブラリである。開発は IBPSA Modelica Working Group が行い、2012〜2017 年は IEA EBC Annex 60、2017〜2022 年は IBPSA Project 1 の枠で進められた [2][70]。ライセンスは 3-clause BSD [2]。

README は、通常は利用者が直接使うものではなく他のライブラリの開発者が取り込むものだと述べ、中核として使う 4 つのライブラリを挙げる [2]。AixLib（RWTH Aachen）、Buildings（LBNL）、BuildingSystems（UdK Berlin）、IDEAS（KU Leuven）である。Project 1 のページも IBPSA を 4 つのライブラリの核と書く [70]。IDEAS の README は自分を IBPSA から派生した 4 つの姉妹ライブラリの 1 つと説明する [75]。

したがって実務では、まず使う派生を決め、その派生の取得版を読む。IBPSA そのものを読むのは、共通の部品の出どころを調べるときである。

## 原理: 核の共有と名前の付け替え

派生ライブラリの中の部品は IBPSA の部品と同じ内容を、自分のパッケージ名の下に持つ。たとえば `PlugFlowPipe`（11 章の輸送遅れを扱う配管）は、5 つのリポジトリにある。

| ライブラリ | `within` の行 | 取得した場所 |
| --- | --- | --- |
| IBPSA | `within IBPSA.Fluid.FixedResistances;` | [72] |
| Buildings | `within Buildings.Fluid.FixedResistances;` | [73] |
| AixLib | `within AixLib.Fluid.FixedResistances;` | [74] |
| IDEAS | `within IDEAS.Fluid.FixedResistances;` | [75] |
| BuildingSystems | `within BuildingSystems.Fluid.FixedResistances;` | [76] |

`extends` の行も同じで、IBPSA は `IBPSA.Fluid.FixedResistances.BaseClasses.PlugFlowPipe`、Buildings は先頭が `Buildings.` に替わる。つまり派生は IBPSA のクラスを `uses` で外から呼ぶのではなく、取り込んで自分の名前に付け替えている。4 つの派生のどれもこの 1 クラスで IBPSA の名前が出るのは、改訂履歴の IBPSA の issue（1494）への注記と、次の AixLib の印だけだった。AixLib のファイルの末尾には `__Dymola_LockedEditing="Model from IBPSA"` があり [74]、IBPSA 由来を示す。Buildings v12.1.0 のファイルには同じ行が無い [73]。取り込みの印の付け方は派生ごとに違う。

もう 1 つの区別は開発上の経路と実行時の依存である。IBPSA のコードが派生へ取り込まれる経路と、特定のモデルを翻訳するときにロードするパッケージの一覧は別の話で、後者は取得版の `uses` で決まる。取り込みの手順（スクリプトか手作業か、どの頻度か）は、読んだ範囲に書かれていなかった【未確認】。開発者向けの文書は非互換の変更について、4 ライブラリの開発者の了承を得る手順を書く [71] だけだった。

| 用語 | 意味 |
| --- | --- |
| 取り込み | 派生が IBPSA のクラスを自分のリポジトリへ持ち込むこと。手順は【未確認】 |
| 付け替え | `within`・`extends` などのパッケージ名を、派生の名前に替えること |
| `uses` | `package.mo` に書く、依存するライブラリの版の宣言 |

## 式の導出と単位の確認

「同じ部品は、同じ入力に同じ結果を出すはずだ」を検査にするには、比べる量と許容差を決める。

1. 入力をそろえる。11 章の配管なら、質量流量 m_dot、入口と出口の温度差 dT、媒体の比熱 cp、入口の階段。
2. 出力の 1 つ目は熱流 `Q = m_dot*cp*dT`（単位は `kg/s * J/(kg K) * K = W`）。相対差 `|Qa - Qb| / Q` は無次元で、許容差 ε もそのまま無次元の割合になる。
3. 出力の 2 つ目は階段に対する出口の上昇の割合（0〜1、無次元）。この章では t = tau の差で比べる（全時刻の最大差は 0.285）。
4. ε は、区別したい違いより小さく取る。大きいと、部品の違いを見逃す。小さすぎると、数値積分の丸めや許容誤差の差で落ちる。この下限は、2 つのライブラリの結果を並べていないので、この章では値を決められない【未確認】。

## 数値例

**熱流の検査。** 09 章の運転点 14.62 kg/s、dT = 10 K、cp = 4184 J/(kg K) で、熱流は 612 kW（11 章）。両ライブラリが同じ媒体なら、`Qa` と `Qb` は一致するはずである。片方が別の cp を使う場合の大きさは、11 章の SimpleHouse が示す。流量を決める式の cp = 4200 と媒体の cp = 4184 では、熱が 700 W から 697.3 W に変わり、差は 0.38 % である。許容差が 1 % なら、この違いを見逃す。0.1 % なら、検出できる。

**波形の検査。** 同じ配管（遅れ tau = 1.337 s）に入口の階段を入れる。出口の上昇の割合は t = tau で完全混合 1 個が 0.632、5 個が 0.560 である。2 つの部品が違う分割数を持つなら、この時刻で割合が 0.632 と 0.560 に分かれる。許容差をこの差より小さくしておけば検出できる。

**結果の区分。** 上の値は 11 章と同じ式の Python の計算（手元で実行）である。IBPSA の例 1 つは次の節のとおり手元で実行したが、派生の同じ部品は未実行である。検査の立て方を決めただけで、「一致した」とは書けない。

妥当性は許容差を動かしたとき、検出できる違いが単調に増えることで確かめる。

## IBPSA の PlugFlowPipe を実行した結果

IBPSA 自身の例を、手元の OpenModelica 1.27.2 で実行した（2026-12-03）。

| 項目 | 内容 |
| --- | --- |
| 例と版 | `IBPSA.Fluid.FixedResistances.Examples.PlugFlowPipe`。master の commit `7d578c0`（`version="4.0.0"`）。タグは v3.0.0（2018）が最後で、4.0.0 のタグは無いので commit で固定した [77] |
| 条件 | 長さ 100 m、内径 0.1 m、3 kg/s の水。t = 100 s に入口が 50 ℃から 70 ℃へ上がる。配管壁の熱容量と出口の混合体積が無い管（`pipNoMix`）と、ある管（`pip`） |
| 実行 | `checkModel` 成功（343 式・343 変数）。1000 s を全体 2.9 秒で実行。手元の 1 回で、CI の `ibpsa-aixlib` ジョブが同じ検査を回す。手順は `src/Modelica/external/README.md` |
| 無い管の出口が 60 ℃を超える時刻 | 360.64 s。100 + tau = 100 + rho A L / m_flow = 100 + 260.64 s（rho = 995.586 kg/m3）に 2 s 以内で一致 |
| ある管の出口が 60 ℃を超える時刻 | 390 s。無い管より 29 s 遅い（配管壁の熱容量と出口の混合体積の分） |
| 終わりの熱 | m_flow cp (入口 - 出口) = 1615 W、周囲へ失う熱 = 1591 W（基準は 5 % 以内、差は 1.5 %） |
| 水温の範囲 | 周囲 10 ℃と入口の最高 70 ℃の間（最大値の原理） |

## 依存を読む: IBPSA と派生の uses

11 章の手順を、IBPSA と派生に当てはめる。

1. 使う派生の取得版の `package.mo` を開き、`version` と `uses` を読む。
2. `uses` に IBPSA があるかを見る。下の表ではどの派生にも無かった。派生のクラスは自分のパッケージ名の下で完結している。
3. `uses` の Modelica の版と、実行環境で読み込む MSL の版を照合する（11 章）。
4. IBPSA を直接読むときは、IBPSA の取得版の `uses` を別に読む。派生と IBPSA の版の番号は別の体系で、番号から対応は決まらない。

確認日 2026-12-02（要旨のみ）。

| 取得した版 | version | uses | IBPSA は uses に |
| --- | --- | --- | --- |
| IBPSA master [20] | 4.0.0 | Modelica 4.1.0 | - |
| Buildings v12.1.0（CI の版）[73] | 12.1.0 | Modelica 4.0.0 | 無い |
| Buildings master [73] | 15.0.0 | Modelica 4.1.0 | 無い |
| AixLib main [74] | 3.0.1 | SDF 0.4.4、Modelica_DeviceDrivers 2.1.1、Modelica 4.0.0 | 無い |
| IDEAS master [75] | 4.0.0 | Modelica 4.0.0 | 無い |
| BuildingSystems master [76] | 2.0.0-beta | NcDataReader2 2.5.1、Modelica 4.0.0 | 無い |

IBPSA の GitHub の最新リリースは v3.0.0（2018-09-27）で [77]、master の `package.mo` は 4.0.0 を宣言する。単体の IBPSA を固定するなら、タグか commit を記録する。派生の「どの版がどの IBPSA を取り込んだか」を示す記述は、読んだ範囲に無かった【未確認】。

## 構成図

```mermaid
flowchart LR
  Core["IBPSA（共通の核）"] -->|"取り込み・パッケージ名の付け替え"| B["Buildings"]
  Core --> A["AixLib"]
  Core --> S["BuildingSystems"]
  Core --> I["IDEAS"]
  B --> U["利用者のモデル"]
  A --> U
  S --> U
  I --> U
```

左から右はコードの経路を表す図で、実行時のロードの図ではない。利用者が `uses` に書くのは、使う派生（図の中ほど）で、IBPSA ではない。核を直す変更が下流に自動で反映されるという意味でもない。

## 実行

```bash
python3 src/Python/figures/fig_pipe_heat_transport.py
python3 scripts/build_figures.py --check
python3 -m unittest tests.test_book_figures -v
```

1 本目は 11 章の CSV と SVG を作り直す。この章の数値はすべて 11 章のモジュールの出力と同じである。派生ライブラリの `package.mo` を読む手順は取得先のファイルを開いて `grep -n 'uses(' package.mo` を見るだけである。

## 期待結果と図の読み方

![入口を 20 ℃ から 30 ℃ に変えたときの出口の水温。階段、完全混合 1 個、5 個の比較](../../data/pipe-heat-transport/outlet_step.svg)

11 章の図の再掲である。横軸は時間 s、縦軸は出口の水温 ℃。同じ部品を 2 つのライブラリで動かしたとき、この 3 本の曲線のどれかに、両方の出力が重なるかを見るのが、波形の検査である。青の階段（plug flow）と赤の破線（完全混合 1 個）は t = tau で大きく離れる。緑の点線（5 個）は、t = tau では赤との差が小さく、許容差を大きく取ると見分けられない。

結果の区分: 配布元の文書の読み取り（要旨のみ）、Python の計算（手元で実行）、IBPSA の例（手元で実行）、派生の `PlugFlowPipe`（未実行）。合格の目安は、両方を実行して初めて立てられる。

## よくある誤りと切り分け

- 症状: IBPSA がコードを共有するから、Buildings を使うには IBPSA もロードすると思う。原因: 取り込みの経路と、実行時の依存を混ぜた。確認: 取得版の `package.mo` の `uses`。
- 症状: `Buildings.Fluid.FixedResistances.PlugFlowPipe` と `AixLib.Fluid.FixedResistances.PlugFlowPipe` を同じクラスとして混ぜて使う。原因: 内容が同じでも、パッケージ名の違う別のクラスである。確認: `grep -n '^within' PlugFlowPipe.mo`。
- 症状: IBPSA の `version="4.0.0"` と IDEAS の `4.0.0` を同じ世代と見る。原因: 版の番号はライブラリごとの体系である。確認: 表の `version` を、ライブラリ名つきで読む。
- 症状: 要約を経由して読んだ `uses` を、全文を読んだ事実として書く。原因: 要旨のみの区分を落とした。確認: ファイルを取得し、`grep -n 'uses(' package.mo` を自分で実行する。

## 演習

[演習 12](../exercises/12-ibpsa.md) の「共通の核」「名前の付け替え」「熱流の検査」「波形の検査」「uses の読み方」「誤りの指摘」の 6 問と、発展 1 問。

仕組みの図解は [ch12-ibpsa-core-and-derivatives.html](../figures/explainers/ch12-ibpsa-core-and-derivatives.html)。スライド・派生の選択・許容差のスライダーをまとめたノートは `src/marimo/ch12_ibpsa_core_and_derivatives.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- IBPSA は 4 つの派生の共通の核で、利用者は派生を通して使う。派生は IBPSA のクラスを取り込み、自分のパッケージ名に付け替える。
- 依存は取得版の `uses` で読む。確認した範囲ではどの派生の `uses` にも IBPSA は無かった。取り込みの手順は【未確認】。
- 「同じ部品は同じ結果」の検査は、許容差を区別したい違い（0.38 %、0.632 と 0.560）より小さく取る。遅れは式と 2 s 以内で一致した。派生の同じ部品は未実行である。

次は [13](13-aixlib.md) で、IBPSA の派生の 1 つ AixLib を扱う。

## 制約と出典

- 確認日: 2026-12-02 UTC。取得したファイルはすべて要約モデルを経由して読んだ（要旨のみ）。全文は読んでいない。
- 実行したのは、IBPSA の `PlugFlowPipe` の例 1 つ（手元、OpenModelica 1.27.2、2026-12-03。CI の `ibpsa-aixlib` ジョブが同じ検査を回す）と、CI の `buildings` ジョブの Buildings v12.1.0 の SimpleHouse（11 章）。派生の `PlugFlowPipe`、IDEAS、BuildingSystems は実行していない。
- 取り込みの手順、頻度、派生の版と IBPSA の版の対応、`uses` に IBPSA が無い理由は【未確認】。IBPSA の wiki は 3 ページを読み、手順の記述は見つからなかった。AixLib と Buildings v12.1.0 の README に IBPSA の記述は見つからなかった [73][74]。
- 同じ部品の例は `PlugFlowPipe` の 1 つだけで、全クラスについては確かめていない。
- 許容差の下限（丸めと積分の許容誤差）は【未確認】。
- [2] https://raw.githubusercontent.com/ibpsa/modelica-ibpsa/master/README.md
- [20] https://raw.githubusercontent.com/ibpsa/modelica-ibpsa/master/IBPSA/package.mo
- [70] https://ibpsa.github.io/project1
- [71] https://github.com/ibpsa/modelica-ibpsa/wiki/Workflow-for-code-changes
- [72] https://raw.githubusercontent.com/ibpsa/modelica-ibpsa/master/IBPSA/Fluid/FixedResistances/PlugFlowPipe.mo
- [73] Buildings（v12.1.0、同じ日に取得）: https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Fluid/FixedResistances/PlugFlowPipe.mo、https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/package.mo、https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/Buildings/package.mo（master、15.0.0）、https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/README.md
- [74] AixLib（main）: https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/Fluid/FixedResistances/PlugFlowPipe.mo、https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/package.mo、https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/README.md
- [75] IDEAS（master）: https://raw.githubusercontent.com/open-ideas/IDEAS/master/IDEAS/Fluid/FixedResistances/PlugFlowPipe.mo、https://raw.githubusercontent.com/open-ideas/IDEAS/master/IDEAS/package.mo、https://raw.githubusercontent.com/open-ideas/IDEAS/master/README.md
- [76] BuildingSystems（master）: https://raw.githubusercontent.com/UdK-VPT/BuildingSystems/master/BuildingSystems/Fluid/FixedResistances/PlugFlowPipe.mo、https://raw.githubusercontent.com/UdK-VPT/BuildingSystems/master/BuildingSystems/package.mo
- [77] https://api.github.com/repos/ibpsa/modelica-ibpsa/releases/latest
- 11 章の `uses` の読み方は [11](11-buildings.md)。版の対応は [互換表](../../catalog/compatibility.md) の宣言と同じ範囲。

[//]: # (chapter-type: v2)
