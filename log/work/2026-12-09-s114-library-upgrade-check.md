# S114 `library-upgrade-check`

| | |
| --- | --- |
| 日付 | 2026-12-09 |
| ブランチ | `feature/s114-library-upgrade-check` |
| worktree | `.git-worktree/s114-library-upgrade-check` |
| Phase | 本編 第 4 波（所有者の依頼） |
| セッション文書 | `doc/sessions/S114-library-upgrade-check/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

所有者の依頼（2026-12-09）「バージョンアップできるか検証したい」。S111 が CI で回す Chemical v2.0.0・PowerSystems v2.0.0 を、配布元の新しい候補に置き換えても同じ検証が通るかを確かめる。CI の固定（`ci.yml`）は変えない。

## 決めたこと

- 候補は、配布元のタグ・ブランチを全部見て、2025 年以降に動いたものに絞った。Chemical は `v2.0.0`・`master`（2.0.1）・`Branch_21818556`（2.0.2）と、参考に 1.x の `Branch_v1.4.1`（1.4.2）。PowerSystems は `v2.0.0`・`master`（2.1.0）。
- 検証は S111 の `.mos` と `verify_*.py` を無改造で使った。手直しが要らなかったので、スクリプトと試験は変えていない。
- `ci.yml` は変えていない。上げるかどうかと、タグの無い commit に固定する方針は、所有者の判断（解説書の「次回」）。

## やったこと

- 配布元（GitHub の API）で候補の SHA・日付・`package.mo` の version と `uses`・v2.0.0 からの変更・ライセンスを確かめ、`doc/research/library-upgrade-check-2026-12-09.md` に書いた。`doc/research/libraries-2026-12-09.md` に追記の節（7 節）、`src/Modelica/external/README.md` に 1 段落。
- 6 候補（Chemical 4、PowerSystems 2）を、専用の空ディレクトリに SHA 固定で取得し（`rev-parse HEAD` が一致）、`HOME` を MSL 4.1.0 だけにして手元の OpenModelica 1.27.2 で実行した。

## 検証

- 手元で実行（OpenModelica 1.27.2、2026-12-09、同時の `omc` は 1 つ）:
  - Chemical v2.0.0: 264 式・264 変数、暗黙の比熱 4179.805 J/(kg K)、assertion 警告 2 件、`timeTotal` 2.8〜3.4 s（3 回）。S111 の値を再現。
  - Chemical `master`（`33474b4f`）と `Branch_21818556`（`b25facbd`）: 272 式・272 変数、暗黙の比熱 4179.794 J/(kg K)、assertion 警告 2 件（同じ変数・同じ値）、fallback ソルバ警告なし、`timeTotal` 1.4〜1.8 s（各 3 回）。検証スクリプトは終了コード 0。
  - Chemical `Branch_v1.4.1`（参考）: 117 式、assertion 警告 3 件、検証スクリプトは終了コード 0。
  - PowerSystems v2.0.0 と `master`（`a6ec86f7`）: 208 式・208 変数、P = 8323.2 W、回転の誤差 1.4068746168049984e-12 V（全桁一致）、警告 0 件。検証スクリプトは終了コード 0（各 3 回）。
- 未実行: CI（このセッションは `ci.yml` を触っていない）。ほかの `Examples`・`Tests`、ライブラリ付属の参照結果との比較。
- `.venv/bin/python scripts/build_slides.py`: 36 章 489 枚（差分なし）。`.venv/bin/python scripts/validate_all.py`（core）: `PASS=317 FAIL=0 SKIP=0 EXPECTED_FAIL=0`、終了コード 0。`.venv/bin/python scripts/validate_repository.py`: 0 件のエラー。（`mise install --locked` は `bun@latest is not in the lockfile` で失敗したので、`mise run setup` だけで `.venv` を作った。この件は S114 の変更とは無関係。）
- 追加の試験: なし（スクリプトを変えていないため）。

## 残したこと

- 上げるか（Chemical は `master` か 2.0.2 か）、タグの無い commit に固定する方針でよいか、17 章の「v2.0.0」「264 式」を直すか（解説書の「次回」）。
- 17 章・カタログ・`ci.yml` は、並行するセッションの持ち分のため触っていない。
- CI の run: s114 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
