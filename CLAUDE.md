# このリポジトリでの作業ルール

ModelicaLearningJP は建築設備・熱流体・冷凍空調を軸に Modelica / FMI / 制御を学ぶ日本語教材。全体像は [README.md](README.md)、再構築の計画と進捗は [doc/plan/rebuild.md](doc/plan/rebuild.md)、構成の判断は [doc/adr/](doc/adr/)。

運用は同じ所有者の **GlobeMode**（`~/monorepo/Chaos/20261018_GlobeMode`）に合わせる。手順は GlobeMode から移植したスキル `/start-session`・`/finish-session`・`/session-docs`（`.claude/skills/`、S003）にある。迷ったら GlobeMode の `CLAUDE.md` も読む。

## 1. 作業は git worktree の feature ブランチで行う

`main` の作業ツリーを直接編集しない。タスク（＝1 セッション）ごとに worktree を切る。手順は `/start-session`。

```bash
MAIN=$(git worktree list --porcelain | awk '/^worktree /{print $2; exit}')
TOPIC=sNNN-<topic>              # S 番号は doc/sessions/README.md の最後 + 1
cd "$MAIN"
git status --porcelain          # main 側に未コミットの変更があれば止めてユーザーに伝える
git worktree add -b "feature/$TOPIC" ".git-worktree/$TOPIC" main
cd ".git-worktree/$TOPIC"
mise trust && mise install --locked    # worktree のパスごとに信頼が要る。版は mise.toml / mise.lock（ADR-0003）
mise run setup                      # .venv は worktree ごとに作る。共有・symlink しない
```

- ブランチは `feature/sNNN-<topic>`、worktree は `.git-worktree/sNNN-<topic>`（`.gitignore` 済み）。
- コミットは feature ブランチに行う。`main` には `--no-ff` でマージし、`git push origin main`（正本は `main`。`rebuild/terra` は作業履歴）。
- push は main の checkout で `git -c credential.helper= -c 'credential.helper=!gh auth git-credential' push origin main`（既定の helper は WSL で Username を読めず失敗する）。push 後に local と remote の SHA を照合する。
- `git stash`・`pkill`・force push・履歴の書き換え・公開設定の変更をしない。
- main に未コミットの変更があったら止めて伝える。勝手にコミットも stash もしない。
- コミットの作者メールは GitHub の noreply アドレス（`git config user.email`）。個人のメールでコミットしない（S046、[ADR-0006](doc/adr/0006-subagent-defaults-author-email-python-allow.md)）。

## 2. ディレクトリ構造の意味

| 場所 | 意味 | 編集 |
| --- | --- | --- |
| `src/<言語>/` | コード。`Python/{examples,controls,openfoam,ssp}`、`Rust/{fmi-feedthrough,esp32-modbus}`、`C/thermal-fmu`、`Modelica/{ModelicaLearningJP,ThermalPlant,external,rumoca}`、`OpenFOAM/{solid-slab,fixtures}`。`Jupyter/`（Julia の `.ipynb`、S162）と `OMNotebook/`（`.onb`）。`{Julia,Zig,Go,Elixir,Gleam}/` の RC オイラー例（S007、`tests/test_lang_examples.py`）と、5 言語から C 製の熱 FMU を呼ぶ例（S023・S024、Elixir・Gleam は `src/C/thermal-fmu-nif` の NIF、`tests/test_lang_fmu.py`）。ロジックは Python・Rust・C に置き、他は薄く呼ぶ | ○ |
| `book/` | 教材の本文（`chapters/` 36 章、`exercises/`、用語集、一次情報）。章の外の掘り下げ資料 `deep-dive/`（ソルバー、S123。最適化、S127。型は `deep-dive/README.md`）。章の外の入口 `start/browser.md`（インストール無しで RC を動かす。サイトでは外部の Playground を押したときだけ読み込む島、S126、ADR-0009）。章の外の付録 `appendix/notebooks/`（Notebook で学ぶ。OMNotebook・Jupyter（Julia）・marimo の比較。サイトでは `/appendix/`、S162、ADR-0010）。旧 `docs/` と `exercises/` | ○ |
| `site/` | Astro の静的サイト（S120）。`../book/` の Markdown を直接読んで表示する（正本は `book/`。章の文章を写さない）。依存は `package-lock.json` で固定し `npm ci` で入れる。`dist/` は生成物で `.gitignore`。公開しない（ADR-0008） | ○ |
| `book/figures/explainers/` | 章の図解。ソース `chNN-<slug>.src.html` → `mise run explainers:build` で `chNN-<slug>.html`（レンダラ生成。HTML を手で直さない）、Excalidraw の `chNN-<slug>.excalidraw` と書き出した `chNN-<slug>-diagram.svg`。外部 URL を読まない（`check_docs.py` が検査、S052・S054）。`data/<topic>/` の生成図とは別 | ○ |
| `.claude/skills/` | `start-session`・`finish-session`・`session-docs` のほか、図解の外部スキル `frontend-slides`・`visual-explainer`（部分・パッチつき、コミット。Node のレンダラ `kit/render.mjs` を使い、`playwright-core` は固定版の `package.json`）と `excalidraw-diagram`（ライセンスが無く、`.gitignore` 済みでコミットしない）。出どころ・範囲・制限は [.claude/skills/README.md](.claude/skills/README.md)（S052・S054） | ○ |
| `slides/` | `scripts/build_slides.py` が生成する HTML と共通 CSS/JS/Mermaid。章の HTML は手で直さない | 生成物 |
| `cards/` | 章ごとの復習カード（`<章>.yaml`。穴埋めと 4 択）と、その根拠（`evidence/<章>.json`。章の見出しと原文の抜き書き）。章の見出しや抜き書きした文を直すと `tests/test_cards.py` が落ちる。落ちたらカードを見直す（S268） | ○ |
| `catalog/` `data/` `handoff/` `tests/` | カタログ、合成データ（`data/fmi/` は FMU 入出力の CSV/SVG）、転送 manifest、pytest（`tests/validation_groups.json` に登録必須） | ○ |
| `doc/plan/` `doc/adr/` | 計画と進捗（`rebuild.md`。本編の計画は `book.md`、S047）、設計判断。覆すときは消さず Superseded にする | ○ |
| `doc/sessions/SNNN-<topic>/` | セッションごとの `slides.html` と `解説書.md`。索引は `doc/sessions/README.md` | ○ |
| `doc/yomiyasu/` | yomiyasu（日本語の推敲）のビフォー/アフターの記録。`<日付>-SNNN-*.md`、索引は `doc/yomiyasu/README.md`。検査の作業ディレクトリ `.yomiyasu/` はコミットしない | ○ |
| `doc/audit/` `doc/research/` `doc/reports/` `doc/setup/` | 監査報告、調査（出典台帳 `sources-*.json` と調査報告。事実ごとに URL と確認日）、検証報告（日付つきは当時の記録）、VM 移行手順 | ○ |
| `log/work/` | 作業記録（手動、1 セッション 1 枚、`_TEMPLATE.md` から） | ○ |
| `log/sessions/` `log/review/` | 伏せ字にしたセッション記録（S003 のフックが書く）、レビュー履歴 | ○ |

