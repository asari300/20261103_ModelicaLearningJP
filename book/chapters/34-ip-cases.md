# 国内外の知財と公開事例

## 学習目標・前提・時間

目標：公開、採用、実施許諾、特許権を区別する。 前提：Modelica の基本式と単位。目安：45分。

## 対象と位置づけ

Modelica Association は Japanese Modelica Conference 2018 の案内を公開し、Toyota の Yutaka Hirano をプログラム委員長として記載する。[17] これは日本でのコミュニティ活動の事実であり特定製品への採用の証拠ではない。CN113591280A は Modelica の計算方法に関する公開公報のミラーであるが、今回官庁の一次公報は未取得。[16]

## 構成と境界

```mermaid
flowchart LR
  論文や会議 --> 公開情報
  公報 --> 請求項
  許諾 --> 実施条件
```

矢印は情報・エネルギーまたは作業の関係を示す。接続変数の符号と実装依存は別途確認する。

## 原理と単位

特許の公開番号は単位を持たない識別子であり、公開日・出願人・法的状態・国を別々に記録する。権利範囲を公開番号から数値化しない。

## 手順と期待結果

特許庁または対象国官庁の原公報で公開番号、原文、公開日、出願人、請求項、経過情報を照合する。モデルの利用と特許実施は法務に確認する。

期待結果は境界条件と版を記した再現可能な記録であり、この章の説明だけでは実行成功の証拠にならない。

## エラーと切り分け

Google Patents の表示は官庁一次資料ではない。抄録だけでは権利範囲や有効性を確定できない。

## 演習とヒント

会議の講演者と商用製品への採用事実を同一視できるか。

ヒント：上の境界と式に戻り、何が既知でどの単位かを書き出す。演習一覧は [こちら](../exercises/34-ip-cases.md)。

## 解答・評価基準

できない。採用事例は利用主体自身の公開資料で対象製品、用途、年月を確認する。

## 制約と確認日

日本国内の特許公開番号の一次資料は未確認。研究事例を量産製品採用と混同しない。番号を創作せず、官庁確認を残す。 情報確認日：2026-11-05 UTC。

## 国内外の一次資料に基づく利用事例

| 主体・年 | 名称と用途 | Modelica/FMI の根拠 |
|---|---|---|
| EXEDY、2016 | アークばね型ねじりダンパの振動予測 | Yamakaji の会議論文は Modelica による離散化、物理試験との比較、Modelon FMI Add-in for Excel を記す。[32] |
| Toyota IT Center、2016 | ADAS 仮想試作 | 学会論文集は Modelica と Unity を OpenMETA 経由で連成する発表を掲載する。[30] 量産製品への採用を意味しない。 |
| Hitachi / Mitsubishi Hitachi Power Systems、2016 | 熱変形解析 | 学会論文集の題名・著者所属による報告。[30] 実機導入や商用化は未確認。 |
| DLR ほか、2025 | VDCWorkbench | 車両運動・エネルギー管理の制御開発／検証向け Modelica ライブラリの会議論文。[31] |
| 米国 DOE、確認済公式資料 | Spawn | 建物モデルと EnergyPlus に関わる公的プロジェクト。[15] この行の開始年は未確認。 |

出願公開番号 CN113591280A は補助的な Google Patents ミラーで確認した識別子であり、官庁原公報・権利状態・適用範囲は未確認。[16] 出願公開、成立、存続、対象国、ライセンス許諾はそれぞれ別の事実である。ソースコードが公開されても特許の自由実施権を推定できない。日本の番号・権利状態は未確認のため作らない。

## Sources

[16] https://patents.google.com/patent/CN113591280A/en — CN113591280A patent mirror
[17] https://modelica.org/events/modelica2018japan — Japanese Modelica Conference

[15] https://www.energy.gov/cmei/buildings/articles/spawn-energyplus-spawn — Spawn DOE

[30] https://ep.liu.se/en/conference-issue.aspx?issue=124&series=ecp — 2016 Japanese Modelica Conference proceedings

[31] https://elib.dlr.de/222189/ — DLR VDCWorkbench 2025 paper

[32] https://ep.liu.se/en/conference-article.aspx?series=ecp&issue=124&Article_No=1 — Yamakaji 2016 paper
