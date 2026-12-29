#!/usr/bin/env python3
"""S281: append the rows of one CI run to data/ci-run-numbers-2026-12/ci_runs.csv and ci_jobs.csv, from `gh run view <run> --json databaseId,createdAt,attempt,event,headBranch,headSha,conclusion,jobs`
(saved to a file).  Usage: add_ci_rows.py <json file>.  Rows go in the order of the run number (the run must be newer than the last row of ci_runs.csv)."""
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

D = Path(__file__).resolve().parents[1] / 'ci-run-numbers-2026-12'


def secs(a, b):
    f = '%Y-%m-%dT%H:%M:%SZ'
    return int((datetime.strptime(b, f) - datetime.strptime(a, f)).total_seconds())


def main():
    r = json.load(open(sys.argv[1], encoding='utf-8'))
    run = r['databaseId']
    jobs = sorted(r['jobs'], key=lambda j: j['name'])
    bad = [j['name'] for j in jobs if j['conclusion'] != 'success']
    runs = list(csv.reader(open(D / 'ci_runs.csv', encoding='utf-8')))
    assert int(runs[-1][0]) < run, 'the run is not newer than the last row'
    with open(D / 'ci_runs.csv', 'a', encoding='utf-8', newline='') as f:
        csv.writer(f, lineterminator='\n').writerow([run, r['createdAt'], r['attempt'], r['event'], r['headBranch'], r['headSha'][:7], r['conclusion'], len(jobs), ' '.join(bad)])
    with open(D / 'ci_jobs.csv', 'a', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        for j in jobs:
            first = next((s['name'] for s in j['steps'] if s['conclusion'] not in ('success', 'skipped')), '')
            w.writerow([run, j['name'], j['databaseId'], j['conclusion'], j['startedAt'], secs(j['startedAt'], j['completedAt']), first])


if __name__ == '__main__':
    main()
