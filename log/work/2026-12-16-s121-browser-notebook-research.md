# S121 `browser-notebook-research`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s121-browser-notebook-research` |
| worktree | `.git-worktree/s121-browser-notebook-research` |
| Phase | 本編 第 4 波（所有者の指示の調査と設計案） |
| セッション文書 | `doc/sessions/S121-browser-notebook-research/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

所有者の指示（2026-12-16）「最初期の導入ではソフトをインストールするのが大変だろうから、ブラウザ版で試せるような教材にしたい。Astro のアイランドアーキテクチャに埋め込んでもいい」「Notebook 形式での学習も Appendix か発展系かどこかでほしい。OMNotebook、marimo、Jupyter（Julia）など」。調べるのは、ブラウザで Modelica を動かす手段（Rumoca のブラウザ版、OpenModelica Playground、ほか）、Notebook の各環境、Astro への載せ方の設計案。調査と設計案だけ（マージと push は親）。

## 決めたこと

- 入口の推奨は、OpenModelica Playground を、クリックで読み込む iframe（フレームワーク無しのカスタム要素）で載せ、外部リンクと手順を常に併記する案（b）。Rumoca は 27 章でリンクにとどめ、自サイトへの同梱（案 c）は判断待ち。
- Notebook は付録 A「Notebook で学ぶ」（36 章は変えない）に、OMNotebook・Jupyter + Julia・Jupyter + FMPy の 3 本。marimo の 36 本は変えない。
- 既定のまま進めた（判断待ち 10 件は調査報告の末尾）。ユーザーと決めたことは無い。

## やったこと

- 追加: `doc/research/browser-notebook-2026-12-16.md`、`doc/research/sources-browser-notebook-2026-12-16.json`（50 件）、`doc/sessions/S121-browser-notebook-research/{slides.html,解説書.md}`、この作業記録。
- 変更: `doc/sessions/README.md` と `doc/plan/rebuild.md` に 1 行ずつ。本文・`catalog/`・CI・設定・依存は変えていない。
- 観測は、固定版の `playwright-core` 1.64.1 の Chromium で公開サイトを 1 つずつ操作（教材の `.mo` だけを貼った）、Node（`--permission`）で `@cognipilot/rumoca` 0.11.1 の WASM、公式の Rumoca v0.11.1 の CLI。スクリプト・スクリーンショット・取得物は作業ツリーの外の一時ディレクトリ。

## 検証

- 公開サイトの観測: ヘッダ確認 2 サイト（X-Frame-Options・frame-ancestors は無し）、iframe の中の動作 2 サイト（動いた）。OpenModelica Playground に教材の 7 モデルを貼って 7 件実行できた（RC の v(5) = 0.993262093 V、解析解との差 4.0e-8 V）。`?config=` に `data:` URL で渡す方法が動いた。OMNotebook クライアントは表示まで（セルの評価は未実行）。
- Rumoca Playground: Decay の balanced の表示（3 回）。Create Scenario からの実行は 0 / 3（「Discovering models...」のまま、最長 80 秒）。ガイドの実行ブロックで Decay・RC が動いた（501 点）。
- Node の `@cognipilot/rumoca` 0.11.1: 5 モデルが実行でき、Decay の最大差 5.0e-7。公式の v0.11.1 の CLI で CI と同じ 3 コマンドが通った（101 点、最大差 1.99e-7）。
- 未達: 公開 URL の JSON を `?config=` に渡す確認（loopback はブラウザの制限で失敗）。MSL を Rumoca の WASM に渡す確認（ModelicaServices が OpenModelica 独自）。
- `.venv/bin/python scripts/validate_all.py`（core）: PASS 350 / FAIL 0 / SKIP 0。
- `.venv/bin/python scripts/validate_repository.py`: 下の「締めの検査」。
- session-docs の `check_docs.py`: 下の「締めの検査」。
- 台帳 50 件、【未確認】19 件。
- 漏洩検査（追跡ファイルに `/home/`・ログイン名・メール・トークンが無いこと）: 下の「締めの検査」。
- CI の結果: S121 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 締めの検査

- `validate_all.py`（core）: PASS 350 / FAIL 0 / SKIP 0。
- `validate_repository.py`: 0 validation error(s)。
- `check_docs.py`: スライド 118 件 OK（S121 を含む）、リンク 文書 497 件 / 相対リンク 1353 件 / 切れ 0 件。
- 漏洩検査: 追加・変更した 6 ファイルで `/home/`・ログイン名・メール・トークンの文字列は 0 件（`git log main..HEAD --format=%ae` は noreply だけであることをコミット後に確かめる）。
- manifest: 最後のコミットで `scripts/handoff.py build` → `verify`。

## 残したこと

- 判断待ち 10 件（調査報告の末尾と解説書の「次回」）。承認されたら、S120 の `site/` に島のコンポーネントと設定の生成・試験を足す。
- Rumoca Playground のエディタからの実行が通らなかった原因は未確認。
- 本文の 27 章（Rumoca v0.10.4 に固定）と CI は触っていない。v0.11.1 への更新は判断待ち。
