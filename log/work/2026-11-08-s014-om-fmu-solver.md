# S014 `om-fmu-solver`

| | |
| --- | --- |
| 日付 | 2026-11-08 |
| ブランチ | `feature/s014-om-fmu-solver` |
| worktree | `.git-worktree/s014-om-fmu-solver` |
| 段階 | 再構築 3（連携） |
| セッション文書 | `doc/sessions/S014-om-fmu-solver/` |
| セッション記録 | コミットしていない（S003 と同じ。ユーザーの判断待ち） |

## 依頼

「このまま JST20:00 まで進めて」の続き。S012 で見つけた「OpenModelica の CS FMU は既定で陽的オイラー法」の続きとして、CVODE 版の FMU を作って比べた。並行して S015（OpenFOAM の連成）を同じ 1 体のサブエージェントが進めている。

## 決めたこと

- `verify.mos` の最後に `setCommandLineOptions("--fmiFlags=s:cvode")` と `buildModelFMU(..., fileNamePrefix="ThermalPlantCVODE")` を足した。教材の `export.mos` は変えない。
- `verify_results.py` に `check_fmu_cvode`: FMU の `resources/*_flags.json` に `cvode`、刻み 10 s で解析解と < 1e-3 K。
- `ci.yml` は変えない（S015 が持つ）。feature を push して `ci.yml` を手動実行した。

## やったこと

- 変更: `src/Modelica/verify.mos`、`src/Modelica/verify_results.py`、README・STATUS・HANDOFF の OpenModelica の行、計画、索引。
- 追加: セッション文書、この作業記録。

## 検証

- CI run 42459651986（`workflow_dispatch`、feature）: 8 ジョブすべて成功。`ThermalPlantCVODE.fmu step 10 s: flags { "s" : "cvode" }, max|analytic diff| = 0.000579 K`。既定版は 0.96 K（10 s）・0.0924 K（1 s）のまま。
- S012 の main の CI: run 42459571391 で 8 ジョブすべて成功。
- 手元: `mise run check` で core PASS 50 / FAIL 0 / SKIP 0、`validate_repository.py` 0 errors、`check_docs.py` リンク 195 件中の切れ 0、render の問題 0。

## 残したこと

- Modelica 由来の FMU を閉ループ・preCICE で使う（監査 13 の変数番号を名前で引く形にしてから）。
