# リポジトリ品質監査 2026-11-26

監査: 親（DeepSeek）/ 日付 2026-11-26 / 対象 `main` e9552f4（S047 のマージ後）と S048 の差分

対象: `main` の写しと worktree `.git-worktree/s048-audit-pass`。読んだだけで終わらせず、手元で再現できるものは実行して確かめた。CI とネットワークが要るものは未確認と書いた。

## このリポジトリは何か

建築設備・熱流体・冷凍空調を題材に、Modelica・FMI・SSP・制御を学ぶ日本語教材。36 章の本文、384 枚の HTML スライド、Python・Rust・C・Modelica・OpenFOAM の小さな実装例、5 言語（Julia・Zig・Go・Elixir・Gleam）から C 製の熱 FMU を呼ぶ例、12 ジョブの GitHub Actions。実設備にはつながず、通信は loopback か mock だけ。

想定した負荷: 1 人が WSL（RAM 8 GB）で script と試験を回す。worktree は同時に 1 つ。CI は `main` への push で回る。公開リポジトリなので、秘密と個人情報の混入を最も重く見た。

## 実行した検査

- `python3 scripts/validate_repository.py`: 直す前 **13 件** → 直した後 **0 件**（実リポジトリのルート）。
- `PYTHON=/usr/bin/python3 sh scripts/validate_all.sh`: **core 124 件 合格・FAIL 0・SKIP 0**。
- `python3 -I .claude/skills/session-docs/check_docs.py`: 文書 197・相対リンク 554・切れ **0**。
- `sh -n scripts/*.sh`、JSON の parse、`compileall`（scripts・src/Python・tests・.claude/hooks）: すべて通る。
- `python3 scripts/handoff.py verify`: 514 ファイル一致（S048 の最後に作り直した）。
- 追跡ファイルの秘密の形（`ghp_`・`github_pat_`・`AKIA`・`sk-`・秘密鍵）と、私的 IP・`/home/<名前>` の `git grep`: 現在の追跡ファイルに 0 件（監査報告の中の説明用の文字列を除く）。
- セッション: `doc/sessions/S001〜S047` の 47 組に `slides.html` と `解説書.md`、`log/work/` に 47 枚、索引に 47 行。`log/sessions/` の 2 ファイルに 47 の S 番号がすべて出てくる。`save_session_log.py --check` は 2 件・取りこぼし 0 件。
- 前回の監査（[2026-11-19](2026-11-19-ponytail-audit.md)）の 13 件は、S032〜S047 の記録と現在のコードで、直っていることを確認した（伏せ字、handoff、FMI の cwd、Rust の NaN、スライドのキー、OpenFOAM の交換、`timeout-minutes` と鍵の指紋など）。個別の再現試験は前回の報告と各セッションの記録にある。

## 指摘（重要な順）

### 直したもの

1. **静的検査が、コミットしない会話ログを読んでいた**（再現済み、重さ 高）
   - `scripts/validate_repository.py:62-63` は `log/sessions/` を除外していたが、`log/local/` を除外していなかった。手元には `log/local/` があるので、会話ログの中の当時のパス（`reports/STATUS.md`、`../../../CLAUDE.md` など）を「切れたリンク」として 13 件報告し、`mise run check` が必ず落ちた。CI には `log/local/` が無いので通り、手元と CI で結果が違った。
   - 直し: `p.relative_to(root).parts[:2] not in (('log', 'sessions'), ('log', 'local'))`。実リポジトリのルートで 0 件。`tests/test_repository_validation.py` の `test_log_local_links_are_not_checked_but_other_places_are` が、除外を外すと落ちる。
2. **セッションの 3 点セットに検査が無かった**（追加、重さ 中）
   - 索引に載っていないセッションや、`解説書.md` の欠けは、人の注意でしか見つからなかった。
   - 直し: `validate_repository.py` が各 `doc/sessions/S[0-9]{3}-*` に `slides.html` と `解説書.md` があること、索引の**表の行**（`| S048 |`）があることを見る。索引の文中に S 番号が出てくるだけでは通さない（`refine(validation)`）。`test_session_directories_need_slides_explanation_and_index_row` が、索引に S002 を文中で書いても、行が無ければ落ちることを確かめる。

### 直していないもの

3. **CI が外部の鍵を指紋で確かめない箇所が 2 つ残る**（読んで確認、重さ 低）（`.github/workflows/ci.yml:179-185,235`）
   - ESI の `add-debian-repo.sh` は、取得したファイルの先頭が `#!` であることだけを見て実行する（S044）。Foundation の `gpg.key` は `/etc/apt/trusted.gpg.d/` に置くだけで、指紋を見ない（`signed-by` でも絞っていない）。
   - 直さない理由: 正しい指紋をこの環境で取得・確認できない（ネットワークが無い）。S035 の OpenModelica と同じ形（指紋の定数と照合）にするのが筋だが、値を推測で書かない。
   - 飛ばした場合: CI の取得経路が乗っ取られたとき、鍵をそのまま信頼する。前回の監査と同じ指摘で、優先度は低いが残る。

## 確かめられていないこと

- GitHub Actions の実行（ネットワークが無い。push もこの環境からはできない）。
- `mise run check` の `mise` 経由の実行（`.venv` が無いため、同じスクリプトを `PYTHON=/usr/bin/python3` で回した）。
- FMI・SSP・protocols・lang・Rust・OpenFOAM・preCICE の任意群（依存と実ツールが無い）。前回の CI の結果（run 44459563568、12 ジョブ成功）を事実として参照しただけで、今回は再実行していない。
- 実機（ESP32、BACnet、KNX）と実設備。
- 他モデル（Mimo・Qwen・GLM）による差分のレビュー: DeepAI Code の同時実行の上限（2 件）を別の作業（`20261120_conclave`）のサブエージェントが使っていたため、6 回試して開始できなかった。この報告は親の実行と静的検査にもとづく。
