# yomiyasu の推敲記録

日本語の文章を yomiyasu（`~/.agents/skills/yomiyasu`、3.4.1）で推敲したときの、直した箇所のビフォー/アフターを残す場所。

## 置き方

- ファイル名は `<日付>-SNNN-<持ち分>.md`。1 人のワーカー（または 1 回の作業）につき 1 ファイル。
- 直した箇所ごとに、場所（ファイルと行）、ビフォー、アフター、理由を書く。直さずに残したものと、その理由も書く。
- 意味・数値・見出し・コード・リンクを変えない。判断に迷うものは直さず、書き手への確認としてセッションの解説書の「次回」に残す。
- 検査の作業ディレクトリ `.yomiyasu/` はコミットしない（自分の `.gitignore` で除外済み）。

## 一覧

### 2026-11-19 S030（[セッション文書](../sessions/S030-yomiyasu-book/解説書.md)）

| 記録 | 持ち分 | 直した数 |
| --- | --- | --- |
| [S030-A](2026-11-19-S030-A.md) | `book/chapters/01`〜`09` | 7 件（5 ファイル） |
| [S030-B](2026-11-19-S030-B.md) | `book/chapters/10`〜`18` | 3 件（3 ファイル） |
| [S030-C](2026-11-19-S030-C.md) | `book/chapters/19`〜`27` | 3 ファイル（20・21・25 章、各 1 行） |
| [S030-D](2026-11-19-S030-D.md) | `book/chapters/28`〜`36` | 3 ファイル（32・35・36 章、各 1 行。32 章は 4 件） |
| [S030-E](2026-11-19-S030-E.md) | `book/exercises/01`〜`32` | 7 件（7 ファイル） |
| [S030-F](2026-11-19-S030-F.md) | README・CONTRIBUTING・HANDOFF・`book/index.md`・用語集・参考文献 | 5 件 |
| [S030-G](2026-11-19-S030-G.md) | `book/exercises/33`〜`36` | 10 件（2 ファイル） |

統合役は全部の差分を読み直し、戻した直しは無い（07 章 4 行目、21 章 4 行目、HANDOFF 19・39 行目を含め、意味は変わっていないと判断した）。統合役が足した事実の直しとコードブロックの前後の空行は推敲ではないので、ここには含めず [作業記録](../../log/work/2026-11-19-s030-yomiyasu-book.md) に書いた。

### 2026-11-19 S039（[セッション文書](../sessions/S039-yomiyasu-docs/解説書.md)）

| 記録 | 持ち分 | 直した数 |
| --- | --- | --- |
| [S039](2026-11-19-S039.md) | ADR 5 本、`doc/setup/`、STATUS・REQUIREMENTS、FILES.md | 4 件（4 ファイル、各 1 行） |

### 2026-12-02 S055（[セッション文書](../sessions/S055-book-p3-ch14/解説書.md)）

