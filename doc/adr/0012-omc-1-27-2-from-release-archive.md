# ADR-0012 CI は OpenModelica 1.27.2 を、版ごとの保管庫から入れる

- 状態: Accepted（2026-12-25、S233。1.27.2 に固定する所有者の判断はそのまま）

## 背景

CI の 3 ジョブ（`buildings`・`openmodelica`・`ibpsa-aixlib`）は、step「OpenModelica 1.27.2 を入れる」で OpenModelica の apt の `release` の索引 `https://build.openmodelica.org/apt noble release` から `omc=1.27.2-1 omlibrary=1.27.2-1` を入れていた。2026-12-25 の main の run 51772843343 で、この 3 ジョブが `E: Version '1.27.2-1' for 'omc' was not found`（`omlibrary` も同じ）で落ちた。1 時間前の run 51767752911 は 15 ジョブとも成功していた。

- 原因はこのリポジトリの変更ではない。`https://build.openmodelica.org/apt/dists/noble/release/binary-amd64/Packages.gz` が 2026-12-25 10:14 GMT に更新され（`Last-Modified`、2026-12-25 に `curl -sL` で確認）、`omc`・`omlibrary` は `1.28.0-1` だけになった。`release` は「最新の安定版」を指す流動の索引で、古い版は残らない。
- `precice` ジョブは `needs: openmodelica` なので、`openmodelica` が落ちて skipped になった（`.github/workflows/ci.yml` の `precice` ジョブ）。ほかの 11 ジョブは成功し、core は PASS 2126・FAIL 0・SKIP 0 だった。
- 版ごとの保管庫 `https://build.openmodelica.org/omc/builds/linux/releases/1.27.2/` に、同じ形の apt の木がある。`dists/noble/release/binary-amd64/Packages.gz` に `omc`・`omlibrary`・`omc-common`・`libomc`・`libomcsimulation` の `1.27.2-1` があり（`Filename` は保管庫の `pool/contrib-noble/`）、`dists/noble/Release` と `Release.gpg` がある。`InRelease` は無い（404）。
- 手元（2026-12-25）で、root なし・何も入れずに確かめた。鍵 `https://build.openmodelica.org/apt/openmodelica.asc` の主鍵の指紋は `OPENMODELICA_KEY_FPRS` の 2 本と同じ。`gpg --verify Release.gpg Release` は、その鍵（5DE8…B30A）で `Good signature`。`Release` の `Packages.gz` の SHA256 は取得した `Packages.gz` と一致。一時の設定の `apt-get update`（終了コード 0）のあと、`apt-cache policy omc omlibrary omc-common libomc libomcsimulation` の候補はどれも `1.27.2-1`。`apt-get install` は実行していない（deb の取得・展開は未実行）。

## 決定

1. CI で OpenModelica を入れる 3 か所の取得元を `deb [arch=amd64 signed-by=…] https://build.openmodelica.org/omc/builds/linux/releases/1.27.2/ noble release` に替える。`omc=1.27.2-1 omlibrary=1.27.2-1` の固定、鍵の取得元、`OPENMODELICA_KEY_FPRS` の指紋の照合、`scripts/apt-install.sh` の使い方は変えない。
2. omc の版は上げない（1.27.2 のまま）。
3. 3 か所が同じ保管庫の行で、流動の索引を取得元にしていないことを `tests/test_ci_workflow.py`（`OpenModelicaArchiveSource`）が確かめる。

## 結果

- 保管庫は署名つき（`Release.gpg`）で、版が動かない。流動の索引の更新で固定した版が消える形は無くなる。CI での通過は push のあとの run で確かめる（この ADR の時点では未確認）。
- 1.28.0 へ上げるかは所有者の判断待ち。上げるなら、(1) 教材の版の記述（02 章など）、(2) `data/omc-version-drift-2026-12/` の「1.27.2 では未実行」の結果の取り直し、(3) CI の固定（`omc=`・保管庫の URL、この試験）を変える。
- 弱点: 保管庫が消えたり、鍵が替わったりしたら、また落ちる（鍵は指紋の照合が検知する）。備えの案（実装しない）: `precice-openfoam` ジョブの ESI の deb（`scripts/esi-deb-cache.sh`）に倣い、`omc`・`omlibrary` と依存の deb を `actions/cache` に置き、SHA-256 の一覧と照合して入れる。
- 保管庫の `Packages.gz` の取得で apt が一度 404 を表示する圧縮形式がある（`Packages.xz` など。終了コードは 0）。
