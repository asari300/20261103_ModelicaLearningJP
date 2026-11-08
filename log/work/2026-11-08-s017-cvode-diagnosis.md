# S017 `cvode-diagnosis`

| | |
| --- | --- |
| 日付 | 2026-11-08 |
| ブランチ | `feature/s017-cvode-diagnosis` |
| worktree | `.git-worktree/s017-cvode-diagnosis` |
| 段階 | 再構築 4（監査の残り） |
| セッション文書 | `doc/sessions/S017-cvode-diagnosis/` |
| セッション記録 | コミットしていない（S003 と同じ。ユーザーの判断待ち） |

## 依頼

「このまま JST20:00 まで進めて」の続き。S016 で【未確認】とした、CVODE 版の FMU の閉ループに残る 0.0127 K の原因を調べた。

## 決めたこと

- `verify_results.py` に `diagnose_input_step` を足した（出力だけ、合否に入れない。失敗しても `diagnose failed` と出すだけ）。
- 結論は、誤差の入り方（事実）と原因（推定【未確認】）を分けて書いた。
- README・STATUS・HANDOFF・32 章の「原因は【未確認】」を診断の結果に置き換え、32 章のスライドを生成し直した。

## やったこと

- 変更: `src/Modelica/verify_results.py`、README、STATUS、HANDOFF、`book/chapters/32-integration.md`、`slides/chapters/32-integration.html`、計画（S017 の行、yomiyasu は `S018〜`）、索引。
- 追加: セッション文書、この作業記録。

## 検証

- CI run 42460846215（`workflow_dispatch`、feature）: 8 ジョブすべて成功。診断の数字は解説書の表。
- 手元: `mise run check` で core PASS 60 / FAIL 0 / SKIP 0（S015 の後）、`validate_repository.py` 0 errors、`build_slides.py` 36 章 384 枚、`check_docs.py` リンク 219 件中の切れ 0、render の問題 0。

## 残したこと

- 原因の確定（OpenModelica の FMU の CVODE の扱いを読む）。
