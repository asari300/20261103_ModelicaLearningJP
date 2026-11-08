# S015 `openfoam-coupling`

| | |
| --- | --- |
| 日付 | 2026-11-08 |
| ブランチ | `feature/s015-openfoam-coupling` |
| worktree | `.git-worktree/s015-openfoam-coupling` |
| Phase | 再構築 6（OpenFOAM） |
| セッション文書 | `doc/sessions/S015-openfoam-coupling/` |
| セッション記録 | （親が `/finish-session` でコピー） |

## 依頼

OpenFOAM の実 CFD と adapter の連成（`run_field.py` + `field_adapter.py`）を CI で実際に回し、`solid-slab` の格子と刻みの収束を確かめる。手元には OpenFOAM を入れない（ADR-0002）。この回は ci.yml を持ち、`src/Modelica/` は触らない。通らなければ、通らない事実と原因を残す。

## 決めたこと

- 連成は 10 s ごと 300 区間・0D 1e5 J/K（3000 s）と、教材のコマンドのまま（`--dt 1 --steps 10`）の 2 本。100 s や 10 s では熱が cold 壁に届かず、0D に何も起きないので、前者が物理の確認、後者は教材の手順が動くことの確認。0D の熱容量は、explicit な交換が安定する G Δt / C < 2（G = k/(Δx/2) = 8000 W/K）を満たす値にした。既定の 1e4 J/K・Δt = 10 s は手元の 1 次元モデルで発散するので、CI にも入れていない（CI では確かめていない。手元のモデルだけの観察）。
- 合否は物理量だけ: 固体のエネルギー収支（累積のずれ ≤ hot 壁エネルギーの 1e-3）、0D の収支、cold 壁の熱が出る向き、0D の単調な上昇、独立な 1 次元の連成モデルとの一致（1e-3 K）、adapter の `power_w` = −q_cold A。閾値は run の数字（収支 9.7e-6、モデル差 7.5e-5 K）より十分緩く、物理の誤り（符号の取り違え、10 %の収支のずれ）は検出できる幅にした。閾値を緩めて通したものは無い。
- 収束の閾値: 空間の比 3.7〜4.3、時間の比 1.9〜2.1。手元の独立モデルが予測する値（空間 3.97・3.91、時間 2.00）のまわりに、2 次と 1 次の理論値（4 と 2）を含めて取った。
- ci.yml: 追加の段に `if: ${{ !cancelled() }}` を付け、1 回の run で全部の数字が見えるようにした（失敗はそのままジョブの失敗になる）。
- `run_field.py` の変更は最小限: hot 壁も出力、`foamRun` の出力を `log.foamRun` へ、`coupling.jsonl` に区間ごとの結果、`--capacity`（既定 10000 J/K のまま）、交換の直前の `wallHeatFlux.at_exchange`。既存の試験は変わらず通る。

## やったこと

- `src/OpenFOAM/solid-slab/check.py` をセル数と刻みを受ける形にし（既定は従来どおり）、`convergence.py`（空間・時間の収束）、`check_coupling.py`（連成の収支・向き・独立モデル）を追加。core の試験 `tests/test_openfoam_convergence.py`（4 件）と `tests/test_openfoam_coupling_check.py`（6 件）を `validation_groups.json` に登録。
- ci.yml の `openfoam` ジョブに 3 つの段（連成 3000 s、教材のコマンド、収束 7 ケース）。
- CI を 4 回回した。1 回目 run 42460020339: `controlDict` に入れた日本語のコメントで adapter の ASCII 書き出しが落ちた。2 回目 run 42460168296: 連成は 300 区間完走し、独立モデルと一致（0D 1.9e-5 K、固体 7.5e-5 K）したが、`power_w` が後から読んだ −q_cold A と最大 112 W ずれ、区間の収支が 0.2 % ずれた。原因は、再開した `foamRun` が開始時刻の `wallHeatFlux` を更新後の 0D の温度で書き直すこと。`wallHeatFlux.at_exchange` に写して解決。3 回目 run 42460346759: 連成は全部通ったが、`foamDictionary` が絶対パスを受け付けず収束の段が落ち、10 s の連成で 0D に何も届かないため収支の割り算がゼロ割になった。cd してから相対パスで編集、絶対値の下限を足して解決。4 回目 run 42460522590: 8 ジョブすべて成功。
- 文書: solid-slab の README、README・STATUS・HANDOFF・FILES の OpenFOAM の行、セッション文書、この記録、索引と計画の行。

## 検証

- CI run 42460522590（`workflow_dispatch`、feature ブランチ）: core・lang・rust・fmi・protocols・precice・openfoam・openmodelica の 8 ジョブ成功。`openfoam` は 1 分 43 秒。
  - 連成 3000 s: 0D 最終 302.793333 K、0D のエネルギー 279333 J、hot 壁から 1.35799e7 J。固体の蓄熱と 0D の合計 1.35798e7 J、累積のずれ最大 132 J（9.7e-6）、区間の残差最大 3.047 J（相対 5.8e-6、最大は step 19）。0D の収支のずれ 2.5e-8 J、`power_w` と −q_cold A の差 0 W、q_hot 最小 2218 W/m²、q_cold 最大 4.1e-9 W/m²。独立モデルとの差は固体 7.5e-5 K、0D 1.9e-5 K。
  - 教材のコマンド（10 s）: 0D は 300 K、hot 壁から 594042 J、累積のずれ 2.34e-9（相対）、q_hot 最小 4.7e4 W/m²、独立モデルとの差は固体 3.1e-8 K。
  - 収束: 空間（刻み 0.0125 s）0.098342 / 0.024771 / 0.0063351 K、比 3.970・3.910。時間（40 セル）の解の差 0.0069695 / 0.0034818 / 0.0017403 K、比 2.002・2.001。
  - 従来の 2 本（教材のケースのまま 100 s、定常）: 0.1124 K・4.91e-4 K、0.001 K で S011 と同じ。
- 手元: `mise run check` で core 60 件合格・FAIL 0・SKIP 0、`validate_repository.py` 0 errors、`check_docs.py` リンク切れ 0。
- 通っていない・未実行: 複数面のパッチでの面の並び順（hot・cold とも 1 面のパッチ）。メッシュのより細かい収束（80 セルまで）。preCICE の OpenFOAM adapter。ブラウザ試験、他の群は触っていないので回していない。
- 漏洩検査: 各コミットの直前に実施、0 件。

## 残したこと

- 面の並び順: セル数を y・z 方向にも増やして 1 面でないパッチを作り、wallHeatFlux の値の並びと `areas` の対応を確かめる。
- preCICE の OpenFOAM adapter（ESI 系 v2606 以前との差の判断が先）、制御との結合。
- main へのマージと push は親が行う。ci.yml を変えたので、マージ後の main の run（`openfoam` ジョブに 3 段増える）を確かめる。remote の feature ブランチは消していない（親が消す）。

## main の取り込み（親、2026-11-08 17:0x）

- S014・S016 を含む main をマージ。衝突は README・HANDOFF・計画・索引・manifest。README と HANDOFF は OpenModelica の行を main 側（S014・S016 の結果）、OpenFOAM の行をこちら側に。計画と索引は行を S 番号の順に並べ、yomiyasu の行は `S017〜`。計画の S013 の行の状態も「完了」に直した。
- マージ後の検証（手元）: core PASS 60 / FAIL 0 / SKIP 0、`validate_repository.py` 0 errors、FMI 9/0/0、SSP 5/0/0、`check_docs.py` リンク 212 件中の切れ 0。
