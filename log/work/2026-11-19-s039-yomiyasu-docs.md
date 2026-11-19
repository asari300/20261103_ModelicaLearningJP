# S039 `yomiyasu-docs`

| | |
| --- | --- |
| 日付 | 2026-11-19 |
| ブランチ | `feature/s039-yomiyasu-docs` |
| worktree | `.git-worktree/s039-yomiyasu-docs` |
| Phase | 運用（文書の文章） |
| セッション文書 | `doc/sessions/S039-yomiyasu-docs/` |
| セッション記録 | （親が `log/sessions/` にコミットする） |

## 依頼

設計判断（ADR 5 本）、手順（`doc/setup/hostinger.md`）、現状報告（`doc/reports/STATUS.md`・`REQUIREMENTS.md`）、`FILES.md` を yomiyasu で必要最小限だけ推敲し、`STATUS.md` の古い事実を 1 つ直す。S038（`.claude/hooks/`）と S040（コードのレビュー）が別の worktree で並列に動いている。

## 決めたこと

- 直すのは、短い主題のあとの間を作るだけの読点だけ（4 件）。「正本」「台帳」「版」、箇条書き・太字の多さ、「ではなく」は残した。理由は [記録](../../doc/yomiyasu/2026-11-19-S039.md)。
- 事実の直しは推敲と別のコミットにした。
- 日付つきの「〜時点」の節と、検証報告は触らない。

## やったこと

- `doc/adr/0002`・`0004`・`0005`、`doc/reports/STATUS.md` の読点を各 1 行外した。
- `doc/reports/STATUS.md` の 7 行目「9ジョブ」を「12ジョブ」に、11 行目の「ブラウザ試験はCIに入っていない」を S021 から CI で回るに。
- 新規: `doc/yomiyasu/2026-11-19-S039.md`、`doc/sessions/S039-yomiyasu-docs/`、この記録。`doc/yomiyasu/README.md` に 1 件。

## 検証

- yomiyasu: 4 ファイルに `yomiyasu_check.py run --no-record`（meaning_risk 0、直した箇所 1 か所ずつ）。原文と直した後から読点「、」を除くと、ADR-0005 と STATUS は一致、ADR-0002 と ADR-0004 は英字の前の半角スペース 1 つだけの差。行数は 4 ファイルとも同じ。
- 事実の直し: `ci.yml` のジョブ 12 個、`tests/browser_ui.py` の試験 7 件、計画の S021 の行と進捗表で確かめた。
- `validate_repository.py`: 0 validation errors。
- `check_docs.py`: S039 のデッキ OK・NG 0、文書 163 件 / 相対リンク 437 件 / 切れ 0 件。
- `mise run check`: 回していない（持ち分が文書だけで、重い検査は並列の S038・S040 と重ねない）。
- ステージした差分の漏洩検査: 下の結果。

## 残したこと

書き手に確かめたい点 5 件は解説書の「次回」の表に残した（STATUS の更新日と節の見出し、FILES.md の ADR 一覧、REQUIREMENTS.md の LICENSE の記述、ADR-0004 の空白、STATUS の古い「優先する残作業」）。manifest・索引・計画は統合役か親が最後に触る（触っていない）。
