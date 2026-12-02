# VCLib と VCLibPy：ヒートポンプの COP

## 学習目標・前提・時間

- COP を熱と仕事の比として定義し、暖房 COP と冷房 COP の関係（`COP_h = COP_c + 1`）と、補機を含める場合の違いを数値で示せる。
- カルノー COP を温度から計算し、総合例（[36](36-integrated-hvac.md)）の固定 COP=3 がその何 % かを言える。
- VCLib（動的、Modelica）と VCLibPy（定常、Python）を、配布元で確かめた事実の範囲で区別できる。

前提は [10 建物の熱と室温制御](10-building-thermal.md) の熱収支と、[14 蒸気サイクルの収支と ClaRa](14-clara.md) の熱と仕事の収支。時間は 75 分。次は [16 建築設備ライブラリ比較](16-library-comparison.md)。

## 原理と記号

ヒートポンプは蒸発器で低温側から熱を受け取り、圧縮機で仕事を加え、凝縮器で高温側へ熱を渡す。冷媒の循環に熱が溜まらない定常では、高温側へ渡る熱は低温側から取った熱と圧縮機の仕事の和になる。COP は使った熱（暖房なら高温側へ渡した熱、冷房なら低温側から取った熱）を、投入した仕事で割った比である [60]。

| 記号 | 意味 | 単位 |
| --- | --- | --- |
| Q_hot | 高温側へ渡す熱 | kW |
| Q_cold | 低温側から取る熱 | kW |
| W_comp | 圧縮機の電力 | kW |
| W_aux | 補機（ファン、ポンプ、制御）の電力 | kW |
| COP_h, COP_c | 暖房 COP、冷房 COP | 無次元 |
| T_h, T_c | 高温側、低温側の温度（絶対温度） | K |
| eta_II | 実際の COP とカルノー COP の比 | 無次元 |

## 式の導出と単位の確認

1. 定常のエネルギー保存を、熱と仕事の大きさで書く: `Q_hot = Q_cold + W_comp`。
2. 定義は `COP_h = Q_hot/W_comp`、`COP_c = Q_cold/W_comp`。1 を使うと `COP_h = COP_c + 1` になる [60]。
3. 補機まで含める場合は `COP_sys = Q_hot/(W_comp + W_aux)`。「COP」の語だけでは補機の有無が決まらないので、分母に入れた電力の範囲を書く。
4. 理想（エントロピーを生まない可逆な循環）では `Q_hot/T_h = Q_cold/T_c`。`Q_cold = Q_hot*T_c/T_h` を 1 に入れると `W_comp = Q_hot*(T_h - T_c)/T_h`。よって `COP_h,max = T_h/(T_h - T_c)`、`COP_c,max = T_c/(T_h - T_c)`（カルノー COP）[60]。
5. 実機はこれより低い。`eta_II = COP/COP_max` と置くと 1 未満の値になる。

単位は kW/kW で無次元。4 の温度は必ず K で入れる。差 `T_h - T_c`（温度リフト）は K でも °C でも同じ値になるが、分子の T_h は絶対温度でなければならない。

## 数値例 1: 定義と補機

`Q_hot = 6 kW`、`W_comp = 2 kW`、補機 `W_aux = 0.5 kW` とする。

- `Q_cold = 6 - 2 = 4 kW`。収支の残差は 0 kW。
- `COP_h = 6/2 = 3`、`COP_c = 4/2 = 2`。`3 = 2 + 1` が成り立つ。
- 補機を含めると `COP_sys = 6/(2 + 0.5) = 2.4`。全体の電力は 2.5 kW。

同じ熱と同じ圧縮機の電力でも、分母に補機を入れるだけで COP は 3 から 2.4 へ 20% 下がる。比べる相手の COP がどの電力を分母にしているかを先に確かめる。結果の区分は「Python の計算（手元で実行）」。

## 数値例 2: カルノー COP と固定 COP=3

室内 21 °C（294.15 K）、外気 5 °C（278.15 K）とする。外気 5 °C は総合例の外気 `5 + 4*sin(...)` °C の平均である。熱交換器の温度差を 0 とすると、温度リフトは 16 K。

- `COP_h,max = 294.15/16 = 18.38`。冷房側は `COP_c,max = 17.38`（18.38 - 1）。
- 固定 COP=3 はこれの `3/18.38 = 16.32%`。カルノー COP は 3 の 6.1 倍。

実機では、凝縮器は室温より高く、蒸発器は外気より低い温度で働く。両側に温度差 5 K を足すと、T_h は 299.15 K、T_c は 273.15 K で、リフトは 26 K。10 K を足すとリフト 36 K になる。

