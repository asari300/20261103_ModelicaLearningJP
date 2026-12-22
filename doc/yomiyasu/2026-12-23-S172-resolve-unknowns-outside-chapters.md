# yomiyasu 推敲記録 S172（章の外の「未確認」の解消で足した文）

yomiyasu 3.4.1 の方針（必要最小限）/ モデル Sonnet 5.5 / 日付 2026-12-23 / 対象: この作業が足した・書き換えた文（`book/deep-dive/` の 13 ページ、`book/appendix/notebooks/omnotebook.md`、`book/start/browser.md`）。

lint（`yomiyasu_lint.py`、種類 manual）を、各ページの差分の追加行だけに実行した。error は 0 件。warn は 3 件（直訳語「版」。l3-15・l3-4-omc-optimize・browser）、info は短い主題のあとの読点（pause_comma）と直訳語（calque「版」）だった。

## 直さなかった候補

- 「版」の warn・calque: 教材全体で、ソフトウェアの版を「版」と書く（OpenModelica の「1.27.2 の版」など）。既存の文の語で、意味を優先して残した。
- pause_comma: 「Rosenbrock と IMEX は、」「このページは、」のように、読点のあとに別の主題が来る形か、長い主題の区切りで、外すと掛かり先が変わる。

## 直した候補

なし。この作業は「未確認」だった文を、確かめた内容（何を・どう・どの版で・いつ）に差し替えるもので、文体の推敲はしていない。ビフォー/アフターの差し替えは 0 件。
