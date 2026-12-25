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
- core の `validate_all.py`（1 回。main の f42bebf の上で、ほかの worker の `validate_all.py` が回っていないことを `pgrep` で確かめてから、約 29 分）: PASS=2662・FAIL=0・SKIP=0。そのあと main の S249 と S252 を取り込んだ。取り込んだ後は core の全体を再実行せず（別の worker の `validate_all.py` が走っていたため）、関連の試験を回した。1 回目の取り込み後: 103 件 OK（`tests.test_marimo_dd_hvac_claims_b2`・`test_marimo_prose_numbers`・`test_entry_docs_counts`・`test_fix_propagation_notebooks`・`test_marimo_dd_language`・`test_marimo_notebooks`）、`marimo check` と 79 本のスクリプト実行・`tests.marimo_strict` OK、`build_figures.py --check` 63 モジュール・704 ファイル・差 0、`build_slides.py` 36 章・489 枚（差 0）。2 回目の取り込み後: `tests.test_marimo_dd_hvac_claims_b2`・`test_marimo_prose_numbers`・`test_marimo_dd_language` OK。
- `check_docs.py`: 文書 1027 件・相対リンク 2232 件・切れ 0 件、S250 のデッキ OK。`validate_repository.py`: 0 件のエラー。
- 手元の実行の関門: `top` の idle は 77〜87 %、`free` の available は 3.0〜3.6 GB。
- ステージした差分の漏洩検査: コミットごとの、ステージした差分への絶対パス（ホームの下）の検索は 0 件。`git diff main...HEAD` の追加行に、ログイン名・メール・トークン・ホスト名・課金や支払の語は 0 件。`git log main..HEAD --format=%ae` は noreply の 1 種類だけ（4 コミット）。manifest: `scripts/handoff.py build`（base は最後の取り込み後の HEAD）と `verify` を最後のコミットで回した（結果は報告）。`.venv-marimo`・`.venv-browser`・`.venv/tmp-s250` は `.gitignore` 済みで追跡されない。
- CI の run ID: S250 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-26、統合の前）: storage と loads のノートの差分を全部読んだ（「層が無限なら 3/4」→「全部（1）」はピストン流れの定義から、「予熱は短いほど節約は減る」→「増える」は設定を下げている時間が長くなることから、向きが正しいことを確かめた）。変わったのはノート 5 本の文（18 か所）・新しい試験・一覧・文書だけで、`_dd_hvac.py`・書き手の試験・ページ・関数・許可表は変わっていない。comfort・heatpump・network の差分、試験 33 件の中身、一覧 115 行は読んでいない。ワーカーは main（S249・S252）を取り込んだあと core の全体を回し直していない（関連の 103 件だけ）。CI で確かめる。この時点の main は `openmodelica` ジョブが赤（言語のノートの 1.27.2 での失敗。S252 でも直らず、調べている途中）で、このセッションの変更とは別の原因。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 残したこと

- `heatpump.py:327`（損失 0 で着霜の時間 0。ページ `l2-10` の表にも 0 が出る）を関数とページで直すか（既定は今のまま）。
- `chain_row` の `frac` の名前（既定は今のまま）と、N が大きいときの遅さ。
- 第 3 バッチは S251 が確かめる。
