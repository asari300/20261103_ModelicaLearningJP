# data/optimization-tools-libs

Records of the optimization deep dive pages that compare tools (L3-6 Python libraries, L3-7 commercial tools). Other sessions add their own sections and files here.

## Python packages and commercial tools (S146)

- `py_packages.csv`: package, latest PyPI version and release date, the GitHub repository named by the GitHub API response, `archived`, `pushed_at`, latest GitHub release, and the number of the source in `doc/research/sources-book.json`. Taken on 2026-12-17 with `curl -sL https://pypi.org/pypi/<name>/json` and `curl -sL https://api.github.com/repos/<owner>/<repo>` (and `/releases/latest`), with no User-Agent, cookie or login. Renamed repositories redirect, so the repository column is the one the API answers with (tisimst/pyDOE -> pydoe/pydoe, anyoptimization/pymoo -> the-dual-space/pymoo).
- `commercial.csv`: one row per public document of a vendor domain that the L3-7 page cites: tool, document, URL, the version label the document shows, how much of it was read (`body`, `partial`, `not_fetched`), the source number and the feature names found. The document of MathWorks that could not be fetched (HTTP 404) is kept as a `not_fetched` row.
- Nothing is run: these are statements of public documents and API answers, not results of the tools. `tests/test_optimization_tools_tables.py` reads both files and compares them with the pages and the ledger (no network).
