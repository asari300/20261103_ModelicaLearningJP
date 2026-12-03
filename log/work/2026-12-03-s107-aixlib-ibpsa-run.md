# S107 `aixlib-ibpsa-run`

| | |
| --- | --- |
| 日付 | 2026-12-03 |
| ブランチ | `feature/s107-aixlib-ibpsa-run` |
| worktree | `.git-worktree/s107-aixlib-ibpsa-run` |
| Phase | 本編 第 4 波（所有者の判断の反映） |
| セッション文書 | `doc/sessions/S107-aixlib-ibpsa-run/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

所有者の判断（2026-12-03）「扱うライブラリを増やす」「実行してよい」。AixLib と IBPSA の例を 1 つずつ、Buildings と同じ形で CI で検査・実行し、12・13 章の「未実行」を実行結果に置き換える。

## 決めたこと

- IBPSA は `Fluid.FixedResistances.Examples.PlugFlowPipe`（master の commit `7d578c0`。4.0.0 のタグは無い）、AixLib は `ThermalZones.ReducedOrder.Examples.SimpleRoomOneElement`（v3.0.1）。試して通らなかった例は無い。
- 2 つを 1 ジョブ `ibpsa-aixlib` にした（OpenModelica を入れる時間を 1 回にする）。
- 検査の基準は手元の試し運転を見てから、式で説明できる幅に置いた。
- 本文の数値は「手元で実行」と明記し、CI の run の番号は本文に置かない。

## やったこと

- `.github/workflows/ci.yml` に `ibpsa-aixlib` ジョブを足した。`src/Modelica/external/` に `verify-ibpsa.mos`・`verify_ibpsa.py`・`verify-aixlib.mos`・`verify_aixlib.py` と README の節。`tests/test_modelica_ibpsa_aixlib_check.py`（18 件）と `tests/validation_groups.json`。
- 12・13 章（本文の字数は 4443 から 4439、4712 から 4680）、演習 12・13、図解・Excalidraw・notebook の「未実行」を実行の事実に。16 章に 1 文。
- ジョブの数 13 から 14: 2 章ほか（セッション文書の 5 節）。

## 検証

- 手元で実行（OpenModelica 1.27.2、2026-12-03）: IBPSA は checkModel 343 式・343 変数、遅れ 360.64 s、熱の収支の差 1.5 %。AixLib は 816 式・816 変数、1 年を全体 10.2 秒、部屋全体の収支が 0.006 %。
- `scripts/validate_all.py`: `CORE: PASS=294 FAIL=0 SKIP=0`、終了コード 0。
- `build_figures.py --check`: 差 0。`build_slides.py`: 36 章 488 枚。`build_catalog.py build`: 差分なし。
- `explainers:build` の後、直した図解 3 枚（02・12・13 章）を幅 390 で下までスクロールして撮り、見た。横スクロール 0、外部への要求 0。
- CI の `ibpsa-aixlib` ジョブ: **S107 自身の CI は、マージ後に親が確かめる**

## 残したこと

- カタログの IBPSA・AixLib の「CI での実行」は触っていない（所有者が見て確認したい）。
- `CLAUDE.md` の「13 ジョブ」は親が 14 に直す。
- 2 章の Excalidraw の SVG は文字だけを手で直した。
