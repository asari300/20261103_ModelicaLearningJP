# 元のコミットからの差

元は nicobailon/visual-explainer @ 916b212（MIT、取得日 2026-12-02）の `plugins/visual-explainer/` と、リポジトリ直下の `LICENSE`。ModelicaLearningJP が S052 で入れた。元の位置は取得済みの写し `~/.agents/skills-ref/visual-explainer/plugins/visual-explainer/`。

## 入れなかったもの

| 元の位置 | 理由 |
| --- | --- |
| `video/`、`references/video.md`、`commands/generate-video.md` | 動画。ffmpeg・Playwright・外部 API（台本を送る）を使う |
| `pptx/` | PPTX の書き出し。使わない |
| `mcp/`、`extension.ts`、`.claude-plugin/` | MCP サーバーと Pi の拡張。使わない |
| `plan/`、`references/plans.md`、`templates/plan.html`、`commands/generate-visual-plan.md`、`commands/plan-review.md` | plan ページは `vscode://file/<絶対パス>` を埋める |
| `commands/state-machine.md` | `<ve-flow>` の model はリポジトリのコードを子プロセスで実行する |
| `commands/diff-review.md`、`commands/project-recap.md` | 図解に要らないので入れない |
| 直下の `README.md`、`CHANGELOG.md`、`package.json`、`plugin.json`、`install-pi.sh`、`scripts/`、`skills/`、`configs/`、`eval/`、`examples/`、画像 | スキルの本体ではない。`install-pi.sh`・`scripts/` は実行を伴う |

## 変えた行

| ファイル | 元の行 | 変更 |
| --- | --- | --- |
| `kit/render.mjs` | 178〜180 | Google Fonts の `<link>` 3 本（`fonts.googleapis.com`、`fonts.gstatic.com`）を出力へ埋める行を消し、`<style data-ve-kit>` から始める |
| `kit/render.mjs` | 16 | `../plan/render.mjs` の import を消す（`plan/` を入れないため） |
| `kit/render.mjs` | 230〜231 | `renderPageForHost` の plan 分岐（`renderPlanForHost`）を消す |
| `kit/render.mjs` | 263、279 | `hasPlan`・`renderPlan` の分岐を消し、`renderPage` だけを呼ぶ |
| `templates/page.html` | 9〜11 | Google Fonts の `<link>` 3 本を消す |
| `templates/slide-deck.html` | 10〜12 | 同上 |
| `references/extras.md` | 4 以降 | `## Images`（surf・画像生成）と `## Older recipes`（raw.githubusercontent を取りに行く）の節を消す。`## Mermaid` は残す |

## 残した外部 URL（実行時には読まれない）

- `references/motion.md` の three.js の importmap（`cdn.jsdelivr.net`）。使わないと SKILL.md に書いた。
- SVG の名前空間 `http://www.w3.org/2000/svg`。

## 注意（SKILL.md の「このリポジトリでの制限」に対応）

- `kit/machine.mjs` は `<ve-flow>` の model を `node:child_process` の `spawnSync` で実行する。使わない。
- `kit/render.mjs` の `--open` は `xdg-open` を起動する。使わない。
- `kit/look.mjs` は `playwright-core` を動的に import し、出力フォルダの `*.sheet*.png` と `*.crops/` を `rmSync` で消す。`--no-check` を付ければ呼ばれない。
- `kit/vendor/pele.mjs`（縮小版、677,817 バイト）は全文を読んでいない。検索した結果は [解説書](../../../doc/sessions/S052-diagram-skills/解説書.md) に数字で書いた。

## S054 で足した変更（2026-12-02）

| ファイル | 変更 |
| --- | --- |
| `kit/render.mjs` 257 | CLI の `renderPage(source, { root })` を `{ root, models: false }` にした。`<script type="text/plain" model>` があると `machine.mjs:50` の `spawnSync` でリポジトリのコードを子プロセスで実行する経路が、CLI では通らなくなる（`machine.mjs:271` が「models run only when …」の誤りを返す） |
| `kit/render.mjs` 282 | `--open` を `openFile`（`xdg-open` の起動）から、メッセージを出すだけにした。`openFile`（236〜239）と `spawn` の import（7）は残るが呼ばれない |
| `package.json`、`package-lock.json`（新規） | `playwright-core` 1.64.1 だけ。`kit/look.mjs:24` の `import("playwright-core")` は、`look.mjs` の位置から上へたどる `node_modules` を探すので、このフォルダに置く。`npm ci --ignore-scripts` で入る。`node_modules/` は `.gitignore` 済み |

使わない経路が既定で通らないことの確認は、[S054 の解説書](../../../doc/sessions/S054-explainer-toolchain/解説書.md) に `path:line` つきで書いた。