| 熱交換器の温度差 | リフト K | カルノー COP | 3 が占める割合 % |
| --- | --- | --- | --- |
| 0 K | 16 | 18.38 | 16.32 |
| 5 K | 26 | 11.51 | 26.07 |
| 10 K | 36 | 8.45 | 35.51 |

eta_II を 0.4 と仮定すると（演習用の値で、測定値ではない）、10 K の行の COP は `0.4*8.45 = 3.38`。リフトが 36 K 程度なら、固定の 3 は桁として不自然でない。ただし 3 が実機の代表値かどうかは、この章は確かめていない【未確認】。

## 数値例 3: 固定 COP=3 の位置づけ

[総合例](../../src/Python/examples/hvac_capstone.py) は電力を `熱/COP` で出す。COP は定数 3 で、冷媒の物性、外気温、供給温度、部分負荷、霜は入っていない。

6 kW の暖房なら電力は `6/3 = 2.0 kW`。COP が外気の低い時間に 2.0 まで下がっていれば `6/2 = 3.0 kW` で、固定値の見積もりより 50% 多い。逆に COP を暖房の値でなく冷房の値（2）と取り違えても同じ 3.0 kW になる。

3 つの制御方式の電力量はどれも熱を同じ定数で割るので、方式の間の大小は変わらない。固定 COP=3 は方式の比較には使える簡略で、絶対の電力量を実機に当てはめる根拠にはならない。

## 構成図

```mermaid
flowchart LR
  L[低温側 T_c] -->|Q_cold| E[蒸発器]
  E --> K[圧縮機]
  P[電力 W_comp] --> K
  K --> D[凝縮器]
  D -->|Q_hot| H[高温側 T_h]
  D --> V[膨張弁]
  V --> E
```

冷媒は蒸発器、圧縮機、凝縮器、膨張弁の順に輪になって回る。ラベルのついた 3 本が熱と電力の出入りで、COP は `Q_hot/W_comp`。VCLib はこの輪を動的に、VCLibPy は定常の点として計算する。

## VCLib と VCLibPy の使い分け

配布元で確かめたことは次のとおり（確認日 2026-12-02）。

| | VCLib | VCLibPy |
| --- | --- | --- |
| 言語・性質 | Modelica、冷媒レベルからシステムレベルまでの動的モデル [22] | Python、定常のプロセス設計とシミュレーション [5] |
| 状態 | README は開発中と書き、AixLib への統合を予定する [22] | `pip install vclibpy` で入れる [5] |
| 物性 | README に記載なし | CoolProp と REFPROP を使える。REFPROP は別に購入が要る [5] |
| ライセンス | リポジトリのページは BSD-3-Clause を表示する [61]。README に VCLib 個別の記載はない | README のバッジは BSD 3-Clause [5] |

VCLib の論文は 2022 年に出ている [14]。論文の公開条件（CC BY-NC 4.0）とコードのライセンスは別のもの。動的（VCLib）と定常（VCLibPy）の結果を比べるときは、同じ冷媒、過熱度、周囲条件と補機の範囲に揃える。本教材は物性ライブラリを依存に入れない（導入しない方針）ので、冷媒の物性値は載せず、どちらのライブラリも実行していない。

## 実行

```bash
python3 src/Python/figures/fig_heat_pump_cop.py
python3 scripts/build_figures.py --check
python3 -m unittest tests.test_book_figures -v
```

1 本目が `data/heat-pump-cop/` に CSV 3 本と SVG 2 本を作る。2 本目は作り直した結果を `data/` とバイト比較し、3 本目は本文の数値が図のモジュールの出力と一致するかを確かめる。

## 期待結果と図の読み方

![COP と温度リフトの関係。カルノー COP、その 0.4 倍、固定 COP=3 の線と、リフト 16 K の縦線](../../data/heat-pump-cop/cop_vs_lift.svg)

横軸は温度リフト T_h - T_c（K）、縦軸は暖房 COP（無次元）。T_h は 294.15 K で固定した。カルノー COP はリフト 10 K で約 29、60 K で約 5 まで下がる。0.4 倍の線はリフト 39.2 K で固定の COP=3 と交わる。縦線は数値例 2 のリフト 16 K。リフトが大きい日ほど COP は下がり、固定値との差が開く。

![高温側へ渡す熱、低温側から取る熱、圧縮機の電力、補機の電力、全体の電力を kW で並べた棒グラフ](../../data/heat-pump-cop/heat_balance.svg)

縦軸は kW。6 kW の熱が 4 kW の低温側の熱と 2 kW の圧縮機の電力の和に等しい。補機 0.5 kW を足した全体の電力は 2.5 kW。棒の高さは `heat_balance.csv` の値と一致し、残差は 0.0。

