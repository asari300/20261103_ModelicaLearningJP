"""scripts/fetch_reference_fmu.py の download の再試行（2026-11-08、CI で github.com の 504 が続いた）。通信はしない。"""
import importlib.util
import io
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('fetch_reference_fmu', ROOT / 'scripts/fetch_reference_fmu.py')
fetch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fetch)


class Body(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


class BrokenBody(Body):
    """接続はできたが、読み取りの途中で失敗する応答（2026-11-08 の CI の run 42472901473: response.read() で TimeoutError）。"""
    def __init__(self, error):
        super().__init__(b'partial')
        self.error = error

    def read(self, *args):
        raise self.error


class DownloadRetry(unittest.TestCase):
    def run_with(self, responses):
        calls = []

        def urlopen(url, timeout):
            calls.append(url)
            item = responses[len(calls) - 1]
            if isinstance(item, BrokenBody):
                return item
            if isinstance(item, Exception):
                raise item
            return Body(item)

        with mock.patch.object(fetch.urllib.request, 'urlopen', urlopen), mock.patch.object(fetch.time, 'sleep', lambda s: None):
            return fetch.download('https://example.invalid/x'), calls

    def test_server_errors_are_retried(self):
        gateway = urllib.error.HTTPError('u', 504, 'Gateway Time-out', {}, None)
        data, calls = self.run_with([gateway, urllib.error.URLError('reset'), b'ok'])
        self.assertEqual((data, len(calls)), (b'ok', 3))

    def test_a_timeout_while_reading_the_body_is_retried(self):
        data, calls = self.run_with([BrokenBody(TimeoutError('The read operation timed out')), b'ok'])
        self.assertEqual((data, len(calls)), (b'ok', 2))

    def test_connection_errors_while_reading_are_retried(self):
        broken = [BrokenBody(ConnectionResetError('reset')), BrokenBody(ConnectionAbortedError('aborted')), BrokenBody(TimeoutError('t'))]
        data, calls = self.run_with(broken + [b'ok'])
        self.assertEqual((data, len(calls)), (b'ok', 4))

    def test_gives_up_when_the_read_keeps_timing_out(self):
        with self.assertRaises(TimeoutError):
            self.run_with([BrokenBody(TimeoutError('t')) for _ in range(5)])

    def test_client_errors_are_not_retried(self):
        with self.assertRaises(urllib.error.HTTPError):
            self.run_with([urllib.error.HTTPError('u', 404, 'Not Found', {}, None), b'never'])

    def test_gives_up_after_the_last_attempt(self):
        gateway = urllib.error.HTTPError('u', 504, 'Gateway Time-out', {}, None)
        with self.assertRaises(urllib.error.HTTPError):
            self.run_with([gateway] * 5)


if __name__ == '__main__':
    unittest.main()
