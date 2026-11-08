# S025 `buildings-rumoca`

| | |
| --- | --- |
| 日付 | 2026-11-08 |
| ブランチ | `feature/s025-buildings-rumoca` |
| worktree | `.git-worktree/s025-buildings-rumoca` |
| Phase | 再構築 9（Modelica） |
| セッション文書 | `doc/sessions/S025-buildings-rumoca/` |
| セッション記録 | （親が `/finish-session` でコピー） |

## 依頼

「未実行」の外部 Modelica ライブラリ Buildings（第 11 章、`src/Modelica/external/buildings-simplehouse.mos`）を CI の OpenModelica で実際に回す。時間が残れば Rumoca（第 27 章、`Decay.mo`）も CI で回す。版を固定し、合否の基準は先に決め、通らなければ閾値を緩めず原因を調べる。`ci.yml` は新しいジョブを足すだけ。手元に OpenModelica・Buildings・Rumoca は入れない。

## 決めたこと

- **Buildings v12.1.0**（2025-05-29、commit `560c8e4337169b95d6570716784ff0bff5d7ad4e`）。MSL 4.0.0 を使う（`uses`）。教材の他のモデルと同じ MSL で、OpenModelica 1.27.2 の `omlibrary` に入っているため、別の MSL を足さずに済む。OpenModelica のパッケージ索引（`https://libraries.openmodelica.org/index/v1/index.json`、確認 2026-11-08）で 12.1.0 は `fullSupport`（12.1.1 以降は MSL 4.1.0）。新しい版（13.0.1、14.0.0）は MSL 4.1.0 が要る。
- 取得は `git clone --depth 1 --branch v12.1.0` と commit の確認、`actions/cache`（キー = commit）。リリースの zip（255 MB）は手元でも github.com が 504 を返して取れず、SHA-256 を得られなかった。git の commit は内容で決まるので固定の強さは同じ。`installPackage` は OpenModelica の索引と GitHub の両方に頼るので選ばなかった。
- Buildings の基準（結果を見る前に決めた。`verify_buildings.py` の docstring）: checkModel 成功、室温 15〜25 ℃、外気が Chicago の 1 月 1 日として妥当（−35〜+10 ℃、1 K 以上動く）、暖房のヒステリシス（22 ℃を 0.3 K 超えてオン・20 ℃を 0.3 K 下回ってオフの標本が 0）、放熱器が負の熱を出さない、ダンパ 0.25〜1、壁の収支 2 %（C ΔT = ∫ポートの熱流、部品の熱流の和）、放熱器と加熱器が 10 % 以内。
- Rumoca は v0.10.4 の配布バイナリ（Linux x86_64）。SHA-256 `1b99d867…` をリリース API の `digest` から取り、CI で確かめる。GlobeMode の `cargo xtask fetch-rumoca`（版固定とハッシュの確認）に倣った（読んだだけで触っていない）。ライセンスは Apache-2.0。直リンクの 504 を避けるため `gh release download`。基準: 解析解との差 < 1e-4、単調に減る、solve IR が状態 1・パラメータ 1。`rumoca sim -o Decay.csv --dt 0.1` で CSV が書ける（拡張子で形式が決まる）。
- 既定のまま進めたこと: Rumoca の許容差は既定（`--atol`・`--rtol` は付けない）。Buildings の `numberOfIntervals` は 1440（60 s 間隔）、許容差 1e-6、`dassl`。

## やったこと

- 新規: `src/Modelica/external/verify-buildings.mos`、`verify_buildings.py`、`src/Modelica/rumoca/verify_decay.py`、`tests/test_modelica_buildings_check.py`（6 件）、`tests/test_modelica_rumoca_check.py`（5 件）、ci.yml の `buildings`・`rumoca` ジョブ、セッション文書、この記録。
- 変更: `src/Modelica/external/README.md`・`src/Modelica/rumoca/README.md`、第 11 章・第 27 章（`build_slides.py`）、README・STATUS・HANDOFF・FILES、CLAUDE.md の CI の一覧（3 節）、`/finish-session` の一覧、計画、索引。
- CI の run: 42465933711（`buildings` が基準 3 つで落ちた。下の訂正）、42466173046（`rumoca` が github.com の 504 で取得に失敗）、42466407409（`gh release download` で取得でき、CLI の使い方を確認）、42466497090（出力の形式を確認）、42466555449（`rumoca` も `buildings` も成功。他のジョブは 1 回目の試行で `fmi` と `precice` が github.com の 504 で落ち、`gh run rerun --failed` の 2 回目で 12 ジョブすべて成功）。
- **訂正（基準の想定が逆だった）**: 最初の run（42465933711）で `verify_buildings.py` が 3 つ落ちた。放熱器が負の熱を出す（−700 W）、壁の部品の和がポートと合わない、放熱器と加熱器の熱が逆符号（−5.10e7 J と +5.17e7 J）。調べると、Buildings の放熱器の `Q_flow` は、出した熱の符号を反転したもの（暖房中は −Q_flow_nominal）で、基準を決めたときの私の想定が逆だった。証拠は 3 つ: −700 W が暖房オンの区間だけ現れる、積分の大きさが加熱器の熱と 1.2 % で一致する、符号を直すと壁の収支が桁まで一致する。符号の解釈だけを直し、閾値は 1 つも変えていない。

## 検証

- CI run 42466555449（`workflow_dispatch`、feature ブランチ、2 回目の試行で 12 ジョブ成功）。
  - `buildings`: checkModel 成功（1247 式・1247 変数）、初期化・シミュレーション成功、全体 12 秒（コンパイル 3.4 s、積分 0.12 s）。室温 19.84〜22.00 ℃、外気 −12.3〜−1.1 ℃、暖房オン 85 %・切り替え 4 回、壁の C ΔT 14032281 J、ポートの積分 14051532 J、部品の和 14051532 J、放熱器 5.103e7 J、加熱器 5.167e7 J。
  - `rumoca`: SHA-256 一致、solve IR は状態 1・パラメータ 1、101 点、x(10) = 0.36787963、解析解との最大差 1.94e-7。
- 手元: `mise run check` で core PASS 83 / FAIL 0 / SKIP 0（新しい試験 11 件を含む）、`validate_repository.py` 0 errors、`build_slides.py` 36 章 384 枚、`check_docs.py` リンク切れ 0。
- 通っていない・未実行: Buildings の年間計算、`SimpleHouse` 以外のクラス、付属の参照結果（`Resources/ReferenceResults`）との比較。Rumoca での MSL などの大きなモデル、ソースからのビルド。BOPTEST・Spawn・HIL・OMPython。
- 漏洩検査: 各コミットの直前に実施、0 件。

## 残したこと

- Buildings: 年間の計算、ほかのクラス、参照結果との比較。新しい版（MSL 4.1.0）で回すなら、MSL 4.1.0 を OpenModelica に入れる手順が先。
- Rumoca: 大きなモデル（MSL の例題）、ソースからのビルド。GlobeMode の記録では未対応が多い。
- github.com のリリース資産の 504 が今日は何度も出た。CI の `curl` の再試行は 15 秒 × 5 回で足りないことがある（このセッションで 3 回）。
- main へのマージと push は親が行う。ci.yml に `buildings`・`rumoca` の 2 ジョブが増える。remote の feature ブランチは消していない。
