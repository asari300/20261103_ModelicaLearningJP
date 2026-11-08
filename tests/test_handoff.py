import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/handoff.py'


def run(*args, cwd, check=True):
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True, check=check)


class HandoffTest(unittest.TestCase):
    def test_dirty_tree_reconstructed_and_mutation_detected(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            repo = Path(tmp) / 'source'; repo.mkdir()
            run('git', 'init', '-q', cwd=repo)
            run('git', 'config', 'user.email', 'test@example.invalid', cwd=repo)
            run('git', 'config', 'user.name', 'Test', cwd=repo)
            for name in ('changed', 'deleted'):
                (repo / name).write_text('base\n')
            run('git', 'add', '.', cwd=repo)
            run('git', 'commit', '-qm', 'base', cwd=repo)
            base = run('git', 'rev-parse', 'HEAD', cwd=repo).stdout.strip()
            (repo / 'changed').write_text('staged\n')
            run('git', 'add', 'changed', cwd=repo)
            (repo / 'changed').write_text('final\n')
            (repo / 'deleted').unlink()
            (repo / 'staged-add').write_text('added\n')
            run('git', 'add', 'staged-add', cwd=repo)
            (repo / 'loose').write_text('untracked\n')
            build = run(sys.executable, str(SCRIPT), 'build', '--base', base, cwd=repo, check=False)
            self.assertEqual(build.returncode, 0, build.stderr)
            manifest = json.loads((repo / 'handoff/manifest.json').read_text())
            self.assertEqual(manifest['git_base'], base)
            self.assertEqual({x['path'] for x in manifest['files']}, {'changed', 'staged-add', 'loose'})
            clone = Path(tmp) / 'clone'
            run('git', 'clone', '-q', str(repo), str(clone), cwd=repo)
            run('git', 'apply', str(repo / 'handoff/worktree.patch'), cwd=clone)
            (clone / 'loose').write_bytes((repo / 'loose').read_bytes())
            (clone / 'handoff').mkdir()
            (clone / 'handoff/manifest.json').write_bytes((repo / 'handoff/manifest.json').read_bytes())
            verified = run(sys.executable, str(SCRIPT), 'verify', cwd=clone, check=False)
            self.assertEqual(verified.returncode, 0, verified.stdout + verified.stderr)
            (clone / 'changed').write_text('tampered')
            self.assertNotEqual(run(sys.executable, str(SCRIPT), 'verify', cwd=clone, check=False).returncode, 0)
            (clone / 'changed').write_text('final\n')
            manifest['files'][0]['sha256'] = '0' * 64
            (clone / 'handoff/manifest.json').write_text(json.dumps(manifest))
            self.assertNotEqual(run(sys.executable, str(SCRIPT), 'verify', cwd=clone, check=False).returncode, 0)

    def test_build_and_verify_from_subdirectory_cover_whole_repo(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            repo = Path(tmp) / 'source'; (repo / 'sub').mkdir(parents=True)
            run('git', 'init', '-q', cwd=repo)
            run('git', 'config', 'user.email', 'test@example.invalid', cwd=repo)
            run('git', 'config', 'user.name', 'Test', cwd=repo)
            (repo / 'top.txt').write_text('top\n'); (repo / 'sub/inner.txt').write_text('inner\n')
            run('git', 'add', '.', cwd=repo)
            run('git', 'commit', '-qm', 'base', cwd=repo)
            base = run('git', 'rev-parse', 'HEAD', cwd=repo).stdout.strip()
            build = run(sys.executable, str(SCRIPT), 'build', '--base', base, cwd=repo / 'sub', check=False)
            self.assertEqual(build.returncode, 0, build.stderr)
            self.assertFalse((repo / 'sub/handoff').exists(), 'manifest must not be written under the current folder')
            manifest = json.loads((repo / 'handoff/manifest.json').read_text())
            self.assertEqual({x['path'] for x in manifest['files']}, {'top.txt', 'sub/inner.txt'})
            verified = run(sys.executable, str(SCRIPT), 'verify', cwd=repo / 'sub', check=False)
            self.assertEqual(verified.returncode, 0, verified.stdout + verified.stderr)


if __name__ == '__main__':
    unittest.main()
