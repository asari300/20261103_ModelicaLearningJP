# S233 `ci-omc-archive`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s233-ci-omc-archive` |
| worktree | `.git-worktree/s233-ci-omc-archive` |
| Phase | CI の保守 |
| セッション文書 | `doc/sessions/S233-ci-omc-archive/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が記入） |

## 依頼

main の CI（run 51772843343）で `buildings`・`openmodelica`・`ibpsa-aixlib` が「OpenModelica 1.27.2 を入れる」で落ちた。OpenModelica の apt の `release` の索引が 2026-12-25 10:14 GMT に 1.28.0 だけになったため。omc は 1.27.2 のまま、取得元を版ごとの保管庫に替える。

## 決めたこと

- 取得元は `https://build.openmodelica.org/omc/builds/linux/releases/1.27.2/ noble release`（末尾の `/` あり。`apt-get update` が通る形を手元で確かめた）。固定 `omc=1.27.2-1 omlibrary=1.27.2-1`、鍵の取得元、指紋の照合は変えない（既定。1.28.0 へ上げるかは所有者の判断待ち）。
- 章は変えない。`book/chapters/02-environment.md:102` は公式ページへの案内と CI の `omc=1.27.2-1` の記述で、今も正しい。章に apt の手順そのものは無い。
- `precice` ジョブが skipped だったのは `needs: openmodelica`（`.github/workflows/ci.yml:123`）のため。

## やったこと

- `.github/workflows/ci.yml` の 3 か所（`deb … noble release` の行。370〜371・429〜430・643〜644 行）を替え、各行の直前に注を 1 行。
- `tests/test_ci_workflow.py` に `OpenModelicaArchiveSource`（3 件）。古い `ci.yml`（main の e05b519）では `omc_source_problems` が 6 件を返し、新しいものでは 0 件（先に失敗を確かめた）。
- `doc/adr/0012-omc-1-27-2-from-release-archive.md`、`doc/sessions/S233-ci-omc-archive/`、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/` に各 1 行。
- 調べて直さなかった所: `scripts/`・`mise.toml`・`doc/setup/`・`README.md`・`book/` に同じ取得元は無い（`grep`）。過去の記録（`log/`・`doc/sessions/`・`doc/research/`）は当時の事実なので直していない。

## 検証

実行した（手元、何も入れず・root なし・一時の `GNUPGHOME` と一時の apt の設定）:

- 鍵の主鍵の指紋 2 本は `OPENMODELICA_KEY_FPRS` と同じ。`gpg --verify Release.gpg Release` は 5DE8…B30A で Good signature。`Packages.gz`（6309 バイト）の SHA256 は `Release` の記載と一致。
- `apt-get update` 終了コード 0、`apt-cache policy` の候補は `omc`・`omlibrary`・`omc-common`・`libomc`・`libomcsimulation` の 5 つとも `1.27.2-1`。5 つの deb に HTTP 200。
- 未実行: `apt-get install`（保管庫だけの一時の設定では Ubuntu の依存を解決できないため、`-s` はシミュレーションで `clang` などが入れられないと止まった）。

試験:

- `tests.test_ci_workflow`・`tests.test_ch02_environment`・`tests.test_modelica_ibpsa_aixlib_check`: 80 件 OK（unittest、`.venv`）。
- `build_slides.py`: 36 章 / 489 スライド、差 0。`build_catalog.py build`: 差 0。`validate_repository.py`: 0 件。`check_docs.py`: 切れ 0 件、スライド OK。
- core（`validate_all.py`）: PASS 2129・FAIL 0・SKIP 0（1112 秒。main の 2126 に新しい 3 件）。main（S231 取り込み後）を合わせた状態で PASS 2156・FAIL 0・SKIP 0（1185 秒）。
- CI: S233 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- CI は未確認（親が push のあとで確かめる）。
- 1.28.0 へ上げるか、deb を `actions/cache` に置く備えを足すかは所有者の判断待ち（既定は上げない・足さない）。
- 公式の Linux の案内どおりに入れる読み手は、今は 1.28.0 になる（02 章は版を 1.27.2 と書く）。章は変えていない。
