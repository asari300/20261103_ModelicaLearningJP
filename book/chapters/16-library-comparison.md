# ライブラリ比較：カタログの表を読み、計算の手間を見積もる

## 学習目標・前提・時間

- カタログ（`catalog/libraries.json`）の 15 件を、分野・ライセンス・MSL の版・対応ツール・CI での実行の軸で比べ、空欄を空欄のまま読める。
- 空欄（null）が「配布元に記述が無い」のか「まだ確かめていない」のかを、配布元の README で切り分ける手順を説明できる。
- 計算の手間を `N_runs × t_run` で見積もり、記録のある実測値だけを使って、予算から回せる回数を逆算できる。

前提は [11](11-buildings.md) の `uses` の読み方と [15](15-vclib.md) までの個別のライブラリ。時間は 60 分。次は [17](17-other-domains.md)。

## 原理: 比べる軸と、空欄の読み方

カタログは一次資料の調査地図で、網羅した一覧でも動作の保証でもない。各ライブラリの README やパッケージの宣言を読んで欄を埋めており、読んで見つからなかった欄は null のまま残る。表の「未確認」は null の表示である。したがって「未確認」は不支持ではなく、「確かめられていない」か「記述が無い」のどちらかで、カタログからは区別できない。

| 軸 | カタログの欄 | わかること | 欄が空のとき |
| --- | --- | --- | --- |
| 分野 | `category` | 何を扱うライブラリか | 全件が埋まっている |
| ライセンス | `license` | 使える条件 | 条件を確かめるまで使えない |
| MSL の版 | `msl_version` | 読み込む Modelica Standard Library | 環境の版と合うか判断できない |
| 対応ツール | `supported_tools` | 動かせると書かれた処理系 | 動く処理系が分からない |
| 実行状況 | カタログに無い | 本リポジトリの CI で動かしたか | 「未実行」と書く |

最後の軸は、カタログに欄が無いので、本リポジトリの記録から足した。この欄の CI 実行は 15 件中 2 件で、Buildings（v12.1.0 の SimpleHouse だけ [11](11-buildings.md)）と、MSL 4.1.0 を読む教材のモデルである。欄は S118 時点で未更新（下の注）。実行していないライブラリは「動く」と書かず、配布元の記述として書く。

## 式の導出と単位の確認

候補を絞ったあと、計算の手間を見積もる。

1. 総時間は `T = N_runs × t_run`。`N_runs` は実行の回数（無次元）、`t_run` は 1 回の実測の時間（s）で、T の単位は s になる。
2. 予算 `T_budget`（s）から回せる回数は `N_max = floor(T_budget / t_run)`（無次元）。
3. `t_run` は読み込み・コンパイル・積分を含む 1 回の全体を測る。CI のジョブ全体の秒数（OpenModelica の導入などを含む）は使わない。
4. これは手間の目安で、精度の保証ではない。コンパイル結果を使い回せれば実際は小さくなりうるが、本リポジトリでは使い回しを測っていない【未確認】。

| 記号 | 意味 | 単位 |
| --- | --- | --- |
| N_runs | 実行の回数 | - |
| t_run | 1 回の実測の時間 | s |
| T_budget | 使える時間の予算 | s |
| N_max | 予算で回せる回数 | - |

## 数値例

記録のある `t_run` は Buildings v12.1.0 の SimpleHouse を OpenModelica 1.27.2 で 1 日分動かした 12 s だけである（CI、run 42466555449、S025。`doc/reports/STATUS.md:14`）。内訳はコンパイル 3.4 s、積分 0.12 s（`src/Modelica/external/README.md:30`）。

**前向き。** パラメータを 50 通り振る。`50 × 12 s = 600 s`、つまり 10 分である。

**逆算。** 予算を 1 時間（3600 s）とする。`floor(3600 / 12) = 300` で、300 回まで回せる。

**妥当性。** 内訳は 3.4 + 0.12 = 3.52 s で、残りの 8.48 s（71 %）の内訳は記録に無い【未確認】。この見積もりは毎回全体をやり直す場合の目安である。CI の `buildings` ジョブ全体は 58 秒（run 44458511976、`doc/plan/rebuild.md:28`）で、`t_run` と別の量なので混ぜない。`t_run` の記録がある候補は 15 件中 1 件だけで、残りは試しに 1 回測ってからでないと見積もれない。結果の区分は、算術は手元で実行、`t_run` は CI の記録からの転記である。

## 比較表 1: 建物・プラント・冷凍の 6 件

次の表は `src/Python/figures/fig_catalog_matrix.py` が `catalog/libraries.json` から作り、`scripts/build_catalog.py` の出力（`catalog/libraries.md`・`catalog/compatibility.md`）と名前・件数・各欄が一致することを確かめている。

