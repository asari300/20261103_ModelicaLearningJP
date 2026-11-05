# FOSSEE：教育活動と化学

## 学習目標・前提・時間

目標：普及活動と個別ソフトウェアの境界を説明する。 前提：Modelica の基本式と単位。目安：45分。

## 対象と位置づけ

FOSSEE IIT Bombay は OMChemSim を開発・維持する研究グループとして記載されている。[7] OMChemSim の化学成分モデルと、その周辺の教材・flowsheet 活動は同じ製品ではない。[7][21]

## 構成と境界

```mermaid
flowchart LR
  教科書の課題 --> モデル
  モデル --> flowsheet
  flowsheet --> 検算
```

矢印は情報・エネルギーまたは作業の関係を示す。接続変数の符号と実装依存は別途確認する。

## 原理と単位

混合器の定常物質収支は Σm_in = Σm_out [kg/s]。成分ごとの収支も書き、反応がある場合は生成消費項を追加する。

## 手順と期待結果

公式ドキュメントで flowsheet の入力単位、物性パッケージ、境界条件を確認し、単位操作一つから追試する。[21] 元教材の配布条件を確認するまではコピーしない。

期待結果は境界条件と版を記した再現可能な記録であり、この章の説明だけでは実行成功の証拠にならない。

## エラーと切り分け

収支が合わないときは質量流量とモル流量の取り違え、組成の合計、入力と出力の符号を調べる。

## 演習とヒント

2つの流入が 1 kg/s と 3 kg/s の非反応混合器の流出量は？

ヒント：上の境界と式に戻り、何が既知でどの単位かを書き出す。演習一覧は [こちら](../../exercises/18-fossee.md)。

## 解答・評価基準

4 kg/s。密度や体積流量は別途物性を必要とする。

## 制約と確認日

初回取得はタイムアウトしたが、2026-11-05 UTCの再取得でCompleted Books、Textbook Companion Project、Resourcesの公式本文をHTTP 200で確認した。[35][36][37] 個別コードのダウンロード・OpenModelica実行は未実施。

## 公開教材を選ぶ具体例

Textbook Companionは標準教科書の解答例をOpenModelicaコードに移す活動で、書籍本文を配布するものではない。[35][36] Completed Booksで次を確認できる。[35]

|教材名・著者|一覧の完了年|本教材との接続|
|---|---|---|
|Heat Transfer 10th Edition — J P Holman|2017|08・10章の熱伝導/熱収支から追試する|
|Fluid Mechanics — Frank M. White|2019|09章の圧力と流量、仮定した密度を照合する|
|Fundamentals Of Engineering Thermodynamics — Moranほか|2021|15章のエネルギー収支/冷媒物性へ進む|

一覧の完了年は書籍の出版年やOpenModelica対応版ではない。[35] 各書籍リンクから対象例を選び、元の問題番号・入力・単位・媒体・実行環境を記録する。最初の比較対象には [本教材の熱容量例](../../examples/modelica/ModelicaLearningJP/package.mo) と [Python検算](../../examples/python/basics.py) を使える。定常熱移動の式と過渡熱容量の式を同じ問題と思い込まない。

一覧ページのフッターにはCC BY-SA 4.0表示と、FOSSEEロゴ・関連画像について無許諾利用を禁じる別通知がある。[35] この表示だけからダウンロードコード・書籍本文・ロゴに一律の再利用許可があるとは判断せず、個別配布物のLICENSE/著作権表示も読む。本リポジトリには第三者の問題本文・コードを転載していない。

ResourcesにはSpoken Tutorialへの案内と、化学プロセスシミュレーション・物性計算の論文、教材利用の学習経路がある。[37] まず単位操作一つで入出力の物質/熱収支を確認してからflowsheet全体へ進む。収束失敗時は媒体と相状態、境界の自由度、初期値の順に切り分ける。

## 再利用の境界：活動とソフトウェア

FOSSEE は IIT Bombay のグループであり、OMChemSim はそのグループが開発する Modelica 化学プロセスモデル群である。[7] 混合器に 1 kg/s と 3 kg/s を流す例はこの教材独自の検算であり、特定の FOSSEE 公開教材を再配布したものではない。教材本文・図・サンプル・ソフトは別々に権利条件を確認する。flowsheet を入手しても媒体定義と相平衡モデルが揃わなければ物質収支以外の物性を再現できない。

## Sources

[7] https://raw.githubusercontent.com/FOSSEE/OMChemSim/master/README.md — OMChemSim
[21] https://omchemsim.readthedocs.io/en/latest — OMChemSim docs

[35] https://om.fossee.in/textbook-companion/completed-books — FOSSEE Completed Books（本文取得）

[36] https://om.fossee.in/textbook-companion-project — Textbook Companionの目的（本文取得）

[37] https://om.fossee.in/resources — FOSSEE学習資源・論文一覧（本文取得）
