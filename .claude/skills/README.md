# `.claude/skills/` の図解スキル（S052、S054 で道具立てを足した）

手順を書いた自前のスキル（`start-session`・`finish-session`・`session-docs`）のほかに、外部の 3 スキルを、監査（2026-12-02）のうえで扱う。取得済みの写しは `~/.agents/skills-ref/`。中のスクリプトを、下の表で許したもの以外は実行しない。

| スキル | 出どころと固定版 | ライセンス | コミット | 入れた範囲 | 制限 |
| --- | --- | --- | --- | --- | --- |
| [frontend-slides](frontend-slides/SKILL.md) | https://github.com/zarazhangrui/frontend-slides @ 9906a34（確認日 2026-12-02） | MIT（[LICENSE](frontend-slides/LICENSE)） | する | `SKILL.md`、`animation-patterns.md`、`viewport-base.css`、`LICENSE` | `scripts/`（Vercel へ公開・`npm`・Playwright の取得）、プリセット、テンプレートは入れない。外部フォント・CDN なし。入れたままにする（ユーザーの判断 8） |
| [visual-explainer](visual-explainer/SKILL.md) | https://github.com/nicobailon/visual-explainer @ 916b212（確認日 2026-12-02） | MIT（[LICENSE](visual-explainer/LICENSE)、同梱の Pele は [PELE-LICENSE](visual-explainer/kit/vendor/PELE-LICENSE)） | する（パッチつき。差は [LOCAL-CHANGES.md](visual-explainer/LOCAL-CHANGES.md)） | `SKILL.md`、`kit/`、`references/`、`templates/`、`commands/` の 4 本、固定版の `package.json`・`package-lock.json`（S054） | レンダラ `kit/render.mjs` は Node（`mise.toml`）で `mise run explainers:build` から使う。`playwright-core` は 1.64.1 固定（`npm ci`）で、`kit/look.mjs` が `mise run explainers:check` で使う。video・pptx・mcp・plan・state-machine は入れない。`<ve-flow>` の model・`--open`・`npx -y`・外部 API は使わない（CLI は `models: false`、`--open` は無効） |
| excalidraw-diagram-skill | https://github.com/coleam00/excalidraw-diagram-skill @ 8646fcc（確認日 2026-12-02） | なし（LICENSE ファイルも README の記述も無い） | しない（`.gitignore` 済み） | 入れない | 再配布できないのでコミットしない。`SKILL.md` は書き方の手引きとして読んでよい（ユーザーの判断 7）。スキルの描画 `references/render_excalidraw.py` は版指定なしの `esm.sh` を読むので動かさず、自前の `scripts/render_excalidraw.py`（`@excalidraw/excalidraw@0.18.1` 固定）で書き出す |

## 手元で excalidraw のスキルを使うなら

`git clone https://github.com/coleam00/excalidraw-diagram-skill` を 8646fcc に固定して、この無視されるパス `.claude/skills/excalidraw-diagram/` に置く。`SKILL.md` は書き方の手引きとしてだけ読む。スキルの文章とコードをリポジトリに写さない。

## 図解を作り、検査する（S054）

```bash
mise install --locked                  # node 24.23.0
mise run explainers:build              # chNN-<slug>.src.html → chNN-<slug>.html（外部への通信なし）
mise run explainers:check              # .explainers-out/ に作り直し、Chromium で描画を検査し、コミット済みの HTML とバイト照合（npm ci が要る）
mise run explainers:excalidraw         # chNN-<slug>.excalidraw → chNN-<slug>-diagram.svg（esm.sh から固定版を取得。手元の作業時だけ）
```

- 描画の検査（`look.mjs`）の Chromium は、Python 側の Playwright 1.64.1 と同じ版（リビジョン 1248）で、`.venv-browser`（`mise run browser:test`）が入れたキャッシュを使う。新しいブラウザを落とさない。
- 検査が書く `*.sheet*.png` と `*.crops/` は `.explainers-out/`（`.gitignore` 済み）に出る。
- CI には Node も Chromium も要らない。CI（core）は、`.src.html` の対応、`.excalidraw` が JSON であること、SVG の対応と外部 URL なしを試す（`tests/test_marimo_notebooks.py`、`tests/test_check_docs.py`）。

## 図解の置き場所（S052 で決めた）

- 章の図解は `book/figures/explainers/chNN-<slug>.html`（ソース `.src.html` から生成）。Excalidraw は同じ場所に `.excalidraw` と書き出した `-diagram.svg`。
- 既存の `book/` には図の置き場所が無く、章の図（SVG）は `scripts/build_figures.py` が `data/<topic>/` に生成してバイト照合している。図解 HTML は生成物と混ぜないので、別に `book/figures/explainers/` を設けた。
- `.claude/skills/session-docs/check_docs.py` が `book/figures/explainers/*.html` を検査する。`<link href=http…>`、`<script src=http…>`、`@import`（http…）、`fonts.googleapis`・`fonts.gstatic`、`vscode://`、`/home/` を誤りにする。
- `doc/sessions/*/slides.html` はこれらのスキルの対象外で、`session-docs` の規則（共通 CSS/JS だけ）に従う。