| 名前 | 分野 | ライセンス | MSL宣言 | ツール | CI での実行 |
|---|---|---|---|---|---|
| Buildings | 建築 HVAC 地域熱 | BSD-3-Clause（法務ファイル要確認） | 4.1.0（開発版15.0.0宣言） | 未確認 | CI 実行（v12.1.0 の SimpleHouse） |
| IBPSA | 建築 地域熱 | 修正BSD（追加条項要確認） | 4.1.0（開発版宣言） | 未確認 | 未実行 |
| AixLib | 建築 HVAC 地区 | BSD-3-Clause（法務ファイル要確認） | 4.0.0（開発版宣言） | 未確認 | 未実行 |
| ClaRa | プラント 蒸気 | 未確認 | 未確認 | 未確認 | 未実行 |
| VCLib（X-HD） | 冷凍 ヒートポンプ | 未確認 | 未確認 | 未確認 | 未実行 |
| VCLibPy | 冷凍 ヒートポンプ 物性 | BSD-3-Clause（README記載） | 未確認 | 未確認 | 未実行 |

Buildings の MSL は開発版（15.0.0）の宣言で、CI が動かした v12.1.0 は MSL 4.0.0 を要求する（読み込まれるのは 4.1.0。[11](11-buildings.md)）。表の版と CI の版は別である。依存の欄が埋まっているのは AixLib（SDF 0.4.4、Modelica_DeviceDrivers 2.1.1）と VCLibPy（CoolProp または REFPROP、任意）など 4 件だけで、表には載せていない（CSV にある）。表の「未実行」の IBPSA と AixLib は、CI の `ibpsa-aixlib` ジョブが実行して成功した（run 48416949005）。ClaRa は手元だけで、CI では未実行である。

## 比較表 2: 周辺分野の 9 件

分野ごとの読み方は [17](17-other-domains.md) で扱う。ここでは同じ列で並べる。

| 名前 | 分野 | ライセンス | MSL宣言 | ツール | CI での実行 |
|---|---|---|---|---|---|
| Chemical（Mateják） | 化学 物性 蓄電池 | BSD-3-Clause | 4.0（README記載） | 未確認 | 未実行 |
| OMChemSim | 化学 プロセス | 未確認 | 未確認 | 未確認 | 未実行 |
| Modelica Standard Library | 電気 電力 機械 熱 流体 制御 | 未確認 | 未確認 | 未確認 | CI 実行（4.1.0 を読む教材のモデル） |
| PowerSystems | 電力 電気 風力 | Modelica License 2 | 4.0.0（2.0.0宣言） | 未確認 | 未実行 |
| VirtualFCS | 水素 燃料電池 蓄電池 車両 | MIT（README） | 4.1.0（開発README） | OpenModelica 1.20–1.27（READMEの記載、1.24 win64を常用テスト） | 未実行 |
| AircraftDynamics | 航空 機械 飛行力学 | GPL-3.0（README） | 未確認 | 未確認 | 未実行 |
| VDCWorkbench | 車両 蓄電池 機械 電気 制御 | CC BY-NC-ND 4.0（README。非商用・改変物制限） | 未確認 | Dymola 2026x Refresh 1, OpenModelica 1.27.0 64-bit（開発者報告） | 未実行 |
| ModelicaGym | 制御 最適化 強化学習 FMI | 未確認 | 未確認 | 未確認 | 未実行 |
| CEA HTSE | 水素 電解 熱 電気 | 未確認 | 未確認 | 未確認 | 未実行 |

この表の欄で CI 実行は Buildings と MSL の 2 件、13 件は未実行である。Chemical・PowerSystems・OMChemSim・VirtualFCS も同じジョブが実行して成功した。ライセンスの表記は配布元の記述の写しで、法務上の判断ではない。

## 空欄の読み方: 配布元に記述が無いのか、確かめていないのか

ライセンスが空欄の 6 件のうち、配布元の README などを 2026-12-02 に取り直して確かめたのは 4 件である（要旨のみ）。

| ライブラリ | 取り直した結果 | 空欄の理由 |
| --- | --- | --- |
| OMChemSim | ライセンス・版・ツール・MSL の記述なし [121] | 配布元に記述が無い |
| MSL | 3-Clause BSD、最新は v4.1.0（2025-05-23）と書く [120] | カタログがまだ確かめていない |
| ModelicaGym | ライセンスの記述なし。ツールは Dymola と JModelica を挙げる [122] | ライセンスは記述なし、ツールは未記入 |
| CEA HTSE | modified BSD 3-clause と書く。版の番号はない [123] | カタログがまだ確かめていない |

ClaRa と VCLib は [14](14-clara.md) と [15](15-vclib.md) が扱った。ClaRa は配布元のサイトが Modelica License 2.0 と書き、GitHub のページには記載が無い。VCLib はリポジトリのページが BSD-3-Clause を表示する。どちらも表では空欄のまま（カタログは変えていない）。表を使うときは、空欄の件を配布元で確かめる。

