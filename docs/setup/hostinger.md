# Hostinger VMへの引き継ぎと安全な閲覧

## まずホストとコンテナを区別する

この作業で検証した保存先はコンテナ内の `/opt/data/monorepo/Chaos/ModelicaLearningJP` である。Hostinger VMのユーザー名、ホーム、Docker volume対応は仮定しない。VMで `pwd`、`id`、`printf '%s\n' "$HOME"`、`uname -sm` を実行し、コンテナを使う場合はホスト側管理者がvolumeの永続化を確認する。秘密鍵は教材へコピーしない。

## リポジトリ取得

指定先は非公開リポジトリであり、読み取り権限が必要。最初にSSH認証を確認する。GitHubのSSHテストは認証成功でもシェル非提供のため通常終了コード1になるので、メッセージも確認する。

```sh
ssh -T git@github.com
git ls-remote git@github.com:asari300/20261103_ModelicaLearningJP.git
```

以下は専用ブランチがpush済みになってから、新しいVMで実行する。既に保存先が存在する場合はcloneを重ねず、`git status --short`、`git remote -v` とHANDOFFを先に確認する。

```sh
mkdir -p /opt/data/monorepo/Chaos
git clone --branch rebuild/terra git@github.com:asari300/20261103_ModelicaLearningJP.git /opt/data/monorepo/Chaos/ModelicaLearningJP
cd /opt/data/monorepo/Chaos/ModelicaLearningJP
git status --short
git rev-parse HEAD
```

通常cloneではブランチ内容がリポジトリ直下にある。開発作業を分離するなら、既存worktree/ブランチ名との衝突を確認してから次を実行する。

```sh
git worktree list
git worktree add -b study/local .git-worktree/study-local HEAD
```

`.git-worktree/` 自体は通常Git追跡外。開発worktree内のファイルは、そのブランチのリポジトリ直下としてGitHubに保存される。ディレクトリの入れ子を二重にcloneする必要はない。

## コア環境と閲覧

```sh
python3 --version
python3 -m venv .venv
. .venv/bin/activate
python3 -m http.server 8000 --bind 127.0.0.1
```

閲覧URLは `http://127.0.0.1:8000/slides/index.html`。VMのループバックを手元から開くにはSSHトンネルを使う。`<VM_HOST>` と `<USER>` は実際の接続先に置き換える。認証情報を教材やGitに保存しない。

```sh
ssh -L 8000:127.0.0.1:8000 <USER>@<VM_HOST>
```

これはデプロイではなくローカル閲覧。教材用HTTPサーバを `0.0.0.0` で公開しない。MarkdownとコードはHTTPなしでも直接読める。HTMLのコピーやモジュール読込、図の描画はブラウザとセキュリティ制約に依存するため、HTTPでの閲覧を推奨する。オフライン制約は実装済みのREADMEと第三者資産一覧を参照する。

## 依存の段階

1. Markdown/HTML閲覧: Pythonサーバは便宜的なもの。モデル計算には不要。
2. コア教材生成/数値例: READMEと固定依存ファイルの実コマンドを使う。未固定の最新版を一括更新しない。
3. Rust: `rustc --version`、`cargo --version` を記録し、提供されたmanifestとlockを使う。
4. OpenModelica、FMPy、OpenFOAM、通信スタック: 任意依存。まず基礎例とローカルモックで確認し、別段階で導入する。

環境調査時にはOpenModelica/OpenFOAMは未導入だった。VMに導入済みでも、記録された版・MSL・OS/ABI・共有ライブラリ条件との一致を検証する。商用ツールの購入や実設備アクセスはこの教材のセットアップに含まれない。

## 再開時の順序

HANDOFF → reports/STATUS → reports/validation の順に読み、未検証範囲を確認する。最新ファイルに実装されているコマンドだけを実行する。manifestのハッシュ一致は転送整合性を示すものであり、Modelicaの物理的正しさや署名による発行者証明を意味しない。
