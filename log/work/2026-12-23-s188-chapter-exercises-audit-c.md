# S188 `chapter-exercises-audit-c`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s188-chapter-exercises-audit-c` |
| worktree | `.git-worktree/s188-chapter-exercises-audit-c` |
| Phase | 保守 |
| セッション文書 | `doc/sessions/S188-chapter-exercises-audit-c/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

`book/exercises/25-*.md`〜`36-*.md`（12 ファイル、82 問）を独立の読み手として解き直し、誤りを最小に直し、監査報告と試験を足す。本文の誤りは報告だけ。

## 決めたこと

- 解答の数字の誤りは 0 件。直したのは、原因の取り違え（33 章）、並びの崩れ（28 章）、指す場所の違い（36 章）、広すぎる言い切り・記録の欠けた説明（25・26・27・28・32・34・35・36 章）。
- 本文（31 章・33 章）の食い違いは直さず、`doc/audit/2026-12-23-chapter-exercises-c.md` に位置・再現・字数の見積もりを書いた。
- 既定のまま進めた判断: 31 章の `decode_dpt9` の一文、33 章の「0.6 倍」の直し方（書き手の判断待ち）。

## やったこと

- 演習 9 ファイルの直し（25・26・27・28・32・33・34・35・36 章）。29・30・31 章は直し無し。
- 新規: `tests/test_chapter_exercises_c.py`（core、5 件）、`tests/ex_c_load.py`（読み込みの補助）、`doc/audit/2026-12-23-chapter-exercises-c.md`、`doc/sessions/S188-chapter-exercises-audit-c/`、`doc/yomiyasu/2026-12-23-S188-chapter-exercises-audit-c.md`。
- 登録・索引: `tests/validation_groups.json`、`doc/sessions/README.md`、`doc/plan/rebuild.md`、`doc/yomiyasu/README.md`。

## 検証

- `tests/test_chapter_exercises_c.py`: 5 件 OK、約 0.6 秒（実行した、手元）。照合した解答の数字 280 種類、照合されないもの 0。修正前の演習に戻すと 4 件落ちることを確認した。
- 実行した（手元）: 手計算、CRC16・DPT 9.001・優先度配列・SHA-256 の再計算、`extended.PID`・`adapters.py`・図のモジュール、solid-slab の 1 次元モデル。未実行: preCICE・OpenFOAM・Rumoca・FMPy・実機（CI の run を `gh run view` で読んだだけ）。omc は使っていない。
- CI の run ID（マージ後）: S188 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 閉じの検査（`validate_all.py` ほか）の件数は、最終報告に書く。

## 残したこと

- 本文の指摘 A（31 章、-2 字）と B（33 章、+10〜25 字、上限超過の章）は書き手の判断。
- 規則に反して 1 回だけ、標準入力から Python を実行した（拒否はされなかった。以降は使っていない）。
