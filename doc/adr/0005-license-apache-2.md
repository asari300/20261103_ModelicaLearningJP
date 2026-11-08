# ADR-0005 リポジトリのライセンスは Apache-2.0

- 状態: Accepted（2026-11-08、S027。ユーザーの判断）

## 背景

リポジトリは 2026-11-08 から public だが、全体の配布ライセンスは所有者が決めておらず、`LICENSE` も置いていなかった（README・HANDOFF・CONTRIBUTING・THIRD_PARTY_NOTICES に「未決定」と書き、勝手に決めない方針だった）。2026-11-08 の夜、ユーザーが **Apache-2.0**（ユーザーの表記は「Apatch2.0」）にすると決めた。

## 決定

- リポジトリの所有者が書いたもの（教材の本文、コード、スライド、文書、設定、合成データ）の配布条件は **Apache License 2.0**。ルートの `LICENSE` に全文を置く。本文は <https://www.apache.org/licenses/LICENSE-2.0.txt> を改変せずに取った（確認 2026-11-08、202 行・11358 バイト、SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`）。
- **第三者のものは元のライセンスのまま**で、Apache-2.0 には含めない。一覧と条件は [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) が正本。リポジトリにある第三者のファイルは次のとおり。
  - `slides/assets/mermaid.min.js`: MIT（[MERMAID-LICENSE.txt](../../slides/assets/MERMAID-LICENSE.txt)）。
  - `src/OpenFOAM/solid-slab/` の `constant/physicalProperties`・`system/fvSchemes`・`system/fvSolution`: OpenFOAM Foundation 12 の `tutorials/multiRegion/CHT/heatedDuct` 由来、GPL-3.0-or-later（[OPENFOAM-COPYING](../../src/OpenFOAM/solid-slab/OPENFOAM-COPYING)。元の著作権ヘッダを保持）。
  - `src/C/thermal-fmu/include/fmi2*.h`: FMI 2.0.1 のヘッダ、BSD-2-Clause（各ファイルに MODELISAR / Modelica Association Project の著作権表示を保持）。
  - `src/OpenFOAM/precice-slab/` の構成: preCICE の `tutorials/flow-over-heated-plate`（LGPL-3.0）に倣ったもので、`system/fvSchemes`・`system/preciceDict` はその形に近い。
- リポジトリに取り込んでいないもの（CI で取得・ビルドして使う、または依存として入れる）は、それぞれの条件のままで、この決定の対象外: preCICE の OpenFOAM adapter（GPL-3.0）、OpenFOAM（GPL-3.0 など）、Buildings（3-clause BSD）、Rumoca（Apache-2.0）、libprecice、FMPy、Reference FMUs、markdown-it-py など。
- 寄稿は Apache-2.0 の第 5 節（明示しない限り、取り込みを意図して提出された寄稿は Apache-2.0 の条件に従う、という趣旨）に従う（CONTRIBUTING に書く）。
- 各ファイルの先頭に SPDX の行や著作権表示は足さない（今のファイルに無いので一貫させる）。マニフェストの欄だけ `Apache-2.0` にする（`src/Rust/*/Cargo.toml` の `license`、`src/Gleam/*/gleam.toml` の `licences`。Go・Julia・Zig・Elixir には欄が無い）。

## 結果

- 法的な判断はここに書かない。以下は事実と、わかっていないこと。
- 事実（確認 2026-11-08、出典: [Apache Software Foundation の GPL 互換性のページ](https://www.apache.org/licenses/GPL-compatibility.html)、[Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)）:
  - ASF のページは、Apache 2 のソフトウェアは GPLv3 のプロジェクトに含められるが、GPLv3 のソフトウェアは Apache のプロジェクトには含められない、と書いている（一方向）。GPLv2 は互換とされていない。
  - Apache-2.0 の第 4 節は、再配布するときの条件（ライセンスのコピーを渡す、変更したファイルに変更を明記する、著作権・特許・商標・帰属の表示を残す、NOTICE ファイルがあれば引き継ぐ）を定めている。このリポジトリには NOTICE ファイルは無い。
- **【未確認】**（ユーザーまたは法律の助言が要る）:
  - GPL-3.0-or-later 由来の 3 ファイル（`solid-slab`）を含むリポジトリを、Apache-2.0 の教材として配布したときの扱い。リポジトリ全体が 1 つの結合された著作物なのか、別々のファイルの集まり（aggregation）なのかは、判断していない。当該ファイルは元の GPL のまま、`OPENFOAM-COPYING` を添えて、THIRD_PARTY_NOTICES に書いてある。OpenFOAM のコード自体は取り込んでいない（設定ファイルだけ）。
  - 同じ 3 ファイルを外す（CI で OpenFOAM の tutorial から取得して使う）案は、今回は採っていない。ファイルを外すか残すかは、配布の範囲（教材の読者に何を渡すか）に関わる。
  - `precice-slab` の LGPL-3.0 のチュートリアルに倣ったファイルの扱い。
  - 教材の本文（散文）に、ソフトウェア用のライセンスである Apache-2.0 を当てること。ユーザーの決定なのでそのとおりにしたが、文章向けのライセンス（CC など）との違いは検討していない。
  - Apache-2.0 の付録の著作権表示（`Copyright [yyyy] [name of copyright owner]`）の年と名前。`LICENSE` は全文を改変せずに置いたので、著作権者の名前はどこにも書いていない。所有者が決めて README や NOTICE に書くかは、ユーザーの判断。
  - 他人が public のリポジトリに送る pull request の扱い（PR は使わない運用だが、寄稿の受け方の細部は決めていない）。
- 反映したファイル: `LICENSE`、README（ライセンスの節、英語の要約）、HANDOFF、CONTRIBUTING、THIRD_PARTY_NOTICES、`src/C/thermal-fmu/README.md`、マニフェスト（Cargo.toml、gleam.toml）。
