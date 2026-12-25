# S245 `marimo-hvac-claims-audit`

| | |
| --- | --- |
| 日付 | 2026-12-26 |
| ブランチ | `feature/s245-marimo-hvac-claims-audit` |
| worktree | `.git-worktree/s245-marimo-hvac-claims-audit` |
| Phase | hvac 掘り下げ資料（marimo ノート） |
| セッション文書 | `doc/sessions/S245-marimo-hvac-claims-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。hvac の marimo ノート 7 本（`src/marimo/dd_hvac_{psychro,hx,pumpfan,envelope,refcycle,vent,solar}.py`）の地の文（f 文字列の外）に手で書いた主張を全部取り出し、`_dd_hvac.py` の関数を部品の範囲の両端・中央・既定で呼んで独立に確かめる。成り立つ・条件つき・誤り・確かめられないに分け、誤りと条件つきは、新しい試験 `tests/test_marimo_dd_hvac_claims.py` を先に書いて失敗を確かめてから文だけを最小に直す。数字・部品・関数・既定値は変えない。マージと push は親。

## 決めたこと

- 主張は 116 件（湿り空気 17・熱交換器 20・ポンプとファン 17・壁体 16・冷凍サイクル 12・換気 16・日射 18）。成り立つ 95・条件つき 16・誤り 5・確かめられない 0。一覧は `data/marimo-hvac-claims-2026-12/claims.csv`。
- 誤り 5 件と条件つき 16 件はすべて文だけを直した。冷凍サイクルは直しなし。
- 直しで足した数字（0.5〜0.6 倍、0.04 %・1.6 %・10000 W/K、2.5 %、86 %）は、`tests/test_marimo_prose_numbers.py` の許可表に 7 行足し、根拠を一覧の CSV の確かめ方の欄にした（試験を弱めていない。許可の追加で、理由は表の直前のコメント）。
- 関数側の問題は直さず報告に回す: `one_zone_stack` が温度差 0 で `ZeroDivisionError`（部品は 5 K から）。`eps_limit` は NTU = 1000 の値（文を直した）。
- 実行の区分: 関数の呼び出し（手元の Python）と実ブラウザは実行した。omc は動かしていない（冷媒の物性は記録 `data/hvac-refcycle-omc/cases.csv` を読むだけ）。

## やったこと

- 試験 `tests/test_marimo_dd_hvac_claims.py`（62 件）を先に書いて 20 件の失敗を確かめ、`tests/validation_groups.json` の core に `test_marimo_dd_hvac.py` の次として登録した。
- ノートの文を直した（6 本。湿り空気 5 か所、熱交換器 5 か所、ポンプとファン 1 か所、壁体 2 か所、換気 3 か所、日射 4 か所）。ノートごとにコミットした。
- 一覧 `claims.csv`、監査報告 `doc/audit/2026-12-26-marimo-hvac-claims.md`、セッション文書、yomiyasu の記録（短い主題の直後の読点を 3 か所外した）、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行。
- 手順の逸脱: 自動の判定による拒否が 1 回（空の `python3 -` を呼ぶ何もしない呼び出し。私の誤りで、回避せずに止めた）。`mise install --locked` は bun のロックファイルが無くて失敗したので、`sh scripts/setup.sh` で `.venv` を作った。pytest が `.venv` に無いので試験は `unittest` で回した。

## 検証

- `tests/test_marimo_dd_hvac_claims.py`: 62 件 OK。直す前の最初の実行は 20 件が失敗。うち 18 件が文の検査（意図した失敗）、2 件は試験側の見直し（浮動小数の丸め 3.000000000000001 の比べ方と、UA × 対数平均の格子を 3 × 3 から 10 × 10 にしたこと。許容は緩めていない）。
- `tests/test_marimo_dd_hvac.py`・`tests/test_marimo_prose_numbers.py`・上の試験（main を取り込んだ後）: 82 件 OK。
- `marimo check`（7 本）: 0 件。7 本のスクリプト実行: すべて exit 0。`tests.marimo_strict`: 7 件 OK。
- 実ブラウザ（`scripts/marimo_browser_check.py`、ノート 1 本ずつ。直した後の 1 回）: 部品 63 個（湿り空気 9・熱交換器 12・ポンプとファン 10・壁体 8・冷凍サイクル 5・換気 9・日射 10）、変化を確かめた 63、押さなかった 0、不具合 0（「動かしても出力が変わらない」は 0 件）。終了後に自分の marimo と Chromium のプロセスが残っていないことを `pgrep` で確かめた。
- `check_docs.py`: 文書 996 件・相対リンク 2152 件・切れ 0 件、S245 のデッキ OK。`validate_repository.py`: 0 件のエラー。
- core の `validate_all.py`（1 回。main の S243 を取り込んだ後、S244 を取り込む前）: PASS=2555・FAIL=0・SKIP=0。他の worktree の `validate_all.py` が先に回っていたので 27 回（約 27 分）待ってから回した。S244 を取り込んだ後は core の全体を再実行せず、関連の試験 115 件（`tests.test_marimo_dd_hvac_claims`・`tests.test_marimo_dd_hvac`・`tests.test_marimo_prose_numbers`）OK、`marimo check`（7 本）0 件・スクリプト実行 7 本 exit 0・`tests.marimo_strict` 7 件 OK、`check_docs.py`（文書 1001 件・相対リンク 2175 件・切れ 0 件）、`validate_repository.py` 0 件のエラー。
- manifest: `scripts/handoff.py build`（base は main をマージした後の HEAD）と `verify` が通った（3333 ファイル）。manifest の再生成は最後のコミット
- CI の run ID: S245 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-26、統合の前）: 変わったファイルを確かめた（7 本のうち 6 本の文、新しい試験、一覧、`test_marimo_prose_numbers.py` の許可表に 7 行。`_dd_hvac.py`・`test_marimo_dd_hvac.py`・ページは変わっていない）。許可表の 7 行は、根拠が監査の一覧（`claims.csv`）で、ページにも CSV にも無い数字を文に足したためのもの（既定で認めた。判断待ちに残す）。湿り空気のノートの 97 行の「Buck のままで、順位が入れ替わる」を「2 位以下の順位が入れ替わる」にした（一覧の psychro-05 の確かめ方のとおり。直したあと、関連の試験 115 件が通った）。親が S241 で直した 3 つの文は、監査のあとも成り立つ形で残っている。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。
- ステージした差分の漏洩検査: コミットごとの、ステージした差分への絶対パス（ホームの下）の検索は 0 件（main を取り込んだコミットで main 側の文書の 1 行が当たったが、私の差分ではない）。`git diff main...HEAD` の追加行に、ログイン名・メール・トークン・ホスト名・課金や支払の語は 0 件。`git log main..HEAD --format=%ae` は noreply の 1 種類だけ。

## 残したこと

- 温度差 0 の `one_zone_stack`（既定は直さない）。
- `eps_limit` を解析の極限にするか（既定は今のまま）。
- 第 2 バッチのノートにも同じ型の一覧と試験を足すか（既定は足す）。
