# セットアップ・引継ぎ検証

記録: 2026-11-05 10:35 UTC。実環境と検出版は `reports/environment.json`（Python 3.12.3、Linux x86_64、rustc/cargo 1.99.1、omc/OpenFOAM 検出なし）。Terra effort 実値未確認。

## 実行結果

- TDD: `python3 -m unittest discover -s tests -p test_handoff.py -v` は実装前に script 不在で失敗、実装後成功。小さな一時 Git repo で tracked の staged+unstaged 変更、削除、staged 新規と untracked を作成し、base の clone に patch を適用し untracked を直接コピーして SHA256/size 照合。元ファイルの改変と manifest 中の hash 改変をそれぞれ検出。元 repo の Git index は変更していない。
- `python3 -m unittest discover -s tests -p test_tooling.py -v`: scripts 不在で RED、追加後 GREEN。core test の skip が非成功になること、ensurepip 不足時の管理者向けエラー、環境情報を確認。
- `scripts/setup.sh`: この環境では system Python の ensurepip 不足で失敗。システム導入せず administrator に python3-venv 等を依頼するエラーを出力。`VENV_DIR=.venv-integration scripts/setup.sh` は既存 pip 使用で markdown-it-py 3.0.0、mdurl 0.1.2 を導入し成功。新規 venv の成功は未検証。
- `PYTHON=.venv-integration/bin/python scripts/validate_all.sh`: CORE 34 PASS、0 FAIL、0 SKIP（後続の並行追加を含む最終実行）。FMI/browser は任意で未実施、OpenModelica/OpenFOAM 本体は対象外。並行編集のため後で再実行すること。
- `PYTHON=.venv-integration/bin/python scripts/validate_all.sh --fmi`: CORE 32 PASS、FMI 0 PASS / 1 SKIP（REFERENCE_FMU 未指定）、終了 1。skip は合格に数えない。browser は未実施。
- `python3 scripts/validate_repository.py`: 0 validation error(s)。静的検査のみ。

## 使い方と範囲

1. `scripts/setup.sh` は core Python venv と `scripts/requirements-slides.txt` の固定依存のみを導入。既存 pip 入り環境には `VENV_DIR=/path/to/venv scripts/setup.sh` を使える。OS package、OpenModelica、OpenFOAM、FMPy、browser は自動導入しない。
2. `scripts/validate_all.sh` は core のみ。既定 interpreter は `.venv/bin/python`、変更時 `PYTHON=/path/to/python`。`--fmi` は REFERENCE_FMU と FMPy、`--browser` は Playwright と Chromium を要求し、要求されたテストが skip/失敗/0件の場合は終了 1。未指定の optional は NOT RUN と表示し core 成功に混ぜない。
3. 作業が静止した後に `python3 scripts/handoff.py build --base 20e46c5efc009afc73c170e91b1f4cbc459ef5ff`、直後に `python3 scripts/handoff.py verify`。作業を変えると inventory が古くなるため、親が最終 commit 前に再生成・再検証する。base object が復元先で利用可能であることが必要。
4. `manifest.json` は生成 UTC 時刻・基準 commit・パス・バイト数・SHA256 を保持。対象は Git tracked と nonignored untracked の実ファイル。`worktree.patch` は base から作業ツリーへの tracked 変更（stage と未 stage の最終合成、binary 対応）だけ。untracked は patch ではなく元のパスで実ファイルを別途転送する。base checkout → `git apply handoff/worktree.patch` → untracked ファイルと manifest をコピー → `python3 scripts/handoff.py verify`。検証側にも本 script が必要。patch 自体はハッシュ対象外で、manifest 自体の真正性は保証しない。信頼できる別経路で署名等を提供すること。
5. 循環と漏洩防止のため `handoff/` 全体、`.git`、cache/build/venv ディレクトリ、archive、patch/diff、ログ、`.env` と一般的 secret/key 名を対象から外す（厳密なパターンは `scripts/handoff.py`）。symlink は拒否。名前ベースの除外は全秘密を検出できないため、配布前に人が内容とライセンスを確認する。除外された必要データがあれば別経路で管理する。
