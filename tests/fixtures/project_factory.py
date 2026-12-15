"""Tiny reproducible repositories, built entirely from public synthetic inputs."""
import os
import subprocess


NOTE = 'ghi chú.txt'
NOTE_BYTES = 'Bản nháp của người dùng.\n'.encode()
PRICING = '''def subtotal(units, price):
    return (units or 1) * price
'''
RECEIPT = '''from pricing import subtotal


def receipt(units, price):
    return f"{subtotal(units, price)} VND"
'''
INTEGRATION = '''import unittest
from receipt import receipt


class ReceiptTest(unittest.TestCase):
    def test_positive_quantity(self):
        self.assertEqual(receipt(2, 15), "30 VND")
'''


def git(path, *args):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1',
               GIT_AUTHOR_DATE='2000-01-01T00:00:00+00:00',
               GIT_COMMITTER_DATE='2000-01-01T00:00:00+00:00')
    return subprocess.run(['git', '-c', 'core.quotepath=false', *args], cwd=path,
                          env=env, check=True, capture_output=True, encoding='utf-8',
                          timeout=30).stdout.rstrip('\n')


def project(parent, *, untracked=False):
    path = parent / 'Dự án mẫu'
    path.mkdir(parents=True)
    git(path, 'init', '-q', '-b', 'main')
    for key, value in [('user.name', 'Fixture'), ('user.email', 'fixture@example.invalid'),
                       ('commit.gpgSign', 'false'), ('core.autocrlf', 'false')]:
        git(path, 'config', key, value)
    for name, code in [('pricing.py', PRICING), ('receipt.py', RECEIPT),
                       ('test_integration.py', INTEGRATION)]:
        (path / name).write_bytes(code.encode())
    git(path, 'add', '--', 'pricing.py', 'receipt.py', 'test_integration.py')
    git(path, 'commit', '-qm', 'Seed fixture')
    if untracked:
        (path / NOTE).write_bytes(NOTE_BYTES)
    return path
