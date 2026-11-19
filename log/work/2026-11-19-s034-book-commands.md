# S034 `book-commands`

| | |
| --- | --- |
| 日付 | 2026-11-19 |
| ブランチ | `feature/s034-book-commands` |
| worktree | `.git-worktree/s034-book-commands` |
| Phase | 運用（監査 2026-11-19 の指摘 5・8） |
| セッション文書 | `doc/sessions/S034-book-commands/` |
| セッション記録 | （親が `log/sessions/` にコミットする） |

## 依頼

監査の指摘 5（第 8 章と演習 05 の `from examples.python.basics import ...` が `ModuleNotFoundError`）と指摘 8（README・STATUS の試験件数「48件」が古い）を、再現してから直す。

## 決めたこと

- import は `cd src/Python/examples && python3 -c 'import basics; ...'` にした（`tests/test_basics.py` と同じ import）。意味と本文の数値は変えていない。演習 05 には `dt=0.02` の比較と、実測値 0.00185 V・0.00371 V を足した。
- 再発防止の試験は `tests/test_book_commands.py`（2 件、core）。book/ の fenced block と inline code から `from X import` / `import X`（`cd <dir>` があればその dir も探す）、`python3 <path>.py`、`unittest tests.x`、`-p test_x.py` を拾い、実在を確かめる。
- 件数は、数字を 1 つ書き換えるのでなく、日付と確かめ方を付けた。現在値は `mise run check` の出力を見る、とした。

## やったこと

- 直したコマンド: `book/chapters/08-basic-models.md:31,40,42`、`book/exercises/05.md:10`（`from examples.python.basics` が計 4 件）。
- 直した件数: `README.md:48,94`、`doc/reports/STATUS.md:11`（48件）。
- 他の古いパス: `git ls-files` 全体を `examples.python`・`from examples`・`examples/python`・`docs/`・`exercises/`・`.venv-integration` で検索。残りは日付つきの `doc/reports/*`（2026-11-05 の記録）、ADR、計画、監査、S004 の記録で、当時の記録として触らない。book/ の他の `python3 <path>.py` と `unittest tests.x` は全部実在した。
- スライド: `scripts/build_slides.py` で再生成。章 08 の HTML だけが変わった。
- 新規: `tests/test_book_commands.py`、`tests/validation_groups.json` に 1 行、セッション文書、この記録。

## 検証

- 再現（直す前）: `python3 -c "from examples.python.basics import compare_spring_and_heat"` → `ModuleNotFoundError: No module named 'examples'`。
- 直した後に実行: `cd src/Python/examples && python3 -c 'import basics; print(basics.compare_spring_and_heat())'` → `{'spring': 0.007423386349430738, 'heat': 3.6788252884889516e-05}`（本文 0.00742 m・0.0000368 K と一致）。`energy_balance_errors(0.002)` → `{'spring': 0.008761707774912364, 'heat': 2.5564759198459797e-09}`（本文 0.00876 J・2.56e-9 J と一致）。演習 05 は `dt=0.01` が 0.0018470998982131892、`dt=0.02` が 0.0037097610843251916（0.01 s のほうが小さい）。
- 試験: 直す前の `python3 -m unittest tests.test_book_commands` は 1 件失敗（import が 4 件）、1 件成功。直した後は 2 件とも成功（Ran 2 tests, OK）。
- 件数の確かめ方: `.venv/bin/python` で `tests/validation_groups.json` の各群を `unittest.TestLoader().discover('tests', pattern=<file>)` で集め、`countTestCases()` を足した（実行せず収集）。S034 開始時（main 2826227）は core 25 ファイル 90 件、`test_book_commands.py` を足して 26 ファイル 92 件。FMI 9・SSP 5・protocols 8・lang 2。FMI・SSP・protocols は README の 9・5・8 と一致。
- `scripts/build_slides.py`: 36 章 384 枚（枚数は変わらない）。`scripts/validate_repository.py`: 0 errors。`check_docs.py`: スライド OK、リンク切れ 0。
- 通っていない・未実行: `mise run check` と `mise run lang:test`（統合役が回す）。core の実行（収集だけ）。

## 残したこと

- 他の worktree の作業が試験を足すので、README・STATUS の「90件」は統合役が収集し直す。
- doc/reports の日付つき報告にある古い `examples/python/...` は、当時の記録として残した。
