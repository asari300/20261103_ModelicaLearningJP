# S153 `marimo-dd-browser-check`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s153-marimo-dd-browser-check` |
| worktree | `.git-worktree/s153-marimo-dd-browser-check` |
| Phase | 教材（marimo） |
| セッション文書 | `doc/sessions/S153-marimo-dd-browser-check/` |
| セッション記録 | 親がコミットする（`log/sessions/`） |

## 依頼

S150・S151 の掘り下げ資料のノート 13 本（`dd_solver_*.py` 6 本、`dd_optimization_*.py` 7 本）を、ブラウザで開いてスライダー・選択・ボタンを動かし、再計算されて表示が変わるかを実際に確かめる（両セッションとも未確認と報告していた）。壊れているものは、計算は `src/Python/` の既存関数を呼ぶだけ、という決まりと、既定値の数字・CSV・既存の試験の期待値を保って直す。確認の手順を再実行できるスクリプトにする（`tests/validation_groups.json` と `.github/` は変えない）。ついでに 27 章の表の「Rumoca を手元で実行: 未実行」を L3-4 に合わせる（字数を増やさない）。

## 決めたこと

- 道具は既存のものだけ。`.venv-browser`（`requirements-browser.txt`、Playwright 1.64.1）と `.venv-marimo`（`requirements-marimo.txt`、marimo 0.26.0）を作り、Chromium は Playwright 1.64.1 のもの（リビジョン 1248、版 156.0.8078.4、ヘッドレス）。`playwright install chromium` は何も取得しなかった（手元のキャッシュにあった）。
- ノートごとに `marimo run --headless --host 127.0.0.1 --port <空き>` を 1 つだけ起動し、`Popen` の PID で止めた（`pkill` は使わない）。トークンは出力に書かない。
- 部品はページの `marimo-ui-element` を列挙して動かす（名前を決め打ちしない）。slider は両端と中央（キー操作）、dropdown は全選択肢、number は ±1 刻み、checkbox は反転、multiselect は最後の選択肢の切り替え。戻したあとの出力が最初と同じかも見る。
- 変化の判定は、本文の文字と SVG（属性を並べ替えて文字にしたもの）の差。スライダーのツールチップと aria-live の領域は除く（除かないと、戻したあとの出力が最初と違うと誤判定した）。
- `marimo run` はセルの例外を画面に出さない（空白になる）ので、サーバーのログの `Traceback` と console の内部エラーを見る。実際に例外を起こす試験用ノートで、画面では見えず、ログで見えることを確かめた。
- 生の Markdown の検査は、スクリーンショットを見て気づいた不具合（search の表）を機械の検査にしたもの。
- スクリプトは `scripts/marimo_browser_check.py`（約 15 分、手元だけ）。`tests/validation_groups.json` に入れず、CI も変えない。`src/marimo/README.md` に実行の仕方を足した。
- 27 章: 表の 1 行を `| Rumoca を実行 | 実行した（手元） | L3-4 |` にした（前は `| Rumoca を手元で実行 | 未実行 | 入れていない |`、同じ 32 字）。ほかの行（MSL・FMU・v0.11.1 は未実行）は L3-4 も同じ【未確認】なので変えない。
- 27 章に結びつくノート `ch27_rumoca_decay.py` の「手元に入れていない」を「手元の実行は掘り下げ L3-4 にある」にした。図解 `ch27-rumoca-decay.excalidraw` と書き出した SVG の「Rumoca は手元に無い」は触っていない（書き出しに esm.sh への通信が要る）。章の「よくある誤り」の `rumoca: command not found: 手元に無い` は、原因の説明として正しいので残した。

## やったこと

