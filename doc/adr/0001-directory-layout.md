# ADR-0001 ディレクトリ構成を GlobeMode 流にする

- 状態: Accepted（2026-11-08、S001）

## 背景

教材・コード・報告が `docs/ examples/ reports/ scripts/ tests/` に平らに置かれ、言語ごとの入口と開発文書の置き場が無い。同じ所有者の GlobeMode は `src/<言語>/`・`doc/`・`log/`・`.git-worktree/` で運用し、セッションごとの文書と ADR を残している。ユーザーは GlobeMode に合わせた再構築と、Python / Rust / Julia / Gleam / Elixir / Zig / Go からの利用を求めた。

## 決定

- コードは `src/<言語>/` に置く。既存は Python / Rust / C / Modelica / OpenFOAM、新規は Julia / Gleam / Elixir / Zig / Go。業務ロジックは Python・Rust・C に置き、他の言語は薄く呼ぶ。
- 教材の本文は `book/`（旧 `docs/` と `exercises/`）、生成物は `slides/` のまま。
- 開発文書は `doc/`（`plan/ adr/ sessions/ yomiyasu/ audit/ research/ reports/ setup/`）、記録は `log/`（`work/ sessions/ review/`）。
- 作業は `.git-worktree/sNNN-<topic>` の `feature/sNNN-<topic>` で行い、`main` に `--no-ff` でマージする。
- `tests/`・`data/`・`catalog/`・`handoff/` はルートに残す。

## 結果

- `scripts/` と `tests/` の `slides/chapters`・`examples/...` 参照を S004 で更新する。試験の件数（core 46）が変わらないことを移動の完了条件にする。
- `doc` と `docs` の混在を避けるため `docs/` は残さない。README・FILES・HANDOFF のリンクを同じコミットで直す。
- `docs/` → `book/` は S002 で実施した（core 46 件は改名の前後で同数）。`exercises/` と `setup/` の移動は後のセッション（S004）。
- 他の言語を足すときは GlobeMode の `src/{Elixir,Gleam,Julia,Zig}/` の作りに合わせる。
- 構造の移動（`examples/` → `src/<言語>/`、`exercises/` → `book/exercises/`、`reports/` → `doc/reports/`・`doc/research/`、`book/setup/` → `doc/setup/`）は S004 で実施した。`local.py` の試験 4 件を削除したため core は 46 → 42 件で、移動の前後では 42 件のまま変わらない。
