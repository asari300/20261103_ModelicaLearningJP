# S134 `precice-openfoam-cache-only`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s134-precice-openfoam-cache-only` |
| worktree | `.git-worktree/s134-precice-openfoam-cache-only` |
| Phase | CI の外部不調への対策（S044・S060・S095 の続き） |
| セッション文書 | `doc/sessions/S134-precice-openfoam-cache-only/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

CI の `precice-openfoam` が、dl.openfoam.com のボット確認の HTML（run 49783322508 の 1 回目、run 49802544386 の 1 回目と再実行）で 3 回落ちた。キャッシュが当たったときは配布元に接続せず、キャッシュした deb だけで入れる形にする。完全性の照合を弱めない。回避の細工はしない。

## 決めたこと

- deb 6 個の SHA-256 の一覧 `scripts/esi-debs-2606.sha256` と、戻した deb を全部照合する（`esi-deb-cache.sh verify`、`result=ok|nolist|mismatch`）。ok なら `apt-install.sh 60` にパスを渡して入れる。nolist・mismatch・キャッシュ外れは従来の step。
- 一覧は手元から配布元の署名つき索引で作った（`Release.gpg` を公開鍵で `gpgv` 検査して Good signature。`Release` の SHA256 と `Packages` が一致）。憶測のハッシュは書いていない。キャッシュの中身との一致は最初の CI の run で確かめる（2 段階目は解説書 6 節の (ii)(iii)）。
- キーは v1 のまま。ジョブ数 15。`stale` は一覧があれば索引を 1 回見て、取れなければ警告して続ける（「当たったら一切接続しない」の例外。判断待ち、既定は残す）。
- 既定で進めた: step を 2 つ足した（照合、キャッシュだけで入れる）。ch02 は core・rust の step 数だけを数えるので影響なし。

## やったこと

- `.github/workflows/ci.yml`（`precice-openfoam` の step 4 つ）、`scripts/esi-deb-cache.sh`（`verify`・`stale` の拡張・`stage` の SHA-256 出力）、`scripts/esi-debs-2606.sha256`（新）、`tests/test_ci_workflow.py`（8 件増）、`CLAUDE.md` 3 節の 1 文。
- セッション文書、索引・計画の行、この記録。

## 検証

- 実行した（手元）: `tests.test_ci_workflow` 38 件 OK（変更前は 30 件）。`sh -n scripts/esi-deb-cache.sh`。YAML の読み込み（別 worktree の `yaml`、`ci.yml` が 15 ジョブ）。`stale` を本物の索引に当てて 6 個の SHA-256 が全部見つかる。
- 配布元への接続（手元、各 1 回）: `add-debian-repo.sh` の HEAD（200・`application/x-sh`）と本文、`pubkey.gpg`、`Release`・`Release.gpg`、`Packages.gz`、`dl.openfoam.org/gpg.key` の HEAD。回避の細工なし。
- `gh cache list`: `esi-debs-v1-ubuntu-24.04-2606` は 74.64 MiB、作成 2026-12-02T11:15:44Z、最終利用 2026-12-16T13:06:56Z。一覧の 6 個の大きさの合計 78275554 バイト = 74.65 MiB と一致。
- 未実行（CI）: ジョブ全体（パス指定の `apt-get install`、本物のキャッシュでの `verify`）。
- 合成: 試験の deb・索引は偽。
- CI の結果: マージ後に親が確かめる。

## 締めの検査

- 実行した（手元）: `validate_all.py`（core）`PASS=488 FAIL=0 SKIP=0 EXPECTED_FAIL=0`。`validate_repository.py` 0 validation error(s)。`check_docs.py` はデッキ全件 OK、リンクは文書 540 件・相対リンク 1444 件・切れ 0 件。`build_slides.py` は book を触っていないので未実行。
- ステージした差分の漏洩検査: コミット前に実行（`/home/`・ログイン名・メール・トークン）。
- `scripts/handoff.py build` → `verify`: 最後のコミットで実行。

## 残したこと

- 最初の CI の run で `verify` が ok になるか。mismatch なら一覧かキャッシュのどちらが誤りかを署名つき索引で確かめる。
- ESI が 2606.0 の正式版を出したときの一覧の作り直し。
- `stale` を残すか（判断待ち）。
