# ADR-0009 インストール無しの入口は、外部の Playground を押したときだけ読み込む島で載せる

- 状態: Accepted（2026-12-16、S126。所有者の指示を受けた既定の判断。下の「所有者の判断待ち」は残る）

## 背景

初学者は、最初の 1 回でソフトを入れる所でつまずきやすい。所有者は 2026-12-16 に「最初期の導入ではソフトをインストールするのが大変だろうから、ブラウザ版で試せるような教材にしたい。Astro のアイランドアーキテクチャに埋め込んでもいい」と指示した。S121 の調査（`doc/research/browser-notebook-2026-12-16.md`）は、OpenModelica Playground を、クリックで読み込む iframe として載せる案 (b) を勧めた。ADR-0008 のとおり、サイトは UI フレームワークを入れず、外部の読み込みを 0 にしている。

## 決定

1. **入口のページの正本は `book/start/browser.md`**（章の外。36 章の番号・字数の上限・章の型の検査に入らない。`book/deep-dive/` の前例）。Markdown と GitHub の表示だけで成り立つように、手順・モデルの全文・外部リンクをすべて本文に書く。
2. **島は `<modelica-try-it>`（フレームワーク無しのカスタム要素）**。Markdown の `<!-- modelica-try-it: RC -->`（GitHub では見えない HTML コメント）を、サイトの mdast プラグイン（`site/src/plugins/book-links.mjs`）が島の HTML に置き換える。島の HTML と `?config=` の設定は、ビルド時に `src/Modelica/ModelicaLearningJP/package.mo` の model から作る（`site/src/lib/try-it.mjs`。モデルを手で複製しない）。スクリプトは `site/src/scripts/try-it.js` で、島のあるページにだけ載る。
3. **押すまで外部へ接続しない**。初期の HTML は、説明・外部リンク（新しいタブ）・手順だけで、`iframe`・外部の `script`・`link` を持たない。JavaScript がボタンを足し、押されたときだけ、リンクの URL を `iframe` で開く。JavaScript が無効でも、リンクと手順で同じことができる。
4. **版を固定する**。`https://playground.openmodelica.org/v1.28.0-dev.beta.1/`（`1.28/` は毎日更新、`latest/` は master）。1.28 の正式版が出たら `site/src/lib/try-it.mjs` と `book/start/browser.md` の両方を替える（`tests/test_browser_entry.py` と `tests/test_site_build.py` が、全 URL が固定の版であることを見る）。
5. **iframe の属性**: `title`、`loading="lazy"`、`referrerpolicy="no-referrer"`、`sandbox="allow-scripts allow-same-origin"`。Playground は自分のオリジンで WebAssembly と Worker を動かすので `allow-same-origin` が要る。親とはオリジンが違うので、MDN が注意する「同じオリジンで scripts と same-origin を併用してサンドボックスを外せる」場合に当たらない [358]。popup・form・親の遷移・download は許さない。`allow`（権限ポリシー）の `cross-origin-isolated` は付けない: 親が cross-origin isolated でないので効かず、Playground の仕様どおり「実行の取り消し・進捗・ネイティブ FMU の書き出し」が使えないだけで、教材の最小モデルには影響しない（S121 の観測、S126 の iframe でも `crossOriginIsolated` は false）。サイトを isolated で配る場合は付け直す。
6. **区分を分ける**。入口の実行は「ブラウザ版で実行した（日付、Playground の版）」で、OpenModelica 1.28 の開発ビルド（Rust 版）である。本編の数値の根拠（OpenModelica 1.27.2、CI）とは別の実装なので、ページに両方を書き、数値の一致を前提にしない。
7. **止まったときの代わり**: (1) リンクを新しいタブで開いてモデルを貼る、(2) [02 実行環境](../../book/chapters/02-environment.md) で手元に入れる、(3) [01](../../book/chapters/01-learning-path.md) の Python の図。サービスの監視ジョブは作らない。
8. **自前ホストしない**。Playground の web ビルド（zip 91 MB、解凍 295 MB）と Rumoca の WebAssembly（npm の `@cognipilot/rumoca` 0.11.1、解凍 83.7 MB）は同梱しない。前者は AGPL v3 か OSMC-PL v1.8 の再配布と、COOP/COEP のヘッダを付けるサーバが要る。後者は依存とサイズが増える。どちらも所有者の判断待ち（既定: しない）。Rumoca のブラウザ版は 27 章の続きとして、リンクと注意だけを入口に書く。

## 結果

- サイトのページは 80 から 81（`/start/browser/`）。`tests/test_site_build.py`（群 site）が、押す前の iframe 0・外部の読み込み 0・リンクの固定版・生成した設定が `.mo` と一致することを見る。`tests/test_browser_entry.py`（core）が Markdown 単体の整合を見る。`.github/` は変えない（`site` ジョブは `test_site_build.py` を回すので新しい試験を拾う）。
- 実機の確認は S126 の作業記録（Playwright、手元、固定版の `playwright-core` 1.64.1）。外部のサイトの動作は、自動の試験では見ない。
- 弱点: `?config=` の `data:` URL は公式の文書になく、Simulator のソースにある使い方で、将来も通るかは【未確認】。通らなくなっても、リンクから Playground を開いてモデルを貼る手順が残る。
- 所有者の判断待ち（既定つき）: (1) 入口に外部サービスを使うこと（既定: 使う）、(2) 区分を別にすること（既定: 別）、(3) 自前ホスト・Rumoca の WebAssembly の同梱（既定: しない）、(4) 公開サイトの定期確認ジョブ（既定: 作らない）。
