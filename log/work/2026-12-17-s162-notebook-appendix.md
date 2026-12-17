# S162 `notebook-appendix`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s162-notebook-appendix` |
| worktree | `.git-worktree/s162-notebook-appendix` |
| Phase | 教材（付録） |
| セッション文書 | `doc/sessions/S162-notebook-appendix/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

所有者の判断（2026-12-17「依存を足す」）で、付録 A「Notebook で学ぶ」を章の外に作る。OMNotebook と Jupyter（Julia）を足し（marimo は 49 本ある）、記録の数値と照合する。出典は [870]〜[899] のみ。

## 決めたこと

- 置き場は `book/appendix/notebooks/` の 4 ページ。サイトは collection 1・ページ 1・リンク規則 1 の最小変更（ADR-0010）。
- Julia の依存は IJulia 1.34.5 だけ（Manifest 48 項）。`OrdinaryDiffEqTsit5` は別の複製で測り（+112 MB・+68 項・+2 分 42 秒）、足さなかった。
- Python 側は `requirements-jupyter.txt` に 17 個を `==`（13 MB）。画面の `notebook` は固定しない。
- 出力は消してコミット。照合の値は metadata に出どころつきで書く。
- CI にジョブは足さない。条件（5 分以内・キャッシュ可）のうち、時間は手元で 4 分 20 秒（`Pkg.instantiate`）だが、ジョブ 15 → 16 の波及が章の字数の上限と図解に及ぶため。形と波及は解説書に書いた。
- 既定のまま進めたこと: 判断待ちは解説書の「次回」に 1 件 1 行。

## やったこと

- 追加: `book/appendix/notebooks/{index,omnotebook,jupyter,marimo}.md`、`src/Jupyter/`（Project・Manifest・`rc_euler.ipynb`・`heat_capacity.ipynb`）、`src/OMNotebook/rc_heat.onb`、`requirements-jupyter.txt`、`scripts/notebook_check.py`、`tests/test_notebook_appendix.py`（core に登録）、`doc/adr/0010-notebook-appendix.md`、`site/src/pages/appendix/[...slug].astro`。
- 変更: `site/src/content.config.ts`、`site/src/plugins/book-links.mjs`、`site/README.md`、`tests/test_site_build.py`、`book/index.md`、`README.md`、`CLAUDE.md` の 2 節の 2 行、`book/references.md`（[870]〜[883] の 14 件。本文 +13・一部 +1）、`doc/research/sources-book.json`。
- 文書: 解説書・スライド・この記録、索引 2 行、yomiyasu の記録。

## 検証

- 実行した（手元・ヘッドレス）: `notebook_check.py` で `rc_euler` 18/18、`heat_capacity` 7/7、`.onb` の値の照合 4/4（omc 1.27.2 の対話 API。model 2・simulate 2 も成功）。空の venv と空の depot から作り直した環境でも同じ。
- 実行時間: 全セル 1 本約 3 秒。導入は `Pkg.instantiate` 4 分 20 秒、`Pkg.add` の初回 5 分 41 秒（事前コンパイルのタスク 1）。depot 185 MB、Python 側 13 MB。`df -h` は 233G → 234G 使用（残り 724G → 722G）。
- 未実行: OMNotebook の画面でのセル評価（画面なしの起動は 15 秒生存。評価は未確認）、JupyterLab の画面、GitHub の runner での導入時間。
- core の静的な試験: `tests.test_notebook_appendix` 12 件 OK、`tests.test_references_status` 7 件 OK、`mise run site:check`（site の試験 15 件 OK）。
- 締めの検査（手元）: core `validate_all.py` は PASS 868 / FAIL 0 / SKIP 0（初回は 866 / 2 で、`test_book_commands` が付録の `import Pkg` と `ノート.py` を拾った。`using Pkg` と言い換えて通した。直したあとは該当 2 件と付録の 12 件を再実行して OK）。`check_docs.py`: 文書 633・相対リンク 1654・切れ 0 件。`validate_repository.py`: 0 error。`build_figures.py --check`: 差分 0。`build_slides.py`: 36 章 489 スライドで `slides/` に差分なし。`mise run site:check`: 15 件 OK。`notebook_check.py` の再実行: 18/18・7/7・4/4。OMNotebook の画面なしの起動は、絶対パスで 15 秒生存（相対パスは「File not found」）。
- CI: S162 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 字数（地の文）: index 2564、omnotebook 3209、jupyter 3204、marimo 2524（4 ページとも 2500〜4000）。
- 判断待ちは解説書の「次回」に 5 件（CI ジョブ、OrdinaryDiffEq、`notebook` の固定、GUI の確認、01 章への 1 行）。
- 出典の欠番 [884]〜[899] は使っていない。