## 構成図

```mermaid
flowchart LR
  Req["要件"] --> Axes["軸で絞る（表）"]
  Axes --> Blank["空欄を配布元で確かめる"]
  Blank --> Run["1 回測る: t_run"]
  Run --> Est["N_runs × t_run"]
  Est --> Ok{"予算内か"}
  Ok -->|はい| Pick["候補に残す"]
  Ok -->|いいえ| Axes
```

左から右は選定の手順で、データの流れではない。例として、冷媒の定常設計は VCLibPy で候補を絞り、切替時の追従は VCLib の動的モデルを検討し、複数建物の配管と室温は AixLib と Buildings も比べる。Python と Modelica の結合の可否は別に検証する。

## 実行

```bash
python3 src/Python/figures/fig_catalog_matrix.py
python3 scripts/build_catalog.py build --check
python3 scripts/build_catalog.py search VCLibPy
```

1 本目は `data/catalog-matrix/` の CSV・表・SVG を作り直す。同じ関数が `catalog/` の 2 つの表との一致を確かめ、違えば落ちる。2 本目は `catalog/` が JSON と一致するかの確認で、3 本目は全 JSON の欄への部分一致の検索である。手元でできるのは Python の計算だけで、ライブラリの取得と実行はしない。

## 期待結果と図の読み方

![15 件のライブラリの、カタログに値がある欄と CI での実行の行列](../../data/catalog-matrix/matrix.svg)

行がライブラリ、列が欄である。塗りの四角はカタログに値がある欄、破線の空の四角は null（未確認）。右端の列は丸で、塗りが CI 実行、空が未実行を表す。一番下の数は埋まっている件数で、ライセンス 9/15、MSL 6/15、ツール 2/15、依存 4/15、FMI の根拠 1/15、CI 2/15（欄は未更新）になる。行を縦に見るとライセンスだけ多く、ツールと FMI の根拠は空欄が目立つ。結果の区分はカタログの集計（手元で実行）。

## よくある誤りと切り分け

- 症状: 「未確認」の欄を、そのライブラリが対応していない意味で読む。原因: null は不支持ではなく、確かめていない。確認: 配布元の README を開く。
- 症状: カタログの `version_checked` の 14.0.0 が CI で動いたと書く。原因: CI は v12.1.0（MSL 4.0.0）の SimpleHouse だけ。確認: `grep -n BUILDINGS_TAG .github/workflows/ci.yml`。
- 症状: CI のジョブ全体の秒数を `t_run` にする。原因: 導入と取得を含む。確認: 実行の step だけの時間を記録から探す。
- 症状: カタログの JSON を直したのに表が古い。原因: `catalog/*.md` は生成物。確認: `python3 scripts/build_catalog.py build --check`。

## 演習

[演習 16](../exercises/16-library-comparison.md) の「表の読み取り」「空欄の理由」「見積もり」「実行の区分」「選定」「誤りの指摘」の 6 問と、発展 1 問。

仕組みの図解は [ch16-library-selection-matrix.html](../figures/explainers/ch16-library-selection-matrix.html)。スライド・軸の選択・`N_runs` と `t_run` のスライダーをまとめたノートは `src/marimo/ch16_library_selection_matrix.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- 15 件を分野・ライセンス・MSL・ツール・CI での実行で比べた。表の CI 欄は Buildings の SimpleHouse と MSL の 2 件で未更新。
- 空欄は空欄のまま読む。理由は、配布元に記述が無い場合と、まだ確かめていない場合がある。
- 計算の手間は `N_runs × t_run`。記録のある `t_run` は SimpleHouse の 12 s だけで、残りは 1 回測ってから見積もる。

次は [17](17-other-domains.md) で、周辺分野のライブラリの地図を読む。

## 制約と出典

- 確認日: 2026-12-02 UTC。[120]〜[123] は配布元のページを取得し、要約モデルを経由して読んだ（要旨のみ）。カタログの欄の確認日は 2026-11-05。
- カタログに BuildingSystems と IDEAS の項が無い（[12](12-ibpsa.md) が扱う）。
- 【未確認】: ClaRa・VCLib のカタログの空欄と配布元の記述の差の扱い、MSL・HTSE・ModelicaGym の欄を埋めるかどうか、`t_run` の内訳の残り 8.48 s、コンパイル結果の使い回しの効果。
- 表の CI 欄が数えるのは Buildings v12.1.0 の SimpleHouse（1 日）と、MSL 4.1.0 を読む教材の 8 モデル（`verify.mos`）だけ。
- [120] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/master/README.md
- [121] https://raw.githubusercontent.com/FOSSEE/OMChemSim/master/README.md
- [122] https://raw.githubusercontent.com/ucuapps/modelicagym/master/README.md
- [123] https://github.com/CEA-Liten/HTSE

[//]: # (chapter-type: v2)
