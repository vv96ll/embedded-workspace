import importlib.util
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

BASE = Path(__file__).resolve().parents[1]
SCRIPT = BASE / 'embedded-workspace/scripts/update_skill.py'
SPEC = importlib.util.spec_from_file_location('update_skill', SCRIPT)
mod = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = mod
SPEC.loader.exec_module(mod)


class UpdateSkillTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()

    def _make_skill_tree(self, root: Path, *, extra: dict[str, bytes] | None = None) -> Path:
        files = {
            'SKILL.md': b'---\nname: embedded-workspace\n---\n# New\n',
            'scripts/init_workspace.py': b'print("init")\n',
            'scripts/update_skill.py': SCRIPT.read_bytes(),
            'assets/AGENTS.md': b'# AGENTS\n',
            'references/layout.md': b'# Layout\n',
        }
        if extra:
            files.update(extra)
        for rel, content in files.items():
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        return root

    def _run_git(self, cwd: Path, *args: str) -> str:
        result = subprocess.run(
            ['git', *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            self.fail(f'git {" ".join(args)} failed: {result.stderr or result.stdout}')
        return result.stdout.strip()

    def test_sync_from_local_source_outer_and_inner_and_idempotence(self):
        repo_src = self.base / 'upstream-repo'
        self._make_skill_tree(repo_src / 'embedded-workspace')
        # Add ignored artifacts that must not be synced
        (repo_src / 'embedded-workspace/scripts/__pycache__').mkdir(parents=True)
        (repo_src / 'embedded-workspace/scripts/__pycache__/x.pyc').write_bytes(b'pyc')
        (repo_src / 'embedded-workspace/.DS_Store').write_bytes(b'ds')

        target = self.base / 'installed' / 'embedded-workspace'
        self._make_skill_tree(target)
        (target / 'SKILL.md').write_bytes(b'old skill\n')
        (target / 'references/layout.md').unlink()

        plan = mod.update_skill(target, source=repo_src)
        self.assertEqual(plan.added, ['references/layout.md'])
        self.assertEqual(plan.updated, ['SKILL.md'])
        self.assertEqual(plan.pruned, [])
        self.assertFalse((target / 'scripts/__pycache__').exists())
        self.assertFalse((target / '.DS_Store').exists())
        self.assertEqual((target / 'SKILL.md').read_bytes(), b'---\nname: embedded-workspace\n---\n# New\n')

        # Direct inner skill directory source + idempotence
        plan2 = mod.update_skill(target, source=repo_src / 'embedded-workspace')
        self.assertEqual(plan2.added, [])
        self.assertEqual(plan2.updated, [])
        self.assertEqual(plan2.extra, [])

    def test_dry_run_and_prune_behavior(self):
        src = self.base / 'src-skill'
        self._make_skill_tree(src)

        target = self.base / 'dst-skill'
        self._make_skill_tree(
            target,
            extra={'scripts/workspace_ops.py': b'old\n', 'old_dir/obsolete.md': b'old\n'},
        )
        (target / 'SKILL.md').write_bytes(b'old\n')

        dry = mod.update_skill(target, source=src, dry_run=True)
        self.assertEqual(dry.updated, ['SKILL.md'])
        self.assertEqual(dry.extra, ['old_dir/obsolete.md', 'scripts/workspace_ops.py'])
        self.assertEqual(dry.pruned, [])
        self.assertEqual((target / 'SKILL.md').read_bytes(), b'old\n')

        kept_apply = mod.update_skill(target, source=src, dry_run=False, prune=False)
        self.assertEqual(kept_apply.updated, ['SKILL.md'])
        self.assertEqual(kept_apply.pruned, [])
        self.assertTrue((target / 'scripts/workspace_ops.py').is_file())
        self.assertTrue((target / 'old_dir/obsolete.md').is_file())

        prune_dry = mod.update_skill(target, source=src, dry_run=True, prune=True)
        self.assertEqual(prune_dry.pruned, ['old_dir/obsolete.md', 'scripts/workspace_ops.py'])
        self.assertTrue((target / 'old_dir/obsolete.md').is_file())

        prune_apply = mod.update_skill(target, source=src, dry_run=False, prune=True)
        self.assertEqual(prune_apply.pruned, ['old_dir/obsolete.md', 'scripts/workspace_ops.py'])
        self.assertFalse((target / 'scripts/workspace_ops.py').exists())
        self.assertFalse((target / 'old_dir').exists())
        self.assertTrue(target.is_dir())

    def test_safety_guards_reject_invalid_targets_sources_links_and_args(self):
        src = self.base / 'src'
        self._make_skill_tree(src)

        non_skill = self.base / 'not-a-skill'
        non_skill.mkdir()
        (non_skill / 'random.txt').write_text('hi\n', encoding='utf-8')
        with self.assertRaises(ValueError):
            mod.update_skill(non_skill, source=src)

        target = self.base / 'dst'
        self._make_skill_tree(target)

        bad_src = self.base / 'bad-src'
        bad_src.mkdir()
        (bad_src / 'SKILL.md').write_text('incomplete\n', encoding='utf-8')
        with self.assertRaises(ValueError):
            mod.update_skill(target, source=bad_src)

        with self.assertRaises(ValueError):
            mod.update_skill(target, source=target)

        nested_target = target / 'nested'
        self._make_skill_tree(nested_target)
        with self.assertRaises(ValueError):
            mod.update_skill(nested_target, source=target)

        with self.assertRaises(ValueError):
            mod.update_skill(target, timeout=0)
        with self.assertRaises(ValueError):
            mod.update_skill(target, repo='-upload-pack=evil')
        with self.assertRaises(ValueError):
            mod.update_skill(target, ref='--orphan')

        with self.assertRaises(ValueError):
            mod.update_skill(target, source=src, ref='main')
        err = io.StringIO()
        with mock.patch.object(sys, 'stderr', err):
            rc = mod.main(['--target', str(target), '--source', str(src), '--ref', 'main'])
        self.assertEqual(rc, 1)
        self.assertIn('--ref cannot be combined with --source', err.getvalue())

        with mock.patch.object(mod, '_is_link', side_effect=lambda p: p == target):
            with self.assertRaises(ValueError):
                mod.update_skill(target, source=src)

        if os.name == 'nt':
            junc = self.base / 'junc-target'
            res = subprocess.run(
                ['cmd', '/c', 'mklink', '/J', str(junc), str(target)],
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode == 0:
                self.addCleanup(lambda: os.rmdir(junc) if os.path.lexists(junc) else None)
                with self.assertRaises(ValueError):
                    mod.update_skill(junc, source=src)

    def test_refuses_dirty_git_repo_target_scoped_and_allows_dry_run(self):
        if shutil.which('git') is None:
            self.skipTest('git unavailable')

        src = self.base / 'src'
        self._make_skill_tree(src)
        (src / 'assets/AGENTS.md').write_bytes(b'# Updated AGENTS\n')

        git_repo = self.base / 'git-installed'
        skill_dir = git_repo / '.claude/skills/embedded-workspace'
        self._make_skill_tree(skill_dir)
        (git_repo / 'firmware').mkdir(parents=True)
        (git_repo / 'firmware/main.c').write_text('int main(void) { return 0; }\n', encoding='utf-8')
        self._run_git(git_repo, 'init', '-b', 'main')
        self._run_git(git_repo, 'config', 'user.email', 'test@example.com')
        self._run_git(git_repo, 'config', 'user.name', 'Test User')
        self._run_git(git_repo, 'add', '.')
        self._run_git(git_repo, 'commit', '-m', 'Initial')

        # Unrelated dirty/untracked files outside target skill directory do not block updating
        (git_repo / 'firmware/main.c').write_text('int main(void) { return 1; }\n', encoding='utf-8')
        (git_repo / 'firmware/untracked.c').write_text('// wip\n', encoding='utf-8')
        plan_unrelated = mod.update_skill(skill_dir, source=src)
        self.assertFalse(plan_unrelated.dirty_git)
        self.assertEqual(plan_unrelated.updated, ['assets/AGENTS.md'])
        self._run_git(git_repo, 'add', '.claude/skills/embedded-workspace')
        self._run_git(git_repo, 'commit', '-m', 'Sync skill')

        # Dirty tracked file inside skill_dir: dry_run previews and warns; apply refuses
        (skill_dir / 'SKILL.md').write_text('local edit\n', encoding='utf-8')
        dry_plan = mod.update_skill(skill_dir, source=src, dry_run=True)
        self.assertTrue(dry_plan.dirty_git)
        self.assertEqual(dry_plan.updated, ['SKILL.md'])
        self.assertEqual((skill_dir / 'SKILL.md').read_text(encoding='utf-8'), 'local edit\n')

        out = io.StringIO()
        with mock.patch.object(sys, 'stdout', out):
            rc = mod.main(['--target', str(skill_dir), '--source', str(src), '--dry-run'])
        self.assertEqual(rc, 0)
        self.assertIn('warning: target has uncommitted Git changes', out.getvalue())

        with self.assertRaises(ValueError):
            mod.update_skill(skill_dir, source=src, dry_run=False)

    def test_dirty_git_check_fails_closed_on_timeout_and_skips_when_git_missing(self):
        src = self.base / 'src'
        self._make_skill_tree(src)
        target = self.base / 'dst'
        self._make_skill_tree(target)

        with mock.patch.object(
            subprocess,
            'run',
            side_effect=FileNotFoundError('git not found'),
        ):
            plan = mod.update_skill(target, source=src)
            self.assertFalse(plan.dirty_git)

        with mock.patch.object(
            subprocess,
            'run',
            side_effect=subprocess.TimeoutExpired(cmd=['git'], timeout=5),
        ):
            with self.assertRaises(ValueError):
                mod.update_skill(target, source=src)

    def test_git_fetch_update_branch_tag_full_and_short_sha(self):
        if shutil.which('git') is None:
            self.skipTest('git unavailable')

        upstream = self.base / 'upstream'
        self._make_skill_tree(upstream / 'embedded-workspace')
        (upstream / 'embedded-workspace/assets/AGENTS.md').write_bytes(b'# AGENTS v1\n')
        self._run_git(upstream, 'init', '-b', 'main')
        self._run_git(upstream, 'config', 'user.email', 'test@example.com')
        self._run_git(upstream, 'config', 'user.name', 'Test User')
        self._run_git(upstream, 'add', '.')
        self._run_git(upstream, 'commit', '-m', 'Release v1')
        sha_v1 = self._run_git(upstream, 'rev-parse', 'HEAD')
        short_v1 = self._run_git(upstream, 'rev-parse', '--short', 'HEAD')
        self._run_git(upstream, 'tag', 'v1.0.0')

        (upstream / 'embedded-workspace/assets/AGENTS.md').write_bytes(b'# AGENTS v2\n')
        self._run_git(upstream, 'add', '.')
        self._run_git(upstream, 'commit', '-m', 'Release v2')
        short_v2 = self._run_git(upstream, 'rev-parse', '--short', 'HEAD')

        target = self.base / 'target'
        self._make_skill_tree(target)
        (target / 'assets/AGENTS.md').write_bytes(b'old agents\n')

        repo_uri = upstream.as_uri()

        plan_main = mod.update_skill(target, repo=repo_uri, ref='main', timeout=30)
        self.assertEqual(plan_main.source_commit, short_v2)
        self.assertEqual((target / 'assets/AGENTS.md').read_bytes(), b'# AGENTS v2\n')

        plan_tag = mod.update_skill(target, repo=repo_uri, ref='v1.0.0', timeout=30)
        self.assertEqual(plan_tag.source_commit, short_v1)
        self.assertEqual((target / 'assets/AGENTS.md').read_bytes(), b'# AGENTS v1\n')

        mod.update_skill(target, repo=str(upstream), ref='main', timeout=30)
        plan_full_sha = mod.update_skill(target, repo=repo_uri, ref=sha_v1, timeout=30)
        self.assertEqual(plan_full_sha.source_commit, short_v1)
        self.assertEqual((target / 'assets/AGENTS.md').read_bytes(), b'# AGENTS v1\n')

        mod.update_skill(target, repo=repo_uri, ref='main', timeout=30)
        plan_short_sha = mod.update_skill(target, repo=repo_uri, ref=short_v1, timeout=30)
        self.assertEqual(plan_short_sha.source_commit, short_v1)
        self.assertEqual((target / 'assets/AGENTS.md').read_bytes(), b'# AGENTS v1\n')

    def test_checkout_remote_ref_40_char_fallback_partial_error_and_shared_deadline(self):
        full_sha = 'a' * 40
        clone_dir = self.base / 'clone-test'

        # 1. Partial clone failure surfaces partial stderr instead of earlier fetch stderr
        calls = [
            subprocess.CompletedProcess(['git'], 0, '', ''),  # init
            subprocess.CompletedProcess(['git'], 1, '', 'fetch unadvertised sha refused'),
            subprocess.CompletedProcess(['git'], 128, '', 'partial clone filter unsupported'),
        ]
        with mock.patch.object(mod, '_run_git', side_effect=calls):
            with self.assertRaisesRegex(ValueError, 'partial clone filter unsupported'):
                mod._checkout_remote_ref('https://example.com/repo.git', full_sha, clone_dir, timeout=30)

        # 2. Shared deadline rejects expired budget across steps
        with mock.patch('time.monotonic', side_effect=[100.0, 101.0, 111.0]):
            with mock.patch.object(
                mod,
                '_run_git',
                return_value=subprocess.CompletedProcess(['git'], 0, '', ''),
            ):
                with self.assertRaisesRegex(ValueError, 'timed out'):
                    mod._checkout_remote_ref('https://example.com/repo.git', 'main', clone_dir, timeout=10)

    def test_cli_self_update_and_cp1252(self):
        target = self.base / '\u6280\u80fd \u7a7a\u95f4'
        shutil.copytree(BASE / 'embedded-workspace', target)
        (target / 'SKILL.md').write_text('outdated\n', encoding='utf-8')
        (target / 'legacy.txt').write_text('keep\n', encoding='utf-8')

        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'cp1252'
        self_script = target / 'scripts/update_skill.py'

        res = subprocess.run(
            [sys.executable, '-B', str(self_script), '--source', str(BASE)],
            capture_output=True,
            env=env,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr.decode('cp1252', errors='replace'))
        self.assertNotIn(b'UnicodeEncodeError', res.stderr)
        self.assertIn(b'~ SKILL.md', res.stdout)
        self.assertIn(b'! extra (kept): legacy.txt', res.stdout)
        self.assertEqual(
            (target / 'SKILL.md').read_bytes(),
            (BASE / 'embedded-workspace/SKILL.md').read_bytes(),
        )

        res2 = subprocess.run(
            [sys.executable, '-B', str(self_script), '--source', str(BASE)],
            capture_output=True,
            env=env,
            check=False,
        )
        self.assertEqual(res2.returncode, 0, res2.stderr.decode('cp1252', errors='replace'))
        self.assertIn(b'Already up to date.', res2.stdout)


if __name__ == '__main__':
    unittest.main()
