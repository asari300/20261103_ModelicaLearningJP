# S033 `openfoam-checks`

| | |
| --- | --- |
| 日付 | 2026-11-19 |
| ブランチ | `feature/s033-openfoam-checks` |
| worktree | `.git-worktree/s033-openfoam-checks` |
| Phase | 運用（S031 監査の指摘への対応） |
| セッション文書 | `doc/sessions/S033-openfoam-checks/` |
| セッション記録 | 親が `/finish-session` で作る |

## 依頼

S031 の監査の指摘 3（NaN の見逃し）、4（`precice-slab/run.py` の待ち）、7（ZeroDivisionError）、13（`heater.py` の cwd 依存のパス）を、失敗する試験で再現してから直す。

## 決めたこと

- `numbers()` は `src/Python/openfoam/field_adapter.py` に 1 つだけ置き、`number()` を通す。`solid-slab/check.py` の T、`room.csv`、`coupling.jsonl` も同じ検査にした。不合格は `ValueError`（非 0）。
- 指摘 4 は `src/Python/precice/run.py` の `wait_both` を `importlib` で読んで使った（共有の場所へは移さない。最小の変更）。
- 指摘 7 は `drift_ratio()` を `verdict` と表示で共有した。
- 持ち分の外（`doc/sessions/README.md`、`doc/plan/rebuild.md`、`README.md`、`handoff/`、`slides/`）は触っていない。manifest の作り直しは親に任せる。

## やったこと

- `src/Python/openfoam/field_adapter.py`、`src/OpenFOAM/solid-slab/{check,check_coupling}.py`、`src/OpenFOAM/precice-slab/{check,run}.py`、`src/Python/precice/heater.py`。
- 試験: `tests/test_openfoam_{slab_check,coupling_check,precice_check}.py` に 6 件、`tests/test_precice_launchers.py`（新規、`validation_groups.json` の core に登録）に 2 件。

## 検証

- 直す前: 足した 8 件がすべて落ちた（NaN は `ValueError not raised`、割り算は `ZeroDivisionError`、`run.py` は 60 秒待ち、`heater.py` は設定が見つからない）。
- 直した後（実行した）: `test_precice_launchers`・`test_openfoam_{slab_check,coupling_check,precice_check,convergence,field}`・`test_precice_wait_both` の 7 ファイル 34 件 OK。
- `scripts/validate_repository.py`: 0 件のエラー。
- `check_docs.py`: S033 のデッキ OK / リンク 368 件中の切れ 0 件。
- 合成 fixture: 合成の T・`room.csv`・`coupling.jsonl`、偽の `blockMesh`・`fmiprecice`・`laplacianFoam`、偽の `precice`・`numpy`。
- 未実行（CI で確かめる）: 実 OpenFOAM の `openfoam` ジョブ、実 preCICE の `precice-openfoam` ジョブ（実 `room.csv` が `number()` を通ること）。`mise run check`・`lang:test`・manifest・漏洩検査は回していない（親が行う）。CI の run の ID は未取得。

## 残したこと

- `precice-slab/run.py` の 2 つ目の `Popen` が失敗したとき、1 つ目が残る（起きにくいので未対応）。
- 実 CFD の成功は CI の結果で確かめる。
