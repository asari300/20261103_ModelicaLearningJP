# omc-version-drift（S196）

教材が根拠にする omc 1.27.2 の記録を、手元の別の版の omc（2026-12-23 は 1.28.0-dev.beta.2）で回し直して比べる道具。報告は [doc/reports/2026-12-23-omc-1.28-drift.md](../../../doc/reports/2026-12-23-omc-1.28-drift.md)、データは [data/omc-version-drift-2026-12/](../../../data/omc-version-drift-2026-12/)。

## 手順

1. `src/` と `data/` を、リポジトリの外の作業用の場所 `<work>` にコピーする（既存の `data/` を上書きしないため）。コピーの直後の時刻を控える。
2. `<work>` の中で、既存の `refresh_*.py` を変えずに回す（出力先は `<work>/data/<dir>/`）。そのままでは回らないものは、この フォルダの `drv_*.py` が同じ関数を呼ぶ。
   - `drv_modelica_results.py <work> <一時フォルダ>`: CI の照合を落ちても続け、checkModel の件数を 1.28 の印字から読む。
   - `drv_extra_b_fmu.py <work>`: FMI 2.0 と 3.0 の FMU を別のフォルダに書き出す。
   - `drv_solver_extra_b.py <work>`・`drv_fmu_types.py <work>`・`drv_fmu_desc.py <work>`: FMPy を使わない部分だけ。
   - `drv_probe_flags.py <work> <ログのフォルダ>`: 旗の完全なログを残す。
3. `compare_records.py <時刻> data <work>/data <summary.csv> <cells.csv> <dir>...` で、1.27.2 の記録（リポジトリの `data/`）と比べて分類する。標準ライブラリだけ。
4. `find_impact.py <impact.csv>` で、教材のどの行が 1.27.2 の数字・ふるまいを書いているかを探す（読むだけ）。

omc を呼ぶのは 2 だけ。試験（`tests/test_omc_version_drift.py`）は omc も FMPy も呼ばず、書いた CSV を読む。omc は同時に 1 つだけ回す。
