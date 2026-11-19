#!/usr/bin/env python3
"""save_session_log.py の伏せ字の規則の試験（S218）。トークンの種類ごとに redact と leftovers を確かめる。"""

import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import save_session_log  # noqa: E402
from save_session_log import leftovers, redact  # noqa: E402

# 本物ではない並び（種類ごとの接頭辞と長さだけ合わせる）
TOKENS = [f"{p}_{'a1B2' * 9}" for p in ("ghp", "gho", "ghu", "ghs", "ghr")]


class Redact(unittest.TestCase):
    def test_github_tokens_of_every_kind(self):
        for t in TOKENS:
            text = f"token is {t} ok"
            self.assertNotIn(t, redact(text), t)
            self.assertTrue(leftovers(text), t)           # 伏せていない文は --check が拾う
            self.assertFalse(leftovers(redact(text)), t)

    # 秘密の値は作り物。形（名前・区切り・長さ）だけ本物に似せる（S032）
    SECRETS = [
        ("export GH_TOKEN=abcdefgh12345678", "abcdefgh12345678"),
        ("OPENAI_API_KEY=abcdefgh12345678", "abcdefgh12345678"),
        ("AWS_SECRET_ACCESS_KEY: abcdefgh12345678", "abcdefgh12345678"),
        ('{"password": "hunter2hunter2"}', "hunter2hunter2"),
        ('{"client_secret":"abcdefgh12345678"}', "abcdefgh12345678"),
        ("DB_PASSWORD='abcdefgh12345678'", "abcdefgh12345678"),
        ("api_key = abcdefgh12345678", "abcdefgh12345678"),
        ('curl -H "Authorization: Bearer abcdefghijklmnop1234"', "abcdefghijklmnop1234"),
        ("authorization: bearer abcdefghijklmnop1234.x-y_z", "abcdefghijklmnop1234"),
        ("-----BEGIN OPENSSH PRIVATE KEY-----\nZmFrZWtleWJvZHk=\n-----END OPENSSH PRIVATE KEY-----", "ZmFrZWtleWJvZHk="),
        ("-----BEGIN PRIVATE KEY-----", "BEGIN PRIVATE KEY"),
    ]

    def test_common_secret_shapes(self):
        for text, secret in self.SECRETS:
            self.assertNotIn(secret, redact(text), text)
            self.assertTrue(leftovers(text), text)
            self.assertFalse(leftovers(redact(text)), text)

    # 引用符の中に空白がある値は、閉じる引用符まで伏せる（S040 の指摘 4）
    QUOTED = [
        ('password = "p@ss w0rd long"', "w0rd"),
        ('TOKEN="abc def ghijklmnop"', "ghijklmnop"),
        ("api_key: 'abcdefgh ijklmnop'", "ijklmnop"),
        ("password = \"it's a secret!\"", "secret"),
        ('{"token": "abcdefgh ijklmnop", "x": 1}', "ijklmnop"),
    ]

    def test_quoted_values_with_spaces(self):
        for text, secret in self.QUOTED:
            self.assertNotIn(secret, redact(text), text)
            self.assertTrue(leftovers(text), text)
            self.assertFalse(leftovers(redact(text)), text)
        self.assertEqual(redact('{"token": "abc", "other": "xxxxxxxxxxxx"}'), '{"token": "abc", "other": "xxxxxxxxxxxx"}')

    # 長い英数字の連なりで、メールの規則が 2 乗の時間にならない（S040 の指摘 3。20,000 字で 0.49 秒だった）
    def test_long_run_without_at_sign_is_fast(self):
        for text in ("a" * 20000, "a.b-" * 5000):
            t = time.perf_counter()
            redact(text)
            self.assertLess(time.perf_counter() - t, 0.1, text[:4])

    def test_emails_are_still_redacted(self):
        for text in ("x foo.bar+tag@example.co.jp y", "*a%b@sub.example.com", "a@b.cc"):
            self.assertIn("<email>", redact(text), text)
            self.assertNotIn("@", redact(text), text)
        self.assertEqual(redact("a" * 30 + "@example.com"), "<email>")

    def test_ordinary_text_is_kept(self):
        for text in (
            "sorted(xs, key=lambda x: x[0])",
            "key: mise-v1-linux-x64-abcdef0123456789",
            "token = t[0]",
            "Token: <redacted>",
            "commit 2826227a1b2c3d4e5f60718293a4b5c6d7e8f901",
            "tokenizer.max_token_count = 1024",
        ):
            self.assertEqual(redact(text), text)
            self.assertFalse(leftovers(text), text)


