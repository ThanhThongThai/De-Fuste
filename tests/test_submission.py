"""Offline checks for the release instructions. No repository writes."""
import hashlib
import os
import re
import subprocess
import sys

import pytest

import verify_submission as check


def test_dataset_identity(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    data = tmp_path / 'data'
    data.mkdir()
    original = b'fixture'
    digest = hashlib.sha256(original).hexdigest()
    (data / 'SHA256SUMS').write_text(digest + '  working_capital.sqlite\n')
    source = tmp_path / 'external.sqlite'
    with pytest.raises(ValueError, match='Thiếu'):
        check.check_data(source)
    source.write_bytes(original)
    assert check.check_data(source) == digest
    source.write_bytes(b'changed')
    with pytest.raises(ValueError, match='Sai dữ liệu'):
        check.check_data(source)
    assert source.read_bytes() == b'changed'


def test_release_uses_full_hash_and_excludes_private_files(monkeypatch):
    sha = 'a' * 40
    responses = {'rev-parse': sha, 'status': '', 'ls-files': '', 'ls-tree': 'app.py\0.env.example\0data/SHA256SUMS'}
    monkeypatch.setattr(check, 'git', lambda command, *args: responses[command])
    check.check_checkout(sha)
    for wrong in [sha[:8], 'b' * 40, 'main']:
        with pytest.raises(ValueError, match='HEAD'):
            check.check_checkout(wrong)
    responses['status'] = ' M app.py'
    with pytest.raises(ValueError, match='thay đổi'):
        check.check_checkout(sha)
    responses['status'] = ''
    for name in ['.env', 'source/.private/state', 'postgres.json', 'data/working_capital.sqlite',
                 'sessions.sqlite3-wal', 'pgdata/info', 'tai-khoan-demo.txt', '.workspace-local',
                 'Source code/tests/practice_t1_cashflow.csv', 'practice_t1_eligibility.CSV',
                 'practice_set/README.md', 'H4B S1_Round 2_Topic 1_dataset.zip',
                 'ai-working-capital-financing/README.md', 'source/data/customers.csv',
                 'data/manifest.json']:
        responses['ls-tree'] = 'app.py\0' + name
        with pytest.raises(ValueError, match='tệp riêng'):
            check.check_checkout(sha)


def test_keep_public_examples_and_test_code():
    for name in ['.env.example', 'static/sao-ke-mau.csv', 'tests/test_practice.py',
                 'data/README.md', 'data/SHA256SUMS']:
        assert not check.private_file(name)


@pytest.mark.parametrize('guide', ['README.md', 'README.vi.md', 'PROMPT.md', 'PROMPT.vi.md'])
def test_local_guide_links_resolve(guide):
    """The English and Vietnamese guides must still point at real source files."""
    text = (check.ROOT / guide).read_text(encoding='utf-8')
    paths = re.findall(r'\]\(([^)\s#]+)(?:#[^)]*)?\)', text)
    local = [path for path in paths if '://' not in path and not path.startswith('mailto:')]
    assert any(path.endswith('.py') for path in local)
    assert not [path for path in local if not (check.ROOT / path).exists()]


def test_required_release_files_exist(monkeypatch):
    """Match the same tracked paths that the release preflight asks Git to check."""
    sha = 'b' * 40
    required = []

    def checkout(command, *args):
        if command == 'ls-files':
            required.extend(path for path in args if not path.startswith('--'))
        return sha if command == 'rev-parse' else ''

    monkeypatch.setattr(check, 'git', checkout)
    check.check_checkout(sha)
    assert 'scripts/reproduce.py' in required
    assert not [path for path in required if not (check.ROOT / path).is_file()]


def test_missing_data_fails_before_bootstrap(tmp_path):
    script = tmp_path / 'setup_local.py'
    script.write_bytes((check.ROOT / script.name).read_bytes())
    env = dict(os.environ, VK_DATA=str(tmp_path / 'missing.sqlite'), PYTHONIOENCODING='utf-8')
    # Never install dependencies, even if a future regression reaches bootstrap.
    (tmp_path / 'venv.py').write_text('def create(*a, **kw): raise AssertionError("unexpected setup")')
    result = subprocess.run([sys.executable, '-B', str(script)], cwd=tmp_path, env=env,
                            capture_output=True, encoding='utf-8', timeout=15)
    assert result.returncode != 0 and 'VK_DATA' in result.stderr
    assert not (tmp_path / '.venv').exists()
