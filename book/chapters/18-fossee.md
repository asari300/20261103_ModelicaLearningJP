# 18 FOSSEE：OpenModelica の公開資料と、この教材との併用

## 学習目標・前提・時間

- FOSSEE の活動と、ライブラリの OMChemSim を、配布元の記述で区別できる。
- 公開資料の数を確認日つきの値として引き、数え方を言える。
- 題の語から近い章を選び、「題が近い」と「内容が同じ」を書き分ける。

前提は [17](17-other-domains.md) の OMChemSim の位置と [02](02-environment.md)。時間は 45 分。次は [19](19-ide-history.md)。

## 原理: FOSSEE の活動と、OMChemSim という製品

fossee.in は FOSSEE を、教育と研究での自由なソフトウェア（FLOSS）の利用を進める事業で、インドの教育省の ICT による教育の国家ミッションの一部と書く [300]。OpenModelica の頁の目標は商用のライセンスに頼らず使えるようにすることである [301]。

OpenModelica の活動は 3 つ読み取れる。Textbook Companion は標準の教科書の解答例を OpenModelica に移し、書籍の本文は配布しない [35][36]。Spoken Tutorial は約 10 分の画面録画による自習の教材である [302]。Flowsheeting は既存のフローシートを OpenModelica で組み直す活動である [304]。

OMChemSim は活動ではなくライブラリで、README は FOSSEE の研究グループが開発・維持すると書く [7]。条件も別に読む。

## 式の導出と単位の確認: 混合器の収支

最初の確認は単位操作 1 つの収支である。この教材の検算は反応も蓄積も無い混合器で、FOSSEE の資料の値ではない。

1. 全質量: `m_out = m1 + m2`。単位は kg/s。
2. 成分 A: `m_out*w_out = m1*w1 + m2*w2`。w は質量分率（無次元）で、両辺は kg/s。
3. m1 = 1 kg/s（w1 = 0.2）、m2 = 3 kg/s（w2 = 0.4）なら、m_out = 4 kg/s、成分 A は 0.2 + 1.2 = 1.4 kg/s、w_out = 1.4/4 で 35%。

## 数値例: 公開されている数と、題の語から見た章

**例 1: 完了した書籍の数。** Completed Books の一覧は 68 冊（Sl No 1〜68）で、Year of Completion の列は 2017 年 18 冊、2018 年 11 冊、2019 年 27 冊、2020 年 11 冊、2021 年 1 冊（和は 68）。2019 年は 39.7% を占める。年は完了の年で、出版年ではない。Sl No 6 の頁は出版年を 2010、一覧は 2017 とする [306]。Resources の頁は Journal Publications 2 件、Conference Proceedings 5 件、Fellowship/Internship Report 14 件を挙げ [37]、Spoken Tutorial の検索は 14 本を返した（要旨のみ）[303]。数は更新で変わる。

**例 2: 題の語と章。** 題に語を含む冊を数える（大文字小文字を区別しない）。内容は読んでいない。

| 題の語 | 冊数 | 近い章 |
| --- | --- | --- |
| heat transfer | 9 | 08・10 |
| fluid | 11 | 09 |
| thermodynamics | 8 | 14・15 |
| chemical | 14 | 17 |
| control | 1 | 28 |

heat transfer と fluid の両方を含むのは 1 冊（Sl No 10）で、ほかの組に重なりは無い。上の 3 語の和 28 から引くと、重なり 1 冊、和集合 27 冊である。語の並びが違う題（Sl No 18 の Heat and Mass Transfer）は数えない。候補は Heat Transfer 10th Edition（Sl No 6、08・10 章）、Fluid Mechanics（Sl No 32、09 章）、Fundamentals Of Engineering Thermodynamics（Sl No 68、14・15 章）。

## 構成図

```mermaid
flowchart LR
  F["FOSSEE（IIT Bombay）"] --> A["Textbook Companion: 解答コード"]
  F --> B["Spoken Tutorial: 動画"]
  F --> C["Flowsheeting: 化学フローシート"]
  F --> D["OMChemSim: ライブラリ"]
  A --> E["題の語から 08・09・10・14・15・17・28 章へ"]
  B --> G["03・04 章の前提"]
  D --> H["License 頁: BSD 3-Clause"]
```

上の 3 つは活動、OMChemSim はライブラリで、条件の頁も別。矢印は章への読み方の候補で、内容の一致ではない。

## 実行