| 記録 | 持ち分 | 直した数 |
| --- | --- | --- |
| [S055-ch14](2026-12-02-S055-ch14.md) | `book/chapters/14-clara.md`、`book/exercises/14-clara.md` | 9 件（2 ファイル。読点を外した） |
| [S056-ch15](2026-12-02-S056-ch15.md) | `book/chapters/15-vclib.md`、`book/exercises/15-vclib.md` | 11 件（2 ファイル。読点を外した） |
| [S057-ch28](2026-12-02-S057-ch28.md) | `book/chapters/28-controls.md`、`book/exercises/28-controls.md` | 5 件（2 ファイル。読点を外した 4 件と、根拠の無い 1 句） |
| [S058-ch33](2026-12-02-S058-ch33.md) | `book/chapters/33-validation.md`、`book/exercises/33-validation.md` | 6 件（章だけ。読点を外した） |
| [S059-ch05](2026-12-02-S059-ch05.md) | `book/chapters/05-numerics.md`、`book/exercises/05.md` | 12 件（章だけ。読点を外した 11 件と、太字の記号の外側のスペース 1 件） |
| [S061-ch36](2026-12-02-S061-ch36.md) | `book/chapters/36-integrated-hvac.md`、`book/exercises/36-integrated-hvac.md` | 5 件（章だけ。読点を外した） |
| [S062-ch08](2026-12-02-S062-ch08.md) | `book/chapters/08-basic-models.md`、`book/exercises/08.md` | 12 件（章だけ。読点を外した） |
| [S063-ch01](2026-12-02-S063-ch01.md) | `book/chapters/01-learning-path.md`、`book/exercises/01.md` | 8 件（2 ファイル。読点を外した） |
| [S064-ch32](2026-12-02-S064-ch32.md) | `book/chapters/32-integration.md`、`book/exercises/32-integration.md` | 3 件（章 2、演習 1。読点を外した） |
| [S065-ch29](2026-12-02-S065-ch29.md) | `book/chapters/29-modbus.md`、`book/exercises/29-modbus.md` | 9 件（2 ファイル。読点を外した 8 件と、主述が合わない 1 文の組み替え 1 件） |
| [S066-ch11](2026-12-02-S066-ch11.md) | `book/chapters/11-buildings.md`、`book/exercises/11-buildings.md` | 19 か所（2 ファイル。読点を外した 17、「熱量」の言い換え 2） |
| [S068-ch30](2026-12-02-S068-ch30.md) | `book/chapters/30-bacnet.md`、`book/exercises/30-bacnet.md` | 5 件（章。読点を外した 4 件と、言い換え 1 件） |
| [S069-ch12](2026-12-02-S069-ch12.md) | `book/chapters/12-ibpsa.md`、`book/exercises/12-ibpsa.md` | 40 件（2 ファイル。読点を外した 38 件と、README の要約の引用符を外した 2 件） |
| [S071-ch31](2026-12-02-S071-ch31.md) | `book/chapters/31-knx.md`、`book/exercises/31-knx.md` | 5 件（章。読点を外した 4 件と、太字の記号の前後の空白 1 件） |
| [S072-ch13](2026-12-02-S072-ch13.md) | `book/chapters/13-aixlib.md`、`book/exercises/13-aixlib.md` | 12 件（2 ファイル。読点を外した 11 件と、図の説明の言い換え 1 件） |
| [S073-ch16](2026-12-02-S073-ch16.md) | `book/chapters/16-library-comparison.md`、`book/exercises/16-library-comparison.md` | 6 件（章 2、演習 4。読点を外した 6 件） |
| [S075-ch25](2026-12-02-S075-ch25.md) | `book/chapters/25-cosimulation.md`、`book/exercises/25-cosimulation.md` | 1 件（演習。読点を外した 1 件） |
| [S076-ch17](2026-12-02-S076-ch17.md) | `book/chapters/17-other-domains.md`、`book/exercises/17-other-domains.md` | 4 件（章。読点を外した 4 件） |
| [S074-ch21](2026-12-02-S074-ch21.md) | `book/chapters/21-fmu-export.md`、`book/exercises/21-fmu-export.md` | 3 件（章 2 件、演習 1 件。読点を外した 3 件） |
| [S078-ch20](2026-12-02-S078-ch20.md) | `book/chapters/20-fmi.md`、`book/exercises/20-fmi.md` | 6 件（章 4、演習 2。読点を外した 6 件） |
| [S077-ch22](2026-12-02-S077-ch22.md) | `book/chapters/22-python-fmu.md`、`book/exercises/22-python-fmu.md` | 10 件（章 6、演習 4。読点を外した 10 件） |
| [S079-ch03](2026-12-02-S079-ch03.md) | `book/chapters/03-language.md`、`book/exercises/03.md` | 3 件（章。読点を外した 3 件） |
| [S081-ch06](2026-12-02-S081-ch06.md) | `book/chapters/06-design.md`、`book/exercises/06.md` | 1 件（演習。読点を外した 1 件） |
| [S080-ch04](2026-12-02-S080-ch04.md) | `book/chapters/04-acausal.md`、`book/exercises/04.md` | 5 件（章。読点を外した 3 件と、文末の繰り返しをほどいた 2 件） |
| [S082-ch07](2026-12-02-S082-ch07.md) | `book/chapters/07-msl.md`、`book/exercises/07.md` | 7 件（章 5、演習 2。読点を外した 7 件） |
| [S083-ch02](2026-12-02-S083-ch02.md) | `book/chapters/02-environment.md`、`book/exercises/02.md` | 5 件（章 3、演習 2。文末の繰り返し 2 と読点 3） |
| [S085-ch23](2026-12-02-S085-ch23.md) | `book/chapters/23-rust.md`、`book/exercises/23-rust.md` | 6 件（演習 2、章 2、ノート 1、図解 1。読点を外した 1 件と、drop の訳語をそろえた 5 件） |
| [S084-ch26](2026-12-02-S084-ch26.md) | `book/chapters/26-openfoam.md`、`book/exercises/26-openfoam.md` | 6 件（章 2、演習 4。読点を外した 6 件） |
| [S087-ch24](2026-12-02-S087-ch24.md) | `book/chapters/24-ssp.md`、`book/exercises/24-ssp.md` | 18 件（章 5、演習 3、図解・ノート・Excalidraw 8、読点 2。「入り口」を「エントリ」にそろえた 16 件と読点を外した 2 件） |
| [S088-ch27](2026-12-03-S088-ch27.md) | `book/chapters/27-rumoca.md`、`book/exercises/27-rumoca.md` | 3 件（章 2、演習 1。読点を外した 2 件と、数え方の表記をそろえた 1 件） |
| [S089-ch35](2026-12-03-S089-ch35.md) | `book/chapters/35-fmu-distribution.md`、`book/exercises/35-fmu-distribution.md` | 5 件（章 3、演習 2。読点を外した 5 件） |
| [S091-ch18](2026-12-03-S091-ch18.md) | `book/chapters/18-fossee.md`、`book/exercises/18-fossee.md` | 14 件（章 13、演習 1。読点を外した 14 件） |
| [S090-ch19](2026-12-03-S090-ch19.md) | `book/chapters/19-ide-history.md`、`book/exercises/19-ide-history.md` | 6 件（章 5、演習 1。読点を外した 5 件と、カタカナ語を言い換えた 1 件） |
| [S092-ch34](2026-12-03-S092-ch34.md) | `book/chapters/34-ip-cases.md`、`book/exercises/34-ip-cases.md` | 8 件（章 6、演習 2。読点を外した 8 件） |
| [S143-chapters-unknowns](2026-12-17-S143-chapters-unknowns.md) | `book/chapters/21-fmu-export.md`、`27-rumoca.md`、`32-integration.md`（演習 21・27 は解答を合わせた） | 新しい文 6 件（lint 候補 1 件を直した）と、字数のための短縮 20 か所 |
| [S147-solver-deep-dive-audit](2026-12-17-S147-solver-deep-dive-audit.md) | `book/deep-dive/solvers/` の 20 ページと入口 | 字数のための短縮 16 組（7 ページを 4000 字以下に）、用語の統一 6 語（意味は同じ） |
| [S149-optimization-deep-dive-audit](2026-12-17-S149-optimization-deep-dive-audit.md) | `book/deep-dive/optimization/` の入口と 27 ページ、`book/glossary.md` | L1-4 の字数のための短縮 12 組（4141→3998）、用語の統一 2 語（意味は同じ）、語句の補い 2 件 |
| [S158-owner-decisions](2026-12-17-S158-owner-decisions.md) | `book/deep-dive/optimization/l2-5-bayes.md`、`book/deep-dive/solvers/` の 2 ページ、27 章の図解 | 字数のための短縮 8 組、図解の言い回し 4 か所（スキルは呼んでいない。手作業の記録） |
| [S156-solver-deep-dive-missing-a](2026-12-17-S156-solver-deep-dive-missing-a.md) | `book/deep-dive/solvers/` の新規 5 ページ | 言い回し 2 件と、事実の訂正 4 件（yomiyasu のスキルは起動していない） |
| [S159-solver-deep-dive-missing-b](2026-12-17-S159-solver-deep-dive-missing-b.md) | `book/deep-dive/solvers/` の新規 5 ページ（L1-11・L2-11・L2-12・L3-11・L3-12） | 読点を外した 30 か所と、用語の事実の訂正 3 件（スキルは起動し、lint のみ。原文との差分の検査は未実行） |
| [S161-fix-terms-after-merge](2026-12-17-S161-fix-terms-after-merge.md) | `book/deep-dive/solvers/` の 3 ページ | 表記の統一 3 か所（スキルは呼んでいない） |
| [S162-notebook-appendix](2026-12-17-S162-notebook-appendix.md) | `book/appendix/notebooks/` の 4 ページ | 読点を外した 27 か所（lint のみ。diff の検査は未実行） |
| [S157-optimization-extra-a](2026-12-17-S157-optimization-extra-a.md) | `book/deep-dive/optimization/` の新しい 6 ページ（L2-9・L1-12・L1-13・L3-9・L2-10・L2-11） | 短い主題のあとの読点 27 か所を外した（意味・数字は同じ） |
| [S160-optimization-extra-b](2026-12-17-S160-optimization-extra-b.md) | `book/deep-dive/optimization/` の新しい 6 ページ（L2-12・L2-13・L1-14・L1-15・L3-10・L3-11） | 短い主題のあとの読点 39 か所を外し、抽象比喩 1 か所を直した（意味・数字は同じ） |
| [S165-optimization-new-pages-audit](2026-12-17-S165-optimization-new-pages-audit.md) | この監査が足した・書き換えた文（`book/deep-dive/optimization/` の 15 ページと用語集） | この監査が書いた文の短い主題のあとの読点 6 か所を外した（意味・数字は同じ） |
| [S168-notebook-appendix-audit](2026-12-17-S168-notebook-appendix-audit.md) | この監査が足した・書き換えた文（`book/appendix/notebooks/` の 4 ページ） | lint の info 9 件はすべて残した（読点は条件の区切り。差し替え 0 件） |
| [S172-resolve-unknowns-outside-chapters](2026-12-23-S172-resolve-unknowns-outside-chapters.md) | この作業が足した・書き換えた文（`book/deep-dive/` の 13 ページと付録 A・入口の 2 ページ） | lint は error 0・warn 3（「版」）で、差し替え 0 件 |
| [S173-solver-exercises](2026-12-23-S173-solver-exercises.md) | `book/deep-dive/solvers/exercises/` の 2 ファイル（確かめる問い 60 問） | 短い主題のあとの読点 26 か所を外した（意味・数字は同じ。スキルの run と verify を実行） |
| [S174-optimization-exercises](2026-12-23-S174-optimization-exercises.md) | `book/deep-dive/optimization/exercises/` の 2 ファイル（確かめる問い 70 問） | 短い主題のあとの読点 26 か所を外した（意味・数字は同じ。スキルの run と verify を実行） |
| [S175-solver-exercises-audit](2026-12-23-S175-solver-exercises-audit.md) | S175 で直した問いと解答の文、`book/deep-dive/README.md` の 1 項目 | 読点 1 か所と連用形の名詞 1 か所を直した（意味・数字は同じ。run を実行、verify は記録なしの指定で未実行） |
| [S176-solver-exercises-l3](2026-12-23-S176-solver-exercises-l3.md) | `book/deep-dive/solvers/exercises/l3.md`（確かめる問い 31 問）と、S176 で足した文 | 直訳語「版」6 か所、読点 2 か所、同じ文末の連続 2 か所を直した（意味・数字は同じ。run を実行、意味が変わる恐れ 0 件。verify は記録なしの指定で未実行） |
| [S178-open-causes](2026-12-23-S178-open-causes.md) | S178 で足した・直した文（ソルバー・最適化のページ 10 本とノート 3 本） | 読点 3 か所を外した（意味・数字は同じ。lint を実行。run の全工程は未実行） |
| [S180-optimization-exercises-l3](2026-12-23-S180-optimization-exercises-l3.md) | `book/deep-dive/optimization/exercises/l3.md`（確かめる問い 32 問） | 直訳語「版」12 か所と読点 2 か所を直した（意味・数字は同じ。run を実行、意味が変わる恐れ 3 件は自分で書いたかぎ括弧の中で意味は同じ。verify は記録なしの指定で未実行） |
| [S179-solver-l3-exercises-audit](2026-12-23-S179-solver-l3-exercises-audit.md) | S179 で直した `book/deep-dive/solvers/exercises/l3.md` の文（17 か所） | 意味・数字・条件の修正だけで、言い回しは直さなかった（run を実行、意味が変わる恐れ 18 件は意図した修正。verify は記録なしの指定で未実行） |
| [S182-optimization-l3-exercises-audit](2026-12-23-S182-optimization-l3-exercises-audit.md) | S182 で直した `book/deep-dive/optimization/exercises/l3.md` の文（追加した 13 か所） | 短い主題のあとの読点 4 か所を外した（意味・数字は同じ。run を実行、verify を実行。「版」を「バージョン」に替える提案は採らず、監査で「版」に戻した） |
| [S181-optimization-exercises-audit](2026-12-23-S181-optimization-exercises-audit.md) | S181 で直した `book/deep-dive/optimization/exercises/{l1,l2}.md` の文（22 か所） | 意味・数字・条件の修正だけで、言い回しは直さなかった（run を実行、意味が変わる恐れは意図した修正。verify は記録なしの指定で未実行） |
| [S183-notebook-prose-guard](2026-12-23-S183-notebook-prose-guard.md) | `doc/audit/2026-12-23-notebook-prose.md`（ノートの文の監査報告） | 短い主題のあとの読点 11 か所と、実行の指定の書き方 1 文を直した（意味・数字は同じ。run を実行し verify も合った。直訳語「版」1 か所は指定により直さず） |
| [S184-page-fixes-round2](2026-12-23-S184-page-fixes-round2.md) | `book/deep-dive/optimization/` の 7 ページに足した 9 か所の文 | 短い主題のあとの読点 2 か所と、条件を示す文の前の指示語 1 か所を直した（意味・数字は同じ。run を 2 回実行し verify も合った。「版」を「バージョン」に替える提案は採っていない） |
| [S187-chapter-exercises-audit-b](2026-12-23-S187-chapter-exercises-audit-b.md) | `book/exercises/` の 13〜24 章の演習に足した 11 か所の文 | 短い主題のあとの読点 1 か所を直した（意味・数字は監査の指摘のとおり。run を 1 回実行し verify も合った。「版」を「バージョン」に替える提案は採っていない） |
| [S186-chapter-exercises-a](2026-12-23-S186-chapter-exercises-a.md) | S186 で直した `book/exercises/` の 01〜12 章の演習の文 | 言い回しを直したのは 4 か所（述語の補い、主語と述語の距離など）。意味・数字は同じ。run を 1 回実行、verify は記録なしの指定で未実行。「版」を「バージョン」に替える提案は採っていない |
| [S188-chapter-exercises-audit-c](2026-12-23-S188-chapter-exercises-audit-c.md) | `book/exercises/` の 25〜36 章の演習に足した 9 か所の文 | 短い主題のあとの読点 3 か所を外した（意味・数字は同じ。run を実行し verify も合った。「版」を「バージョン」に替える提案は採っていない） |
| [S189-chapter-body-fixes](2026-12-23-S189-chapter-body-fixes.md) | `book/chapters/` の 08・09・16・20・23・31・33 章で S189 に直した 8 か所の文 | 09 章の「ですが」を 1 か所「で」にした（意味は同じ。run を 2 回実行し verify も合った。「版」を「バージョン」に替える提案は採っていない） |
| [S190-chapter-not-run-ledger](2026-12-23-S190-chapter-not-run-ledger.md) | `book/chapters/` の 03・04・06・22・29・32 章で S190 に直した実行の区分の文 | 言い回しは直さなかった（lint の候補は 0 件。意味・数字は S190 の事実の修正）。「版」を「バージョン」に替える提案は採っていない |
| [S191-simplehouse-run-time](2026-12-23-S191-simplehouse-run-time.md) | `book/chapters/16-library-comparison.md` の 43・49 行目（S191 で書き直した文） | 「他」を「ほか」にし、落ちた主語「この見積もりは」を戻した（意味・数字は同じ。run を実行し verify も合った。「版」を「バージョン」に替える提案は採っていない） |
| [S192-ci-run-numbers](2026-12-23-S192-ci-run-numbers.md) | `README.md` の 79・150 行目で S192 に足した・直した 2 文（48416949005 の 7 回目の試行、44457222808 の HTTP の状態） | 言い回しは直さなかった（足した事実の文。lint は元の文の読点 1 件のみで、元のまま残した）。「版」を「バージョン」に替える提案は採っていない |
| [S194-open-causes-round2](2026-12-23-S194-open-causes-round2.md) | `book/deep-dive/{optimization,solvers}` の 19 ページで S194 に書き直した文（46 文の切り分けの結果） | 文末の連続と読点の 4 か所だけ直した（意味・数字は実験の結果）。「版」を「バージョン」に替える提案は採っていない |
| [S195-open-causes-round2-audit](2026-12-23-S195-open-causes-round2-audit.md) | `book/deep-dive/{optimization,solvers}` の 9 ページで S195 に直した文（監査の結果の置き換え） | 言い回しは直さなかった（事実の置き換えだけ。run と verify は合った）。「版」を「バージョン」に替える提案は採っていない |
| [S196-omc-version-drift](2026-12-23-S196-omc-version-drift.md) | `doc/reports/2026-12-23-omc-1.28-drift.md`（報告書の本文） | 短い主題のあとの読点 4 か所を外し、確かめていない「乱数を使わない決定的な記録」の語を外した（意味・数字は同じ。「版」を「バージョン」に替える提案は採っていない） |
| [S197-chapter-bodies-audit-a](2026-12-23-S197-chapter-bodies-audit-a.md) | `doc/audit/2026-12-23-chapter-bodies-a.md`（監査報告の本文） | 短い主題のあとの読点 4 か所だけ外した（意味・数字は同じ。章の本文は事実の直しだけで、言い回しは直していない。「版」を「バージョン」に替える提案は採っていない） |
| [S198-chapter-bodies-audit-b](2026-12-23-S198-chapter-bodies-audit-b.md) | S198 が 13〜24 章で書き換えた 12 文 | 短い主題のあとの読点 1 か所だけ外した（読点のみ）。「版」を「バージョン」に替える提案は採っていない |
| [S199-chapter-bodies-c](2026-12-23-S199-chapter-bodies-c.md) | `book/chapters/` の 25・26・28・29・32・33・36 章で S199 に直した 23 か所の文（と写し） | 言い回しは直さなかった（lint の候補は 0 件。意味が変わる恐れ 16 件はすべて意図した事実の訂正と重複文の削除）。run と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S200-chapter-bodies-fix-audit](2026-12-24-S200-chapter-bodies-fix-audit.md) | 36・04・28 章で S200 に直した 4 文 | 短い主題のあとの読点 1 か所だけ外した（読点のみ）。意味が変わる恐れ 6 件はすべて意図した事実の訂正の数値。「版」を「バージョン」に替える提案は採っていない |
| [S203-solver-l2-bodies](2026-12-24-S203-solver-l2-bodies.md) | ソルバー L2 のページで S203 に直した文 | 短い主題のあとの読点 6 か所だけ外した（読点のみ）。「版」を「バージョン」に替える提案は採っていない |
| [S201-solver-l1-bodies-audit](2026-12-24-S201-solver-l1-bodies-audit.md) | 掘り下げ solvers L1（11 ページ）と用語集で S201 が直した文 | 言い回しは直さなかった（lint の候補は既存の読点と文末だけ。意味が変わる恐れ 20 件は意図した事実の訂正と重複文の削除）。「版」を「バージョン」に替える提案は採っていない |
| [S202-optimization-l1-bodies-audit](2026-12-24-S202-optimization-l1-bodies-audit.md) | `book/deep-dive/optimization/` の L1-1〜L1-14 で S202 に直した変更行 | 言い回しは直さなかった（直した行はすべて意図した事実の訂正・条件の追加・重複文の削除）。run 2 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S206-optimization-l3-bodies-audit](2026-12-24-S206-optimization-l3-bodies-audit.md) | `book/deep-dive/optimization/` の L3-1・2・3・5・9・15 で S206 に直した変更行 | 言い回しは直さなかった（直した行はすべて意図した事実の訂正・条件の追加・重複文の削除）。run 2 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S204-optimization-l2-bodies-audit](2026-12-24-S204-optimization-l2-bodies-audit.md) | `book/deep-dive/optimization/` の L2-1〜L2-13 で S204 に直した変更行 | 言い回しは直さなかった（直した行はすべて意図した事実の訂正・条件の追加・重複文の削除）。run 2 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S205-solver-l3-bodies-audit](2026-12-24-S205-solver-l3-bodies-audit.md) | `book/deep-dive/solvers/` の L3-1〜L3-12 と演習 L3 で S205 に直した変更行 | 言い回しは直さなかった（直した行はすべて意図した事実の訂正・条件の追加・古い未確認の更新・重複文の削除）。run 1 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S207-deep-dive-l1-fix-audit](2026-12-24-S207-deep-dive-l1-fix-audit.md) | `book/deep-dive/` の L1 ページと演習で S207 に直した変更行 | 言い回しは直さなかった（直した行はすべて意図した事実の訂正・条件の追加・重複文の削除）。run 1 回、verify 合う。「版」を「バージョン」に替える提案は採っていない |
| [S208-deep-dive-l2-fix-audit](2026-12-24-S208-deep-dive-l2-fix-audit.md) | `book/deep-dive/` の L2 ページと演習 L2 で S208 に直した変更行 | 言い回しは直さなかった（直した行はすべて事実の訂正・条件の追加・重複文の削除・原因の追記）。run 1 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S209-deep-dive-l3-fix-audit](2026-12-24-S209-deep-dive-l3-fix-audit.md) | `book/deep-dive/` の solvers L3-1・L3-4・L3-7・L3-10 と optimization L3-9 で S209 に直した変更行 | 言い回しは直さなかった（直した行はすべて意図した事実の訂正・範囲の追加・断定の弱め）。run 1 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S210-entry-pages-audit](2026-12-24-S210-entry-pages-audit.md) | 用語集・目次・掘り下げの入口・付録 A で S210 に直した変更行 | 言い回しは直さなかった（直した行はすべて事実の訂正・条件の追加・版の日付つきの書き直し）。run 1 回、verify 合う。「版」を「バージョン」に替える提案は採っていない |
| [S212-fix-propagation-exercises](2026-12-25-S212-fix-propagation-exercises.md) | 演習（13・25・26・28・36 章と、ソルバー・最適化の L1〜L3 の答）で S212 に直した変更行 | 言い回しは直さなかった（直した行はすべて本文の条件・理由・版の書き方を写す訂正）。run 1 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S211-fix-propagation-notebooks](2026-12-25-S211-fix-propagation-notebooks.md) | S211 に直したノート 9 本・README 1 本・図解 5 本（`.src.html`）の変更行 | 言い回しは直さなかった（直した行はすべて事実の訂正と条件の追加）。run 1 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S214-audit-leftovers](2026-12-25-S214-audit-leftovers.md) | S214 に直した本文の変更行（章 05・16、最適化・ソルバーの掘り下げ 5 ページ、演習 3 本、ノート 3 本） | 読点 3 件を外し、そのほかの言い回しは直さなかった（直した行はすべて事実の訂正と条件・版の追加）。run 1 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S213-curriculum-gap-audit](2026-12-25-S213-curriculum-gap-audit.md) | S213 の報告 `doc/audit/2026-12-25-curriculum-gaps.md`（新規。太字の描画 2 件と文末のコロン 1 件を直した） | 言い回しは直さなかった（候補の表は事実の列挙）。「版」を「バージョン」に替える提案は採っていない |
| [S215-hvac-deep-dive-skeleton](2026-12-25-S215-hvac-deep-dive-skeleton.md) | S215 の入口 `book/deep-dive/hvac/index.md`（新規）と `doc/adr/0011-hvac-deep-dive-series.md`（新規）。短い主題の直後の読点と、値の太字と、続く文末を直した | 言い回しは直さなかった（表は計画の列挙）。「入口」「版」「正本」はこの教材の語として残した。run 2 回（入口・ADR 各 1）と verify は合った |
| [S216-hvac-psychro](2026-12-25-S216-hvac-psychro.md) | S216 の湿り空気 3 ページ（L1-1・L2-1・L3-1。新規）。短い主題の直後の読点 8 件を外し、文末「です」の続きを 1 か所分けた | 数値・表・出典は触らなかった。L1-2 は検査だけで直す所なし。run 3 回（ページごとに 1 回）と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S217-hvac-hx](2026-12-25-S217-hvac-hx.md) | S217 の熱交換器 2 ページ `book/deep-dive/hvac/l1-3-heat-exchanger.md`・`l2-2-effectiveness-ntu.md`（新規。短い主題の直後の読点 8 件と引用の書き方 1 件を直し、L1-3 は字数の上限のため括弧書きなど 3 か所を削った） | 言い回しはほぼ直さなかった（式と数値の列挙）。「熱量」「版」は用語として残した。run 7 回（2 ページ×2 と L2-2 の確かめ直しで 3）と verify は合った |
| [S218-hvac-pumpfan](2026-12-25-S218-hvac-pumpfan.md) | S218 のポンプ・ファンの 3 ページ（L1-4・L2-3・L3-2）と確かめる問い | 短い主題の直後の読点を 19 か所外し、そのほかは直さなかった。run 4 回（1 文書 1 回）と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S219-hvac-first-pages-audit](2026-12-25-S219-hvac-first-pages-audit.md) | S219 の監査で直した hvac の文（L2-1・L2-2・L2-3・L3-1 と `exercises/psychro.md` の追加行だけ） | 短い主題の直後の読点を 6 か所外し、そのほかは直さなかった。run 1 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S220-hvac-envelope](2026-12-25-S220-hvac-envelope.md) | S220 の壁体と熱伝達の 3 ページ（L1-6・L2-12・L2-13） | 短い主題の直後の読点を外し、そのほかは直さなかった。run 3 回（1 ページ 1 回）と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S221-hvac-refcycle](2026-12-25-S221-hvac-refcycle.md) | S221 の冷凍サイクル 3 ページ（L1-5・L2-8・L3-4） | 短い主題の直後の読点を 34 か所外し、そのほかは直さなかった。run 3 回（1 ページ 1 回）と verify は合った。確かめる問いは検査していない。「版」を「バージョン」に替える提案は採っていない |
| [S223-hvac-vent](2026-12-25-S223-hvac-vent.md) | S223 の換気と多室の 2 ページ（L2-15・L2-16） | 短い主題の直後の読点を 9 か所外し、そのほかは直さなかった。run 2 回（1 ページ 1 回）と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S224-hvac-second-pages-audit](2026-12-25-S224-hvac-second-pages-audit.md) | S224 の監査で直した hvac の文（L2-12・L2-13・L1-5・L3-4 と `exercises/envelope.md` の追加行だけ） | 短い主題の直後の読点を 2 か所外し、そのほかは直さなかった。run 1 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S222-hvac-solar](2026-12-25-S222-hvac-solar.md) | S222 の日射と気象の 3 ページ（L1-7・L1-8・L2-14） | 短い主題の直後の読点を外し、そのほかは直さなかった。最後の run と verify は合った（3 ページで合計 9 回の run）。「版」を「バージョン」に替える提案は採っていない |
| [S227-hvac-third-pages-audit](2026-12-25-S227-hvac-third-pages-audit.md) | S227 の監査で直した hvac の文（L1-7・L1-8・L2-14・L2-15・L2-16 の追加・差し替え 10 か所） | lint 候補 0 件。L2-15 の 1 か所だけ目的語の抜けを直した。run 2 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S225-hvac-heatpump](2026-12-25-S225-hvac-heatpump.md) | S225 のヒートポンプの 2 ページ（L2-9・L2-10） | 短い主題の直後の読点を 16 か所外し、そのほかは直さなかった。run 2 回（1 ページ 1 回）と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S226-hvac-network](2026-12-25-S226-hvac-network.md) | S226 の配管網と弁の 3 ページ（L2-4・L2-5・L3-3） | 短い主題の直後の読点を外し、同じ文末の 3 連続を 2 か所避けた。そのほかは直さなかった。run 3 回（1 ページ 1 回）と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S228-hvac-loads](2026-12-25-S228-hvac-loads.md) | S228 の熱負荷と設備容量の 2 ページ（L1-9・L2-17） | 短い主題の直後の読点を 16 か所外し、連用形名詞「比べ」を 1 か所戻した。run 2 回（1 ページ 1 回）と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S229-hvac-fourth-pages-audit](2026-12-25-S229-hvac-fourth-pages-audit.md) | S229 の監査で直した hvac の文のうち L2-10 の凸性の 1 文だけ | 主語を戻して 2 文に分けた 1 か所。そのほかは意味を変えずに直せる所がなく直さなかった。run 1 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S231-hvac-comfort](2026-12-25-S231-hvac-comfort.md) | S231 の熱的快適と国内の規準の 2 ページ（L2-18・L3-12） | 短い主題の直後の読点を 15 か所外し、そのほかは直さなかった。run 2 回（1 ページ 1 回）と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S233-ci-omc-archive](2026-12-25-S233-ci-omc-archive.md) | S233 の ADR-0012 と解説書の自分の文 | 短い主語の直後の読点を 4 か所外し、「こちら」を「このリポジトリ」にした。lint だけで run / verify は回していない。「版」を「バージョン」に替える提案は採っていない |
| [S232-hvac-nominal](2026-12-25-S232-hvac-nominal.md) | S232 の公称値とゼロ流量の 2 ページ（L2-6・L2-7） | 短い主題の直後の読点を 18 か所外し、主語が二重だった 1 文を直した。そのほかは直さなかった。run 2 回（1 ページ 1 回）と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S230-hvac-storage](2026-12-25-S230-hvac-storage.md) | S230 の蓄熱槽の 2 ページ（L2-11・L3-5） | 短い主題の直後の読点を 15 か所外し、余分な空白を 1 つ詰めた。そのほかは直さなかった。run 2 回（1 ページ 1 回。L3-5 は修正後の 2 回目）と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S236-hvac-sixth-pages-audit](2026-12-25-S236-hvac-sixth-pages-audit.md) | S236 の監査で直した hvac の文 12 か所（L2-11・L3-5・L2-6・L2-7 と演習の答） | 短い主題の直後の読点を 1 か所外し、そのほかは直さなかった。run 1 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S234-hvac-fifth-pages-audit](2026-12-25-S234-hvac-fifth-pages-audit.md) | S234 の第 5 バッチ 4 ページの監査で足した文（L1-9・L2-17・L2-18） | 短い主題の直後の読点を 3 か所外した。そのほかは直さなかった。run 1 回と verify は合った。lint の候補 1 件（文末の「です」の続き）は残した。「版」を「バージョン」に替える提案は採っていない |
| [S237-hvac-renewables](2026-12-25-S237-hvac-renewables.md) | S237 の地中熱・太陽熱と放熱器・太陽光発電・蓄電池の 2 ページ（L3-10・L3-11） | 短い主題の直後の読点を 8 か所外し、「黙って」を 1 か所「気づかないうちに」にした。そのほかは直さなかった。run 2 回（1 ページ 1 回）と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S235-hvac-tmyvav](2026-12-25-S235-hvac-tmyvav.md) | S235 の気象ファイルと空調機の 2 ページ（L3-6・L3-7） | 短い主題・主語の直後の読点を 22 か所外した。そのほかは直さなかった。run 2 回（1 ページ 1 回）と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S238-hvac-plant](2026-12-25-S238-hvac-plant.md) | S238 のチラー・冷却塔と熱源プラントの 2 ページ（L3-9・L3-8） | 短い主題・主語の直後の読点を 10 か所外した。そのほかは直さなかった。run 2 回（1 ページ 1 回、記録なし）。最終稿の照合は実行していない。「版」を「バージョン」に替える提案は採っていない |
| [S239-hvac-seventh-pages-audit](2026-12-25-S239-hvac-seventh-pages-audit.md) | S239 の気象ファイルと空調機の 2 ページ（L3-6・L3-7）の監査で足した文 | 短い主語・主題の直後の読点を 2 か所外し、そのほかは直さなかった。run 1 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S241-marimo-hvac-deep-dive](2026-12-26-S241-marimo-hvac-deep-dive.md) | S241 の hvac の marimo ノート 7 本の地の文と、`src/marimo/README.md` の新しい節 | 短い主題の直後の読点を 9 か所外し、そのほかは直さなかった。run 1 回と verify は合った。「熱量」「装置露点」「出口」は専門の語なので残した。「版」を「バージョン」に替える提案は採っていない |
| [S240-hvac-eighth-pages-audit](2026-12-25-S240-hvac-eighth-pages-audit.md) | S240 の監査で足した文（L3-10・L3-11） | 短い主題の直後の読点を L1-5 に 4 か所・L2-8 に 1 か所外し、「です」が 3 回続いた 1 か所を「でした」にした。run 1 回（L3-10）と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S242-hvac-ninth-pages-audit](2026-12-26-S242-hvac-ninth-pages-audit.md) | S242 のチラー・冷却塔と熱源プラントの 2 ページ（L3-9・L3-8）の監査で足した文 | 短い主語・主題の直後の読点を L1-5 に 4 か所・L2-8 に 1 か所外し、そのほかは直さなかった。run 3 回と verify 2 回は合った（抜粋への検査で、2 ページの全文ではない）。「版」を「バージョン」に替える提案は採っていない |
| [S243-hvac-series-consistency](2026-12-26-S243-hvac-series-consistency.md) | S243 の点検で書き換えた文（index.md の 3 文。L3-3 の 1 文は変更なし） | 短い主題・副詞句の直後の読点を 3 か所外した。run 1 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S244-marimo-hvac-batch2](2026-12-26-S244-marimo-hvac-batch2.md) | S244 の hvac の marimo ノート 6 本の地の文 | 短い主題の直後の読点を 1 か所外し、そのほかは直さなかった。run 1 回と verify は合った。「熱量」は残した。「版」を「バージョン」に替える提案は採らなかった。 |
| [S246-hvac-entry-docs](2026-12-26-S246-hvac-entry-docs.md) | S246 で入口の文書・計画・ADR に足した文のうち、読点の候補が出た 5 か所 | 短い主題のあとの読点を L1-5 に 4 か所・L2-8 に 1 か所外し、そのほかは直さなかった。run 1 回と verify は合った（抜粋への検査で、足した 23 行の全文ではない）。「版」を「バージョン」に替える提案は採っていない |
| [S245-marimo-hvac-claims-audit](2026-12-26-S245-marimo-hvac-claims-audit.md) | S245 の主張の監査で直した hvac の marimo ノートの地の文 | 短い主題の直後の読点を 3 か所外し、そのほかは直さなかった。run 2 回と verify は合った。「版」を「バージョン」に替える提案は採っていない |
| [S247-marimo-hvac-batch3](2026-12-26-S247-marimo-hvac-batch3.md) | S247 の hvac の marimo ノート 3 本の地の文 | 短い主題の直後の読点を 11 か所外し、書き間違いの句点 1 か所を直した。そのほかは直さなかった。「版」を「バージョン」に替える提案は採っていない |
| [S248-language-deep-dive-skeleton](2026-12-26-S248-language-deep-dive-skeleton.md) | S248 の新しい入口 `language/index.md` の地の文 | 短い主題のあとの読点を 9 か所外し、そのほかは直さなかった。run 1 回と verify は合った（候補 13 → 6）。「版」を「バージョン」に替える提案は採っていない |
| [S249-language-arrays-first](2026-12-26-S249-language-arrays-first.md) | S249 の L1-1 `language/l1-1-arrays-for.md` の地の文 | 短い主題のあとの読点を 6 か所外し、そのほかは直さなかった。run 1 回と verify は合った（候補 9 → 3）。「版」を「バージョン」に替える提案は採っていない |
| [S250-marimo-hvac-claims-b2](2026-12-26-S250-marimo-hvac-claims-b2.md) | S250 の hvac の marimo ノート 6 本の地の文 | 短い主題の直後の読点を 1 か所外し、そのほかは直さなかった。「版」を「バージョン」に替える提案は採っていない |
| [S252-language-ci-1272](2026-12-26-S252-language-ci-1272.md) | S252 の解説書（言語のノートの CI の修正）の地の文 | 短い主題のあとの読点を 1 か所外し、そのほかは直さなかった。run 1 回と verify は合った（候補 1 → 0）。「版」を「バージョン」に替える提案は採っていない |
| [S251-marimo-hvac-claims-b3](2026-12-26-S251-marimo-hvac-claims-b3.md) | S251 の hvac の marimo ノート 3 本の、直した地の文 | lint の見直し候補は 0 件。推敲で直した箇所はなし。「版」を「バージョン」に替える提案は採っていない |
| [S253-language-rangeprobe-1272](2026-12-26-S253-language-rangeprobe-1272.md) | S253 の解説書（RangeProbe の CI の修正）の地の文 | 短い主題のあとの読点を 1 か所外し、そのほかは直さなかった。run 2 回と verify は合った（候補 3 → 2）。「版」を「バージョン」に替える提案は採っていない |
| [S254-language-diag-capture](2026-12-29-S254-language-diag-capture.md) | S254 の解説書（CI の台帳・診断の取り方）の地の文 | 短い主題のあとの読点を 2 か所外し、そのほかは直さなかった。run 3 回と verify は合った（候補 5 → 3）。「版」を「バージョン」に替える提案は採っていない |
| [S256-language-diag-first](2026-12-29-S256-language-diag-first.md) | S256 の L1-5・L2-8 の地の文 | 短い主題・主語のあとの読点を L1-5 に 4 か所・L2-8 に 1 か所外し、そのほかは直さなかった（候補 L1-5 13 → 9、L2-8 8 → 8）。「版」を「バージョン」に替える提案は採っていない |
| [S257-language-names-first](2026-12-29-S257-language-names-first.md) | S257 の L2-3・L2-4 の本文の地の文 | 短い主題・目的語のあとの読点を 11 か所外し、そのほかは直さなかった（候補 L2-3 14 → 10、L2-4 13 → 12）。「版」を「バージョン」に替える提案は採っていない |
| [S259-language-arrays-audit](2026-12-29-S259-language-arrays-audit.md) | S259 の独立監査の報告と解説書の地の文 | 短い主題・主語のあとの読点を 2 か所外し、そのほかは直さなかった（候補 報告 5 → 3、解説書 4 → 4）。「版」を「バージョン」に替える提案は採っていない |
| [S261-language-diag-1272-columns](2026-12-29-S261-language-diag-1272-columns.md) | S261 の L1-5・L2-8 の 1.27.2 の行 | 短い主題のあとの読点を 1 か所外し、そのほかは直さなかった（候補 L1-5 8 → 7）。 |
| [S266-language-annot-first](2026-12-29-S266-language-annot-first.md) | S266 の L1-4・L2-5 の地の文 | 短い主題・主語のあとの読点を 7 か所外し、そのほかは直さなかった（「版」を「バージョン」に替える提案は採っていない） |
| [S264-language-names-1272-final](2026-12-29-S264-language-names-1272-final.md) | S264 の L2-3・L2-4 の 1.27.2 の文 | 新しい文の読点を 1 か所外し、そのほかは直さなかった（候補は 10 件と 12 件のまま）。「版」を「バージョン」に替える提案は採っていない |
| [S260-language-events-first](2026-12-29-S260-language-events-first.md) | S260 の L1-3・L2-7 の地の文 | 短い主題のあとの読点を L1-3 に 5 か所・L2-7 に 3 か所外し、そのほかは直さなかった（候補 L1-3 7 → 2、L2-7 4 → 2）。「版」を「バージョン」に替える提案は採っていない |
| [S262-language-diag-audit](2026-12-29-S262-language-diag-audit.md) | S262 の diag の独立監査の報告・解説書・2 ページに足した文 | 短い主題・主語のあとの読点を 5 か所外し、そのほかは直さなかった（「版」を「バージョン」に替える提案は採っていない） |
| [S263-language-functions](2026-12-29-S263-language-functions.md) | S263 の L2-2 の地の文 | 短い主題・場面の枠のあとの読点を 7 か所外し、そのほかは直さなかった（候補 14 → 9）。「版」を「バージョン」に替える提案は採っていない |
| [S267-language-names-audit](2026-12-29-S267-language-names-audit.md) | S267 の names の独立監査の報告・解説書・2 ページに足した文 | 短い主題・主語のあとの読点を 7 か所外し、そのほかは直さなかった。「版」を「バージョン」に替える提案は採っていない |
| [S265-language-events-audit](2026-12-29-S265-language-events-audit.md) | S265 の events の独立監査の報告・解説書・2 ページに足した文 | 短い主題のあとの読点を 1 か所外し、そのほかは直さなかった（「版」を「バージョン」に替える提案は採っていない） |
| [S269-language-functions-1272-ext](2026-12-29-S269-language-functions-1272-ext.md) | S269 で L2-2 に足した 1.27.2 の文 | 短い主題のあとの読点を 1 か所外し、そのほかは直さなかった（候補 11 → 10）。「版」を「バージョン」に替える提案は採っていない |
| [S271-language-functions-audit](2026-12-29-S271-language-functions-audit.md) | S271 の functions の独立監査の報告・解説書・L2-2 に足した文 | 短い主題のあとの読点を 3 か所外し、そのほかは直さなかった。「版」を「バージョン」に替える提案は採っていない |
| [S270-language-diag-second](2026-12-29-S270-language-diag-second.md) | S270 の L2-9・L3-2 の地の文 | 短い主題のあとの読点を 16 か所外し、そのほかは直さなかった（候補 L2-9 7 → 3、L3-2 14 → 7）。「版」を「バージョン」に替える提案は採っていない |
| [S272-language-state-machines](2026-12-29-S272-language-state-machines.md) | S272 の L3-1 の地の文 | 短い主題・主語のあとの読点を 7 か所外し、そのほかは直さなかった。「版」を「バージョン」に替える提案は採っていない |
| [S273-language-documentation](2026-12-29-S273-language-documentation.md) | S273 で書いた L3-4 と、L1-4・L2-5 に足した文 | 短い主題のあとの読点を 13 か所外し、そのほかは直さなかった。「版」を「バージョン」に替える提案は採っていない |
| [S278-language-diag-init-audit](2026-12-29-S278-language-diag-init-audit.md) | S278 の監査報告・解説書・L2-9 と L3-2 に足した文 | 短い主題のあとの読点を 8 か所外し、そのほかは直さなかった。「版」を「バージョン」に替える提案は採っていない |
| [S279-language-1272-facts](2026-12-29-S279-language-1272-facts.md) | S279 で L2-2・L3-1 に足した文 | 短い主題のあとの読点を 1 か所外し、そのほかは直さなかった。「版」を「バージョン」に替える提案は採っていない |
| [S275-language-linearize](2026-12-29-S275-language-linearize.md) | S275 の L1-6・L2-10 の地の文 | 短い主題のあとの読点を 14 か所外し、そのほかは直さなかった。「ここで分かること:」のコロンと「です」の連続は残した |
| [S282-language-conventions-omedit](2026-12-29-S282-language-conventions-omedit.md) | S282 の L3-5・L3-7 の地の文 | 短い主題のあとの読点を 20 か所外し、そのほかは直さなかった。「版」を「バージョン」に替える提案は採っていない |
| [S280-language-results](2026-12-29-S280-language-results.md) | S280 で書いた L1-7・L2-11 | 短い主題のあとの読点を 16 か所外し、同じ文末「です」が続く 2 か所のうち末尾の文を言い換え、そのほかは直さなかった。「版」を「バージョン」に替える提案は採っていない |
| [S281-language-annot-audit](2026-12-29-S281-language-annot-audit.md) | S281 で L1-4・L2-5・L3-4 に足した文 | 短い主題のあとの読点を 5 か所外し、文末の繰り返しを 2 か所言い換えた。「版」を「バージョン」に替える提案は採っていない |
| [S283-language-compare-results](2026-12-30-S283-language-compare-results.md) | S283 で書いた L2-12 と解説書 | 短い主題のあとの読点を 12 か所外し、そのほかは直さなかった。「ここで分かること:」のコロンと「ます」が 3 回続く文は残した。「版」は替えていない |
| [S285-language-external-functions](2026-12-30-S285-language-external-functions.md) | S285 で書いた L3-3 | 短い主題のあとの読点を 6 か所外し、そのほかは直さなかった。「版」を「バージョン」に替える提案は採っていない |
| [S286-language-blocks-complex](2026-12-30-S286-language-blocks-complex.md) | S286 で書いた L3-8 | 候補 3 件のうち文章は直さなかった。「版」を「バージョン」に替える提案は採っていない |
| [S287-language-regression-tests](2026-12-30-S287-language-regression-tests.md) | S287 で書いた L3-6 と解説書 | 短い主題のあとの読点を 9 か所外し、「台帳」を「一覧」にした。「ここで分かること:」のコロンと「版」の直訳語の候補は残した |
| [S288-language-media](2026-12-30-S288-language-media.md) | S288 で書いた L2-6 | 候補 9 件のうち、読点を 5 か所外した。ほかは直さなかった。「版」を「バージョン」に替える提案は採っていない |
| [S289-language-analysis-audit](2026-12-30-S289-language-analysis-audit.md) | S289 で直した L1-6・L2-10・L2-12 の文と解説書 | 足した文の短い主題のあとの読点を 3 か所外した。そのほかの候補は書き手の文で、触っていない。「版」は替えていない |
| [S290-language-data-audit](2026-12-30-S290-language-data-audit.md) | S290 で直した L1-7・L2-11・L3-3 | 足した文の読点 3 か所と「です」の連続 1 か所を直し、字数を空けるために重複の文を削った。「ここで分かること:」と「版」は残した |
| [S291-language-performance](2026-12-30-S291-language-performance.md) | S291 で書いた L2-13 と演習 | 表現を 1 か所、事実の誤りになりかねない文を 1 か所直した。「版」は替えていない |