## 3. 検証の約束

- 実 FMU・実 CFD・実機通信の成功を、Python やモックの成功で代用しない。報告では「実行した」「合成 fixture」「loopback」「未実行」を分けて書く。
- 試験は `mise run check`（core・静的検査・伏せ字の規則）と `mise run lang:test`（Julia / Zig / Go / Elixir / Gleam の例と、熱 FMU を呼ぶ例）。任意群は `.venv/bin/python scripts/validate_all.py --fmi|--ssp|--protocols|--lang`。件数を作業記録に数字で書く。
- CI は GitHub Actions（`.github/workflows/ci.yml`。core・lang・rust・fmi・protocols・precice・precice-openfoam・openfoam・buildings・rumoca・openmodelica・browser・marimo・ibpsa-aixlib・site の 15 ジョブ（`ibpsa-aixlib` は S107、`site` は S120）。手元の対応は `mise run check`・`lang:test`・`rust:test`・`fmi:test`・`browser:test`・`marimo:check`・`site:check`）。`main` への push で回る。core の試験を回すのは `core` ジョブだけで、`fmi`・`protocols`・`browser` は `validate_all.py --no-core` で自分の群だけを回す（S148。手元の `mise run check`・`fmi:test`・`browser:test` は今までどおり core も回す）。全ジョブに `timeout-minutes` があり、パイプのある step は `shell: bash`（pipefail）で、OpenModelica の apt 鍵は指紋を照合する（S035）。`precice-openfoam` は ESI の deb を `actions/cache` に置き、当たったら SHA-256 の一覧（`scripts/esi-debs-2606.sha256`）と照合して配布元に接続せず入れ、取得が失敗したら取りかけの `partial/` を診断に出す（S060・S134）。push の後に `gh run list --branch main --limit 3` と `gh run watch <id> --exit-status` で結果を確かめ、作業記録に run の ID を書く。リポジトリは public（2026-11-08 から）なので、push する差分の漏洩検査を省かない。
- 教材・カタログを変えたら `python3 scripts/build_slides.py`、`python3 scripts/build_catalog.py build`、`python3 scripts/validate_repository.py` を通す。
- 追跡ファイルを変えたら `scripts/handoff.py build --base "$(git rev-parse HEAD)"` → `verify` で manifest を作り直す。
- 機械は WSL（RAM 8 GB）。`uptime` の load average が 10 を超えているときは重い検査を並べない。
- ローカルでのビルド・実行（pytest・`mise run ...`・各スクリプト・`.venv` の作成など、Python や Node を動かす操作）は、CPU 使用率が 60% 以下のときだけ（2026-12-02 のユーザーの指示）。直前に `top -bn1 | sed -n 3p` を見て idle が 40% 未満なら 60 秒待って見直し（最大 15 回）、下がらなければ実行せず「未実行（CPU）」と報告する。試験は可能な限り GitHub Actions に回し、手元では自分が足した試験と、締めに必須の生成・検査（manifest・リンク・validate）だけにする。下の load average の目安と併せて守る。

