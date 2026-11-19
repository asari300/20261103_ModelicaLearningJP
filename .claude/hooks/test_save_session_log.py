#!/usr/bin/env python3
"""save_session_log.py の伏せ字の規則の試験（S218）。トークンの種類ごとに redact と leftovers を確かめる。"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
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


if __name__ == "__main__":
    unittest.main()
