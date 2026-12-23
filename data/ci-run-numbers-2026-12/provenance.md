# CI の run の番号を引く数字の出どころ（S192、2026-12-23）

教材が「CI の run ○○ の値」と書く数字を、その run のログに当てて、ログの行を写したもの。台帳は `doc/audit/2026-12-23-s192-ci-run-numbers-ledger.md`、試験は `tests/test_ci_run_numbers.py`。

## ファイル

| ファイル | 中身 |
| --- | --- |
| `ci_log_lines.csv` | ログの行の写し（量の ID、run、日付、ブランチ、SHA、run の結論、ジョブ、ジョブ ID、step、ログの行番号、値、単位、行の原文、注）。量ごとに、ログに出た run の数だけ行がある |
| `ci_doc_forms.csv` | 教材での書き方（量の ID、教材の値の書き方、それを見つける正規表現）。試験は、ログの値を教材の有効数字に丸めた値が書き方と一致するかを見る |
| `ci_runs.csv` | 台帳が引く 39 run の結論・日付・ブランチ・SHA・ジョブ数・成功でないジョブ・試行の回数 |
| `ci_jobs.csv` | その 39 run の全ジョブの結論・開始時刻・所要秒・最初に成功しなかった step |

## 取り方

- 日付: 2026-12-23。
- ログ: `gh run view <run> --job <job_id> --log`、1 ジョブにつき 1 回、ジョブごとに数秒あけた。ログの列は `ジョブ<TAB>step<TAB>時刻 本文`。新しいログでは step の列が `UNKNOWN STEP` になるため、その行の step の名前は `.github/workflows/ci.yml` の step 名から補った。
- run・ジョブ: `gh run view <run> --json conclusion,headBranch,headSha,createdAt,jobs,workflowName`、`gh api repos/<owner>/<repo>/actions/runs/<id>`（試行の回数）。
- 1 回目の試行のログ: run 42466555449 は 1 回目の試行で `fmi` と `precice` が github.com の 504 で落ち、`gh run rerun --failed` の 2 回目で成功した。1 回目のログは `gh api --allow-escape-sequences repos/<owner>/<repo>/actions/jobs/<job_id>/logs`（`gh run view --job` は古い試行のジョブ ID にも最新の試行のログを返すため、使えない）。`ci_log_lines.csv` ではその行の `note` に「1 回目の試行」と書いた。
- run 48416949005 は 7 回目の試行まである。1〜6 回目は `precice` が開始されず（step なし、3 s 前後で failure。理由は教材の範囲外）、7 回目（2026-12-16）は開始して download-artifact で `modelica-fmus` が見つからず失敗した。`ibpsa-aixlib` ジョブの時刻は 1 回目のまま引き継がれる（再実行は成功したジョブの開始・終了と記録を引き継ぐ）。
- アーティファクトはダウンロードしていない。
- 写した行は、ログの原文のまま（時刻の接頭辞は除く）。ログイン名・メール・トークン・ホスト名・手元のホームのパスを含む行は写さない（作る側が止める）。

## 保持期間

- `gh api repos/<owner>/<repo>/actions/permissions/artifact-and-log-retention` の答え: `{"days":90,"maximum_allowed_days":90}`（2026-12-23 に確かめた）。90 日が上限で、設定は変えていない（`.github/` と設定は触らない）。
- 引いている最も古い run は 2026-11-08（42457703276 など）。そのログは 2027-02-06 ごろに消える（2026-11-08 + 90 日。ログの保持は run の作成からの日数で、正確な消える時刻は【未確認】）。run の結論・日付・SHA・ジョブの所要時間は `ci_runs.csv`・`ci_jobs.csv` に写してあり、ログの行は `ci_log_lines.csv` に写してある。消えたあとも試験はこの CSV だけで回る（ネットワークを使わない）。
- 2026-11-19 の run（44449999172 から 44459563568）は 2027-02-17 ごろ、2026-12 の run は 2027-03 ごろまで残る。

## 重ねていないもの

S189・S190・S191 が写した `data/chapter-fixes-2026-12/`・`data/chapter-run-status-2026-12/`・`data/simplehouse-run-time-2026-12/` は参照するだけで、同じ行を写し直していない。

## 写していないもの

- 試験の assert が根拠の値（lang の「1e-9 K 以内」など）、step の成功が根拠の事実（OpenFOAM の連成の単調な上昇）、ログに出ない量（Rumoca の exp(−1) との差など、CSV の行から計算した値）は、台帳に「ログに出ない量」と書いた。
- `.github/workflows/ci.yml` のコメントが引く run は範囲の外。
