# S054 `explainer-toolchain`

| | |
| --- | --- |
| 日付 | 2026-12-02 |
| ブランチ | `feature/s054-explainer-toolchain` |
| worktree | `.git-worktree/s054-explainer-toolchain` |
| Phase | 本編の図解（S052・S053 の続き） |
| セッション文書 | `doc/sessions/S054-explainer-toolchain/` |
| セッション記録 | 親が `log/sessions/` にコミットする |

## 依頼

ユーザーの 2026-12-02 の判断 13 件（解説書の 2.1 に原文と反映先）を道具立てにする。Node を `mise.toml` に足し、visual-explainer のレンダラで 09・10 章の図解を作り直し、固定版の `playwright-core` で描画を検査し、Excalidraw の図を 1 枚ずつ足す。

## 決めたこと

- Node 24.23.0（LTS）。`mise lock node` で足し、他の道具の行は変わらない（34 行増）。
- `playwright-core` は依頼文の 1.56.0 でなく 1.64.1。`requirements-browser.txt` が 1.64.1 で、リビジョン 1248 の Chromium キャッシュと一致する。
- `package.json` は `.claude/skills/visual-explainer/`（`kit/look.mjs:24` の `import()` が上へ `node_modules` を探すため）。
- 描画の検査は `.explainers-out/`（`.gitignore` 済み）に出す。`scripts/validate_repository.py` の SKIP に足した。
- Excalidraw は `@excalidraw/excalidraw@0.18.1`（`?deps=react@18.3.1,react-dom@18.3.1`）。`?bundle` は esm.sh の `@braintree/sanitize-url@6.0.2/es2022/dist/constants.mjs` が 404 で読み込みが終わらず（2 回、60 秒と 180 秒で打ち切り）、`?bundle` なしにした。
- CI のジョブは足さない。

## やったこと

- `mise.toml`・`mise.lock`・`.gitignore`、`scripts/explainers.sh`・`scripts/render_excalidraw.py`、`.claude/skills/visual-explainer/{package.json,package-lock.json}`。
- レンダラの 2 パッチ（`kit/render.mjs:257` の `models: false`、`:282` の `--open` 無効）。`LOCAL-CHANGES.md` に記録。
- `book/figures/explainers/` に、ソース `ch09-pipe-flow.src.html`・`ch10-room-control.src.html` と、それを `mise run explainers:build` で作り直した `.html`、`.excalidraw` と `-diagram.svg` を 2 組。
- `src/marimo/_common.py` に `explainer_html`、2 本のノートブックを差し替え。
- 規則と文書: `CLAUDE.md` 2 節・6 節、`.claude/skills/README.md` と 2 つの `SKILL.md`、`THIRD_PARTY_NOTICES.md`、`doc/plan/book-chapter-template.md`、`src/marimo/README.md`、README の「384 枚」を 389 枚に（`README.md`・`HANDOFF.md`・`finish-session/SKILL.md`。日付つきの記録と監査は直さない）。
- `check_docs.py` が `*.svg` も検査（1 行）。

## 検証

区分は「手元で実行」「未実行」。

- 手元で実行: `mise lock node`、`mise install --locked node`、`npm ci --ignore-scripts`（`added 1 package`、4 回）、`render.mjs --lint`（2 本）。
- 手元で実行: `explainers:build` を 4 回（うち 2 回は `mise run explainers:build`）。ソースを最後に直した後の 2 回の `.html` は同じ md5 で、3 回目の `explainers:check` の作り直しとも `cmp` が一致した（日時などの揺れは無い）。
- 手元で実行: `explainers:check` を 3 回。1 回目は 3 件の指摘（`ERR_FILE_NOT_FOUND` が 390・1280 の 2 件、ch09 の「乱流（2300 超）」が枠に触れる 1 件）。直して 2・3 回目は 2 本とも `Visual check: no problems`（最小の文字 12.25px（390）、ch09 14.73px・ch10 17.22px（1280））。`ERR_FILE_NOT_FOUND` は、検査の出力先に SVG が無かったため（`scripts/explainers.sh` が SVG を写すようにした）。
- 手元で実行: `render_excalidraw.py` 2 本（ch09 10,015 バイト、ch10 18,999 バイト）。出力に `@font-face` なし、外部 URL は `http://www.w3.org/2000/svg` のみ。
- 目で見た: 検査のシート（ch09 の 3 枚、ch10 の 3 枚）、ダークの全体（ch09・ch10 の 1100 px 幅の全ページ）、Excalidraw の SVG の描画（2 枚）。文字の重なり・はみ出し・日本語の豆腐は無かった。
- 目で見ていない: 390 px の全ページ（検査のシートの先頭画面だけ）、実際の Excalidraw のアプリで `.excalidraw` を開いたとき（最小のフィールドだけの JSON で、`restore` を通して書き出せることまでは確認）。
- 手元で実行: `python3 -m unittest tests.test_marimo_notebooks tests.test_check_docs` 22 件 OK（このセッションで足したのは 4 件）。`check_docs.py` はデッキ・図解とも NG なし。
- 未実行: `mise run check` の全体、`marimo:check`（指示により CI で見る）、CI 全体、`explainers:check` の CI（作らない）。
- CPU: すべて実行の前に idle を見た（`top -bn1 | sed -n 3p`、idle 40% 未満なら 60 秒待ち、最大 15 回）。例外が 2 回ある。`npm ci`（idle 0%）と `render.mjs --lint`（idle 0.3%）は、idle を見たのと同じコマンドの中で、結果を待たずに実行してしまった。以後は待つスクリプトを前に置いた。マシンは他のセッションの負荷で idle が 40% を下回り続け、待ちが数十分あった。
- S053 の CI は run 46846018446（main c085eaf）、結果は 13 ジョブすべて成功（2026-12-02、親が `gh run view` で確認。`marimo` ジョブと `openmodelica` の notebook の step を初めて CI に通した）。

## 残したこと

- 判断待ちは `doc/sessions/S054-explainer-toolchain/解説書.md` の「次回」に 1 件 1 行。
