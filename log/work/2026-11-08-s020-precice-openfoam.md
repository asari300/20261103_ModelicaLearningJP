# S020 `precice-openfoam`

| | |
| --- | --- |
| 日付 | 2026-11-08 |
| ブランチ | `feature/s020-precice-openfoam` |
| worktree | `.git-worktree/s020-precice-openfoam` |
| Phase | 再構築 8（連成） |
| セッション文書 | `doc/sessions/S020-precice-openfoam/` |
| セッション記録 | （親が `/finish-session` でコピー） |

## 依頼

preCICE の OpenFOAM adapter で、実 CFD（固体の熱伝導）と熱 FMU（fmiprecice）を連成し、CI で実際に回す。系統と版は自分で確かめ直して ADR にする。`ci.yml` には新しいジョブを足す形で、既存のジョブ、`src/Python/precice/` の既存ファイル、`src/OpenFOAM/solid-slab/` は変えない。手元に OpenFOAM・preCICE は入れない。

## 決めたこと

- **系統と版**: ESI 系の OpenFOAM v2606（apt、noble、`2606.0~rc2-1`）に adapter v1.4.0 をソースからビルド。出典と理由は [ADR-0004](../../doc/adr/0004-precice-openfoam-esi.md)。調べ直して分かったこと: adapter v1.4.0 は 2026-09-14 で v2606 以前が対象、Foundation の最近の版は maintainer が未対応と回答（2025-04-15）、`Allwmake` は版も系統も確認しない、libprecice の deb に開発用のヘッダと pkg-config が入っている、ESI の apt は noble に 2606 と 2512 がある。ADR-0002 の記録（v1.4.0、v2606 以前）は事実どおりだった。
- パッケージ `2606.0~rc2-1` は release candidate。ビルドは通ったので `openfoam2512` には下げていない。
- ケースは `src/OpenFOAM/precice-slab/`（新規）。構成は公式チュートリアル `flow-over-heated-plate` の `solid-openfoam`（LGPL-3.0）に倣い、値はこの教材のもの。固体は `solid-slab` と同じ k・ρ・c・20 セル。k、ρc、DT の関係を `transportProperties` のコメントに書いた。
- 室の熱容量は 1e5 J/K。熱 FMU は状態を持たず serial-explicit なので、interface の導電率 `k/(Δx/2)` = 8000 W/K と窓 10 s で G Δt / C < 2（0.8）にするため。C = 1000 J/K（FMU の既定）だと Δt を 0.25 s 以下にしないと発散するはず（手元の 1 次元モデルでの見積もり。CI では確かめていない）。`C` は `room-fmi-settings.json` の `model_params` で渡せた（室温の立ち上がりが期待どおりで確認）。
- 合否は物理量だけ: 受け渡し、室の更新（熱 FMU の解析的な式）、固体の収支、向き、独立な 1 次元の連成モデルとの差。閾値は実測（1e-8〜1e-11）よりずっと緩く（収支 1e-3、モデルとの差 1e-3 K、受け渡し 1e-6）、緩めて通したものは無い。連成の順序（Room が先、Solid はその窓の終わりの室温）は、最初の run の `room.csv`（`Q` が 1 窓遅れる、`T` は窓の終わり）と独立モデルの一致から確かめて `check.py` に書いた。
- Foundation 12 は、失敗しても全体を落とさない参考ジョブ（`precice-openfoam-foundation12`）でビルドを試した。`continue-on-error` のジョブは UI で赤く見えるので、残すか消すかは親が決める。
- ci.yml の変更は新しいジョブ 2 つだけ（`openfoam` ジョブの前に挿入。親が並行して末尾に browser ジョブを足すため、末尾を避けた）。

## やったこと

