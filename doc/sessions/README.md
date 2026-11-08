# セッションの索引

各セッションのスライドと解説書。書き方は GlobeMode の `session-docs` スキル（S003 で移植予定）、雛形は [_template/](_template/)。

| S | 日付 | 題名 | ブランチ | 状態 | スライド | 解説書 | 作業記録 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S001 | 2026-11-08 | `rebuild-plan`: 現状確認、GlobeMode 流の再構築計画、CLAUDE.md、ADR-0001、`main` 作成、全体監査 | `feature/s001-rebuild-plan` | 完了 | [slides](S001-rebuild-plan/slides.html) | [解説書](S001-rebuild-plan/解説書.md) | [記録](../../log/work/2026-11-08-s001-rebuild-plan.md) |
| S002 | 2026-11-08 | `docs-to-book`: 教材本文 `docs/` を `book/` に改名、参照の更新と検証 | `feature/s002-docs-to-book` | 完了 | [slides](S002-docs-to-book/slides.html) | [解説書](S002-docs-to-book/解説書.md) | [記録](../../log/work/2026-11-08-s002-docs-to-book.md) |
| S003 | 2026-11-08 | `agent-skills`: GlobeMode の `/start-session`・`/finish-session`・`/session-docs` とセッション記録のフックを移植。mise・Actions の無いこのリポジトリ向けに手順を書き換え、Playwright は uv の一時環境 | `feature/s003-agent-skills` | 完了 | [slides](S003-agent-skills/slides.html) | [解説書](S003-agent-skills/解説書.md) | [記録](../../log/work/2026-11-08-s003-agent-skills.md) |
| S004 | 2026-11-08 | `src-layout`: `examples/` を `src/<言語>/` へ、`exercises/` を `book/exercises/` へ、`reports/` を `doc/` へ移動 | `feature/s004-src-layout` | 完了（main 未マージ） | [slides](S004-src-layout/slides.html) | [解説書](S004-src-layout/解説書.md) | [記録](../../log/work/2026-11-08-s004-src-layout.md) |
| S006 | 2026-11-08 | `integrations`: MuJoCo・OpenFOAM・preCICE・FlowDesigner・Isaac Sim&Lab・ESP32 の調査（URL と確認日）と ADR-0002（優先順位） | `feature/s006-integrations` | 完了 | [slides](S006-integrations/slides.html) | [解説書](S006-integrations/解説書.md) | [記録](../../log/work/2026-11-08-s006-integrations.md) |
| S007 | 2026-11-08 | `languages`: Julia・Zig・Go・Elixir・Gleam の最小例（basics.csv の陽的オイラー法をビット単位で再現）、`mise.toml`・`mise.lock`、GitHub Actions（core・lang）、ADR-0003 | `feature/s007-languages` | 完了 | [slides](S007-languages/slides.html) | [解説書](S007-languages/解説書.md) | [記録](../../log/work/2026-11-08-s007-languages.md) |
| S008 | 2026-11-08 | `esp32-modbus`: ESP32 の Modbus RTU 読み取り専用スレーブの中核（Rust、no_std、依存なし）。ホストで単体試験 7 件、ESP32-C3 の target でビルド、CI に rust ジョブ | `feature/s008-esp32-modbus` | 完了 | [slides](S008-esp32-modbus/slides.html) | [解説書](S008-esp32-modbus/解説書.md) | [記録](../../log/work/2026-11-08-s008-esp32-modbus.md) |
| S009 | 2026-11-08 | `ci-integrations`: GitHub Actions に rust（esp32-modbus・fmi-feedthrough と実 FMU）、fmi（FMI・SSP の群）、protocols（BACnet・KNX の loopback）のジョブを足し、5 ジョブにした | `feature/s009-ci-integrations` | 完了 | [slides](S009-ci-integrations/slides.html) | [解説書](S009-ci-integrations/解説書.md) | [記録](../../log/work/2026-11-08-s009-ci-integrations.md) |
| S010 | 2026-11-08 | `precice`: 熱 FMU（fmiprecice）と比例制御のヒーター（pyprecice）を preCICE で連成し、CI の `precice` ジョブ（libprecice 3.4.1）で実行。最終の室温が解析的な定常値と 5.68e-14 K で一致 | `feature/s010-precice` | 完了 | [slides](S010-precice/slides.html) | [解説書](S010-precice/解説書.md) | [記録](../../log/work/2026-11-08-s010-precice.md) |
