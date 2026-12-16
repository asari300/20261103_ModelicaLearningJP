# S154 `marimo-chapters-browser-check`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s154-marimo-chapters-browser-check` |
| worktree | `.git-worktree/s154-marimo-chapters-browser-check` |
| Phase | 教材（marimo） |
| セッション文書 | `doc/sessions/S154-marimo-chapters-browser-check/` |
| セッション記録 | 親がコミットする（`log/sessions/`） |

## 依頼

S153 が掘り下げ資料のノート 13 本でやったブラウザの確認を、章のノート（`src/marimo/ch*.py`）36 本にも回し、壊れているものを直す。omc など外部の道具を起動するボタン・重い計算のボタンは押さない（押さない部品の見分け方を先にノートを読んで決め、スクリプトに最小の仕組みを足し、除いた部品を一覧にして報告する。手元に omc があっても押さない）。それ以外の入力部品は、出力の変化・既定値への復帰・セルの例外なし・図が空でないことを確かめる。1 本ずつ順に。各ノート 1 枚のスクリーンショットを一時フォルダに撮って見る。不具合は原因を特定して直す（既定値の数字・CSV・既存の試験の期待値、`src/Python/` の挙動、章の本文は変えない）。静的に見つかる型は `tests/marimo_strict.py` に検査を足す。`src/marimo/README.md` の実行の行を、章のノートにも使えることが分かるように直す。

## 決めたこと

- 押さない部品は、ノートを読んで決めた。`run_button` が `omc` を動かすのは 05・08・09・10 章の 4 つで、ラベルがすべて「omc で … を実行する」。スクリプトに `--skip-label 語`（ラベルに語を含む `run_button` は押さない。結果に「押さなかった」と出る）を足し、`--skip-label omc` で回した。
- 章のノートにある部品の種類に合わせ、radio・text・`mo.ui.array` の中身（shadow DOM にあるので Playwright の locator で集める）を動かせるようにした。
- 図の判定は「空でないこと（文字 1 つ以上、系列 1 つ以上）」だけにした。S153 の基準（軸 2 本・文字 3 つ）では、章の素朴な折れ線（01・05・32・36 章）が不具合になった。4 枚とも図だけの画像を撮って目で見て、描けていることを確かめた。
- 部品の所のスクリーンショットも撮る（図の所と合わせて 2 枚）。最初は `marimo-ui-element` 自体を表示に出そうとして大きさ 0 で外れ、さらにページ右上の「…」ボタンに当たったので、`marimo-ui-element` の中の部品に絞った。
- 直し方の判断: 14 章の抽気 0 kg/s は、`src/Python/` を変えず、ノートで例外を捕まえて理由を表示する（S153 の identify と同じ流儀）。28 章は、`build()` を呼ぶ代わりに、表の 4 値を同じ関数で直接出す。10 章は `steps=` で値の一覧を渡す。30 章は `array.vstack()`。
- 02 章と 19 章は、開いたときに `omc --version`（版の表示だけ）を 1 回呼ぶ。ボタンではないので除かず、動いたままにした。

## やったこと

