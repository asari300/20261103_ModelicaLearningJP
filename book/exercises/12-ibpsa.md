# 演習12 IBPSA：共通の核と、派生ライブラリでの読み方

本章の確認日は 2026-12-02。配布元のファイルは取得して要約を経由して読んだ（要旨のみ）。IBPSA は `PlugFlowPipe` の例 1 つだけ手元で実行した（CI の `ibpsa-aixlib` ジョブが同じ検査を回す）。派生ライブラリの `PlugFlowPipe` は実行していない。数の答えは 11 章と同じ `python3 src/Python/figures/fig_pipe_heat_transport.py` の出力の値である。

## 問題1 共通の核

IBPSA の README が IBPSA の使われ方について述べていることを 2 点挙げよ。中核として使う 4 つのライブラリの名前と、開発元の組織を書け。そのうえで、「Buildings を使う利用者は IBPSA も必ずロードする」とは、README の記述だけでは言えない理由を述べよ。

## 問題2 名前の付け替え

次の 3 行は `PlugFlowPipe` を持つ 3 つのライブラリの `within` の行である。

```text
within IBPSA.Fluid.FixedResistances;
within Buildings.Fluid.FixedResistances;
within AixLib.Fluid.FixedResistances;
```

付け替わっている部分と、同じままの部分を述べよ。Buildings の `extends` の行は IBPSA の `extends IBPSA.Fluid.FixedResistances.BaseClasses.PlugFlowPipe(` からどう変わるか。AixLib のファイルの末尾の `__Dymola_LockedEditing="Model from IBPSA"` は何を示すと読めるか。Buildings v12.1.0 のファイルに同じ行が無いことから、何が言えるか。

## 問題3 熱流の検査

09 章の運転点 14.62 kg/s、dT = 10 K の水で、cp = 4184 と cp = 4200 の熱流を求めよ。2 つの値の相対差は何 % か。許容差 1 % と 0.1 % の検査のうち、この違いを検出できるのはどちらか。

## 問題4 波形の検査

入口を階段に変えた配管の出口の上昇の割合は、t = tau で、完全混合 1 個が 0.632、5 個が 0.560 である。2 つの割合の差を求め、dT = 10 K の階段では何 K に当たるかを求めよ。許容差を割合で 0.05 と 0.1 にした検査のうち、この違いを検出できるのはどちらか。

## 問題5 uses の読み方

本章の表（確認日 2026-12-02）で、AixLib の main の `uses` は SDF 0.4.4、Modelica_DeviceDrivers 2.1.1、Modelica 4.0.0 である。AixLib を使うとき、環境にそろえる MSL の版は何か。`uses` に IBPSA が無いことから、宣言として何が言えるか。それは「IBPSA をロードしなくても必ず翻訳できる」という保証になるか。

## 問題6 誤りの指摘

次の文の誤りを指摘せよ。「IBPSA の `package.mo` の `version` は 4.0.0、IDEAS の `package.mo` の `version` も 4.0.0 なので、IDEAS は IBPSA の 4.0.0 を取り込んだ版である」

## ヒント

- README は使われ方と中核のライブラリを述べる。コードの経路と実行時の依存は別の話。
- `within` は、そのファイルがどのパッケージの中にあるかを宣言する。
- `Q = m_dot*cp*dT`。相対差は 2 つの差を基準の値で割る。許容差は検出したい違いより小さくする。
- 完全混合の応答は `1 - exp(-x)*sum(x^k/k!)`、`x = n*t/tau`。
- 表の `uses` の行を、ライブラリ名つきで読む。宣言と実行結果は別。
- 版の番号はライブラリごとの体系。

## 解答例

1. README は、IBPSA が通常は利用者が直接使うものではなく他のライブラリの開発者が取り込むものだと述べ、中核として使うライブラリを挙げる。AixLib（RWTH Aachen）、Buildings（LBNL）、BuildingSystems（UdK Berlin）、IDEAS（KU Leuven）。README が述べるのは取り込みの関係で、実行時のロードではない。実行時のロードは取得版の `uses` で決まる。表の範囲ではどの派生の `uses` にも IBPSA が無い。
2. 付け替わるのは先頭のパッケージ名（`IBPSA` → `Buildings`、`AixLib`）で、`Fluid.FixedResistances` は同じ。Buildings の `extends` は `extends Buildings.Fluid.FixedResistances.BaseClasses.PlugFlowPipe(` になる。AixLib の行は、このモデルが IBPSA 由来で、AixLib の側で編集をロックしていると読める。Buildings v12.1.0 のファイルに同じ行が無いのは、取り込みの印の付け方が派生ごとに違うということで、取り込んでいないという意味ではない（同じ `PlugFlowPipe` が `Buildings` の名前で存在する）。
3. cp = 4184 で 612 kW、cp = 4200 で 614 kW。相対差は 0.38 %。許容差 0.1 % の検査なら検出でき、1 % の検査は見逃す。
4. t = tau の値で比べると、差は 0.632 − 0.560 = 0.072。dT = 10 K の階段では約 0.7 K。許容差 0.05 なら検出でき、0.1 では見逃す。
5. 宣言の MSL は 4.0.0（11 章のとおり、OpenModelica 1.27.2 は 4.1.0 を代わりに読むので、読み込まれた版は翻訳ログで確かめる）。宣言としては AixLib のクラスの依存に IBPSA を足す必要が無い。ただし `uses` は宣言で、実際に翻訳が通ることの保証ではない。AixLib の `PlugFlowPipe` は実行していない（未実行。13 章が実行したのは別の例）。
6. 版の番号はライブラリごとの別の体系で、同じ 4.0.0 でも対応の根拠にならない。対応は取り込んだ時点の commit やタグを示す記述で確かめるもので、読んだ範囲に無い【未確認】。

評価基準: 1 は「取り込み」と「実行時のロード」を分けていること。2 は付け替わる部分を指摘し、「印が無い = 取り込まない」と読んでいないこと。3・4 は式を書き、値が上と合っていること（3 は 0.38 %、4 は 0.072）。5 は宣言と保証を分けていること。6 は番号の体系の違いと【未確認】を述べていること。

## 発展問題

本章は IBPSA から派生への取り込みの手順（スクリプトか手作業か、頻度）を【未確認】にした。この手順を調べるために、どのファイルや文書を取得し、何を比べるか。取得先と比べる行を 3 つ書き、そこから言える範囲と言えない範囲を述べよ。

### ヒント

履歴（commit、issue、タグ）、同じクラスの複数の場所のファイル、`uses` の宣言を使う。要約を経由して読むと、取りこぼしが起きる。

### 解答と評価基準

例: (a) IBPSA の `PlugFlowPipe.mo` と派生の同名のファイルを全文取得し、`within` と `extends` 以外の行の差を比べる。(b) 派生の commit の履歴から、IBPSA の issue や commit を参照する記録を探す。(c) IBPSA の wiki の開発者向けの文書から、派生への反映を述べた箇所を探す。言えるのは、ファイルの差と履歴に残った記録まで。手順そのもの（自動か手作業か）は、記録が無ければ言えない。取得先 3 つと、言える範囲・言えない範囲の 2 点を述べていれば合格。

[本文に戻る](../chapters/12-ibpsa.md)
