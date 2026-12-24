# S213 `curriculum-gap-audit`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s213-curriculum-gap-audit` |
| worktree | `.git-worktree/s213-curriculum-gap-audit` |
| Phase | 保守（教材の網羅性の監査） |
| セッション文書 | `doc/sessions/S213-curriculum-gap-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

教材の全体（36 章・掘り下げ 77 ページ・付録・演習）を、初学者から専門家までに要るのに無い、または浅い主題の面から監査する。報告と台帳だけを作り、`book/`・`src/` は変えない。

## 決めたこと

- 主題は物差し（言語仕様 3.6・Modelica by Example・OpenModelica の手引き・Buildings・建築研究所・IBPSA）から立て、`book/`（`references.md` を除く）を別の語 3 つ以上で数えた。「無」は探した語の全部が 0 件のものだけ。
- 候補は章に足さず、新しい系列の案（A 熱流体・設備、B Modelica 言語、C 制御、D 検証・運用、E 連携）にした。章は上限を超えているか上限ぎりぎりで、余裕は 10 章と 34 章だけ。
- 冷媒の物性は MSL 同梱の R134a で足りる。CoolProp は提案しない。
- ASHRAE（HTTP 403）と SHASE（接続できず）は回避も再試行もせず【未確認】。
- ユーザーと決めたことは無い。所有者の判断が要る 10 件は、既定を付けて報告に書いた。

## やったこと

- 報告 `doc/audit/2026-12-25-curriculum-gaps.md`、出典の一覧 `doc/research/sources-curriculum-gaps-2026-12-25.json`（9 件）、`data/curriculum-gaps-2026-12/{coverage,candidates,feasibility}.csv`、試験 `tests/test_curriculum_gaps.py`（`tests/validation_groups.json` の core に 1 行）。
- セッション文書、索引の行（`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md`）、yomiyasu の記録。`book/`・`src/`・`catalog/`・`.github/`・`doc/plan/book.md` は変えていない。

## 検証

- 地図 111 行（有 28・浅 42・無 41）。候補 39 件（高 13・中 17・低 9、86 ページ）。系列は A 17 件・B 10 件・C 4 件・D 5 件・E 3 件。
- 実行した確認（手元、omc 1.28.0-dev.beta.2。教材と CI は 1.27.2 で未実行）: 12 件成功（F01〜F12）、試し方の誤り 1 件（F13）。値は表と照合していない。
- 取得: 200 が 6 件（G01〜G06）、403 が 1 件、接続不可 1 件。ほかに手元のライブラリの一覧（G09）。
- 試験 `test_curriculum_gaps`: 18 件 OK（約 0.4 秒、SKIP 0）。
- `check_docs.py`: スライド OK（S213 を含む）、リンク 文書 859 件・相対リンク 1978 件・切れ 0 件。`validate_repository.py` 0 エラー、`build_catalog.py build` で `catalog/` の差 0。
- core 全体（`scripts/validate_all.py`）: main f6c38db の上（main は動いておらず取り込みは Already up to date）で、最後の直しのあとに 1 回実行して PASS=1715 FAIL=0 SKIP=0 EXPECTED_FAIL=0。ほかの `validate_all.py` が走っていないことを確かめてから回した。この後の変更は作業記録のこの欄と `handoff/manifest.json` だけ。
- 差分（main...HEAD、1235 行）の漏洩検査: ログイン名・ホスト名・`/home/`・メール・トークン・課金や支払いの語に当たり 0 件。`git log main..HEAD --format=%ae` は noreply のみ。`data/curriculum-gaps-2026-12/` の 3 ファイルは追跡され、無視されていない。
- yomiyasu（3.4.1）: 報告に run `20261224T222902Z-0f12c4f7`、verify 合致。lint ERROR 2 件と文末のコロン 1 件だけ直した。「版」を「バージョン」に替えていない。
- CI: S213 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 所有者の判断 10 件（報告の「所有者が決めること」）。
- ASHRAE・SHASE の一次資料は未取得。値の照合をしていない確認が多い。
