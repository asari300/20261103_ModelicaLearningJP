# 第三者資産・出典・配布条件

確認日: 2026-11-05 UTC（preCICE・Buildings・Rumoca などは 2026-11-08）。本リポジトリの所有者が書いたものは Apache-2.0（[LICENSE](LICENSE)、2026-11-08 に所有者が決定、[ADR-0005](doc/adr/0005-license-apache-2.md)）。ここに書く第三者のものは元のライセンスのままで、Apache-2.0 には含まれない。ここで第三者のライセンスを説明しても、それらに Apache-2.0 を設定したことにはならない。

## 同梱資産

|対象|固定版・所在|配布条件・注意|
|---|---|---|
|Mermaid|10.9.3、[mermaid.min.js](slides/assets/mermaid.min.js)|MIT。著作権・許諾・免責の全文は [MERMAID-LICENSE.txt](slides/assets/MERMAID-LICENSE.txt)。ローカル描画に使用|
|frontend-slides|[zarazhangrui/frontend-slides](https://github.com/zarazhangrui/frontend-slides) @ 9906a34、取得 2026-12-02、[.claude/skills/frontend-slides/](.claude/skills/frontend-slides/SKILL.md)|MIT。LICENSE は [.claude/skills/frontend-slides/LICENSE](.claude/skills/frontend-slides/LICENSE)。入れた範囲は `SKILL.md`・`animation-patterns.md`・`viewport-base.css`・`LICENSE` で、`scripts/`・プリセット・テンプレートは入れない。先頭に本リポジトリの制限を追記した|
|visual-explainer（同梱の Pele を含む）|[nicobailon/visual-explainer](https://github.com/nicobailon/visual-explainer) @ 916b212、取得 2026-12-02、[.claude/skills/visual-explainer/](.claude/skills/visual-explainer/SKILL.md)|MIT。LICENSE は [.claude/skills/visual-explainer/LICENSE](.claude/skills/visual-explainer/LICENSE)。`kit/vendor/` の Pele（obsidianmd/pele、同梱の Lucide は ISC）の許諾は [PELE-LICENSE](.claude/skills/visual-explainer/kit/vendor/PELE-LICENSE)。Google Fonts の埋め込みなどを変え、S054 で CLI の model と `--open` を止め、固定版の `playwright-core` の `package.json` を足した。差と入れなかったものは [LOCAL-CHANGES.md](.claude/skills/visual-explainer/LOCAL-CHANGES.md)|
|excalidraw-diagram-skill|同梱しない（[coleam00/excalidraw-diagram-skill](https://github.com/coleam00/excalidraw-diagram-skill) @ 8646fcc、確認 2026-12-02）|LICENSE が無く、再配布の許諾が無い。`.claude/skills/excalidraw-diagram/` は `.gitignore` で除外する。手元で使う手順は [.claude/skills/README.md](.claude/skills/README.md)。描画はスキルでなく自前の `scripts/render_excalidraw.py`|

Mermaidは初期実装時に固定版を取得。資産の版と取得について [基礎検証記録](doc/reports/core-validation.md) を参照。ライセンス表示を削除して再配布しない。本文の図は教材用のMermaid定義であり、第三者資料の図をそのまま転載したものではない。

## 開発・実行時依存（環境そのものは同梱しない）

- Markdown生成: `markdown-it-py==3.0.0` と `mdurl==0.1.2`。固定指定は [requirements-slides.txt](scripts/requirements-slides.txt)。仮想環境はGit追跡対象外。
- FMI実行: `FMPy==0.3.26` と固定依存は [requirements-fmi.txt](requirements-fmi.txt)。FMPy本体はBSD-2-Clauseで、同梱する第三者要素に追加条件がある。配布元のLICENSE全文を確認し、venvを成果物に含めない。[実行記録と条件](doc/reports/integration-validation.md)。
- ノートブック（`src/marimo/`）: `marimo==0.26.0`（Apache-2.0。ライセンス・版の確認 https://pypi.org/pypi/marimo/json 、確認日 2026-12-02）と、固定した推移的依存は [requirements-marimo.txt](requirements-marimo.txt)。別の `.venv-marimo`（Git追跡対象外）に入れ、venvを成果物に含めない。推移的依存のライセンスは個別には確認しておらず【未確認】。
- ブラウザ検証: Playwright 1.64.1（[requirements-browser.txt](requirements-browser.txt)）、取得したChromiumは開発キャッシュに限定。ブラウザ・依存ライブラリ・キャッシュを教材と一緒に再配布しない。実際の検証対象と版は検証報告に記録する。
- 図解の道具（S054。どれも成果物に同梱しない。確認日 2026-12-02）:
  - Node.js 24.23.0（`mise.toml`・`mise.lock`）。手元の開発環境にだけ入れ、visual-explainer のレンダラ（`kit/render.mjs`）を動かす。ライセンスは配布物の `LICENSE`（MIT を主とし、同梱の第三者部分の条件が続く。第三者部分は個別に確認しておらず【未確認】）。取得元 https://nodejs.org/dist/v24.23.0/ 。
  - `playwright-core` 1.64.1（Apache-2.0、https://registry.npmjs.org/playwright-core/1.64.1 と配布物の LICENSE で確認）。固定は [.claude/skills/visual-explainer/package-lock.json](.claude/skills/visual-explainer/package-lock.json)。`node_modules/` は Git 追跡対象外で、成果物に含めない。ブラウザは入れず、Python 側の Playwright が取得した Chromium のキャッシュを使う。
  - `@excalidraw/excalidraw` 0.18.1（MIT、https://registry.npmjs.org/@excalidraw/excalidraw/0.18.1 、2026-04-20 公開）と React 18.3.1。[scripts/render_excalidraw.py](scripts/render_excalidraw.py) が手元の作業時だけ esm.sh の固定 URL から取得して SVG を書き出す。取得物は保存せず、書き出した SVG に外部のフォントや URL を残さない。内容の照合（SRI）は無く【未確認】。

## OpenFOAM由来のケース設定

`src/OpenFOAM/solid-slab/constant/physicalProperties` と `system/fvSchemes`、`system/fvSolution` はOpenFOAM Foundation 12の `tutorials/multiRegion/CHT/heatedDuct` 由来で、単一領域用にlocationを変更したもの。元の著作権ヘッダを保持し、GPL-3.0-or-laterの [OPENFOAM-COPYING全文](src/OpenFOAM/solid-slab/OPENFOAM-COPYING) を同梱する。出所と変更の記録は [制御・CFD検証](doc/reports/controls-cfd-validation.md) にある。これらの対応ソースはリポジトリで直接閲覧できる。再配布時は対象ファイルと組合せに適用される条件を確認する。これらは Apache-2.0（リポジトリのLICENSE）の対象外で、元のGPL-3.0-or-laterのまま。GPLのファイルを含むリポジトリをApache-2.0として配布することの扱いは判断しておらず、ADR-0005に【未確認】として残した。

## preCICE の OpenFOAM adapter とチュートリアル由来のケース設定

`src/OpenFOAM/precice-slab/` のケースの構成は、preCICE の `tutorials/flow-over-heated-plate`（`solid-openfoam`、LGPL-3.0、確認 2026-11-08）に倣った。adapter（`precice/openfoam-adapter`、GPL-3.0）はCIでソースからビルドして使い、リポジトリには取り込まない。OpenFOAM（ESI 版、GPL-3.0）はaptで入れる。このリポジトリはOpenCFDの承認や推奨を受けていない。[ADR-0004](doc/adr/0004-precice-openfoam-esi.md)。

## 参照FMU

Modelica Association Reference-FMUs v0.0.42を動作確認に使用。BSD-2-Clauseの著作権・許諾・免責全文と取得URL/ハッシュを [連成検証記録](doc/reports/integration-validation.md) に保持している。取得FMU、展開バイナリ、SSPに格納したFMUはキャッシュ/補助配布物として扱い、元の条件を確認せず再配布しない。

FMPyで実行したFeedthroughのCSV/SVGは、この教材が与えた合成入力に対する計算結果。建物の実測値やOpenModelicaから生成した設備FMUの結果ではない。

## 調査資料

公式資料は [参考文献](book/references.md)、[カタログ](catalog/libraries.json)、担当別出典台帳に記録する。リンク・要約・短い根拠の保存は、ライブラリのソース全体の再配布権を意味しない。外部ライブラリのライセンスはカタログで確認済み範囲と未確認を区別する。教材やflowsheet、気象データ、物性ライブラリの転用条件はそれぞれ個別に確認する。

論文の公開、特許公報の閲覧、ソフトウェア利用許諾、標準の公開は別の条件である。法的利用可否をこの教材だけで断定しない。秘密鍵・APIトークン・設備認証情報は保存しない。
