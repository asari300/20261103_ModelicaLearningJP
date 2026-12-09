# S117 `remaining-libraries`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s117-remaining-libraries` |
| worktree | `.git-worktree/s117-remaining-libraries` |
| Phase | 本編 第 4 波（所有者の判断の反映） |
| セッション文書 | `doc/sessions/S117-remaining-libraries/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

所有者の判断（2026-12-03）「扱うライブラリを増やす」「実行してよい」の続き。教材が名前を挙げて一度も実行していないライブラリを洗い出し、OpenModelica 1.27.2 + MSL 4.1.0 で動かせるものを CI で実行して物理で照合する。14 章の ClaRa は必ず可否を判定する。

## 決めたこと

- 教材が挙げるのは 17 件（カタログ 15 + 12 章の BuildingSystems・IDEAS）。実行済み 6、失敗 1、未実行 10（うち Python の 2 件は対象外）。
- 試すのは ClaRa・OMChemSim・VirtualFCS。ClaRa は TILMedia ClaRa 1.9.0（BSD、同梱のコンパイル済みの .so）を足せば動く。SMArtInt は使わない例だけを回すので取得しない。
- 親の追加依頼で、ClaRa と TILMedia の CI の step を外した（ソースの無いバイナリ・物性ライブラリで、`doc/plan/book.md` 8 節の既定に反する。所有者の判断待ち）。外した step は解説書の 7 節。ClaRa は「手元で実行した。CI では未実行（判断待ち）」。
- OMChemSim は v0.9.0 に `Heater` の例が無いので、`master` の commit に固定した。
- CI は `ibpsa-aixlib` に OMChemSim・VirtualFCS の step を足した（14 ジョブのまま。ClaRa は足さない）。`catalog/`・`CLAUDE.md`・14 章の本文は触っていない。17 章の表に 3 行だけ足した。

## やったこと

- 調査: `doc/research/libraries-2026-12-10.md`。
- 検証: `src/Modelica/external/verify-{clara,omchemsim,virtualfcs}.mos`・`verify_{clara,omchemsim,virtualfcs}.py`、README に節。
- 試験: `tests/test_modelica_clara_omchemsim_virtualfcs_check.py`（29 件。`tests/validation_groups.json` に登録）。
- CI: `.github/workflows/ci.yml` の `ibpsa-aixlib`（step 19 → 27、OMChemSim・VirtualFCS の分だけ。ジョブ 14 のまま、PyYAML で読み込めることを確認）。
- 文書: セッション文書、索引、計画。

## 検証

- 手元で実行（OpenModelica 1.27.2、`HOME` を MSL 4.1.0 だけにした）: ClaRa 57 式・57 変数、OMChemSim 347 式・347 変数、VirtualFCS 253 式・253 変数。3 つとも `verify_*.py` が終了コード 0。数値は解説書の 4 節。
- 試験: 追加の 29 件（合成データ）に加え、`test_ci_workflow`・`test_modelica_chemical_powersystems_check`・`test_modelica_ibpsa_aixlib_check` を含む 96 件が通った。
- `.venv/bin/python scripts/build_slides.py`: 36 章 489 枚（17 章のスライドが更新）
- `.venv/bin/python scripts/validate_all.py`（core）: `PASS=350 FAIL=0 SKIP=0 EXPECTED_FAIL=0`（ClaRa・TILMedia の step を外した後）、終了コード 0
- `.venv/bin/python scripts/validate_repository.py`: 0 validation error(s)
- ステージした差分の漏洩検査:
- CI: s117 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 判断待ちは解説書の「次回」。
- 未実行: AircraftDynamics・VDCWorkbench・CEA HTSE・BuildingSystems・IDEAS、ClaRa の `SteamCycle_01` の `simulate`、CI の run。
