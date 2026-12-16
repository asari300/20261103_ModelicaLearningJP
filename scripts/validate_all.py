#!/usr/bin/env python3
"""Run core tests and optionally requested FMI and browser integrations."""
import argparse
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def run_suite(name, suite):
    count = suite.countTestCases()
    print(f'\n{name}: {count} tests', flush=True)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    passed = result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped) - len(result.expectedFailures)
    print(f'{name}: PASS={passed} FAIL={len(result.failures) + len(result.errors)} SKIP={len(result.skipped)} EXPECTED_FAIL={len(result.expectedFailures)}', flush=True)
    return bool(count and result.wasSuccessful() and not result.skipped and not result.expectedFailures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fmi', action='store_true', help='require FMPy, REFERENCE_FMU and cached Feedthrough FMU')
    parser.add_argument('--ssp', action='store_true', help='require cached SSP reference FMU (XSD checked separately)')
    parser.add_argument('--protocols', action='store_true', help='require .venv-protocols (BACpypes3, XKNX) for UDP loopback')
    parser.add_argument('--browser', action='store_true', help='require Playwright and Chromium')
    parser.add_argument('--site', action='store_true', help='require site/dist (mise run site:build) for the Astro site checks')
    parser.add_argument('--lang', action='store_true', help='require the mise tools for src/{Julia,Zig,Go,Elixir,Gleam}')
    parser.add_argument('--no-core', action='store_true', help='skip the core group and run only the requested optional groups (CI jobs other than core; core runs in the core job, S148)')
    args = parser.parse_args()
    if args.no_core and not (args.fmi or args.ssp or args.protocols or args.browser or args.site or args.lang):
        parser.error('--no-core needs at least one of --fmi --ssp --protocols --lang --site --browser (otherwise nothing runs)')
    directory = Path(os.environ.get('TESTS_DIR', ROOT / 'tests')).resolve()
    try:
        groups = json.loads((directory / 'validation_groups.json').read_text())
        if isinstance(groups, dict):
            groups.setdefault('lang', [])  # optional group (S007)
            groups.setdefault('site', [])  # optional group (S120)
        if not isinstance(groups, dict) or set(groups) != {'core', 'fmi', 'ssp', 'protocols', 'lang', 'site'} or any(not isinstance(v, list) or any(not isinstance(n, str) for n in v) for v in groups.values()):
            raise ValueError('expected core, fmi, ssp, protocols and optional lang and site lists')
        names = [name for group in groups.values() for name in group]
        actual = {p.name for p in directory.glob('test_*.py')}
        if len(names) != len(set(names)):
            raise ValueError('duplicate test classification')
        if set(names) != actual:
            raise ValueError(f'unclassified: {sorted(actual - set(names))}; missing: {sorted(set(names) - actual)}')
    except (OSError, ValueError) as exc:
        print(f'Invalid test classification: {exc}', file=sys.stderr)
        return 1
    loader = unittest.TestLoader()
    def suite(group):
        return unittest.TestSuite(loader.discover(str(directory), pattern=name) for name in groups[group])
    if args.no_core:
        ok = True
        print('CORE: NOT RUN (--no-core; the core job runs it)')
    else:
        ok = run_suite('CORE', suite('core'))
    if args.fmi:
        ok = run_suite('FMI', suite('fmi')) and ok
    else:
        print('FMI: NOT RUN (optional; use --fmi)')
    if args.ssp:
        ok = run_suite('SSP', suite('ssp')) and ok
    else:
        print('SSP: NOT RUN (optional; use --ssp)')
    if args.protocols:
        ok = run_suite('PROTOCOLS', suite('protocols')) and ok
    else:
        print('PROTOCOLS: NOT RUN (optional; use --protocols)')
    if args.lang:
        ok = run_suite('LANG', suite('lang')) and ok
    else:
        print('LANG: NOT RUN (optional; use --lang)')
    if args.site:
        ok = run_suite('SITE', suite('site')) and ok
    else:
        print('SITE: NOT RUN (optional; use --site after mise run site:build)')
    if args.browser:
        ok = run_suite('BROWSER', loader.discover(str(directory), pattern='browser_ui.py')) and ok
    else:
        print('BROWSER: NOT RUN (optional; use --browser)')
    print('Other external engines (OMC/OpenFOAM): NOT RUN by this script')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
