# Buildings：建物設備と制御

## 学習目標・前提・時間

目標：HVACモデルを選び、配布版と開発版の依存宣言を区別する。 前提：Modelica の基本式と単位。目安：45分。

## 対象と位置づけ

Buildings は建物、地域エネルギー、蓄熱、制御を扱う。EnergyPlus との Spawn 結合も提供する。[1] README が挙げる安定配布 14.0.0 と、取得時点の開発ブランチ package.mo に書かれた 15.0.0／Modelica 4.1.0 は別物である。[1][18]

## 構成と境界

```mermaid
flowchart LR
  屋外条件 --> 外皮 --> 室温
  空調制御 --> 熱源 --> 室温
```

矢印は情報・エネルギーまたは作業の関係を示す。接続変数の符号と実装依存は別途確認する。

## 原理と単位

室の簡易熱収支 C dT/dt = UA(Tout − T) + Q。C [J/K]、UA [W/K]、T [K]、Q [W]。実ライブラリの多ゾーン式の代替ではない。

## 手順と期待結果

配布ページから版を固定し、ツールで Buildings/package.mo を開く。公式 Examples 内の小さな例を選んで実行し、温度と熱流を保存する。外部ライブラリは [隔離ディレクトリ](../../src/Modelica/external/README.md) に扱い方を記載する。

期待結果は境界条件と版を記した再現可能な記録であり、この章の説明だけでは実行成功の証拠にならない。

## エラーと切り分け

媒体の不足や初期化不良では、まず package の uses と翻訳ログ、外部バイナリ、単位を確認。Spawn は OS 向けバイナリを伴うため単なる package ロードだけでは足りない。[1]

## 演習とヒント

外気が室温より低く Q=0 のとき、室温変化の符号を判定する。

ヒント：上の境界と式に戻り、何が既知でどの単位かを書き出す。演習一覧は [こちら](../exercises/11-buildings.md)。

## 解答・評価基準

C>0、UA>0 なら右辺は負で室温は低下する。時定数は C/UA [s]。

## 制約と確認日

公式例は 2026-11-08 に CI（OpenModelica 1.27.2、Buildings v12.1.0）で実行した（下の「公式 SimpleHouse を読む」）。手元の環境での実行は未実施。README のリリース版と開発版の宣言を混同しない。 情報確認日：2026-11-05 UTC（実行は 2026-11-08）。

## 公式 SimpleHouse を読む

公式 `Buildings.Examples.SimpleHouse` は水放熱器、空気ゾーン、壁熱容量、気象読込を含む。壁容量が短周期の熱流を平滑化し、放熱器が水からゾーンに熱を渡す。加熱能力の公称値は 700 W、空気と水は別媒体である。気象資源を含む外部依存のため最初のモデルロードと数値積分の成否を分ける。[1] [具体的な load/check/simulate スクリプト](../../src/Modelica/external/README.md) は公式クラスを呼ぶ。CI（run 42466555449）で checkModel が成功し、1 日（86400 s、60 s 間隔）を 12 秒で実行した（Chicago の 1 月 1 日の気象、外気 −12.3〜−1.1 ℃）。室温は 19.84〜22.00 ℃ に収まり、暖房は 20〜22 ℃ のヒステリシスどおりに動いた（85 % の時間オン、切り替え 4 回、放熱器が出した熱 5.10e7 J に対し加熱器が入れた熱 5.17e7 J）。壁の熱容量は C ΔT = 1.403e7 J で、ポートの熱流の積分 1.405e7 J と 0.1 % 以内で一致した。運転を真似る前に入力気象、温度単位、初期条件を記録する。

## Sources

[1] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/README.md — Buildings
[18] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/Buildings/package.mo — Buildings package