## 4. 文書の書き方

- 日本語で書く。調査した事実には出典 URL と確認日を付け、確認できなかったものは【未確認】。推測を事実のように書かない。
- 設計の判断は `doc/adr/NNNN-*.md`（状態 / 背景 / 決定 / 結果）。計画を変えたら `doc/plan/rebuild.md` を同じコミットで直す。
- Markdown は見出し・リスト・表・コードブロックの前後を空行にする。

## 5. セッションごとにスライドと解説書と作業記録を残す

- `doc/sessions/SNNN-<topic>/slides.html`（`../../assets/slides.css` と `slides.js` だけを読む。外部 CDN・`<style>`・`style=` を使わない）と `解説書.md`（目的 / 決定と理由 / 図 / 再現手順 / 次回）。雛形は `doc/sessions/_template/`。
- `log/work/<日付>-sNNN-<topic>.md` を `log/work/_TEMPLATE.md` から作り、検証は数字で書く。
- 締めは `/finish-session`: 検査 → 文書 → セッション記録 → 漏洩検査（ログイン名・メール・トークン。`git log main..HEAD --format=%ae` が noreply だけであることも確かめる）→ feature にコミット → main に `--no-ff` マージ → push → 2 つ以上前の worktree の片付け。どれかが落ちたら止めて報告する。
- セッション記録: `.claude/settings.json` の Stop / SessionEnd フックが `.claude/hooks/save_session_log.py` で main の `log/local/`（コミットしない）に伏せ字の整形版と生ログを書く。`/finish-session` が整形版を `log/sessions/` にコピーし、`--check` の取りこぼし 0 件を確かめてからコミットする。

## 6. 管理役とサブエージェント

- 親（メインのセッション）は**管理役**で、確認・マージ・push・報告だけを行う。作業はサブエージェントに渡す。ワーカー（Sonnet / effort high）は**並列にしてよい**（同時に 8 体まで。2026-11-19 のユーザーの指示、S030。2026-11-08 夜の「並行はしない」を覆した）。
- 並列にするときは、持ち分のファイルを重ならないように分ける。索引（`doc/sessions/README.md`）・計画（`doc/plan/rebuild.md`）・manifest・`slides/` などの生成物のような共有ファイルは、統合役か親が最後にまとめて触る。worktree は持ち分が重なるなら分ける。`mise run check` 級の重い検査は同時に 1 つだけ回す。
- 推敲は yomiyasu（`~/.agents/skills/yomiyasu`、3.4.1）で必要最小限にとどめ、直した箇所のビフォー/アフターを `doc/yomiyasu/<日付>-SNNN-*.md` に残す。意味・数値・見出し・コード・リンクを変えない。判断に迷う箇所は直さず、書き手への確認として解説書の「次回」に残す。
- 全体監査・レビューは **Sonnet / effort high**（`ponytail:ponytail-audit`、`ponytail:ponytail-review`。2026-11-19 のユーザーの判断、S046。それまでは Opus / medium。[ADR-0006](doc/adr/0006-subagent-defaults-author-email-python-allow.md)）。読んで論証しただけの指摘は、失敗する試験で再現してから直す。
- 実装の一般ワーカーは **Sonnet / effort high**。共有の骨格を先に固める。
- ブリーフに必ず書く: 対象 worktree の絶対パス、`git stash`・`pkill` 禁止、コミットの末尾はシステムが指示する Co-Authored-By の行（モデル名を固定しない）、報告は 1 回、`path:line` は書く前に確かめる。
- `log/sessions/` へのセッション記録のコミットは親が行う（自動モードの許可の都合）。サブエージェントは触らない。
- 2026-12-02 から、サブエージェントは最初**同時に 1 体**（Sonnet / effort high。上の「8 体まで並列」を 1 体へ絞った。ユーザーの指示、S052）。同じ日の後で、ユーザーが「3 体まで増やしてよい」と指示し、今の上限は**同時に 3 体**（S060）。並列のときの持ち分・共有ファイルの規則（上の 2 つ目の項）はそのまま当てはまる。ユーザーの判断が要る事項は質問せずに貯め、既定で進めて、後でまとめて判断してもらう（解説書の「次回」と最終報告に 1 件 1 行）。
- 図解は `frontend-slides`・`visual-explainer`・`excalidraw-diagram` の 3 スキルを使う（2026-12-02 のユーザーの指示）。制限は [.claude/skills/README.md](.claude/skills/README.md) と各 `SKILL.md` の「このリポジトリでの制限」。2026-12-02 のユーザーの判断（S054）で、Node（`mise.toml`）の visual-explainer のレンダラ（`mise run explainers:build`）、固定版の `playwright-core`（描画の検査 `explainers:check`）、Excalidraw（描画は自前の `scripts/render_excalidraw.py` で版固定。スキル自体はコミットしない）を使ってよい。`--open`・model・`/state-machine`・plan・動画・pptx・MCP・`npx -y`・外部フォントと CDN・公開はしない。
- 小さな章ごとに、スライド・解説・`.mo` の実行スクリプトをまとめた marimo の `.py` を `src/marimo/` に置く（骨格は S053）。
