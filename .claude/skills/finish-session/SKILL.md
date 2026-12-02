---
name: finish-session
description: ModelicaLearningJP のセッションを締める。試験と生成物の検査、スライドと解説書の検査、伏せ字にしたセッション記録のコピーと漏洩チェック、作業記録の仕上げ、feature ブランチへのコミット、main への --no-ff マージと push までを順に行う。「作業を終わる」「まとめて」「コミットして」と言われたとき、または一区切りついたときに使う。手本は GlobeMode の同名スキル。
---

# セッションの締め

順番に通す。**どれかが落ちたら、そこで止めて報告する。** 検査を通さずにコミットしない。すべて worktree（`$WT`）で実行する。

```bash
MAIN=$(git worktree list --porcelain | awk '/^worktree /{print $2; exit}')
```

## 1. 試験と生成物（触った範囲に応じて）

```bash
uptime                                                   # load average が 10 を超えていたら重い群を並べない
mise run check                                           # core・静的検査・伏せ字の規則。件数（PASS/FAIL/SKIP）を作業記録へ
mise run lang:test                                       # src/{Julia,Zig,Go,Elixir,Gleam} を触ったら
.venv/bin/python scripts/validate_all.py --group fmi     # FMI / C の FMU を触ったら
.venv/bin/python scripts/build_slides.py                 # book/ を触ったら（36 章 426 枚）
.venv/bin/python scripts/build_catalog.py build          # catalog/ を触ったら
.venv/bin/python scripts/validate_repository.py          # 0 errors
```

- Rust を触ったら `cargo test`（`CARGO_BUILD_JOBS=2`）。実 FMU・実 CFD・実機の成功をモックで代用しない。

## 2. スライドと解説書

`/session-docs` の手順で書き上げてから検査する。

```bash
python3 -I .claude/skills/session-docs/check_docs.py
uv run --no-project --with playwright python .claude/skills/session-docs/render_slides.py doc/sessions/SNNN-<topic>/*.html
```

- 全デッキ OK、相対リンク切れ 0、render の問題 0。スクリーンショット（`log/local/render/`）を 1 枚は目で見る。

## 3. セッション記録をコピーして伏せ字を検査する

フックは main の `log/local/` に整形版を書く。最新に書き直してから worktree の `log/sessions/` にコピーする。

```bash
BRANCH=$(git branch --show-current)
MD=$(CLAUDE_PROJECT_DIR="$MAIN" python3 .claude/hooks/save_session_log.py --latest --match "$BRANCH" --out "$MAIN/log/local")
cp "$MD" log/sessions/
python3 .claude/hooks/save_session_log.py --check log/sessions/*.md
```

- `--check` の取りこぼしが 0 件。あればフックの `REDACTIONS` に規則を足して作り直す。手で直さない。
- 規則で消せない利用者固有の語（ログイン名・メールの断片など）は、main の `log/local/redact-extra.txt`（コミットしない。1 行 1 語、`#` 行と 3 文字未満は無視、正規表現でなく文字列そのまま）に書く。`redact` と `--check` が読む。機械の名前（ホスト名・WSL のディストリビューション名）は自動で `<host>` になる。
- `log/local/raw/` の生ログは絶対にコミットしない（`.gitignore` 済み）。

## 4. 作業記録・索引・計画

- `log/work/<日付>-sNNN-<topic>.md` の「決めたこと / やったこと / 検証 / 残したこと」を数字で埋める。通っていない項目は「通っていない」と書く。
- `doc/sessions/README.md` の行を仕上げ、`doc/plan/rebuild.md` の進捗表に行を足す。計画を変えたら ADR も同じコミットで。
- 追跡ファイルを変えたので manifest を作り直す（コミット後に別コミット）: `python3 scripts/handoff.py build --base "$(git rev-parse HEAD)" && python3 scripts/handoff.py verify`

## 5. 漏洩を検査してからコミットする

