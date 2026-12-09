# S111 `more-libraries`

| | |
| --- | --- |
| 日付 | 2026-12-09 |
| ブランチ | `feature/s111-more-libraries` |
| worktree | `.git-worktree/s111-more-libraries` |
| Phase | 本編 第 4 波（所有者の判断の反映） |
| セッション文書 | `doc/sessions/S111-more-libraries/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

所有者の判断（2026-12-03）「扱うライブラリを増やす」「実行してよい」。カタログにあって章の無い Chemical・PowerSystems・VCLib を OpenModelica 1.27.2 + MSL 4.1.0 で動かせるか確かめ、動くものは CI で実行して物理で照合する。

## 決めたこと

- Chemical は `Examples.HeatingOfWater`（v2.0.0）、PowerSystems は `Examples.Introductory.Units`（v2.0.0）。どちらも最初の例で通った。
- VCLib は開発ブランチ `issue01_VCLibDev`（`main` の `VCLib/` は README だけ）の読み込みで失敗した。`package.order` が挙げる `HPS_model/Components` に `package.mo` が無い。無理に通さず、CI に足さない。
- CI は既存の `ibpsa-aixlib` ジョブに step を足した（14 ジョブのまま）。取得は commit 固定。
- 検査の基準は手元の試し運転を見てから、式で説明できる幅に置いた。
- 既定で進めた判断事項は解説書の「次回」。

## やったこと

- `src/Modelica/external/` に `verify-chemical.mos`・`verify_chemical.py`・`verify-powersystems.mos`・`verify_powersystems.py` と README の節。
- `.github/workflows/ci.yml`: `ibpsa-aixlib` に cache 2 つ、取得 2 つ、commit の照合の追加、実行・検証の 4 step（step 名のコロンは二重引用符）。
- `tests/test_modelica_chemical_powersystems_check.py`（19 件）と `tests/validation_groups.json`。
- `doc/research/libraries-2026-12-09.md`（ライセンス・版・`uses`・出典・確認日、VCLib のエラー原文）。
- 17 章の「分野ごとの候補」に「手元で実行」の表（字は 5135 のまま）。`slides/chapters/17-other-domains.html` を再生成。
- セッション文書、索引、計画。`catalog/` と `CLAUDE.md` は触っていない。

## 検証

- 手元で実行（OpenModelica 1.27.2、2026-12-09）: Chemical は 264 式・264 変数、1 s の上昇 1.0000466 K、暗黙の比熱 4179.8 J/(kg K)（基準は 4184 の 0.5 %）、質量の変化は相対 2.2e-16、全体 3.3 s。PowerSystems は 208 式・208 変数、P = 8323.2 W、I = 20.4 A、50 Hz の回転の誤差 1.4e-12 V、全体 1.5 s。
- 動かなかった: VCLib（`Expected file .../HPS_model/Components.mo to exist`）。
- Chemical の assertion 警告 2 件（t = 0。初期化とシミュレーションは成功）。
- `python3 -m unittest tests.test_modelica_chemical_powersystems_check tests.test_ci_workflow`: 49 件 OK（新規 19 件、`test_ci_workflow` 30 件）。
- ci.yml を PyYAML で読んだ: 14 ジョブ、`ibpsa-aixlib` の step は 11 から 19。
- `scripts/validate_all.py`: `CORE: PASS=317 FAIL=0 SKIP=0 EXPECTED_FAIL=0`、終了コード 0。
- `build_slides.py`: 36 章 489 枚。`build_catalog.py build`: 差分なし。
- `validate_repository.py`: 作業記録を足す前は 1 件（索引が指す作業記録が無い）。足した後の結果は下。
- CI の `ibpsa-aixlib` ジョブ: S111 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- カタログの 3 件の欄、`CI_RUN`、16 章・17 章の「CI が動かすのは MSL の 1 件」は、CI が通ってから書き換えるか（所有者の判断）。
- PowerSystems の Modelica License 2.0 の扱い、VCLib の不具合の連絡、タグより新しい `master` への固定替え（解説書の「次回」）。
- `CLAUDE.md` のジョブ数は 14 のまま。変更なし。
