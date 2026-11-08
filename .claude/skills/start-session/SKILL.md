---
name: start-session
description: ModelicaLearningJP で新しいセッション（作業）を始める。S 番号を決め、git worktree に feature ブランチを切って .venv を作り、doc/sessions/SNNN-<topic>/ のスライドと解説書の雛形、作業記録の下書きを作る。「作業を始める」「次のセッション」「worktree を切って」と言われたとき、またはこのリポジトリで実装・修正・文書作成を始める前に使う。手本は GlobeMode の同名スキル。
---

# セッションの開始

このリポジトリでは **`main` の作業ツリーを直接編集しない**。1 タスク = 1 セッション = 1 worktree。理由は [CLAUDE.md](../../../CLAUDE.md) の 1 節。

## 1. S 番号と topic を決める

- S 番号は [doc/sessions/README.md](../../../doc/sessions/README.md) の索引で最大の番号 + 1（3 桁）。並行するセッションと番号がぶつかったら、マージの直前に main の索引を見て振り直す。
- topic は英小文字とハイフン（例 `audit-must-fixes`）。依頼から自分で決めてよい。
- どの段階の作業かを [doc/plan/rebuild.md](../../../doc/plan/rebuild.md) のセッション表で確かめる。

## 2. worktree を作る

```bash
MAIN=$(git worktree list --porcelain | awk '/^worktree /{print $2; exit}')
TOPIC=sNNN-<topic>
WT="$MAIN/.git-worktree/$TOPIC"
git -C "$MAIN" worktree list                 # 同名が無いか
git -C "$MAIN" status --porcelain            # main に未コミットの変更があれば止めてユーザーに伝える
git -C "$MAIN" worktree add -b "feature/$TOPIC" "$WT" main
cd "$WT" && mise trust && mise install --locked && mise run setup   # .venv は worktree ごと。共有・symlink しない
```

- FMI 群を回すなら `.venv/bin/pip install -r requirements-fmi.txt`。

## 3. セッション文書の雛形

```bash
mkdir -p "doc/sessions/SNNN-<topic>"
cp doc/sessions/_template/slides.html "doc/sessions/SNNN-<topic>/slides.html"
cp doc/sessions/_template/解説書.md   "doc/sessions/SNNN-<topic>/解説書.md"
```

- タイトルと日付と `data-deck`（`ModelicaLearningJP SNNN 題名`）を書き換える。中身は終わりに `/session-docs` の手順で書く。
- 索引に行を足し、状態を「作業中」にする。

## 4. 作業記録の下書き

`log/work/<YYYY-MM-DD>-sNNN-<topic>.md` を [log/work/_TEMPLATE.md](../../../log/work/_TEMPLATE.md) から作り、「日付 / ブランチ / worktree / 依頼」まで埋める。

## 5. 以降は worktree の中で作業する

- すべてのコマンドとファイル編集を `$WT` で行う。絶対パスで `$WT` を指す。
- 終わったら `/finish-session`。
