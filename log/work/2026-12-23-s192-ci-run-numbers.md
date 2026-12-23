# S192 `ci-run-numbers`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s192-ci-run-numbers` |
| worktree | `.git-worktree/s192-ci-run-numbers` |
| Phase | 保守（章の本文と実行の記録の整合） |
| セッション文書 | `doc/sessions/S192-ci-run-numbers/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

教材が「CI の run ○○ の値」と書いて数字を引く約 70 か所（章だけで 24 種類の run）を、その run のログに当てる。一致しないものは先に失敗する試験で再現してから最小に直す。ログは 90 日で消えるので、証拠の行をリポジトリに写す。古い run から。

## 決めたこと

- 範囲は章に限らず、演習・掘り下げ・付録・入口・README・STATUS・`src/**/README.md`・ノート・図解のソース・図のコードが run の番号を引く行を機械で拾った（386 行、39 種類）。日付つきの記録（`log/work/`・`doc/sessions/`・日付つきの `doc/reports/`・`doc/audit/`・`doc/research/`・`doc/plan/` の過去の行）と生成物（`.html`・`slides/`）は拾わない。
- 写し方は、ログの行を CSV（`ci_log_lines.csv`、253 行、106 量）に、教材の書き方を `ci_doc_forms.csv` に置き、試験が「ログの値を教材の有効数字に丸めた値が書き方と合う」「値の形のある文が引く run は、その値がログにある run だけ」を見る。S189・S190・S191 の `data/` は参照だけで重ねない。
- run の中身が試験の assert や step の成功に依る数字は、台帳に「ログに出ない量」と書く（lang の 1e-9 K、連成の単調な上昇、Rumoca の exp(−1)・1.86e-7 など）。誤りではない。
- 48416949005 は 7 回目の試行まである。1〜6 回目は `precice` が開始されず（step なし、3 s 前後で failure。理由は教材の範囲外）、7 回目（2026-12-16）は開始して download-artifact で失敗した。README が書くのは 1〜6 回目なので、7 回目を括弧で足した（既定。残すかは判断待ち）。
- 44457222808 の「HTTP 200」はログに出ない（`<!DOCTYPE html>` が bash に流れ exit 2 まで）。README と STATUS は「HTML を受け取り（`curl -f` は成功。HTTP の状態はログに出ない）」に直した（`ci.yml` のコメントにも同じ語があるが、`.github/` は触らない範囲なので触っていない）。
- 保持期間は設定を変えない。

## やったこと

- 新規: `data/ci-run-numbers-2026-12/`（4 つの CSV と `provenance.md`）、`doc/audit/2026-12-23-s192-ci-run-numbers-ledger.md`、`tests/test_ci_run_numbers.py`（15 件、`tests/validation_groups.json` の core に登録）、セッション文書、`doc/yomiyasu/2026-12-23-S192-ci-run-numbers.md`、索引 1 行ずつ（`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md`）。
- 直した場所: `doc/reports/STATUS.md:15`（17〜18 分 → 18〜19 分。openfoam は 1158 s、precice は 1066 s。HTTP 200 の書き方）、`book/chapters/29-modbus.md:174`（「S008 の run 44459563568」→「run 44459563568」）、`src/Python/controls/thermal_closed_loop.py:52`（2 K の差を 42460275835 だけに。42460129162 のログに first の欄は無い）、`README.md:79`（7 回目の試行）・`README.md:150`（HTTP の状態）。
- 字数: 29 章 5453 → 5448（上限 5000 を超えている章。増やしていない）。削った文は無い。ほかの章は変えていない。
- 日付つきの記録（`doc/sessions/S016-*`・`S008`・`log/work/` など）の古い run の言及は、当時の記録なので直していない。

## 検証

- 先に失敗する試験: 直す前に、29 章の S008 の組み合わせ、STATUS の分数、コードのコメント、README の 7 回目、HTTP 200 の 5 件が落ちた（ほかの 2 件の失敗は試験の正規表現の誤りで、試験側を直した。試験を弱めて通してはいない）。直したあとは 15 件成功（約 6 秒）。
- ログの取得: `gh run view <run> --job <id> --log` を 1 ジョブ 1 回（39 ログ）、失敗した run の 1 回目の試行は `gh api …/jobs/<id>/logs`。API の上限（core 5000 回/時）には届かず、403・429 は出ていない。
- 台帳 194 行: 合う 185、数字が違う（直した）1、run が違う（直した）2、ログに出ない量 4、ログに出ない量（直した）2、ログが読めない 0。
- 保持期間: `{"days":90,"maximum_allowed_days":90}`。一番古い run は 2026-11-08 で、そのログは 2027-02-06 ごろ（作成から 90 日）に消える。
- 結果の区分: ログを読んだ run は 26（36 ジョブ）で、すべて GitHub Actions の実ログ。ログを読まず `gh run view --json` の成否だけを見た run は 11（42458773915・42465100400・42474954787・44449999172・44451724135・46897821491・46904892717・46907461132・48414584544、S191 が写した 42465933711、S190 が読んだ 51244138043）。手元の実行は、台帳の検査と試験だけ（omc・CFD・実機は動かしていない）。
- 失敗・取り消しの run を引く文は 10 run（42460129162・42460275835・42461476413・42465933711・42466173046・44449999172・44451724135・44454478529・44457222808・48416949005）。どれも文は失敗を失敗と書いている。
- 手元の検査: core `validate_all.py` PASS 1255 / FAIL 0 / SKIP 0（`test_ci_run_numbers` 15 件を含む。main は S191 のまま動いておらず、マージ済みの状態と同じ）。`check_docs.py`: リンク 1896 件中の切れ 0 件、デッキ OK。`validate_repository.py`: 0 errors。`build_figures.py --check`: 46 モジュール 491 ファイル、差 0、エラー 0。`build_slides.py`: 36 章 489 枚（29 章だけ変わった）。`build_catalog.py build`: `catalog/` に差なし。site（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` → `npm run build` → `tests.test_site_build`）: 164 ページ、15 件成功。marimo・ブラウザの検査は、ノートを変えていないので未実行。
- ステージした差分の漏洩検査（`/home/`・ログイン名・ホスト名・メール・トークン。写したログの行を含む 1822 行）: 0 件（試験の正規表現の文字列 1 行を除く）。
- CI: S192 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 保持期間を延ばすか（上限は 90 日。設定は触っていない）。既定は変えない。
- `t_run` は 12 s のまま（S191 から。判断待ち）。omc の外の 6.98 s の内訳は step の計時が要る（S191 から）。
- README の 7 回目の試行の書き足しを残すか。既定は残す。
- `.github/workflows/ci.yml` のコメント（208 行）に「HTTP 200」がある。`.github/` は触らない範囲なので触っていない。
- 差し戻し（親の漏洩検査）: 所有者のアカウントの私的な状態（run 48416949005 の `precice` が開始されなかった理由）を、今の状態の文書・S192 の文書・`data/ci-run-numbers-2026-12/` から外し、開始されなかった事実と step が無いことだけにした。再発を防ぐ試験 2 件（`NoPrivateAccountStateIsWritten`）を足した。日付つきの過去の記録（S118 のスライド・解説書・作業記録・索引の行ほか）に残る同じ記述は直していない。所有者の判断待ち。
