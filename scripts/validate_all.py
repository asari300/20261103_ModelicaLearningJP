#!/usr/bin/env python3
"""Run core tests and optionally requested FMI and browser integrations."""
import argparse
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
    parser.add_argument('--fmi', action='store_true', help='require REFERENCE_FMU and FMPy')
    parser.add_argument('--browser', action='store_true', help='require Playwright and Chromium')
    args = parser.parse_args()
    directory = Path(os.environ.get('TESTS_DIR', ROOT / 'tests')).resolve()
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for path in sorted(directory.glob('test_*.py')):
        if path.name != 'test_integration_fmu_runner.py':
            suite.addTests(loader.discover(str(directory), pattern=path.name))
    ok = run_suite('CORE', suite)
    if args.fmi:
        ok = run_suite('FMI', loader.discover(str(directory), pattern='test_integration_fmu_runner.py')) and ok
    else:
        print('FMI: NOT RUN (optional; use --fmi)')
    if args.browser:
        ok = run_suite('BROWSER', loader.discover(str(directory), pattern='browser_ui.py')) and ok
    else:
        print('BROWSER: NOT RUN (optional; use --browser)')
    print('Other external engines (OMC/OpenFOAM): NOT RUN by this script')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