# 機械の名前と利用者固有の語（S038）。値はすべて作り物。実際の名前は試験に書かない。
def host_env(hostname="fakebox-01.example.lan", distro="FakeDistro-22", pc="FAKEPC"):
    env = {k: v for k, v in (("WSL_DISTRO_NAME", distro), ("COMPUTERNAME", pc)) if v}
    return (mock.patch("socket.gethostname", return_value=hostname),
            mock.patch.dict(os.environ, env, clear=False))


class HostNames(unittest.TestCase):
    def run_with(self, fn, **kw):
        a, b = host_env(**kw)
        with a, b:
            fn()

    def test_machine_names_become_host(self):
        def body():
            for name in ("fakebox-01.example.lan", "fakebox-01", "FakeDistro-22", "FAKEPC"):
                text = f"ssh {name} and grep -r {name} /tmp"
                self.assertNotIn(name, redact(text), name)
                self.assertIn("<host>", redact(text), name)
                self.assertTrue(leftovers(text), name)
                self.assertFalse(leftovers(redact(text)), name)
        self.run_with(body)

    def test_generic_names_are_kept(self):
        text = "github.com localhost ubuntu Ubuntu debian host"
        def body():
            self.assertEqual(redact(text), text)
            self.assertFalse(leftovers(text))
        self.run_with(body, hostname="localhost.localdomain", distro="Ubuntu", pc="")
        self.run_with(body, hostname="ubuntu", distro="Debian", pc="")

    def test_wsl_unc_path_with_unknown_name(self):
        real = r"\\wsl.localhost\Mystery-9\home\x"            # 実際のパス（先頭は 2 つのバックスラッシュ）
        dollar = r"\\wsl$\Mystery-9\home\x"
        shapes = [real, dollar, "//wsl.localhost/Mystery-9/home/x",
                  json.dumps(real)[1:-1], json.dumps(json.dumps(real))[1:-1],     # JSON の中は 4 つ、2 重に入れ子で 8 つ
                  json.dumps(dollar)[1:-1], f"ls {real}\\tmp && grep -r {real}"]
        for text in shapes:
            self.assertNotIn("Mystery-9", redact(text), text)
            self.assertTrue(leftovers(text), text)
            self.assertFalse(leftovers(redact(text)), text)
        self.assertIn("wsl.localhost", redact(shapes[0]))        # 名前だけを消す


class ExtraWords(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, self.tmp, True)

    def write(self, base, body):
        f = base / "log" / "local" / "redact-extra.txt"
        f.parent.mkdir(parents=True)
        f.write_text(body, encoding="utf-8")

    def test_words_are_literal_and_comments_are_ignored(self):
        self.write(self.tmp, "# memo\n\nzq9x-frag\na.b+c\nab\n")
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.tmp)}):
            text = "grep -E 'zq9x-frag|a.b+c' aXb+c ab"
            self.assertEqual(redact(text), "grep -E '<redacted>|<redacted>' aXb+c ab")
            self.assertEqual(sorted(leftovers(text)), ["a.b+c", "zq9x-frag"])
            self.assertFalse(leftovers(redact(text)))

    def test_worktree_reads_main_file(self):
        self.write(self.tmp, "zq9x-frag\n")
        wt = self.tmp / ".git-worktree" / "s999-x"
        wt.mkdir(parents=True)
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        with mock.patch.object(save_session_log, "ROOT", wt), mock.patch.dict(os.environ, env, clear=True):
            self.assertEqual(redact("a zq9x-frag b"), "a <redacted> b")
            self.assertEqual(leftovers("a zq9x-frag b"), ["zq9x-frag"])

    def test_no_file_changes_nothing(self):
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.tmp)}):
            self.assertEqual(redact("zq9x-frag"), "zq9x-frag")


if __name__ == "__main__":
    unittest.main()
