# S276 `ci-openmodelica-timeout`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s276-ci-openmodelica-timeout` |
| worktree | `.git-worktree/s276-ci-openmodelica-timeout` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S276-ci-openmodelica-timeout/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

main の run 52509959547 で `openmodelica` ジョブが `timeout-minutes: 20` に当たって cancelled になった。実測から値を決めて上げる。

## 決めたこと

- `.github/workflows/ci.yml` の `openmodelica` の `timeout-minutes` を 20 から 45 に上げた（この 1 行だけ）。
- 値の根拠は、速い run の step 826 s × ばらつきの比 1.43（実測の最大）+ 言語のページが 28 になるまでの伸び 700 s（速い run）、で最悪 37.6 分、余裕 1.2 倍で 45 分。式は解説書の 3 節。
- 原因は仕事量の増加ではなく、ランナーの速さのばらつき（同じ中身の run が 826 s と 1141 s 以上）。
- 親のブリーフの「残りは `dd_solver_*` と `tests.marimo_strict`」は、ログと違った。83 本の最初の通しは 11:34:29 に終わっており、打ち切られたのは `tests.marimo_strict` の 2 度目の通し（言語の `units` の途中）。
- 直していない無駄: `MarkdownIndentTest` が STRICT のまま全ノートを再実行し、omc のセルを 2 度動かす（step の 46%）。次のセッション。

## やったこと

- `.github/workflows/ci.yml`（1 行）、解説書・スライド、索引の 1 行、計画の 1 行。教材（`book/`）に run の番号は無いので `ci_runs.csv` は変えない。

## 検証

- 実測: 3 つの run（52503098724・52509959547・52511427736）のログを `gh run view --log` で取り、`ran` の行の時刻の差から 83 本ずつの所要を出した（保存は `data/cache/s276/`、コミットしない）。
- `ci.yml` を読む試験 10 ファイル（`PYTHONPATH=tests` つき）の 180 件が通った（`tests.test_ci_workflow` を含む）。
- `check_docs.py`: リンク切れ 0（文書 1118 件、相対リンク 2372 件）。`validate_repository.py`: 0 件。
- CI: run の ID: 【親が記入】