- 新規: `doc/sessions/S154-marimo-chapters-browser-check/{slides.html,解説書.md}`、この作業記録。
- 変更: `scripts/marimo_browser_check.py`（radio・text・array、`--skip-label`、図の判定、2 枚目のスクリーンショット）、`src/marimo/ch10_room_control.py`（スライダー 1 行）、`src/marimo/ch14_rankine_balance.py`（例外の表示 5 行）、`src/marimo/ch28_controls_step.py`（表の 4 値）、`src/marimo/ch30_priority_array.py`（1 行）、`src/marimo/README.md`（実行の行）、`tests/marimo_strict.py`（検査 2 つ）、`doc/sessions/README.md`・`doc/plan/rebuild.md`（各 1 行）。
- 触っていない: `catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`site/`、`data/`、`book/`、requirements、`mise.toml`、`log/sessions/`、`tests/validation_groups.json`、`src/Python/`。

## 見つかった不具合（手元・ブラウザ）

36 本・84 部品のうち、出力が変わらない部品は 0 件。直す前の最初の全件の実行は不具合 26 件（所要 885 秒）で、内訳は、図の判定が厳しすぎた 4、10 章の戻らない出力 2、14 章の例外の行 4、28 章の例外の行 16。本当の不具合は 4 本のノートの 4 種類。

| ノート | 不具合 | 原因 | 直し方 |
| --- | --- | --- | --- |
| 30 章 | 配列の部品が `"array": [ 4 Items` の JSON の木で出る | `mo.ui.array` を `mo.hstack` にそのまま入れた | `row_ops.vstack()` など |
| 10 章 | 外気温を動かすと 278 K になり、既定の 278.15 K に戻れない | `slider(273.15, 283.15, step=1)` は値が step の桁に丸められる | `steps=[…]` |
| 14 章 | 抽気 0 kg/s で ZeroDivisionError、結果が空白 | 図のモジュールの比が 0 ÷ 0 | 例外を捕まえて理由を表示 |
| 28 章 | Kp 0.5 以上で例外（0.5〜0.9 が TypeError、1.0 が AssertionError）。演習の 0.938 K が出ない | `build()` の自己検査と、`None` の書式 | 表の 4 値を `p_offset`・`simulate`・`metrics` で直接出す |

## 検証

数字で書く。実行した（手元・ブラウザ）と未実行を分ける。

- ブラウザの確認（`scripts/marimo_browser_check.py src/marimo/ch*.py --skip-label omc`、実行した・手元・ブラウザ、直した後の全件。所要 905 秒）: ノート 36 本、部品 84（slider 43、dropdown 34、radio 2、text 1、run_button 4）、出力が変わったもの 80、既定に戻して最初の出力に戻ったもの 80、押さなかったもの 4、図 60 枚（すべて空でない）、例外 0、生の Markdown 0、不具合 0。
- 押さなかった 4 つ: 05 章「omc で RC を実行する」、08 章「omc で SpringMass と HeatCapacity を実行する」、09 章「omc で FluidCircuit を実行する」、10 章「omc で RoomControl を実行する」。
- 手元の Python で、`build()` を呼ぶ 6 本の格子全体を呼び直した（実行した）: 09 章 231、10 章 77、14 章 189、15 章 63、32 章 13、33 章 50 通り。失敗は 14 章の抽気 0 の 9 通りだけ（直した）。28 章は、既定と `build()` が通る 2 組で、直した表の 4 値が `build()` と同じ。Kp = 0.5 で偏差 0.938 K。
- スクリーンショットを、全ノートで図の所と最初の部品の所の 2 枚ずつ撮って目で見た（コミットしない）。30 章の JSON の木は、これで気づいた。
- 静的な検査: `ArrayDisplayTest`・`SliderGridTest` は、直す前の 30 章（3 件）・10 章（1 件）で失敗し、直した後に通ることを確かめた。
- `mise run marimo:check`: 49 本を実行、`marimo check` 通る、`marimo_strict` 7 件 OK（前 3 件）。
- `scripts/validate_all.py`（core、実行した）: PASS=810 FAIL=0 SKIP=0（207 秒）。core の試験は足していない（足した検査は marimo が要るので `marimo_strict` に置いた）。
- `check_docs.py`: リンク切れ 0（文書 611 件、相対リンク 1619 件）。スライドのデッキはすべて OK。
- `scripts/validate_repository.py`: 0 件。`scripts/build_figures.py --check`: 38 モジュール、362 ファイル、差分 0、誤り 0。`scripts/build_slides.py`: 36 章 489 枚、差分なし。
- `mise run site:check`: 14 件 OK。
- manifest: 最後のコミットで作り直して `verify`（下の「最終」）。
- 未実行: omc を動かす 4 つのボタンの押下、ブラウザの確認の CI、スライダーのマウスのドラッグ。
- CI（GitHub Actions）の結果: S154 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 押さなかった omc のボタン 4 つを手元の omc で押して確かめるか（既定: 押さない）。
- ブラウザの確認を CI に入れるか（既定: 入れない）。
- 14 章の抽気 0 kg/s を図のモジュール側で扱うか（既定: ノートの表示で扱う）。

## 最終

- 作者メール: `git log main..HEAD --format=%ae` は noreply だけ。ステージした差分の漏洩検査（`/home/`・メール・トークン）: 新しく足した行に該当 0 件。
- manifest: `scripts/handoff.py build --base "$(git rev-parse HEAD)"` → `verify` を、最後のコミットで実行（1760 ファイル）。
