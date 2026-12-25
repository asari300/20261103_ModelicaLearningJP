# S241 `marimo-hvac-deep-dive`

| | |
| --- | --- |
| 日付 | 2026-12-26 |
| ブランチ | `feature/s241-marimo-hvac-deep-dive` |
| worktree | `.git-worktree/s241-marimo-hvac-deep-dive` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S241-marimo-hvac-deep-dive/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

hvac の掘り下げ資料に、ソルバー・最適化のノートと同じ型の marimo ノートを足す。共有の部品 1 本、ノート 7 本（湿り空気・熱交換器・ポンプとファン・壁体・冷凍サイクル・換気・日射）、試験、README の節、`book/deep-dive/hvac/index.md` の表、ノートの本数を数える試験と文書の更新。ページ・関数・データは読むだけで、誤りを見つけても直さず報告する。

## 決めたこと

- ノートは `def _` のセルだけにして、計算は `src/marimo/_dd_hvac.py` の部品が `src/Python/hvac/` の関数を呼んで行う。ページの CSV との照合は部品の `compare_*`（27 関数）に置き、ノートの最後のセルと試験の両方から呼ぶ。
- 7 本とも `# no-mo:`（omc は動かさない）。冷凍サイクルは、ページが記録した R134a の表（`data/hvac-refcycle-omc/cases.csv`）を読むだけで、その表にある温度・過熱度・効率から選ぶ形にした（既定のまま進めた判断）。
- 文の数字は計算した値を f 文字列で埋め、CSV の行数のような数字は書かない（数字の照合の試験が許すのはページ・CSV・コードの定数にある数字）。
- 換気の風、壁の時定数は、対応する関数が無いのでノートに置かない（既定のまま進めた判断）。

## やったこと

- `src/marimo/_dd_hvac.py`（部品）、`src/marimo/dd_hvac_{psychro,hx,pumpfan,envelope,refcycle,vent,solar}.py`（ノート 7 本）。
- `tests/test_marimo_dd_hvac.py`（14 件）を足し、`tests/validation_groups.json` の core の群に `test_marimo_dd_solver.py` と並べて登録した。
- `tests/test_marimo_prose_numbers.py`（62→69 本、26→33、部品 4→5）、`tests/test_entry_docs_counts.py`（`dd_hvac` の数と README の正規表現）、`tests/test_fix_propagation_notebooks.py`（69 本）を直した。
- `src/marimo/README.md`（節の追加、数の更新、検査の表）、`book/deep-dive/hvac/index.md`（ノートの表）、`README.md`・`HANDOFF.md`・`FILES.md`・`doc/reports/STATUS.md`・`doc/plan/rebuild.md`・`book/index.md`・`book/appendix/notebooks/{index,marimo}.md` の本数（62→69、26→33）。
- yomiyasu で地の文と README の節を推敲した（`doc/yomiyasu/2026-12-26-S241-marimo-hvac-deep-dive.md`、9 か所）。

## 検証

数字で書く。すべて手元で実行した（omc・FMPy・ネットワークは使っていない）。

- `tests/test_marimo_dd_hvac.py` 14 件、`tests/test_marimo_prose_numbers.py` 6 件、`tests/test_entry_docs_counts.py`・`tests/test_deep_dive_shape.py`・`tests/test_fix_propagation_notebooks.py`・`tests/test_marimo_notebooks.py` を合わせて 66 件が通った（`main` を取り込んだあとに再実行した試験は 52 件）。
- 照合した値: 27 関数で 1091 個、不一致 0（psychro 168、hx 189、pumpfan 118、envelope 122、refcycle 175、vent 61、solar 258）。
- `marimo check`（`dd_hvac_*.py` 7 本）終了コード 0、7 本のスクリプトとしての実行は例外なし、`.venv-marimo/bin/python -m unittest tests.marimo_strict` 7 件が通った。
- core の全体（`scripts/validate_all.py`、`main` 取り込みの前の木）: 2404 件中 2402 件が通り、2 件が落ちた。落ちたのは `tests/test_notebook_appendix.py`（付録のノートの本数に空調・熱を数えていなかった）と `tests/test_omc_version_drift.py`（付録 `marimo.md` に表の 1 行を足して、記録 `data/omc-version-drift-2026-12/impact.csv` の行番号が 1 ずれた）。両方を直し、2 つの試験を含む 104 件が通った。
- core の全体（2 回目、`main`（hvac の第 8 の監査まで）を取り込み、上の 2 件を直した木）: 2433 件がすべて通った（失敗 0、skip 0、1130 秒）。
- ブラウザ（Chromium、`scripts/marimo_browser_check.py`、1 本ずつ・1 つのブラウザ）: 部品 9・12・10・8・5・9・10（合計 63）が動き、不具合 0（最後の実行）。最初の実行で日射のノートの 2 件（庇の高さと窓の高さのスライダーが出力を動かさない）が見つかり、既定の日を夏至から春分に変えて直した。終わりに、自分の PID の marimo・ブラウザは残っていない。
- `check_docs.py`: デッキ 235 件 OK / 文書 982 件・相対リンク 2138 件中の切れ 0 件
- `validate_repository.py`: 0 validation error(s)。`build_figures.py --check`: 62 モジュール・702 ファイル・差 0・エラー 0
- サイトの検査（`book/deep-dive/hvac/index.md` を変えたため）: `npm ci`・`npm run build`・`tests/test_site_build.py` 16 件が通った（ASTRO_TELEMETRY_DISABLED=1）
- セッション記録の `--check`: 親が行う
- ステージした差分の漏洩検査: コミットごとに `git diff --cached | grep -n '/home/'` が 0 件（試験の文字列 `/home/` を除く）。`main` との差分の全体でも、絶対パス・ログイン名は 0 件。作者のメールは noreply だけ。
- CI の run ID: S241 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-26、統合の前）: ノートの冒頭の「確かめること」7 つを読み、関数の値と突き合わせて 3 つの文を直した（数値と部品は変えていない）。(1) 換気: 「CO2 の定常値は換気回数に反比例」→ 反比例するのは外気からの上乗せ分（1 回/h で 720 ppm、2 回/h で 570 ppm。上乗せ分は 300 → 150 ppm）。人数に比例するのも上乗せ分。(2) 換気: 「壁でつながるほど 2 つの時定数が近づく」→ 長いほうは 1 室にまとめた値に、短いほうは 0 に近づく（L2-16 の表のとおりで、2 つは離れる）。(3) 日射: 「夏至の南壁の日射は冬至より小さい」は、ノートで選べる緯度のうち 65 度では逆（夏至 4466、冬至 2826 Wh/m²。東京・0・20・50・−35 度では成り立つ）なので、東京の緯度と断った。直したあと、関連の試験 20 件、`marimo check`、2 本のスクリプト実行が通った。ブラウザの確認は、文だけの直しなのでやり直していない。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 残したこと

- ノートにしていない持ち分: 配管網と弁、公称値、気象ファイルと空調機、熱源プラント、ヒートポンプ、熱負荷、快適、蓄熱槽、地中熱・太陽熱・端末・電気。
- ページ・関数・データの誤りは見つけなかった（直していない）。
- 冷凍サイクルのノートは、omc の表の条件しか選べない。物性の式が `src/Python/hvac/` に無いため。
- 手元の omc は動かしていない（`.mo` の節は 7 本とも `# no-mo:`）。
