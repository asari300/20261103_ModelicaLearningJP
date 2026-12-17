# S163 `optimization-libs-run`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s163-optimization-libs-run` |
| worktree | `.git-worktree/s163-optimization-libs-run` |
| Phase | P6 |
| セッション文書 | `doc/sessions/S163-optimization-libs-run/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

オーナーの 2026-12-17 の判断「実行で確かめる。リソースが枯渇しないように」。L3-6 を公式の記述から実行した結果に書き直し、同じ問題を自作とライブラリで解いて比べる。27 章の「Rumoca は手元に無い」を直す。

## 決めたこと

- 使い捨ての venv は `/var/tmp` 下（ディスク）に作った。`/tmp` は tmpfs で RAM を使うため。使い終えて削除した（561 MB）。
- wheel のみ（`--only-binary=:all:`）。45 個の SHA-256 を PyPI の JSON と照合し、45 件一致。`requirements-optlibs.txt` はどの環境・CI・mise にもつないでいない。
- scikit-optimize は 8 種で 130 秒、6 種で時間切れだったので 4 種に減らした（記録に書いた）。
- 27 章は、取り込み後に所有者の判断（図解は「手元に入れる前提」）に合わせ、「PATH に無い」という機械の状態の書き方をやめ、「入れてある前提で、数値は CI の記録（手元の実行は L3-4）」にした。
- 試験はライブラリを import せず、CSV とページの数字だけを照合する。

## やったこと

- `data/optimization-libs-run/`（CSV 16 本、`provenance.json`、図 1 枚、README）、`src/Modelica/optimization-experiments/refresh_optimization_libs.py`、`src/Python/figures/fig_optimization_libs.py`、`requirements-optlibs.txt`、`tests/test_optimization_libs_run.py`。
- `book/deep-dive/optimization/l3-6-py-libs.md` の書き直し、`l3-15-libs-run.md` の新設、索引、L1-6・L2-4・L2-6・L2-8 の 1 行ずつ（L2-4 は SALib の標準化の訂正）。
- `book/references.md`・`doc/research/sources-book.json` に [900]〜[902]（[903]〜[919] は空き）。
- 27 章（本文と演習）の「手元に無い」を直した。

## 検証

- 実行（手元、2026-12-17）: Python 3.14.7、SciPy 1.18.1・SALib 1.6.0・Optuna 5.1.0・pydoe 1.8.0・pymoo 0.6.2・scikit-optimize 0.10.2。インストール 46 秒、venv 14 MB から 559 MB。
- 資源: 空きメモリの最小 3919 MB、最長の実験 `global` 93 秒、全体 200 秒。1 スレッド。
- 既定値 38 項目のうち 29 項目は一致、9 項目は違う・足りない・新しい。
- 字数（地の文、前 → 後）: L3-6 2837 → 3698、L3-15 新設 3641、L2-4 3762 → 3797、L2-6 3955 → 3993、L2-8 3802 → 3832、L1-6 3420 → 3463。27 章 3424 → 3413（`inventory.py`）。すべて 4000 以下（27 章は 3500 以下）。
- 試験（手元）: `test_optimization_libs_run` 16 件 OK、`test_optimization_tools_tables` 9 件・`test_deep_dive_shape` 11 件・`test_optimization_audit` 28 件・`test_references_status` 7 件 OK。
- `build_figures.py --check`: 42 モジュール 420 ファイル、差 0、誤り 0。`build_slides.py`: 36 章 489 スライド。`validate_repository.py`: 0 error。`check_docs.py`: 文書 630・相対リンク 1652・切れ 0 件。
- core（`validate_all.py`）: PASS 871 / FAIL 1 / SKIP 0（872 件、327 秒）。落ちた 1 件は `test_book_commands.test_imports_resolve`（L3-6・L3-15 のコメントの「import しない」を import 文と読んだ）。語を直し、該当の 66 件（`test_book_commands`・新旧の最適化の試験）を再実行して OK。core 全体の再実行はしていない
- main（96463aa、S162・S157 を含む）を取り込んだ後（手元）: core `validate_all.py` PASS 918 / FAIL 0 / SKIP 0（395 秒）。`build_figures.py --check` 43 モジュール 446 ファイル 差 0・誤り 0、`validate_repository.py` 0 error、`check_docs.py` 文書 640・相対リンク 1672・切れ 0 件、`build_slides.py` 36 章 489 スライド、`site:check` 15 件 OK。最適化は 34 ページ（main 33 + L3-15）。27 章は S163 の前の 3424 字より少ない 3419 字（`inventory.py`）。
- ステージした差分の漏洩検査: 0 件（`/home/`・メール・トークン・ログイン名。作者メールは noreply のみ）
- CI: S163 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 未実行: SLSQP、`minimize` の `method` 省略、eFAST などの `sobol` 以外の SALib の手法、Optuna の `GPSampler`（`torch` が無い）、Windows・macOS。
- オーナー判断待ち 5 件は解説書の「次回」。
- S157 がページ数の期待値（28）と索引を変えたら、統合が要る。
