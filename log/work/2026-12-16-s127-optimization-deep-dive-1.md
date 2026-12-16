# S127 `optimization-deep-dive-1`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s127-optimization-deep-dive-1` |
| worktree | `.git-worktree/s127-optimization-deep-dive-1` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S127-optimization-deep-dive-1/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

所有者の問い「パラメータ最適化やスイープ探索などは網羅している？」に対する S122 の調査（`doc/research/optimization-sweep-2026-12-16.md`）の最初の実装。章の外の掘り下げ資料 `book/deep-dive/optimization/` の入口と、L1 の 4 ページ（スイープと実験計画・感度の入口・同定の入口・最適化の方法の地図）を、標準ライブラリだけの実験つきで書く。CI の結果: S127 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 決めたこと

- 調査の 4 段（外観・中身・実装と道具・原論文）を、README の段（L0 は章、L1、L2 アルゴリズム、L3 実装・ツール）に割り直した。README の定義は変えず、「話題ごとの段の読み替え」の節だけ足した（既定のまま進めた）。
- 実験は numpy・SciPy を使わない（core の `.venv` に numpy が無い、依存を足さない）。
- 36 章の既定値以外の入力（暖房の上限・設定温度・COP・熱容量）は、`hvac_capstone` の定数を `doe.patched()` で一時的に差し替える。写しは作らない。
- 時間の実測は実行のたびに変わるので、CLAIMS と `data/` に入れない（ページは「手元の実測の一例」）。
- OpenModelica は実行せず、原文を `curl` で読んだ公式の記述だけを書いた。

## やったこと

- 実験: `src/Python/optimization/{doe,sensitivity,identify,search}.py`、図のモジュール `src/Python/figures/fig_optimization.py`、`data/optimization/`（CSV 11・SVG 6）。
- ページ: `book/deep-dive/optimization/{index,l1-1-sweep-and-doe,l1-2-sensitivity,l1-3-identification,l1-4-search-methods}.md`。
- 試験: `tests/test_optimization_experiments.py`（28 件、`validation_groups.json` の core に登録）。`tests/test_deep_dive_shape.py` の入口の検査を話題と件数の引数つきに。`tests/test_site_build.py` に最適化の入口の 1 件と、solvers のページ数の検査の直し 1 行。
- 文書: `book/deep-dive/README.md`（節と検査の行）、`book/index.md`（1 行）、`book/glossary.md`（14 項）、`book/references.md`・`doc/research/sources-book.json`（[330]〜[342]）、`CLAUDE.md`（表の 1 か所）、セッション文書、索引、計画。
- `site/`・`book/chapters/`・`.github/`・`catalog/`・S125 と S126 の持ち分は変えていない。

## 検証

実行した（手元、Python 3.14.7、CPU idle 90% 以上で実行）。

- `tests/test_optimization_experiments.py`: 28 件 OK（16.5 秒）。
- `tests/test_deep_dive_shape.py`・`tests/test_references_status.py`: 18 件 OK。
- `scripts/build_figures.py --check`: 26 モジュール、163 ファイル、差 0、誤り 0。
- `mise run site:check`: 11 件 OK（85 ページ。`site/` は変更なし）。
- `scripts/validate_repository.py`: 誤り 0。`build_slides.py`・`build_catalog.py build`: 差分なし。
- `check_docs.py`: 文書 520 件・相対リンク 1402 件・切れ 0 件。
- 章の字数: `book/chapters/` の本文は変えていない（差分 0 行）。
- 字数（ページ、コード・表・見出し・出典を除く）: L1-1 3862、L1-2 3888、L1-3 3824、L1-4 約 4100（試験の範囲 2000〜4500）。
- `validate_all.py`（core）: PASS=410 FAIL=0 SKIP=0。`validate_all.py --site`: PASS=11。ステージした差分の漏洩検査（ログイン名・メール・トークン・/home/）: 0 件。

未実行: OpenModelica の `-override`・感度・`optimize`、商用ツール、実 FMU・実測データでの同定、marimo ノート、GitHub Actions（親がマージ後に確認）。

## 残したこと

- L1 の残り 7 ページ、L2 の 8 ページ、L3 の 8 ページ（順番の提案は解説書の「次回」）。
- 並行の S125・S126 が触る共有ファイル（`book/index.md`、`book/references.md` の件数の表、`tests/test_site_build.py`、`tests/test_deep_dive_shape.py`、`book/deep-dive/README.md`）は、親が統合でそろえ直す。
