# Hostinger VMへの引き継ぎと安全な閲覧（過去の記録）

> **この文書は過去の記録である。** 2026-11-08 より前の、Hostinger VM（コンテナ）へ非公開リポジトリを移すときの手順を残している。今の運用（worktree、mise、CI、`/start-session`・`/finish-session`）は [CLAUDE.md](../../CLAUDE.md) と [HANDOFF.md](../../HANDOFF.md)、実行済みの範囲は [README](../../README.md) の「検証済みの範囲」にある。以下は、今も有効な部分（ホストとコンテナの区別、SSHトンネルでの閲覧、公開しない・秘密を置かない、依存の段階の考え方）だけを現状に合わせて残した。

## まずホストとコンテナを区別する

当時の保存先はコンテナ内の `/opt/data/monorepo/Chaos/ModelicaLearningJP` だった。今の正本はGitHubの `main` で、保存先のパスは仮定しない。Hostinger VMのユーザー名、ホーム、Docker volume対応も仮定しない。VMで `pwd`、`id`、`printf '%s\n' "$HOME"`、`uname -sm` を実行し、コンテナを使う場合はホスト側管理者がvolumeの永続化を確認する。秘密鍵は教材へコピーしない。

## リポジトリ取得

リポジトリは2026-11-08から公開（public）で、読み取り権限は要らない（それまでは非公開でSSH認証が必要だった）。既に保存先が存在する場合はcloneを重ねず、`git status --short`、`git remote -v` とHANDOFFを先に確認する。

```sh
git clone --branch main https://github.com/asari300/20261103_ModelicaLearningJP.git
cd 20261103_ModelicaLearningJP
git status --short
git rev-parse HEAD
```

通常cloneではブランチ内容がリポジトリ直下にある。作業するときは `main` を直接編集せず、worktreeを切る（`/start-session`、手順は [CLAUDE.md](../../CLAUDE.md) の1節）。`.git-worktree/` 自体はGit追跡外で、worktree内のファイルはそのブランチのリポジトリ直下としてGitHubに保存される。

## コア環境と閲覧

```sh
mise trust && mise install --locked
mise run setup                                  # .venv に固定依存を入れる（mise を使わないなら sh scripts/setup.sh）
python3 -m http.server 8000 --bind 127.0.0.1
```

閲覧URLは `http://127.0.0.1:8000/slides/index.html`。VMのループバックを手元から開くにはSSHトンネルを使う。`<VM_HOST>` と `<USER>` は実際の接続先に置き換える。認証情報を教材やGitに保存しない。

```sh
ssh -L 8000:127.0.0.1:8000 <USER>@<VM_HOST>
```

これはデプロイではなくローカル閲覧。教材用HTTPサーバを `0.0.0.0` で公開しない。MarkdownとコードはHTTPなしでも直接読める。HTMLのコピーやモジュール読込、図の描画はブラウザとセキュリティ制約に依存するため、HTTPでの閲覧を推奨する。オフライン制約は [README](../../README.md) と第三者資産一覧（[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md)）を参照する。

## 依存の段階

1. Markdown/HTML閲覧: Pythonサーバは便宜的なもの。モデル計算には不要。
2. コア教材生成/数値例: `mise run setup` と固定依存ファイル。未固定の最新版を一括更新しない。
3. Rust: `rustc --version`、`cargo --version` を記録し、提供されたmanifestとlockを使う。
4. OpenModelica、FMPy、OpenFOAM、preCICE、通信スタック: 任意依存。まず基礎例とローカルモックで確認し、別段階で導入する。

当時の環境調査ではOpenModelica/OpenFOAMは未導入だった。その後、OpenModelica 1.27.2、OpenFOAM Foundation 12、preCICEはGitHub Actionsの環境で実行し、結果をREADMEの「検証済みの範囲」に書いてある（VMには入れていない）。VMに導入しても、記録された版・MSL・OS/ABI・共有ライブラリ条件との一致を検証する。商用ツールの購入や実設備アクセスはこの教材のセットアップに含まれない。

## 再開時の順序

[CLAUDE.md](../../CLAUDE.md) → [HANDOFF](../../HANDOFF.md) → [README](../../README.md) の「検証済みの範囲」→ [doc/reports/STATUS](../reports/STATUS.md) の順に読み、未実行の範囲を確認する。最新ファイルに実装されているコマンドだけを実行する。manifestのハッシュ一致は転送整合性を示すものであり、Modelicaの物理的正しさや署名による発行者証明を意味しない。