- 新規: `src/OpenFOAM/precice-slab/`（`case/`、`precice-config.xml`、`room-fmi-settings.json`、`room-precice-settings.json`、`run.py`、`check.py`、`README.md`）、`tests/test_openfoam_precice_check.py`（core、6 件）、`doc/adr/0004-precice-openfoam-esi.md`、セッション文書、この記録。
- 変更: `.github/workflows/ci.yml`（新しいジョブ 2 つ）、`tests/validation_groups.json`、THIRD_PARTY_NOTICES.md、README・STATUS・HANDOFF・FILES、計画、索引。
- CI を 3 回回した。run 42462802504: adapter v1.4.0 のビルドに成功、連成が 2000 窓を完走。落ちたのは確認用の `ls | head`（pipefail で SIGPIPE）だけで、`check.py` を足して直した。run 42463173336: `check.py` が通った（数字は下）。run 42463390822: 参考ジョブを足し、ワークフロー全体は成功（参考ジョブは失敗）。

## 検証

- CI run 42463173336（`workflow_dispatch`、feature ブランチ）: `precice-openfoam` を含む全 9 ジョブ成功（参考ジョブを足す前）。`precice-openfoam` は 2 分 5 秒。
  - 実行: 2000 窓、室温 308.944657 K（定常値 309.197619 K の 0.25 K 手前）、`Heat-Flux` 162.8795 W/m²。
  - 固体の収支: 累積のずれ 0.001292 J（hot 壁から入った 2.71164e7 J の 4.76e-11）。窓ごとの最悪は 7.9e-4 J（window 1168）。
  - 受け渡し 5.41e-8（相対）、室の更新 1.14e-13 K、独立モデル: 室温 9.89e-12 K、固体 5.09e-10 K。
- CI run 42463390822: 参考ジョブ `precice-openfoam-foundation12` が `Allwmake exit code: 1`。`wmakeLnInclude error: base directory /opt/openfoam12/src/transportModels/incompressible/ does not exist`（ほか 7 か所）、`fvCFD.H`・`primitivePatchInterpolation.H`・`turbulentTransportModel.H` などが見つからない。ワークフロー全体の結論は success。
- 手元: `mise run check` で core PASS 66 / FAIL 0 / SKIP 0（新しい試験 6 件を含む）、`validate_repository.py` 0 errors、`check_docs.py` リンク切れ 0、render の問題 0。
- 通っていない・未実行: 複数面のパッチでの面の並び順（`interface` は 1 面）、`conservative` な写像、Foundation 12 をソースから入れての adapter のビルド（apt では止まる。コードが API と合うかは未確認）、OpenFOAM v2512 での確認。ブラウザ試験は回していない。
- 漏洩検査: 各コミットの直前に実施、0 件。

## 残したこと

- 複数面のパッチでの面の並び順（セル数を y・z 方向にも増やして `interface` を複数面にする）。
- Foundation 12 をソースから入れての adapter のビルド。fork `precice/openfoam-org-adapter` の状況は【未確認】。
- 参考ジョブを残すか消すか（親が決める）。
- main へのマージと push は親が行う。ci.yml が `precice-openfoam`・`precice-openfoam-foundation12` の 2 ジョブ増えるので、マージ後の main の run を確かめる。remote の feature ブランチは消していない。

## main の取り込み（親、2026-11-08 17:5x）

- 参考ジョブ `precice-openfoam-foundation12` は消した（ADR-0004 の付記）。CI は 10 ジョブ（S021 の browser を含む）。
- S021・S022・S023 を含む main をマージ。衝突は README・STATUS・計画・索引・manifest。README と STATUS の CI の行は 10 ジョブで書き直し、adapter の行はこちらを残した。計画と索引は行を S 番号の順に並べ、重複した S019 の進捗行を 1 つにし、yomiyasu の行は `S025〜`（親が S024 を進めているため）。
- github.com のリリースの取得が HTTP 504 を返し続け（run 42464165546・42464224691 で 2 回ずつ。githubstatus は「正常」）、preCICE の deb・参照 FMU・mise・setup-beam の取得で落ちた。`ci.yml` の `curl` 4 か所に `--retry 5 --retry-delay 15 --retry-all-errors`、`scripts/fetch_reference_fmu.py` に 5xx と接続の失敗だけを取り直す `download`（core の試験 3 件、通信なし）を足した。SHA-256 の照合はそのまま。
- CI run 42465100400: 1 回目は lang だけが setup-beam の 504 で落ち、失敗したジョブを回し直した 2 回目で 10 ジョブすべて成功。`precice-openfoam` の数値は上と同じ。
