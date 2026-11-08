# S012 `openmodelica-ci`

| | |
| --- | --- |
| 日付 | 2026-11-08 |
| ブランチ | `feature/s012-openmodelica-ci` |
| worktree | `.git-worktree/s012-openmodelica-ci` |
| 段階 | 再構築 3（連携） |
| セッション文書 | `doc/sessions/S012-openmodelica-ci/` |
| セッション記録 | コミットしていない（S003 と同じ。ユーザーの判断待ち） |

## 依頼

「このまま JST20:00 まで進めて」の続き。STATUS と README の最優先の残作業だった OpenModelica / MSL の 8 モデルと設備 FMU を、CI のランナーで実行した。並行して S013（入口の文書）を同じ 1 体のサブエージェントが進め、先に main に入った。

## 決めたこと

- `omc=1.27.2-1`・`omlibrary=1.27.2-1`（OpenModelica の apt、noble の release）。手元の機械には入れない。
- 教材の `check.mos`・`export.mos` は変えず、`src/Modelica/verify.mos` を足した（CSV 出力と FMU 生成を同じ回で）。`check.mos` の「作成環境では未実行」のコメントだけ、CI の存在に合わせて直した。
- 照合 `verify_results.py`: 解析解（RC 1e-4、ばね 1e-3、熱 1e-3 K）、部品版と方程式版、RoomControl の帯（10000 s 以降 292.6〜293.7 K、切り替え 2 回以上）、FluidCircuit の流量 > 0、FMU。
- 最初の run 42458927198 で FMU が解析解と 0.96 K ずれて落ちた。手計算で刻み 10 s の陽的オイラー法の誤差（0.96005 K）と一致したので、FMU の基準を「刻み 10 s で漸化式と一致（< 1e-6 K）、刻み 1 s で解析解と < 0.1 K（理論 0.0924 K）」に直した。OpenModelica 1.27 の CS FMU は既定で通信刻みの陽的オイラー法、という事実として文書に書いた。
- 本文 9 章（FluidCircuit）と 10 章（RoomControl）の「この環境では未実行」を CI の結果に置き換え、スライドを生成し直した。
- README・STATUS・HANDOFF・FILES の「S012 で作業中」を結果に置き換えた（S013 の後）。

## やったこと

- 追加: `src/Modelica/verify.mos`、`src/Modelica/verify_results.py`、`tests/test_modelica_verify_results.py`（core、2 件）、セッション文書、この作業記録。
- 変更: `.github/workflows/ci.yml`（`openmodelica` ジョブ）、`tests/validation_groups.json`、`src/Modelica/ModelicaLearningJP/check.mos` のコメント、`book/chapters/09-fluid-media.md`・`10-building-thermal.md`、`slides/chapters/` の 2 章、README、STATUS、HANDOFF、FILES、CLAUDE.md、`/finish-session`、ADR-0003、計画、索引。

## 検証

- CI run 42459071712（`workflow_dispatch`、feature）: 8 ジョブすべて成功。数字は解説書の表。
- CI run 42458927198: `openmodelica` が FMU の照合で失敗（上の経緯）。他の 7 ジョブは成功。
- 手元: `mise run check` で core PASS 50 / FAIL 0 / SKIP 0（S013 の後の 48 + 2）、`build_slides.py` 36 章 384 枚、`validate_repository.py` 0 errors、`check_docs.py` リンク 188 件中の切れ 0、render の問題 0。
- main に入れた後の CI: 下に記入。

## 残したこと

- FMU の積分法の比較（`--fmiFlags` で CVODE など）、Modelica 由来 FMU での閉ループと preCICE 連成。
- 外部ライブラリ（Buildings）、OMPython の例は未実行のまま。
