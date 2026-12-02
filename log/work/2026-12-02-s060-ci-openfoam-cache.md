# S060 `ci-openfoam-cache`

| | |
| --- | --- |
| 日付 | 2026-12-02 |
| ブランチ | `feature/s060-ci-openfoam-cache` |
| worktree | `.git-worktree/s060-ci-openfoam-cache` |
| Phase | CI の保守（S041・S043・S044 の続き） |
| セッション文書 | `doc/sessions/S060-ci-openfoam-cache/` |
| セッション記録 | 親が `log/sessions/` にコミットする |

## 依頼

CI の `precice-openfoam` が ESI 版 OpenFOAM の deb を取りに行く所の、外部の不調への対策。取得失敗時の `partial/` の診断、成功した回の deb の `actions/cache`、CLAUDE.md の同時のサブエージェントの上限（3 体）の反映。

## 決めたこと

- キャッシュは分離型の `actions/cache/restore@v6`・`save@v6`。保存は入れた後で、外れたときだけ。戻した deb は apt が索引と照合する（`dpkg -i` で直接入れない）。
- 対象は `openfoam*.deb`（run 44463295341 の成功した回のログで 6 個、約 78 MB）。
- 診断は `scripts/apt-install.sh` の `APT_FAIL_HOOK` で、失敗のたびに動かす。
- 取得のやり直しは足さない（理由は解説書）。
- `permissions:` は広げない。第三者の action は足さない。

## やったこと

- `scripts/esi-deb-cache.sh`（restore・stage・stale・diagnose）、`scripts/apt-install.sh` に `APT_FAIL_HOOK`、`.github/workflows/ci.yml` の `precice-openfoam` に step 5 つ（探す・戻す・集める・保存・古さの確認）と ESI の step の `env:`。
- `tests/test_ci_workflow.py` に 11 件（step の順、キー、固定、診断の hook、スクリプトの動き）。
- `CLAUDE.md`: 6 節のサブエージェントの上限と、3 節の CI の説明に 1 文。
- `doc/sessions/S060-ci-openfoam-cache/`、索引、`doc/plan/rebuild.md`。

## 検証

- 実装の前に `tests.test_ci_workflow` を回し、3 件が落ちる（失敗 2、エラー 1）ことを確かめた。
- 手元で実行: `tests.test_ci_workflow` 26 件 OK（偽の archives・partial。apt・sudo は動かしていない）。
- 手元で実行: 締めの検査の数字は下に書く。
- 未実行: `mise run check` の全体、実際の apt・SourceForge・`actions/cache`。
- CI: run 46869112981（main f2c38a6、2026-12-02、親が `gh run view` とログで確認）は 13 ジョブすべて成功。キャッシュが外れる経路と保存を確認した（`Cache not found for input keys: esi-debs-v1-ubuntu-24.04-2606` → `保存する deb: 6 個` → `Cache saved with key: esi-debs-v1-ubuntu-24.04-2606`）。当たる経路も run 46871620014（main 34588ee、2026-12-02、親がログで確認）で確かめた（`Cache restored from key: esi-debs-v1-ubuntu-24.04-2606` → `戻した:` が 6 行、古さの警告なし、13 ジョブすべて成功）。apt のログに ESI の `Get:` 行が無いことまでは見ていない。診断の経路は失敗が再発したときだけで、CI では未確認

## 残したこと

- 判断待ち（既定で進めた）: やり直しを足さない／キーに ESI の版を入れない（`stale` の警告で手で上げる）／索引と `add-debian-repo.sh` は取り続ける。
