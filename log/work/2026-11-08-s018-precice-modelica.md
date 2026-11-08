# S018 `precice-modelica`

| | |
| --- | --- |
| 日付 | 2026-11-08 |
| ブランチ | `feature/s018-precice-modelica` |
| worktree | `.git-worktree/s018-precice-modelica` |
| 段階 | 再構築 3（連携） |
| セッション文書 | `doc/sessions/S018-precice-modelica/` |
| セッション記録 | コミットしていない（S003 と同じ。ユーザーの判断待ち） |

## 依頼

「このまま JST20:00 まで進めて」の続き。S016 の残り「Modelica 由来 FMU での preCICE 連成」。並行して S019（本文の事実の見直し）を同じ 1 体のサブエージェントが進め、先に main に入った。

## 決めたこと

- `openmodelica` ジョブが `ThermalPlant.fmu`・`ThermalPlantCVODE.fmu` を `actions/upload-artifact@v7` で上げ、`precice` ジョブが `needs: openmodelica` と `actions/download-artifact@v8` で受け取る（GlobeMode と同じ版）。
- `run.py` は FMU のパスを引数で受け、FMU のパスだけを差し替えた設定の写しを `data/cache/precice/` に作る。
- 最初の run 42461476413 で Modelica 既定版の T_end が 248.458 K（外気 0 K の定常値 50 × 298.15 / 60 と一致）。Modelica の FMU は入力 `TEnv` の既定が 0 K で、fmiprecice は交換する入力しか設定しない。`room-fmi-settings.json` に `model_params: {TEnv: 293.15}` を足した（C 製は内部の既定が 293.15 K なので結果は不変）。
- 25 章に Modelica 由来の FMU の結果と、交換しない入力も明示する必要を 1 文で足した。

## やったこと

- 変更: `.github/workflows/ci.yml`（artifact と `needs`、3 回の実行）、`src/Python/precice/run.py`、`src/Python/precice/room-fmi-settings.json`、`src/Python/precice/README.md`、`book/chapters/25-cosimulation.md`、`slides/chapters/25-cosimulation.html`、README、STATUS、HANDOFF、計画、索引。
- 追加: セッション文書、この作業記録。

## 検証

- CI run 42461793763（`workflow_dispatch`、feature）: 8 ジョブすべて成功。3 つの FMU とも T_end 297.316666667 K、差 5.68e-14 K。
- 直前の main の CI: S015 の run 42461250976、S017 の run 42461368477 とも 8 ジョブ成功。
- 手元: `mise run check` で core PASS 60 / FAIL 0 / SKIP 0、`validate_repository.py` 0 errors、`build_slides.py` 36 章 384 枚、`check_docs.py` リンク 247 件中の切れ 0、render の問題 0。

## 残したこと

- Room の FMU ごとの過渡の比較。preCICE の OpenFOAM adapter。
