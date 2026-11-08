# ADR-0004 preCICE の OpenFOAM adapter は ESI 系の v2606 で動かす

- 状態: Accepted（2026-11-08、S020）

## 背景

[ADR-0002](0002-external-integrations.md) は「preCICE の OpenFOAM adapter は ESI 系 v2606 以前に対応するので、ケースの系統（Foundation 12）との差を先に決める」と残した。教材の `src/OpenFOAM/solid-slab`（S011・S015）は Foundation 12 向けで、CI の `openfoam` ジョブが Foundation の apt（`openfoam12=20250206`）で解いている。preCICE の OpenFOAM adapter で固体（OpenFOAM）と熱 FMU（`fmiprecice`、S010）を連成するには、どの系統・版の OpenFOAM に、どの adapter を合わせるかを決める必要がある。

## 調べたこと（確認日はすべて 2026-11-08）

| 事実 | 出典 |
| --- | --- |
| adapter の最新は v1.4.0（2026-09-14）。「This release mainly supports OpenFOAM v2606 and earlier. Other branches are not currently maintained.」リポジトリの CI のバッジは「Build with OpenFOAM v2606」。ライセンスは GPL-3.0 | [releases/tag/v1.4.0](https://github.com/precice/openfoam-adapter/releases/tag/v1.4.0)、[リポジトリ](https://github.com/precice/openfoam-adapter)、`gh api repos/precice/openfoam-adapter/releases/tags/v1.4.0` |
| v1.3.1（2024-06）は v2406 が主、v1.3.0（2024-03）は v2312（ESI）が主。v1.2.x までの Foundation 向けの版別ブランチは実験的 | [releases](https://github.com/precice/openfoam-adapter/releases) |
| Foundation の最近の版（12）は未対応。maintainer の回答（2025-04-15）: 「最新の adapter は最近の OpenFOAM.org 版をまだ支援しない。openfoam.com に集中している」。Foundation 向けの移植は `precice/openfoam-org-adapter`（作業中の fork）に出る予定。同じ報告者は OpenFOAM 12 で `fvCFD.H: No such file or directory` と `transportModels` の欠落で止まった | [forum の質問](https://precice.discourse.group/t/precice-installation-openfoam-adapter/2439) |
| `Allwmake` は `WM_PROJECT` が `foam`（foam-extend）のときだけ拒否し、openfoam.org と openfoam.com の区別も版の確認もしない。`pkg-config libprecice` を読み、`libpreciceAdapterFunctionObject.so` を `$FOAM_USER_LIBBIN` に入れる | [Allwmake](https://github.com/precice/openfoam-adapter/blob/develop/Allwmake)（`gh api` で v1.4.0 を確認） |
| ESI の最新は v2606（2026-06-26）、前は v2512（2025-12-22） | [release-history](https://www.openfoam.com/download/release-history) |
| ubuntu 24.04（noble）用の apt に `openfoam2606`・`openfoam2606-dev` など（版 `2606.0~rc2-1`）と `openfoam2512`（`2512.0-1`・`2512.0-2`）がある。`openfoam2606-dev` は ビルドに要る開発用のファイル（`-source`、`libscotch-dev`、`libopenmpi-dev` など）に依存する。リポジトリは公式の `add-debian-repo.sh` で追加する | [Packages（noble）](https://dl.openfoam.com/repos/deb/dists/noble/main/binary-amd64/Packages)、[add-debian-repo.sh](https://dl.openfoam.com/add-debian-repo.sh) |
| libprecice の deb（3.4.1、noble）に、ヘッダ（`usr/include/precice`）、`libprecice.so`、`pkgconfig/libprecice.pc`、cmake の設定が入っている。adapter のビルドに別の開発パッケージは要らない | `dpkg -c libprecice3_3.4.1_noble.deb`（[v3.4.1 のリリース](https://github.com/precice/precice/releases/tag/v3.4.1)） |
| 公式のチュートリアル `flow-over-heated-plate` の `solid-openfoam` は、固体を `laplacianFoam` で解き、`preciceDict` の CHT module（`solverType "basic"`、`k`）で `Temperature` を読み `Heat-Flux` を書く。ライセンスは LGPL-3.0 | [tutorials](https://github.com/precice/tutorials/tree/develop/flow-over-heated-plate)（`gh api` で `solid-openfoam/system/preciceDict` ほかを確認） |
| CHT module の `Heat-Flux` は `−k ∂T/∂n`（外向き法線）で書き、読むときは「境界に入る熱流束」として勾配 `Q/k` にする | [CHT/HeatFlux.C（v1.4.0）](https://github.com/precice/openfoam-adapter/blob/v1.4.0/CHT/HeatFlux.C) |

## 決定

- **ESI 系の OpenFOAM v2606**（openfoam.com の apt、ubuntu-24.04、パッケージ `openfoam2606-dev` の `2606.0~rc2-1`）に、**adapter v1.4.0 をソースからビルド**して使う。adapter の公式の対象に合わせる。パッケージの版が release candidate なのは事実で、final の 2606 との差は【未確認】。ビルドで落ちたら `openfoam2512`（final）に下げる手を残してある（今回は不要だった）。
- 連成するケースは Foundation の `solid-slab` とは別に `src/OpenFOAM/precice-slab/` に置く（ESI 向けの `laplacianFoam` のケース）。`solid-slab` と `run_field.py` の自前の adapter の連成（S015）は、Foundation 12 のまま残す。
- libprecice は `precice` ジョブと同じ公式の deb（3.4.1、SHA-256 固定）。
- Foundation 12 での adapter は、CI の参考ジョブ（失敗しても全体を落とさない）でビルドを試し、止まる所を記録する。fork `openfoam-org-adapter` は使わない（版と動作が【未確認】で、作業中と説明されている）。

## 結果

- CI の `precice-openfoam` ジョブ（run 42463173336、2026-11-08）: libprecice 3.4.1 と OpenFOAM v2606（`2606.0~rc2-1`）の上で adapter v1.4.0（commit `0801887b958f3101389cb719838dc8fc864d5369`）がビルドでき、固体スラブと熱 FMU の連成が 2000 窓を完走した。室温は独立した 1 次元の連成モデルと 9.9e-12 K、固体の温度は 5.1e-10 K の差で一致、固体のエネルギー収支のずれは hot 壁から入った全エネルギーの 4.8e-11（詳細は [src/OpenFOAM/precice-slab/README.md](../../src/OpenFOAM/precice-slab/README.md)）。
- 参考ジョブ `precice-openfoam-foundation12`（run 42463390822）: Foundation の apt の `openfoam12=20250206` に adapter v1.4.0 を `Allwmake` すると、`wmakeLnInclude` が `/opt/openfoam12/src/transportModels/incompressible/` などの欠落を報告し、`fvCFD.H`・`primitivePatchInterpolation.H` などのヘッダが見つからずに止まる（`Allwmake exit code: 1`、ライブラリはできない）。forum の報告と同じ症状。Foundation の apt パッケージにはビルドに要るソースのディレクトリが無いため、**adapter のコードが Foundation 12 の API と合うかどうかには、そこまで進めず答えが出ていない**【未確認】。ソースから入れた Foundation 12 で試すのは次の課題。
- ESI の `laplacianFoam` と Foundation 12 の `foamRun`（solid module）の差（ソルバ、`DT` と熱物性の与え方）があるので、2 つのケースの結果は直接は比べない。
- 熱流束の向きは、adapter の CHT module の規約（`Heat-Flux` は固体から出る向きが正）と、S005 の `wallHeatFlux`（CFD 内向きが正）で別。README に書いて混ぜない。
- 残り: 複数面のパッチでの面の並び順、`conservative` な写像、Foundation 12 をソースから入れてのビルド、固体を `chtMultiRegionFoam` の領域にすること。

- 親の判断（S020 のマージ時、2026-11-08）: 参考ジョブ `precice-openfoam-foundation12` は ci.yml から消した。`continue-on-error` でも毎回赤く見え、雑音になるため。止まる所の事実は上の run 42463390822 の記録として残す。Foundation 系で試し直すときは、ソースから入れた Foundation 12 か fork の状況を確かめてから、別の ADR で。
