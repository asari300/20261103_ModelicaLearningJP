# SimpleHouse の時間の出どころ（S191、2026-12-23）

`ci_simplehouse_times.csv` は、CI の `buildings` ジョブの step「SimpleHouse を検査・1 日実行」（`time omc src/Modelica/external/verify-buildings.mos`）が残した時間を、run ごとに写したもの。

## 読んだもの

- 取得: `gh run view <run> --job <job_id> --log`（2026-12-23、各 1 回）。読んだログは 3 つ（run 42465933711、42466173046、42473292270）。残りの 3 run の real と omc の欄は、S190 が読んだ `data/chapter-run-status-2026-12/ci_buildings_times.csv` を写した。step の所要時間（`step_s`）は `gh run view <run> --json jobs` の step の開始と終了の差（秒の整数）。
- 欄: `real_s` は `time` の real（スクリプト全体。起動、ライブラリの読み込み、checkModel、simulate を含む）。`timeFrontend` から `timeTotal` は omc の `SimulationResult`（simulate の内側。`timeTotal` に読み込みと checkModel は入らない）。
- 読めなかった run: 2026-11-08 の `buildings` ジョブを持つ run のうち、ログを読んだのは 2 つ（42465933711、42466173046）。ほかの 42466407409・42466497090・42467402404・42467547920・42472901473 は step の所要時間（15〜19 s）だけを見て、ログは読んでいない。

## 12 s・3.4 s・0.12 s の出どころ

run 42465933711（`feature/s025-buildings-rumoca`、S025 の最初の run）の `buildings` ジョブのログに、`real 0m12.122s`、`timeCompile = 3.377955074`、`timeSimulation = 0.123761542` がある。丸めると 12 s、3.4 s、0.12 s で、3 つとも合う。この run は `verify_buildings.py` の符号の想定が逆で物理の検査が落ちた run だが、その前の omc の step は成功している。S025 の作業記録は、この 3 つの値を、2 回目の試行で全ジョブが成功した run 42466555449 のものとして書いた。42466555449 のログは real 16.301 s、timeCompile 7.62 s、timeSimulation 0.153 s で、3 つとも合わない。S025 の作業記録の `buildings` の行にあるほかの値（室温、エネルギー収支）は、42466555449 のログと合う（S025 の記録。この回では読み直していない）。

## 手元の実行

しない。手元の Buildings は 12.1.2 で CI の v12.1.0 と違い、CI の値の代わりにならないため。
