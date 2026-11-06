# GitHubからの復元検証

2026-11-06 UTC、親エージェントが実行。

- 取得元: `git@github.com:asari300/20261103_ModelicaLearningJP.git`、branch `rebuild/terra`
- 取得コミット: `ba11eff10d534551daac1c1d631dbe524d0e3bbb`
- 復元先: 元worktree配下 `data/cache/restore-ba11eff`（Git追跡外の独立clone）
- manifest基準: `f9de16b2055f3c1f74c0b9f148d7c6064631360f`

実行コマンド:

```sh
git clone --single-branch --branch rebuild/terra git@github.com:asari300/20261103_ModelicaLearningJP.git data/cache/restore-ba11eff
# 以下は復元先をcwdとして実行
python3 scripts/handoff.py verify
python3 scripts/validate_repository.py
python3 scripts/validate_all.py
```

結果: manifest対象240ファイルのサイズ/SHA-256一致、静的検査0 errors、CORE42 PASS/0 FAIL/0 SKIP。復元先にdata/cacheは存在せず、公式FMU・SSP schema・browser cacheなしでコアを実行できた。Python3.12.3と既存の固定Markdown依存を使用したため、新OSへのPython/依存インストールを検証したという意味ではない。

最終patchは0 bytes。基準コミットに全対象ファイルが保存済みのため、復元時のpatch適用は不要。このレポートとmanifest/patchを含むhandoffディレクトリ自体はmanifestのハッシュ対象外。将来本文/コードを編集した場合はbuild/verifyをやり直す。
