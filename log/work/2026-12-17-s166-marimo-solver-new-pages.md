# S166 `marimo-solver-new-pages`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s166-marimo-solver-new-pages` |
| worktree | `.git-worktree/s166-marimo-solver-new-pages` |
| Phase | 教材（marimo） |
| セッション文書 | `doc/sessions/S166-marimo-solver-new-pages/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

所有者の指示「小さな章ごとに marimo にスライド、解説、実行スクリプトをまとめた .py を src/marimo に」「学習者が能動的に学ぶ形」。S150 がソルバーの元の 25 ページに 6 本のノートを作った後に足された新しい 10 ページ（L1-9〜L1-11、L2-9〜L2-12、L3-10〜L3-12）のうち、動かして学ぶ価値が高い主題に 5〜6 本のノートを足す。S150 と同じ型と決まり。ブラウザで全部品を動かして確かめる。

## 決めたこと

- 6 本（8 ページ）。L2-10 と L3-11 は 1 本（`dd_solver_scale.py`）。L2-12・L3-10・L3-12 は作らない（L3-10・L3-12 は指示）。
- 共有の部品は `src/marimo/_dd_solver_extra.py`（元の `_dd_solver.py` と、S167 の `_dd_optimization.py` に触れない）。表は `dd.tbl` で字下げなしの文字列にして `mo.md` に単独で渡す。
- 「最安の方法」の探索は、7 % 刻み（約 11 秒）をページの CSV から読み、倍々（約 1.5 秒）と約 1.41 倍刻み（約 2 秒）をその場で計算する。ボタンは置かなかった（全ノートの全セルが 0.8〜2.1 秒）。
- 乱数は L1-11 の SDE だけ。種を既定（20261217）に固定し、種のメニューと経路の数で変える。`random.random()` だけを使うので版によらず、既定の値は Python 3.14.7 と 3.12.14 の両方で CSV と文字列で一致した。
- L1-11 の「限界の 1.5 倍の刻みでは、どの `m` でも発散」に条件（初期値に格子の粗さ ±1e-3 を足したとき）を足した。ノートの部品で、滑らかな初期値の `m = 10` は 0.1 s までに発散しないことを再現して見つけた。
- 持ち分の外は変えていない（`book/chapters/`・`catalog/`・`.github/`・`.claude/`・`CLAUDE.md`・`site/`・`data/`・`src/Python/solvers/`・requirements・`mise.toml`・`log/sessions/`）。`scripts/marimo_browser_check.py` と `tests/marimo_strict.py` は変えていない。

## やったこと

- `src/marimo/dd_solver_init.py`（L1-9）、`dd_solver_clock.py`（L1-10）、`dd_solver_beyond_ode.py`（L1-11）、`dd_solver_dense_output.py`（L2-9）、`dd_solver_stiff_methods.py`（L2-11）、`dd_solver_scale.py`（L2-10・L3-11）、共有の部品 `_dd_solver_extra.py`。
- `tests/test_marimo_dd_solver_extra.py`（新規。`tests/validation_groups.json` に登録）、`tests/test_marimo_dd_solver.py`（`PAGE_OF` に 6 行、部品の外部 URL の検査に `_dd_solver_extra.py`）。
- 導線: `book/deep-dive/solvers/index.md` の表に 6 行、L1-10・L1-11・L2-9・L2-10・L3-11 の「もっと深く」に 1 行（L1-9・L2-11 は 4000 字で足せない）。`src/marimo/README.md` の一覧に 7 行と検査の表に 1 行。
- セッション文書、索引（`doc/sessions/README.md`）、計画（`doc/plan/rebuild.md`）に 1 行ずつ。

## 検証

- 実行（手元、2026-12-17）: Python 3.14.7（core）と 3.12.14（`.venv-marimo`・`.venv-browser`）、Chromium（Playwright 1.64.1）。ローカルの実行は、毎回 idle 97% 以上・available 4900 MB 以上で行った。
- 共有部品の格子: スライダーと選択肢のすべての値で、部品の関数を呼び直した（使い捨ての呼び出し。試験は線の方法の格子と倍率の全組ではなく 4 m × 2 倍率。ほかは試験も全組。初期化 13 開始値 × 8 歩数、ゲイン 7 × Ts 30、刻み 40、格子 4 × 倍率 8 × 粗さ 2 × 後退 Euler の歩数 4、種 6 × 経路 5、λ 7 × 歩数の組 2、候補 3、行列・並列・独立な計算の全組）。例外 0、図はすべて SVG。
- 既定値の CSV との照合: 143 行（初期化 19、クロック 13、ODE の外 16、密出力 10、剛い系 59、疎行列と並列 26）とページの表 2 行。
- 試験（手元）: `tests.test_marimo_dd_solver_extra`・`tests.test_marimo_dd_solver` は 45 件 OK（Python 3.14.7 で 16.7 秒、3.12.14 で 11.2 秒）。`tests.marimo_strict` 7 件 OK。
- ブラウザ（`scripts/marimo_browser_check.py`、ノートごとに 1 サーバー、127.0.0.1）: ノート 6 本、部品 30（slider 17、dropdown 12、checkbox 1）。変化を確かめたもの 30、既定に戻すと最初の出力に戻ったもの 30、セルの例外 0、図 13 枚はすべて軸・文字・系列あり、生の Markdown 0。再計算の最大は 2.6 秒（候補の細かさを倍々にしたとき）、読み込み 4.5〜5.0 秒。スクリーンショットは 6 枚を目で見た（コミットしない）。
- 最初の実行で見つかった不具合 1 件: L1-11 のチェックボックスが、既定の刻み 0.9 倍では出力を変えなかった。表に「初期値」の列を足して直した。ほかに、全幅のスライダーと同じ行のメニューのラベルが縦に折れるのを 4 か所で縦並びに直した（スクリーンショットで気づいた）。
- `marimo:check`（`scripts/marimo_check.sh`）: 98 秒（49 本、前）→ 82 秒（55 本、後）。S167 が並行して動いていたのでぶれる。6 本のスクリプト実行は 0.84・0.99・1.27・0.87・2.14・1.59 秒（合計 7.7 秒）。CI の `marimo` ジョブの timeout は 10 分。
- 字数（地の文）: L1-10 3530 → 3607、L1-11 3096 → 3270、L2-9 3499 → 3583、L2-10 3714 → 3791、L3-11 3187 → 3264（すべて 4000 以下）。L1-9 3999、L2-11 4000 は変えていない。
- core（`validate_all.py`、main b7f5533 のまま、取り込みは Already up to date。520 秒）: PASS 1010 / FAIL 0 / SKIP 0（新しい試験 `test_marimo_dd_solver_extra.py` を含む）。
- `build_figures.py --check`: 44 モジュール 471 ファイル、差 0、誤り 0。`build_slides.py`: 36 章 489 スライド（差なし）。`validate_repository.py`: 0 error。`check_docs.py`: 文書 656・相対リンク 1717・切れ 0 件。
- 未実行: OpenModelica の実行（ノートは omc を動かさない）、GPU、並列の実測の再現（ノートでは使わない）。
- CI: S166 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 判断待ち 4 件と積み残しは解説書の「次回」。
- `src/marimo/README.md` の「既定は `dd_*.py` の 13 本」は、S167 と合わせて親が統合のときに直す。
