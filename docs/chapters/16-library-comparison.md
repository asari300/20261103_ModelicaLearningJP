# ライブラリ選定と比較

## 学習目標・前提・時間

目標：用途、粒度、媒体、ツール依存、検証の軸で比較する。 前提：Modelica の基本式と単位。目安：45分。

## 対象と位置づけ

Buildings と AixLib は建物設備、IBPSA は共有基盤に重点がある。[1][2][3] ClaRa は発電プラント、VCLibPy は Python の定常冷凍設計を扱う。[4][5] 同じ熱分野でも問題と時間スケールは一致しない。

## 構成と境界

```mermaid
flowchart LR
  要件 --> 粒度 --> 候補
  候補 --> ライセンス
  候補 --> 再現検証
```

矢印は情報・エネルギーまたは作業の関係を示す。接続変数の符号と実装依存は別途確認する。

## 原理と単位

選定時の計算負荷の目安は N_runs × t_run [s]。N_runs は無次元の試行数、t_run は1回あたりの実測時間。精度を保証する指標ではない。

## 手順と期待結果

`python3 scripts/build_catalog.py search HVAC`、`python3 scripts/build_catalog.py build --check` をリポジトリルートで実行する。詳細は [比較表](../../catalog/libraries.md) と [互換性表](../../catalog/compatibility.md)。

期待結果は境界条件と版を記した再現可能な記録であり、この章の説明だけでは実行成功の証拠にならない。

## エラーと切り分け

検索は全 JSON フィールドの部分一致であり、無結果は該当技術が存在しない証拠ではない。null は不支持でなく未確認。

## 演習とヒント

冷媒の定常設計と建物年間負荷に同一モデルを使う問題点は？

ヒント：上の境界と式に戻り、何が既知でどの単位かを書き出す。演習一覧は [こちら](../../exercises/16-library-comparison.md)。

## 解答・評価基準

必要な粒度・時間スケール・外気境界・物性精度が違う。基準モデルとの誤差と計算時間を比較する。

## 制約と確認日

一覧は調査地図で完全網羅ではない。商用ツール動作、FMI書出しは個別未検証。 情報確認日：2026-11-05 UTC。

## 選定例：冷凍機と地区の二段階

ヒートポンプ単体の冷媒選定では VCLibPy の定常計算から候補を絞り、切替時の追従には VCLib の動的モデルを検討する。[5][22] 複数建物に供給する配管・室温が目的なら AixLib / Buildings も比較する。[1][3] ただし Python と Modelica の結合可否は別途検証する。各候補で媒体、公開版、ツール、依存、権利、基準結果、実行時間を記録し、空欄を不支持と解釈しない。

## Sources

[1] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/README.md — Buildings
[2] https://raw.githubusercontent.com/ibpsa/modelica-ibpsa/master/README.md — IBPSA
[3] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/README.md — AixLib
[4] https://api.github.com/repos/ClaRaLibrary/ClaRa — ClaRa
[5] https://raw.githubusercontent.com/RWTH-EBC/vclibpy/main/README.md — VCLibPy
[22] https://raw.githubusercontent.com/RWTH-EBC/X-HD/main/README.md — RWTH X-HD: VCLib
