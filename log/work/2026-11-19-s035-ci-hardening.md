# S035 `ci-hardening`

| | |
| --- | --- |
| 日付 | 2026-11-19 |
| ブランチ | `feature/s035-ci-hardening` |
| worktree | `.git-worktree/s035-ci-hardening` |
| Phase | 運用（監査 2026-11-19 の指摘 9・10） |
| セッション文書 | `doc/sessions/S035-ci-hardening/` |
| セッション記録 | 親（統合役）が `log/sessions/` に入れる |

## 依頼

CI の apt 鍵の信頼（指摘 9）と、`| tee` が終了コードを隠すこと・`timeout-minutes` が無いこと（指摘 10）を直す。いま通っている 12 ジョブの挙動は変えない。

## 決めたこと

- pipefail は、パイプのある 8 step に `shell: bash` を足して入れる。公式の文書で、指定なしは `bash -e {0}`、`shell: bash` は `-eo pipefail` と確かめた（2026-11-19）。
- `apt-cache … | head -3` は pipefail で SIGPIPE になり得るので `sed -n 1,3p` に替えた。
- `omc` は .mos の中の失敗では 0 を返し、ファイルが無いと 1 を返す（手元の 1.27.2）。だから pipefail で緑の run が赤にならない見込み。
- `timeout-minutes`: 10 分を下限に、precice-openfoam 15、openfoam 30、buildings 15。実測は main の 4 run（2026-11-08）。
- 指紋の照合は OpenModelica の 2 ジョブだけ（公式の告知に指紋がある）。OpenFOAM Foundation・ESI は公式が指紋を公開していないので【未確認】のまま照合しない。

## やったこと

- `.github/workflows/ci.yml`: 全 12 ジョブに `timeout-minutes`、8 step に `shell: bash`、env `OPENMODELICA_KEY_FPRS` と照合処理（2 ジョブ）、コメント。
- `tests/test_ci_workflow.py`（3 テスト）と `tests/validation_groups.json` に 1 行。
- `doc/adr/0003-toolchain-and-ci.md` に付記 1 行、`doc/sessions/S035-ci-hardening/`。

## 検証

- `tests/test_ci_workflow.py`: 3 件 OK。直す前の ci.yml（`git show HEAD:…`）に同じ検査をかけると 22 件の指摘（timeout 12、pipefail 8、指紋 2）、直した後は 0 件。
- 構文: PyYAML で ci.yml を読み 12 ジョブ・`timeout-minutes` 全部あり。actionlint 1.7.12 は警告 0（直す前も 0）。
- 実行した: 手元の `omc` 1.27.2 の終了コードの確認、公式の告知と手元で取得した `openmodelica.asc` の指紋の読み取り（主鍵 2 本）、`gh run view`（読み取りのみ）。
- **CI での確認は未実行**（親が main に入れた後の run で確かめる。push も `workflow_dispatch` もしていない）。
- `check_docs.py`: 下の「仕上げ」の欄に記す。
- `mise run check` は回していない（持ち分外。重い検査を避ける指示）。

## 残したこと

- OpenFOAM Foundation・ESI の鍵の指紋の照合【未確認】。
- Foundation の鍵が `trusted.gpg.d` に置かれること（apt 全体の信頼）。
- `build.openmodelica.org/apt` の InRelease の署名鍵【未確認】。
- 動く tag（`actions/*@vN`、`jdx/mise-action@v5`、`erlef/setup-beam@v1`）の固定。
- 索引・計画・manifest は統合役が書く。

## 仕上げ

- `check_docs.py`: デッキ S035 含め全 OK（S035 は OK）、リンク 369 件中の切れ 0 件（文書 140 件）。