```bash
git add -A && git status --porcelain                      # .venv・__pycache__・data/cache が無いこと
LEAK="$(whoami)|$(git config user.email)|gh[opusr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,}|(token|secret|api[_-]?key|passw(or)?d)[A-Za-z0-9_]*[\"']?[ ]*[:=][ ]*[\"']?[^ \"'<]{8,}|(token|secret|api[_-]?key|passw(or)?d)[A-Za-z0-9_]*[\"']?[ ]*[:=][ ]*[\"'][^\"'<]{8,}[\"']|[Bb]earer[ ]+[A-Za-z0-9._~+/=-]{16,}|-----BEGIN [A-Z ]*PRIVATE KEY"
git diff --cached -U0 | grep '^+' | grep -niE "$LEAK" && echo "漏洩の疑いあり。止める" || echo "漏洩の疑い 0 件"
git commit
```

- コミットの作者メールが GitHub の noreply アドレスだけであること（S046、ADR-0006）: `git log main..HEAD --format=%ae | sort -u` の出力が `users.noreply.github.com` で終わる行だけ。個人のメールが出たら止める（`git config user.email` を直して作り直す。公開済みの履歴は書き換えない）。
- ホームの絶対パスは `~` に置き換える。末尾にシステムが指示する Co-Authored-By の行を付ける。

## 6. main にマージして push する

```bash
BRANCH=$(git branch --show-current)
git -C "$MAIN" status --porcelain                         # main に未コミットの変更があれば止める
git merge main                                            # 並行セッションの変更を先に取り込み、1 の試験を回し直す
git -C "$MAIN" merge --no-ff -m "Merge $BRANCH: <要約>" "$BRANCH"
git -C "$MAIN" diff origin/main..main -U0 | grep '^+' | grep -niE "$LEAK" || echo "push 差分の漏洩 0 件"
cd "$MAIN" && git -c credential.helper= -c 'credential.helper=!gh auth git-credential' push origin main
git fetch -q origin && test "$(git rev-parse main)" = "$(git rev-parse origin/main)" && echo "remote 一致"
```

- 既定の credential helper は WSL で Username を読めず失敗する。gh の認証を使う。
- push すると GitHub Actions（`.github/workflows/ci.yml`、core・lang・rust・fmi・protocols・precice・precice-openfoam・openfoam・buildings・rumoca・openmodelica・browser）が回る。結果を確かめ、run の ID を作業記録と報告に書く。落ちたら新しいセッション（worktree）で直す。

  ```bash
  gh run list --branch main --limit 3
  gh run watch <run-id> --exit-status     # 長いので背景で
  gh run view <run-id> --log-failed
  ```

- リポジトリは public（2026-11-08 から）。push する差分の漏洩検査を省かない。
- force push・`--no-verify`・`rebuild/terra` の書き換えをしない。

## 7. 古い worktree を片付ける

**CI が成功したときだけ**、最新から数えて **2 つ以上前** の worktree のうち、未コミットの変更が無く main に取り込み済みのものだけを消す（GlobeMode の決まり）。

```bash
cd "$MAIN"
for t in <2 つ以上前の topic>; do
  test -z "$(git -C .git-worktree/$t status --porcelain)" || { echo "$t に未コミットの変更"; continue; }
  git branch --merged main --format='%(refname:short)' | grep -qx "feature/$t" || { echo "$t は未マージ"; continue; }
  git worktree remove ".git-worktree/$t" && git branch -d "feature/$t"
done
git worktree prune
```

- `.venv` などの未追跡だけが残る worktree は `git worktree remove` が断る。`git -C .git-worktree/$t status --porcelain --ignored` で中身を見てから、無視対象だけなら `--force` を付けてよい。ブランチは `-d` で消す。

## 8. 報告する

作ったもの、試験の数字、ブランチと worktree、main のコミットと remote の一致、片付けた worktree と残した worktree、積み残し。