どちらも与えた温度と電力から Python が計算したもので、実機の測定ではない。結果の区分は「Python の計算（手元で実行）」で、Modelica・VCLib・VCLibPy の実行結果ではない。

## よくある誤りと切り分け

- 温度を °C のまま式に入れる: `21/(21-5) = 1.31` になり、18.38 と大きくずれる。確認: T_h と T_c に 273.15 を足したか。
- 補機の範囲がそろっていない: COP が 3 と 2.4 で食い違う。確認: 分母の電力に何が入っているかを両方の資料で見る。
- 暖房 COP と冷房 COP の取り違え: 暖房の 6 kW に COP_c=2 を使うと電力は 3.0 kW（本来 2.0 kW）。確認: `COP_h - COP_c = 1` か。
- 固定 COP=3 を実機の性能と読む: 確認: 総合例のコードは COP を定数として電力に掛けているだけ。
- 物性呼出のエラー: 冷媒名、適用範囲、物性バックエンドとライセンスを確認する。VCLibPy は Python のライブラリで、Modelica の `package.mo` として開いても動かない。

## 演習

[演習 15](../exercises/15-vclib.md) の「定義と換算」「補機を含める」「カルノー COP」「単位の誤り」「VCLib と VCLibPy の読み分け」と、発展問題「リフトと固定 COP」の 6 問。

仕組みの図解は [ch15-heat-pump-cop.html](../figures/explainers/ch15-heat-pump-cop.html)。スライド・スライダーをまとめたノートは `src/marimo/ch15_heat_pump_cop.py`（[開き方](../../src/marimo/README.md)）。この章に実行できる Modelica のモデルは無いので、ノートの `.mo` の節は未実行の理由を書いている。

## まとめと次の章

- COP は熱と仕事の比で、`COP_h = COP_c + 1`。補機を分母に入れると 3 が 2.4 になるので、範囲を書く。
- カルノー COP は 294.15 K と 278.15 K で 18.38。固定 COP=3 はその 16.32% で、熱交換器の温度差を足すと 26〜36% になる。
- 固定 COP=3 は制御方式の比較用の簡略で、絶対の電力の根拠ではない。VCLib と VCLibPy は実行していない。

次は [16 建築設備ライブラリ比較](16-library-comparison.md) で、ライブラリを同じ条件で比べる手順を扱う。

## 制約と出典

- 確認日: 2026-12-02。
- 理想化: 定常、補機は W_aux だけ、凝縮器と蒸発器の温度は 2 つの熱源の温度に温度差を足しただけ。eta_II=0.4 は仮定。冷媒の物性は使っていない。実機の COP の見積もりには使えない。
- Modelica・VCLib・VCLibPy の実行は無く、数値はすべて `src/Python/figures/fig_heat_pump_cop.py` の計算（手元で実行）。
- 【未確認】: VCLib の版、OpenModelica での動作、VCLib のディレクトリへの BSD-3-Clause の適用範囲、固定 COP=3 が実機の代表値かどうか。
- [5] [VCLibPy の README](https://raw.githubusercontent.com/RWTH-EBC/vclibpy/main/README.md)（確認日 2026-12-02 UTC。取得し、定常のプロセス設計、RefProp と CoolProp、BSD 3-Clause のバッジ、`pip install vclibpy` を確認。要約モデル経由）。
- [14] [VCLib の論文のメタデータ（Crossref）](https://api.crossref.org/works/10.1002/cae.22540)（確認日 2026-12-02 UTC。Computer Applications in Engineering Education 30(5)、2022、論文の条件は CC BY-NC 4.0、コードは GitHub で公開との記述を確認。要約モデル経由）。
- [22] [X-HD の README](https://raw.githubusercontent.com/RWTH-EBC/X-HD/main/README.md)（確認日 2026-12-02 UTC。取得し、動的モデル、開発中、AixLib への統合予定を確認。ライセンス・版・対応ツールの記載は無かった。要約モデル経由）。
- [60] [Coefficient of performance（Wikipedia）](https://en.wikipedia.org/wiki/Coefficient_of_performance)（確認日 2026-12-02 UTC。COP の定義、`COP_h = COP_c + 1`、カルノー COP の式を確認。一般的な定義の確認で、一次の教科書ではない。補機を含むかどうかの記載は無かった。要約モデル経由）。
- [61] [RWTH-EBC/X-HD（GitHub）](https://github.com/RWTH-EBC/X-HD)（確認日 2026-12-02 UTC。`VCLib` フォルダ、BSD-3-Clause license の表示、47 コミットを確認。最終更新日は読み取れなかった。要約モデル経由）。

[//]: # (chapter-type: v2)