```bash
python3 src/Python/figures/fig_fossee_map.py
python3 scripts/build_figures.py --check
python3 -m unittest tests.test_ch18_fossee -v
```

1 本目は `data/fossee-map/` に CSV 3 本と SVG 2 枚を作る。2 本目はバイト比較、3 本目は本文の表との一致を見る。FOSSEE のコードの取得と実行は含めない。

## 期待結果と図の読み方

![Completed Books の完了年ごとの冊数。2017 が 18、2018 が 11、2019 が 27、2020 が 11、2021 が 1](../../data/fossee-map/completed_by_year.svg)

横軸は Year of Completion、縦軸は冊数。2019 年が最も多く、2021 年は 1 冊（Sl No 68）。`keyword_counts.svg` は例 2 の冊数である。

| 内容 | 区分 |
| --- | --- |
| 一覧の 68 冊、Resources の 3 つの数、各頁の記述 | 配布元のページを読んだだけ（本文を取得、2026-12-03） |
| Spoken Tutorial の 14 本 | 読んだだけ（要旨のみ） |
| 年ごとの数、題の語の数 | 実行した（手元、Python の計算） |
| 解答コード、フローシート | 未実行（取得もしていない） |
| OMChemSim の `Heater` の例 1 つ | 実行した（手元と、CI の `ibpsa-aixlib` ジョブ。run 48416949005、S117） |

## 配布元の表示の読み方

om.fossee.in の頁の下には CC BY-SA 4.0 の表示と、FOSSEE のロゴと関連の図の無許諾の利用を禁じる通知が、別に並ぶ [35][301]。一覧はリンク先に例題のコードだけがあり、書籍の部分は複製しないと書く [35]。OMChemSim の docs の License は BSD 3-Clause（Copyright 2020 FOSSEE）で、README には無い [305][7]。表示は別々で、1 つから他の配布物の条件は言えない。使うときはその配布物の表示を読む。法的な判断はしない。

Flowsheeting の頁が案内する OpenModelica は v1.14.1、ライブラリは Simulator-v1.0.zip である [304]。この教材の 1.27.2 とは版が違い、案内どおりに動くかは確かめるまで書かない。

## よくある誤りと切り分け

- 症状: 完了年を出版年と書く。原因: 列名の読み違い。確認: [306] の出版年と比べる。
- 症状: 題の語が同じなので、同じ内容と書く。原因: 題しか読んでいない。確認: 該当の頁の例題（未実施）。
- 症状: README に無いので、ライセンスは無いと書く。原因: 頁を 1 つしか読んでいない。確認: [305]。

## 演習

[演習 18](../exercises/18-fossee.md) の 6 問と発展 1 問。

図解は [ch18-fossee-resource-map.html](../figures/explainers/ch18-fossee-resource-map.html)、ノートは `src/marimo/ch18_fossee_resource_map.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- 活動と OMChemSim は別の対象で、表示も別に読む。
- 数は確認日つきの値で、完了年は出版年ではない。題の語の一致は内容の一致ではない。
- FOSSEE の資料は取得も実行もしていない。OMChemSim の 1 例だけ実行した（S117）。

次は [19](19-ide-history.md) で、Modelica とその周りの版の年表を読む。

## 制約と出典

- 確認日: 2026-12-03（JST。UTC では 2026-12-02）。[303] 以外は頁を取得して読んだ。[303] は要約経由（要旨のみ。通常の取得は 403）。
- 【未確認】: Spoken Tutorial の全題と動画の中身、解答コードの中身・版・個別のライセンス、docs の Requirements & Installation の本文（取得した HTML は見出しだけ）、完了年の公式な定義。
- [7] https://raw.githubusercontent.com/FOSSEE/OMChemSim/master/README.md
- [21] https://omchemsim.readthedocs.io/en/latest
- [35] https://om.fossee.in/textbook-companion/completed-books
- [36] https://om.fossee.in/textbook-companion-project
- [37] https://om.fossee.in/resources
- [300] https://fossee.in/
- [301] https://om.fossee.in/
- [302] https://om.fossee.in/spoken-tutorial
- [303] https://spoken-tutorial.org/tutorial-search/?search_foss=OpenModelica&search_language=English
- [304] https://om.fossee.in/chemical/flowsheeting-project
- [305] https://omchemsim.readthedocs.io/en/latest/license.html
- [306] https://om.fossee.in/textbook-companion/textbook-run/5

[//]: # (chapter-type: v2)