- 新規: `scripts/marimo_browser_check.py`、`doc/sessions/S153-marimo-dd-browser-check/{slides.html,解説書.md}`、この作業記録。
- 変更: `src/marimo/_dd_optimization.py`（`window_fit` が失敗を `failed` で返す）、`src/marimo/dd_optimization_identify.py`（失敗の種を「推定できない」と表示）、`src/marimo/dd_optimization_search.py`（表の字下げ 1 か所）、`src/marimo/dd_optimization_sweep.py`（段落 2 か所）、`src/marimo/ch27_rumoca_decay.py`（文 3 か所）、`src/marimo/README.md`、`tests/test_marimo_dd_optimization.py`（1 件）、`tests/marimo_strict.py`（字下げの検査）、`book/chapters/27-rumoca.md`（表 1 行）、`slides/chapters/27-rumoca.html`（`build_slides.py` の生成）、`doc/sessions/README.md`・`doc/plan/rebuild.md`（各 1 行）。
- 触っていない: `catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`site/`、`data/`、requirements、`mise.toml`、`log/sessions/`、`tests/validation_groups.json`、ほかの章、`src/Python/`。

## 見つかった不具合（手元・ブラウザ）

13 本・61 部品のうち、出力が変わらない部品は 0 件。表示の誤りが 4 件（3 本）。

| ノート | 不具合 | 原因 | 直し方 |
| --- | --- | --- | --- |
| identify | 窓 1800 s（4 点）で、種 9 などで ZeroDivisionError（窓 1800・3600 s、倍率 5 通り、種 0〜59 の 600 通りを走査して 79 通り）。`marimo run` では結果が空白 | 減衰つきガウス・ニュートン法で G が 0 になり、目的関数の `1/g` が落ちる | `window_fit` が捕まえて `failed`、種の表に「推定できない」。試験を 1 件足し、直す前に失敗することを確かめた |
| search | 対話 1 の表が生の `\|` で出る | `"\n".join(` の先頭が 0 字下げで、表の先頭の行が 8 空白のまま残った | `"\n        ".join(` |
| sweep（2 か所） | 段落がコードブロックで出て `` ` `` が生で見える | 0 字下げの表の文字列に、8 空白の f-string をつないだ | 字下げなしの文字列 |

静的な検査（`tests/marimo_strict.py`、S101）は表の行と地の文を見ていなかった。「空行の直後の行が 4 空白以上」を足し、直す前の search・sweep で失敗し、直した後に通ることを確かめた。

## 検証

数字で書く。実行した（手元・ブラウザ）と未実行を分ける。

- ブラウザの確認（`scripts/marimo_browser_check.py`、実行した・手元・ブラウザ、直した後の 4 回目の全件。途中の 3 回で不具合と検査の穴を直した）: ノート 13 本、部品 61（slider 25、dropdown 24、number 4、checkbox 2、multiselect 1、run_button 5）、出力が変わったもの 61、既定に戻して最初の出力に戻ったもの 56（ボタンを除く全部）、図 19 枚（すべて軸・文字・系列あり）、例外 0、生の Markdown 0、不具合 0。
- ボタンの所要（押してから結果が出て落ち着くまで。待ちの約 0.7 秒を含む）: step_control 1.1 秒、sweep 2.0 秒、constrained 2.5 秒、identify 3.8 秒、search 4.2 秒。読み込み 4.1〜5.0 秒。スライダーの再計算は多くが 1.2 秒（待ちの下限）、最大は search の「成功率を数える種の数」の 4.1 秒（種 200 個）。
- 試験用の負例（実行した）: 結びついていないスライダーは「変化なし」として、例外を起こすノートは例外・空白として、検出された。
- スクリーンショット 13 枚を撮って目で見た（コミットしない）。search の表が生の `|` で出る不具合は、これで気づいた。
- `tests.test_marimo_dd_optimization`: 31 件 OK（前 30 件）。`tests.marimo_strict`（`.venv-marimo`）: 3 件 OK。
- `scripts/validate_all.py`（core）: PASS=810 FAIL=0 SKIP=0（204 秒）。
- `mise run marimo:check`: 49 本を実行、`marimo check` 通る、`marimo_strict` 3 件 OK。
- `mise run site:check`: 14 件 OK。
- `scripts/build_figures.py --check`: 38 モジュール、362 ファイル、差分 0、誤り 0。
- `scripts/build_slides.py`: 36 章 489 枚。`build_catalog.py build`: `catalog/` に差分なし。
- 27 章の字数（`inventory.py` の `prose_chars`）: 3424 から 3424（上限 3500）。
- `scripts/validate_repository.py`、`check_docs.py`（リンク切れ 0）、manifest: 最後のコミットで確かめた（下の「最終」）。
- 未実行: ブラウザの確認の CI（入れない方針）。章のノート `ch*.py` 36 本のブラウザ確認（omc を動かすボタンがあるので、今回は dd のみ）。スライダーのマウスのドラッグ。
- CI（GitHub Actions）の結果: S153 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 章のノート（`ch*.py`）のブラウザ確認。omc を押さない形にする。
- 27 章の図解（Excalidraw と SVG）の「Rumoca は手元に無い」。書き出しに esm.sh への通信が要るので触っていない。
- ブラウザの確認を CI に入れるか（既定: 入れない）。
