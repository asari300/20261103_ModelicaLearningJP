"""教材が「CI の run ○○ の値」と書いた数字を、その run のログの写しに当てる（S192）。

標準ライブラリだけ、通信しない。記録は data/ci-run-numbers-2026-12/（CI のログから行を写した CSV と出どころ。ログは保存期間 90 日で消える）。

- 1: 教材が書く形（ci_doc_forms.csv）は、写したログの値を、その形の桁に丸めたものと一致する
- 2: その形を書く文が引く run は、その値がログにある run だけ（章・演習・README・STATUS・外部ライブラリの README・ノート・図解・図のモジュール）。形が 1 か所も見つからない（検査が空になる）ことも落とす
- 3: 文が書く run の SHA・日付・ブランチ・ジョブ数・成功したジョブ数は ci_runs.csv と合う。引く run はすべて ci_runs.csv にある
- 4: 文が書くジョブの所要時間（秒・分）は ci_jobs.csv と合う
- 5: S192 で直した文（run の対応、止まりの分数、コメントの run）
"""
import csv
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/ci-run-numbers-2026-12'
RUN = re.compile(r'(?<![0-9.])((?:4[2-8]|5[0-2])\d{9})(?![0-9])')


def read_csv(name):
    with (DATA / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def text(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def doc_files():
    out = [ROOT / 'README.md', ROOT / 'doc/reports/STATUS.md']
    for d in ('book/chapters', 'book/exercises', 'book/deep-dive', 'book/appendix', 'book/start'):
        out += sorted((ROOT / d).rglob('*.md'))
    out += sorted((ROOT / 'src').rglob('README.md'))
    out += sorted((ROOT / 'src/marimo').glob('*.py'))
    out += sorted((ROOT / 'book/figures/explainers').glob('*.src.html'))
    out += sorted((ROOT / 'src/Python/figures').glob('*.py'))
    out += sorted((ROOT / 'src/Python/controls').glob('*.py'))
    return [p for p in dict.fromkeys(out) if p.is_file()]


def segments(path):
    for n, line in enumerate(path.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
        for s in re.split(r'。|\|', line) if path.name in ('README.md', 'STATUS.md') else line.split('。'):
            yield n, s


def sig_digits(s):
    """doc の書き方の有効数字の数（'3.970' は 4、'22.00' は 4、'0.001' は 1、'5.10e7' は 3）。"""
    mant = s.lower().split('e')[0].lstrip('+-')
    digits = mant.replace('.', '').lstrip('0')
    return max(1, len(digits))


def rounds_to(log_value, doc_value):
    sig = sig_digits(doc_value)
    return float(f'{float(log_value):.{sig - 1}e}') == float(f'{float(doc_value):.{sig - 1}e}')


class LogValuesMatchTheDocForms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_csv('ci_log_lines.csv')
        cls.forms = read_csv('ci_doc_forms.csv')
        cls.by_q = {}
        for r in cls.rows:
            cls.by_q.setdefault(r['quantity_id'], []).append(r)

    def test_every_form_rounds_from_every_logged_value(self):
        for f in self.forms:
            for q in f['quantity_ids'].split(';'):
                self.assertIn(q, self.by_q, q)
                for r in self.by_q[q]:
                    self.assertTrue(rounds_to(r['log_value'], f['doc_value']),
                                    f"{q} run {r['run']} line {r['log_line']}: log {r['log_value']} -> doc {f['doc_value']}")

    def test_the_transcribed_lines_carry_the_log_text(self):
        for r in self.rows:
            self.assertTrue(r['log_text'], r['quantity_id'])
            self.assertRegex(r['sha'], r'^[0-9a-f]{7}$')
            self.assertTrue(r['job_id'].isdigit(), r['quantity_id'])
            self.assertNotRegex(r['log_text'], r'/home/|@|token|ghp_')

    def test_the_value_is_in_the_logged_line(self):
        for r in self.rows:
            v = r['log_value']
            if v in ('9', '5', '7', '8', '1', '0') or r['note'].startswith('導出') or '導出値' in r['note'] or '一致した行の数' in r['note']:
                continue
            if re.fullmatch(r'-?[\d.]+', v) and r['quantity_id'] not in ('s017_cvode_decay_ratio',):
                self.assertIn(v.lstrip('+'), r['log_text'].replace('+', ''), f"{r['quantity_id']} {r['run']}")


class EverySentenceCitesARunThatHasTheValue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = read_csv('ci_log_lines.csv')
        cls.runs_of = {}
        for r in rows:
            cls.runs_of.setdefault(r['quantity_id'], set()).add(r['run'])
        cls.forms = read_csv('ci_doc_forms.csv')
        cls.files = doc_files()

    def test_a_sentence_with_the_value_cites_only_runs_that_have_it(self):
        bad, found, seen = [], {}, set()
        for f in self.forms:
            allowed = set().union(*(self.runs_of[q] for q in f['quantity_ids'].split(';')))
            rx = re.compile(f['doc_regex'])
            key = (f['quantity_ids'], f['doc_value'])
            for p in self.files:
                for n, s in segments(p):
                    if not rx.search(s):
                        continue
                    seen.add(key)
                    runs = set(RUN.findall(s))
                    if not runs:
                        continue
                    if runs <= allowed:
                        found[key] = found.get(key, 0) + 1
                    else:
                        bad.append(f"{p.relative_to(ROOT)}:{n} {f['doc_value']} cites {sorted(runs - allowed)} (has: {sorted(allowed)}): {s.strip()[:110]}")
        self.assertEqual(bad, [])
        # 値の形が 1 か所も見つからない検査にしない（形の正規表現や教材が変わったら気づく）
        # run が値と別の文にある形（「。」で切れる。STATUS の長い行など）は対にならない。そのぶんは台帳に「値は合う、run は離れている」と書いた
        missing = [k for k in ((f['quantity_ids'], f['doc_value']) for f in self.forms) if k not in seen]
        self.assertEqual(missing, [])
        self.assertGreaterEqual(len(found), 60)


class RunFactsMatchTheRunRecord(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = {r['run']: r for r in read_csv('ci_runs.csv')}
        cls.jobs = {}
        for j in read_csv('ci_jobs.csv'):
            cls.jobs[(j['run'], j['job'])] = j
        cls.files = [p for p in doc_files() if 'src/Python' not in str(p) and 'src/marimo' not in str(p)]

    def test_every_cited_run_is_in_the_run_record(self):
        unknown = []
        for p in doc_files():
            for n, s in segments(p):
                for r in RUN.findall(s):
                    if r not in self.runs:
                        unknown.append(f'{p.relative_to(ROOT)}:{n} {r}')
        self.assertEqual(unknown, [])

    def _each(self, pattern):
        rx = re.compile(pattern)
        for p in self.files:
            for n, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
                for m in rx.finditer(line):
                    yield f'{p.relative_to(ROOT)}:{n}', m

    def test_sha_next_to_a_run_is_the_run_sha(self):
        bad = []
        for where, m in self._each(r'run (\d{11})（(?:feature/s\d+、)?main ([0-9a-f]{7})'):
            if not self.runs[m.group(1)]['sha'].startswith(m.group(2)):
                bad.append((where, m.group(1), m.group(2), self.runs[m.group(1)]['sha']))
        for where, m in self._each(r'main ([0-9a-f]{7})）?の run (\d{11})'):
            if not self.runs[m.group(2)]['sha'].startswith(m.group(1)):
                bad.append((where, m.group(2), m.group(1), self.runs[m.group(2)]['sha']))
        for where, m in self._each(r'(?<![0-9a-f])(\d{11})（main ([0-9a-f]{7})'):
            if not self.runs[m.group(1)]['sha'].startswith(m.group(2)):
                bad.append((where, m.group(1), m.group(2), self.runs[m.group(1)]['sha']))
        self.assertEqual(bad, [])

    def test_date_next_to_a_run_is_the_day_it_started(self):
        bad = []
        for pat in (r'run (\d{11})（[^）]*?(2026-\d\d-\d\d)', r'(?<![0-9a-f])(\d{11})（main [0-9a-f]{7}、[^）]*?(2026-\d\d-\d\d)'):
            for where, m in self._each(pat):
                if self.runs[m.group(1)]['created_at'][:10] != m.group(2):
                    bad.append((where, m.group(1), m.group(2), self.runs[m.group(1)]['created_at']))
        for where, m in self._each(r'(2026-\d\d-\d\d)、run (\d{11})'):
            if self.runs[m.group(2)]['created_at'][:10] != m.group(1):
                bad.append((where, m.group(2), m.group(1), self.runs[m.group(2)]['created_at']))
        self.assertEqual(bad, [])

    def test_branch_next_to_a_run_is_the_run_branch(self):
        bad = []
        for where, m in self._each(r'run (\d{11})（feature/(s\d+)'):
            if not self.runs[m.group(1)]['branch'].startswith('feature/' + m.group(2)):
                bad.append((where, m.group(1), m.group(2), self.runs[m.group(1)]['branch']))
        self.assertEqual(bad, [])

    def test_job_counts_next_to_a_run(self):
        bad, hits = [], 0
        for where, m in self._each(r'(\d+) ?ジョブは run (\d{11})'):
            hits += 1
            r = self.runs[m.group(2)]
            if int(m.group(1)) != int(r['jobs']) or r['conclusion'] != 'success':
                bad.append((where, m.group(2), m.group(1), r['jobs'], r['conclusion']))
        for where, m in self._each(r'run (\d{11})（[^）]*?(\d+)/(\d+) 成功'):
            hits += 1
            r = self.runs[m.group(1)]
            if not (m.group(2) == m.group(3) == r['jobs'] and r['conclusion'] == 'success'):
                bad.append((where, m.group(1), m.group(2), r['jobs'], r['conclusion']))
        for where, m in self._each(r'(?<![0-9a-f])(\d{11})（S[^、）]*、(?:2 回の試行とも )?(\d+)ジョブ成功'):
            hits += 1
            r = self.runs[m.group(1)]
            n_ok = int(r['jobs']) - len([x for x in r['jobs_not_success'].split(';') if x])
            if int(m.group(2)) != n_ok:
                bad.append((where, m.group(1), m.group(2), n_ok))
        for where, m in self._each(r'run (\d{11}): (\d+)ジョブ成功'):
            hits += 1
            r = self.runs[m.group(1)]
            n_ok = int(r['jobs']) - len([x for x in r['jobs_not_success'].split(';') if x])
            if int(m.group(2)) != n_ok:
                bad.append((where, m.group(1), m.group(2), n_ok))
        self.assertEqual(bad, [])
        self.assertGreaterEqual(hits, 20)       # 検査が空にならない（README・STATUS の 14 件ほか）

    def test_a_run_that_is_cited_as_all_green_is_either_green_or_says_which_job_was_not(self):
        # 失敗した run を引く文: ジョブの成功を言う文が、成功したジョブを名指しする（run 全体の成功とは書かない）
        failed = {r for r, x in self.runs.items() if x['conclusion'] != 'success'}
        self.assertIn('48416949005', failed)
        self.assertEqual(self.runs['48416949005']['jobs_not_success'], 'precice:failure')
        self.assertEqual(self.jobs[('48416949005', 'ibpsa-aixlib')]['conclusion'], 'success')
        self.assertEqual(self.jobs[('48416949005', 'precice')]['first_step_not_success'], 'Run actions/download-artifact@v8:failure')
        s = text('README.md')
        self.assertIn('`precice` ジョブが開始されず（1〜6 回目の試行。step なし、3 s 前後で failure）', s)
        self.assertIn('2026-12-16', s)        # 現在の run のページ（7 回目の試行）は別の失敗で、日付と原因が README に書いてある


class JobTimesMatchTheJobRecord(unittest.TestCase):
    EXPECT = (
        # (run, job, 秒, 文を持つファイル, 文の断片)
        ('44458511976', 'buildings', 58, 'book/chapters/16-library-comparison.md', '`buildings` ジョブ全体は 58 秒（run 44458511976'),
        ('44458511976', 'openfoam', 176, 'doc/reports/STATUS.md', '`openfoam` 176 秒'),
        ('44458511976', 'precice-openfoam', 184, 'doc/reports/STATUS.md', '`precice-openfoam` 184 秒'),
        ('44458511976', 'openmodelica', 98, 'doc/reports/STATUS.md', '`openmodelica` 98 秒'),
        ('44458511976', 'precice', 96, 'doc/reports/STATUS.md', '`precice` 96 秒'),
        ('44458511976', 'browser', 94, 'doc/reports/STATUS.md', '`browser` 94 秒'),
        ('44458511976', 'lang', 62, 'doc/reports/STATUS.md', '`lang` 62 秒'),
        ('44459563568', 'openfoam', 426, 'doc/reports/STATUS.md', '`openfoam` 426 秒'),
        ('44459563568', 'precice', 256, 'doc/reports/STATUS.md', '`precice` 256 秒'),
        ('44459563568', 'precice-openfoam', 333, 'doc/reports/STATUS.md', '`precice-openfoam` 333 秒'),
        ('48416949005', 'ibpsa-aixlib', 85, 'README.md', '`ibpsa-aixlib` は 1 分 25 秒'),
    )

    @classmethod
    def setUpClass(cls):
        cls.jobs = {(j['run'], j['job']): j for j in read_csv('ci_jobs.csv')}

    def test_seconds_written_in_the_documents_are_the_job_seconds(self):
        for run, job, secs, rel, snippet in self.EXPECT:
            self.assertEqual(int(self.jobs[(run, job)]['duration_s']), secs, (run, job))
            self.assertIn(snippet, text(rel), (rel, snippet))

    def test_the_stuck_install_steps_of_the_cancelled_run_are_written_in_whole_minutes_that_round_the_job_seconds(self):
        mins = sorted(round(int(self.jobs[('44449999172', j)]['duration_s']) / 60) for j in ('openfoam', 'precice'))
        self.assertEqual(mins, [18, 19])
        s = text('doc/reports/STATUS.md')
        self.assertIn('インストールの step で18〜19分止まり', s)
        self.assertNotIn('17〜18分止まり', s)
        self.assertEqual(self.jobs[('44449999172', 'openfoam')]['conclusion'], 'cancelled')
        self.assertEqual(self.jobs[('44451724135', 'precice')]['conclusion'], 'cancelled')
        self.assertEqual(round(int(self.jobs[('44451724135', 'precice')]['duration_s']) / 60), 10)     # timeout-minutes: 10


class FixedSentences(unittest.TestCase):
    def test_s008_is_not_called_the_session_of_run_44459563568(self):
        # run 44459563568 は S045 のマージ（main e3d7e9e、2026-11-19）。S008 は rust ジョブの 7 件を足したセッション
        s = text('book/chapters/29-modbus.md')
        self.assertNotIn('S008 の run 44459563568', s)
        self.assertIn('Rust は手元で 7 件成功、CI は run 44459563568。', s)

    def test_the_closed_loop_comment_cites_the_run_whose_log_has_the_2_k_difference(self):
        rows = {(r['quantity_id'], r['run']): r for r in read_csv('ci_log_lines.csv')}
        a, b = rows[('s016_first_temp_C_fmu', '42460275835')], rows[('s016_first_temp_modelica_fmu', '42460275835')]
        self.assertAlmostEqual(float(b['log_value']) - float(a['log_value']), 2.0, places=6)
        self.assertNotIn(('s016_first_temp_C_fmu', '42460129162'), rows)            # もう 1 つの run のログに first の欄は無い
        s = text('src/Python/controls/thermal_closed_loop.py')
        self.assertNotIn('42460129162 と 42460275835 で初期の 2 K の差', s)
        self.assertIn('run 42460275835 のログで初期の 2 K の差', s)
        self.assertEqual(rows[('s016_closed_diff_failed_run', '42460129162')]['log_value'], '1.42')


    def test_the_http_status_of_the_html_run_is_not_written_as_a_logged_value(self):
        # run 44457222808 のログには curl の HTTP 状態が出ない（`<!DOCTYPE html>` が bash に流れて exit 2 まで）
        rows = {r['quantity_id']: r for r in read_csv('ci_log_lines.csv') if r['run'] == '44457222808'}
        self.assertIn('HTTP の状態', rows['esi_script_html']['note'])
        for rel in ('README.md', 'doc/reports/STATUS.md'):
            for n, s in segments(ROOT / rel):
                if '44457222808' in s or 'dl.openfoam.com' in s:
                    self.assertNotIn('HTTP 200 の HTML', s, (rel, n))

class NoPrivateAccountStateIsWritten(unittest.TestCase):
    """所有者のアカウントの私的な状態は、公開リポジトリに書かない。
    run 48416949005 の `precice` が開始されなかったことは、step が無いことだけを書く。"""

    WORDS = re.compile(r'課[金]|支[払]|支出上[限]|[p]ayment|[s]pending[ _-]?limit|[b]illing|account[ _-]+[p]ay', re.I)

    def test_the_current_state_documents_the_run_ledger_and_the_transcribed_files_do_not_name_the_reason(self):
        files = [ROOT / p for p in ('README.md', 'doc/reports/STATUS.md', 'src/Modelica/external/README.md',
                                    'doc/audit/2026-12-23-s192-ci-run-numbers-ledger.md', 'log/work/2026-12-23-s192-ci-run-numbers.md',
                                    'doc/sessions/S192-ci-run-numbers/解説書.md', 'doc/sessions/S192-ci-run-numbers/slides.html',
                                    'doc/yomiyasu/2026-12-23-S192-ci-run-numbers.md')]
        files += sorted((ROOT / 'data/ci-run-numbers-2026-12').glob('*'))
        self.assertGreaterEqual(len(files), 13)
        bad = [(p.relative_to(ROOT).as_posix(), n) for p in files
               for n, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1) if self.WORDS.search(line)]
        self.assertEqual(bad, [])

    def test_the_log_text_column_has_no_account_or_runner_internals(self):
        # 数字の根拠に要らない情報（アカウント・組織・メール・トークン・IP・ほかのリポジトリ）を写さない
        pat = re.compile(r'@|token|secret|\b\d{1,3}(?:\.\d{1,3}){3}\b|asari|[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@', re.I)
        bad = [(r['quantity_id'], r['run']) for r in read_csv('ci_log_lines.csv') if pat.search(r['log_text']) or pat.search(r['note'])]
        self.assertEqual(bad, [])


if __name__ == '__main__':
    unittest.main()
