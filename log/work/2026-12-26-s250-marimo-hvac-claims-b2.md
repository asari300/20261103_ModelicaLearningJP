# S250 `marimo-hvac-claims-b2`

| | |
| --- | --- |
| 日付 | 2026-12-26 |
| ブランチ | `feature/s250-marimo-hvac-claims-b2` |
| worktree | `.git-worktree/s250-marimo-hvac-claims-b2` |
| Phase | hvac 掘り下げ資料（marimo ノート） |
| セッション文書 | `doc/sessions/S250-marimo-hvac-claims-b2/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。hvac の marimo ノート第 2 バッチ 6 本（`src/marimo/dd_hvac_{heatpump,network,nominal,storage,loads,comfort}.py`）の地の文に手で書いた主張（比例・反比例・大小・単調・極限・原因・「どこでも」）を全部取り出し、`_dd_hvac.py` の関数を、部品の端・中央・既定でない選択肢で呼んで独立に確かめる（書き手の試験には頼らない）。成り立つ・条件つき・誤り・確かめられないに分け、誤りと条件つきは、新しい試験 `tests/test_marimo_dd_hvac_claims_b2.py` を先に書いて失敗を確かめてから文だけを最小に直す。数字・部品・関数・既定値・ページは変えない。マージと push は親。

## 決めたこと

- 主張は 115 件（ヒートポンプ 18・配管網 20・公称値 14・蓄熱槽 23・熱負荷 25・温熱快適 15）。成り立つ 94・条件つき 13・誤り 5・確かめられない 3。一覧は `data/marimo-hvac-claims-2026-12/claims_b2.csv`。
- 誤り 5 件と条件つき 13 件はすべて文だけを直した（ノートの 18 か所）。公称値は直しなし。
- 直しの文に足した数字は、ノートかページにあるものだけにした。`tests/test_marimo_prose_numbers.py` の許可表は足していない。
- 関数側の問題は直さず報告に回す: `heatpump.py:327` が損失 0 のとき着霜の時間を 0 と数える（ノートの文で説明した）、`chain_row` の `frac` は層が無限のときの量ではない。
- 実行の区分: 関数の呼び出し（手元の Python）と実ブラウザは実行した。omc は動かしていない（属性 `nominal` の記録は `data/hvac-nominal-omc/` を読むだけ）。

## やったこと

- 試験 `tests/test_marimo_dd_hvac_claims_b2.py`（33 件）を先に書いて 13 件の失敗を確かめ、`tests/validation_groups.json` の core に `test_marimo_dd_hvac_claims.py` の次として登録した。
- ノートの文を直した（5 本。ヒートポンプ 2 か所、配管網 5 か所、蓄熱槽 5 か所、熱負荷 3 か所、温熱快適 3 か所）。
- 一覧 `claims_b2.csv`、監査報告 `doc/audit/2026-12-26-marimo-hvac-claims-b2.md`、セッション文書、yomiyasu の記録（短い主題の直後の読点を 1 か所外した）、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行。
- 手順の逸脱: この機械の `/tmp`（tmpfs）が満杯になり、Bash が「Disk full」で落ちた（自分の出力ではなく、ほかのセッションの中間ファイルが原因。何も消していない）。親が空きを作ったあと、中間ファイルは worktree の `.venv/tmp-s250/` に置き、一時ファイルを作るコマンドには `TMPDIR` を付けた。落ちたコマンドの出力は失われたので、やり直した。`.venv-marimo`・`.venv-browser` は、この worktree に新しく作った（`uv venv -p 3.12`）。

## 検証

- `tests/test_marimo_dd_hvac_claims_b2.py`: 33 件 OK。直す前の最初の実行は 13 件が失敗（文の検査 12 件と、書いた試験の期待の誤り 1 件。陽 Euler の入れ替わる N を、流量 0.1 kg/s で 1000 より大きいと書いていた。流量 0.1 kg/s では 787 で、文の側の条件づけの根拠になった）。
- `tests/test_marimo_dd_hvac.py`・`tests/test_marimo_dd_hvac_claims.py`: 142 件 OK。`tests/test_marimo_prose_numbers.py`: 6 件 OK。
- `marimo check`（78 本）: 0 件。78 本のスクリプト実行: すべて exit 0。`tests.marimo_strict`: OK（`.venv-marimo`、Python 3.12）。
- 実ブラウザ（`scripts/marimo_browser_check.py`、ノート 1 本ずつ）: 部品 69 個（ヒートポンプ 13・配管網 10・公称値 8・蓄熱槽 10・熱負荷 16・温熱快適 12）、変化を確かめた 69、押さなかった 0、不具合 0。配管網は読点を 1 か所外したあとにもう 1 回（10 個、不具合 0）。ほかの worker の marimo・Chromium が走っていないことを確かめてから回し、終了後に自分のプロセスが残っていないことを `pgrep` で確かめた。
- CORE_PLACEHOLDER
- 手元の実行の関門: `top` の idle は 77〜87 %、`free` の available は 3.0〜3.6 GB。
- ステージした差分の漏洩検査: LEAK_PLACEHOLDER
- CI の run ID: 【親が記入】

## 残したこと

- `heatpump.py:327`（損失 0 で着霜の時間 0。ページ `l2-10` の表にも 0 が出る）を関数とページで直すか（既定は今のまま）。
- `chain_row` の `frac` の名前（既定は今のまま）と、N が大きいときの遅さ。
- 第 3 バッチは S251 が確かめる。
