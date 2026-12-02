# `.claude/skills/` の図解スキル（S052）

手順を書いた自前のスキル（`start-session`・`finish-session`・`session-docs`）のほかに、外部の 3 スキルを、監査（2026-12-02）のうえで扱う。取得済みの写しは `~/.agents/skills-ref/`。中のスクリプトを実行しない。

| スキル | 出どころと固定版 | ライセンス | コミット | 入れた範囲 | 制限 |
| --- | --- | --- | --- | --- | --- |
| [frontend-slides](frontend-slides/SKILL.md) | https://github.com/zarazhangrui/frontend-slides @ 9906a34（確認日 2026-12-02） | MIT（[LICENSE](frontend-slides/LICENSE)） | する | `SKILL.md`、`animation-patterns.md`、`viewport-base.css`、`LICENSE` | `scripts/`（Vercel へ公開・`npm`・Playwright の取得）、プリセット、テンプレートは入れない。外部フォント・CDN なし |
| [visual-explainer](visual-explainer/SKILL.md) | https://github.com/nicobailon/visual-explainer @ 916b212（確認日 2026-12-02） | MIT（[LICENSE](visual-explainer/LICENSE)、同梱の Pele は [PELE-LICENSE](visual-explainer/kit/vendor/PELE-LICENSE)） | する（パッチつき。差は [LOCAL-CHANGES.md](visual-explainer/LOCAL-CHANGES.md)） | `SKILL.md`、`kit/`、`references/`、`templates/`、`commands/` の 4 本 | video・pptx・mcp・plan・state-machine は入れない。Google Fonts の埋め込みを消した。`<ve-flow>` の model・`--open`・外部 API は使わない |
| excalidraw-diagram-skill | https://github.com/coleam00/excalidraw-diagram-skill @ 8646fcc（確認日 2026-12-02） | なし（LICENSE ファイルも README の記述も無い） | しない（`.gitignore` 済み） | 入れない | 再配布できない。描画が版指定なしの `esm.sh` のコードを実行するので使わない |

## 手元で excalidraw を使うなら

`git clone https://github.com/coleam00/excalidraw-diagram-skill` を 8646fcc に固定して、この無視されるパス `.claude/skills/excalidraw-diagram/` に置く。`SKILL.md` は書き方の手引きとしてだけ読む。`references/render_excalidraw.py` は動かさない。

## 図解の置き場所（S052 で決めた）

- 章の図解は `book/figures/explainers/chNN-<slug>.html`。Excalidraw の元ファイルは同じ場所に `.excalidraw`。
- 既存の `book/` には図の置き場所が無く、章の図（SVG）は `scripts/build_figures.py` が `data/<topic>/` に生成してバイト照合している。手書きの図解 HTML は生成物と混ぜないので、別に `book/figures/explainers/` を設けた。
- `.claude/skills/session-docs/check_docs.py` が `book/figures/explainers/*.html` を検査する。`<link href=http…>`、`<script src=http…>`、`@import`（http…）、`fonts.googleapis`・`fonts.gstatic`、`vscode://`、`/home/` を誤りにする。
- `doc/sessions/*/slides.html` はこれらのスキルの対象外で、`session-docs` の規則（共通 CSS/JS だけ）に従う。
