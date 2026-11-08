# Modelica IDEとツールの系譜

## 学習目標・前提・時間

目標：言語、IDE、コンパイラ、実行器を混同しない。 前提：Modelica の基本式と単位。目安：45分。

## 対象と位置づけ

OMEdit は編集環境、Dymola や System Modeler 等は Modelica モデルを扱うツール群として比較する。JModelica と Modelon Impact は名前だけで同一製品・同一開発系譜と決めない。Modelica Association の一覧を一次調査起点とする。[12]

## 構成と境界

```mermaid
flowchart LR
  Modelicaソース --> フロントエンド --> 方程式
  方程式 --> ソルバ --> 結果
  方程式 --> FMU
```

矢印は情報・エネルギーまたは作業の関係を示す。接続変数の符号と実装依存は別途確認する。

## 原理と単位

同じモデルでも誤差 |T1−T2| [K] は許容差・イベント処理・初期化に依存する。比較時は時刻と入力を揃える。

## 手順と期待結果

ツール名・固定版・OS・MSL版・ソルバ・許容差を記録し、同じ小さな例を翻訳、初期化、積分の順に評価する。

期待結果は境界条件と版を記した再現可能な記録であり、この章の説明だけでは実行成功の証拠にならない。

## エラーと切り分け

GUI が起動してもモデルが翻訳・実行できるとは限らない。エラー段階を分けてログを保存。

## 演習とヒント

旧来の IDE が読めることと新ツールで再現できることは同値か。

ヒント：上の境界と式に戻り、何が既知でどの単位かを書き出す。演習一覧は [こちら](../../exercises/19-ide-history.md)。

## 解答・評価基準

同値ではない。言語仕様、外部関数、ライブラリ版、ソルバ、結果を別々に評価する。

## 制約と確認日

全製品の網羅的な年表は未確認。 情報確認日：2026-11-05 UTC。

## 製品とソルバを識別する比較手順

OMEdit は OpenModelica の GUI、Dymola は商用 Modelica 環境、Wolfram System Modeler も別の Modelica ツールである。JModelica.org は旧プロジェクト、Modelon Impact は Modelon の製品であり、名称の連続性だけから現行サポート範囲を推定しない。確認時点の公式一覧と提供元に、製品版、OS、FMI 書出し方式、対応ライブラリ版を問い合わせ、同じ入力を用いて翻訳・初期化・積分のログを比較する。[12] 初出年や終了年は裏付けがないため未記入とする。

## 供給元の公開情報に見る変化

Modelon は JModelica.org のうち Assimulo・PyFMI・FMI Library を GitHub に移し、Modelica コンパイラと最適化機能などの公開オープンソース提供を終了すると説明する。同時にプラットフォーム自体は学術・商用利用向けに開発を続けると記載しており、プロジェクト全体の消滅と解釈しない。[33] Modelon の 2020 年決算報告書は Impact が 2020 年 7 月にリリースされたと記す。[34] これらは別製品・提供形態の事実であり、新旧ツール間の自動互換性を意味しない。JModelica の終了日付、他製品の初出年は未確認。

## Sources

[12] https://modelica.org/libraries — Modelica libraries

[33] https://www.modelon.com/open-source/ — Modelon open source
[34] https://www.modelon.com/wp-content/uploads/2021/03/Modelon-2020Q4-year-end-report.pdf — Modelon annual report
