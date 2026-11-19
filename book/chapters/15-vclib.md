# VCLib と VCLibPy：蒸気圧縮

## 学習目標・前提・時間

目標：正式名称と実装言語、動的モデルと定常設計を区別する。 前提：Modelica の基本式と単位。目安：45分。

## 対象と位置づけ

VCLib は RWTH の X-HD リポジトリにある Modelica の動的蒸気圧縮モデルで、README は AixLib への統合予定と開発中であることを明記する。[22] 論文メタデータも公開コードへのリンクを示す。[14] VCLibPy は RWTH の別の Python 定常設計・シミュレーションプロジェクトで、圧縮機や熱交換器、CoolProp／REFPROP を扱う。[5]

## 構成と境界

```mermaid
flowchart LR
  圧縮機 --> 凝縮器 --> 膨張弁 --> 蒸発器 --> 圧縮機
```

矢印は情報・エネルギーまたは作業の関係を示す。接続変数の符号と実装依存は別途確認する。

## 原理と単位

COP_heating = Q_hot / W_comp。両者とも [W]、COP は無次元。補機を含む場合は、補機の電力を分母に加え、その定義を明記する。

## 手順と期待結果

まず系統図と物性範囲を定め、VCLibPy の公式 notebooks または examples を版固定して追試する。REFPROP を使う場合は別途ライセンスと実行バイナリが必要。[5]

期待結果は境界条件と版を記した再現可能な記録であり、この章の説明だけでは実行成功の証拠にならない。

## エラーと切り分け

物性呼出エラーは冷媒名・適用範囲・物性バックエンドとライセンスを確認。VCLibPy を Modelica の package.mo として開いても動かない。

## 演習とヒント

Q_hot=6 kW、圧縮機=2 kW の COP は？

ヒント：上の境界と式に戻り、何が既知でどの単位かを書き出す。演習一覧は [こちら](../exercises/15-vclib.md)。

## 解答・評価基準

3。ポンプなどの補機を入れたシステム COP はこれとは異なり得る。

## 制約と確認日

VCLib の現行版・配布条件・この環境の実行は未確認。論文の公開条件とソースコードのライセンスを混同しない。 情報確認日：2026-11-05 UTC。

## 冷媒回路の各機器を分解する

図の圧縮機は低圧蒸気に仕事を加え、凝縮器は高温側に熱を渡す。膨張弁は圧力を下げ、蒸発器は低温側から熱を受け取る。定常の境界では概ね Q_hot = Q_cold + W_comp とおけるが、過渡時には冷媒や機器の蓄熱を追加する。VCLib の動的モデルを Python の VCLibPy の定常計算と比較する際は同じ冷媒、過熱度、周囲条件と補機範囲に揃える。[5][22]

## Sources

[5] https://raw.githubusercontent.com/RWTH-EBC/vclibpy/main/README.md — VCLibPy
[14] https://api.crossref.org/works/10.1002/cae.22540 — VCLib DOI metadata
[22] https://raw.githubusercontent.com/RWTH-EBC/X-HD/main/README.md — RWTH X-HD: VCLib
