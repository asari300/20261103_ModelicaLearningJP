# IBPSA：共通基盤と依存

## 学習目標・前提・時間

目標：共有ソースとライブラリロード依存を分離して説明する。 前提：Modelica の基本式と単位。目安：45分。

## 対象と位置づけ

IBPSA は建物・地域エネルギーの共通モデルで、Buildings・AixLib 等に開発者が統合する共通基盤と公式に説明される。[2] これは全利用者が必ず独立 IBPSA をロードするという意味ではない。

## 構成と境界

```mermaid
flowchart LR
  IBPSA共通コード --> Buildings
  IBPSA共通コード --> AixLib
  Buildings --> 利用者モデル
```

矢印は情報・エネルギーまたは作業の関係を示す。接続変数の符号と実装依存は別途確認する。

## 原理と単位

熱流 Q = m_dot cp ΔT。m_dot [kg/s]、cp [J/(kg K)]、ΔT [K]、Q [W]。流向の符号と媒体の cp を明示する。

## 手順と期待結果

各固定版の package.mo を開いて uses を調べる。取得した開発版では IBPSA は Modelica 4.1.0 を宣言する。[20] 比較は [互換表](../../catalog/compatibility.md) に記載。

期待結果は境界条件と版を記した再現可能な記録であり、この章の説明だけでは実行成功の証拠にならない。

## エラーと切り分け

モデル名が見つからない場合、コード共有の系譜図ではなくロード済み名前空間と実際の uses 宣言を点検する。

## 演習とヒント

共有基盤の利用と別パッケージへのロード依存の証拠をそれぞれ挙げる。

ヒント：上の境界と式に戻り、何が既知でどの単位かを書き出す。演習一覧は [こちら](../exercises/12-ibpsa.md)。

## 解答・評価基準

前者は公式README、後者は対象版の package.mo とその例の import を調べる。共有だけで別途ロードを結論しない。

## 制約と確認日

各リリースの全クラスへの推移的依存は未検証。 情報確認日：2026-11-05 UTC。

## 依存を証拠で切り分ける

IBPSA のコードが別プロジェクトへ取り込まれる開発上の経路と、特定モデルの実行時にロードするパッケージの一覧は異なる。[2] 開発者なら同期元と同期先を比較し、利用者なら対象版の `uses` とクラス内参照を調べる。図の IBPSA→Buildings は前者を表す。この矢印は、下流のコピーを変更しても上流に自動反映されることは意味しない。

## Sources

[2] https://raw.githubusercontent.com/ibpsa/modelica-ibpsa/master/README.md — IBPSA
[20] https://raw.githubusercontent.com/ibpsa/modelica-ibpsa/master/IBPSA/package.mo — IBPSA package
