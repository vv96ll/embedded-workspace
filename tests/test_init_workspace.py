import importlib.util
import io
import os
from pathlib import Path
import string
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

BASE = Path(__file__).resolve().parents[1]
SCRIPT = BASE / 'embedded-workspace/scripts/init_workspace.py'
SPEC = importlib.util.spec_from_file_location('init_workspace', SCRIPT)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class InitWorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / '\u8d44\u6599 space'

    def _create_windows_junction(self, link_path: Path, target_path: Path) -> None:
        result = subprocess.run(
            ['cmd', '/c', 'mklink', '/J', str(link_path), str(target_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            self.skipTest(f'mklink /J unavailable: {result.stderr or result.stdout}')
        self.addCleanup(lambda: os.rmdir(link_path) if os.path.lexists(link_path) else None)

    def test_init_creates_core_layout_and_templates(self):
        created = mod.init_workspace(self.root)
        self.assertEqual(
            created,
            [
                'requirements/',
                'hardware/',
                'firmware/',
                'software/',
                'docs/',
                'AGENTS.md',
                'firmware/AGENTS.md',
                'README.md',
                '.gitignore',
                '.gitattributes',
            ],
        )
        for name in mod.CORE_DIRS:
            self.assertTrue((self.root / name).is_dir())

        assets = BASE / 'embedded-workspace/assets'
        for tpl, dst in (
            ('AGENTS.md', 'AGENTS.md'),
            ('firmware-AGENTS.md', 'firmware/AGENTS.md'),
            ('workspace-readme.md', 'README.md'),
        ):
            written = (self.root / dst).read_bytes()
            expected = (assets / tpl).read_bytes().replace(b'\r\n', b'\n')
            self.assertEqual(written, expected)
            self.assertNotIn(b'\r\n', written)

        gitignore = (self.root / '.gitignore').read_text(encoding='utf-8')
        for expected_pattern in ('.DS_Store', 'Thumbs.db', '*.tmp', '*.bak', '~$*', '*.swp'):
            self.assertIn(expected_pattern, gitignore)
        self.assertNotIn('.workspace-ops/', gitignore)
        self.assertNotIn('__pycache__/', gitignore)

        gitattributes_bytes = (self.root / '.gitattributes').read_bytes()
        self.assertEqual(gitattributes_bytes, mod.DEFAULT_GITATTRIBUTES.encode('utf-8'))
        self.assertNotIn(b'\r\n', gitattributes_bytes)
        gitattributes = gitattributes_bytes.decode('utf-8')
        for rule in (
            '* text=auto eol=lf',
            '*.sh text eol=lf',
            '*.bat text eol=crlf',
            '*.cmd text eol=crlf',
            '*.hex -text',
            '*.s19 -text',
            '*.srec -text',
            '*.bin binary',
            '*.elf binary',
            '*.axf binary',
            '*.uf2 binary',
        ):
            self.assertIn(rule, gitattributes)
        self.assertEqual((BASE / '.gitattributes').read_text(encoding='utf-8'), mod.DEFAULT_GITATTRIBUTES)

    def test_crlf_templates_are_normalized_to_lf(self):
        with mock.patch.object(Path, 'read_bytes', return_value=b'line1\r\nline2\r\n'):
            mod.init_workspace(self.root)
        for rel in ('AGENTS.md', 'firmware/AGENTS.md', 'README.md'):
            self.assertEqual((self.root / rel).read_bytes(), b'line1\nline2\n')

    def test_init_is_idempotent_and_preserves_existing_files(self):
        mod.init_workspace(self.root)
        custom = {
            'AGENTS.md': 'custom root rules\n',
            'firmware/AGENTS.md': 'custom firmware rules\n',
            'README.md': 'custom readme\n',
            '.gitignore': 'custom ignore\n',
            '.gitattributes': 'custom attrs\n',
        }
        for rel, content in custom.items():
            (self.root / rel).write_text(content, encoding='utf-8')

        created = mod.init_workspace(self.root)
        self.assertEqual(created, [])
        for rel, content in custom.items():
            self.assertEqual((self.root / rel).read_text(encoding='utf-8'), content)

    def test_dry_run_makes_no_changes(self):
        planned = mod.init_workspace(self.root, dry_run=True)
        self.assertEqual(len(planned), 10)
        self.assertIn('.gitattributes', planned)
        self.assertFalse(self.root.exists())

    def test_claude_and_gemini_adapters_deduplication_and_preservation(self):
        created = mod.init_workspace(
            self.root,
            adapters=['claude', 'claude', 'gemini', 'gemini'],
        )
        self.assertEqual(created.count('CLAUDE.md'), 1)
        self.assertEqual(created.count('firmware/CLAUDE.md'), 1)
        self.assertEqual(created.count('GEMINI.md'), 1)
        self.assertEqual(created.count('firmware/GEMINI.md'), 1)

        self.assertEqual((self.root / 'CLAUDE.md').read_text(encoding='utf-8'), '@AGENTS.md\n')
        self.assertEqual(
            (self.root / 'firmware/CLAUDE.md').read_text(encoding='utf-8'),
            '@AGENTS.md\n',
        )
        self.assertEqual((self.root / 'GEMINI.md').read_text(encoding='utf-8'), '@./AGENTS.md\n')
        self.assertEqual(
            (self.root / 'firmware/GEMINI.md').read_text(encoding='utf-8'),
            '@./AGENTS.md\n',
        )

        (self.root / 'CLAUDE.md').write_text('custom claude\n', encoding='utf-8')
        (self.root / 'GEMINI.md').write_text('custom gemini\n', encoding='utf-8')
        self.assertEqual(mod.init_workspace(self.root, adapters=['claude', 'gemini']), [])
        self.assertEqual((self.root / 'CLAUDE.md').read_text(encoding='utf-8'), 'custom claude\n')
        self.assertEqual((self.root / 'GEMINI.md').read_text(encoding='utf-8'), 'custom gemini\n')

    def test_reset_rules_updates_managed_files_and_preserves_readme(self):
        mod.init_workspace(self.root, adapters=['claude', 'gemini'])
        custom_readme = '# My Board\n\nCustom project index\n'
        (self.root / 'README.md').write_text(custom_readme, encoding='utf-8')
        for rel in (
            'AGENTS.md',
            'firmware/AGENTS.md',
            '.gitignore',
            '.gitattributes',
            'CLAUDE.md',
            'firmware/CLAUDE.md',
            'GEMINI.md',
            'firmware/GEMINI.md',
        ):
            (self.root / rel).write_text(f'outdated {rel}\n', encoding='utf-8')

        created_dry, updated_dry = mod.init_workspace_changes(
            self.root,
            dry_run=True,
            adapters=['claude', 'gemini'],
            reset_rules=True,
        )
        self.assertEqual(created_dry, [])
        self.assertEqual(
            updated_dry,
            [
                'AGENTS.md',
                'firmware/AGENTS.md',
                '.gitignore',
                '.gitattributes',
                'CLAUDE.md',
                'firmware/CLAUDE.md',
                'GEMINI.md',
                'firmware/GEMINI.md',
            ],
        )
        self.assertEqual((self.root / 'AGENTS.md').read_text(encoding='utf-8'), 'outdated AGENTS.md\n')

        created_apply, updated_apply = mod.init_workspace_changes(
            self.root,
            dry_run=False,
            adapters=['claude', 'gemini'],
            reset_rules=True,
        )
        self.assertEqual(created_apply, [])
        self.assertEqual(updated_apply, updated_dry)
        self.assertEqual((self.root / 'README.md').read_text(encoding='utf-8'), custom_readme)
        assets = BASE / 'embedded-workspace/assets'
        self.assertEqual(
            (self.root / 'AGENTS.md').read_bytes(),
            (assets / 'AGENTS.md').read_bytes().replace(b'\r\n', b'\n'),
        )
        self.assertEqual((self.root / 'CLAUDE.md').read_text(encoding='utf-8'), '@AGENTS.md\n')
        self.assertEqual((self.root / 'GEMINI.md').read_text(encoding='utf-8'), '@./AGENTS.md\n')

        self.assertEqual(
            mod.init_workspace_changes(
                self.root,
                adapters=['claude', 'gemini'],
                reset_rules=True,
            ),
            ([], []),
        )

    def test_invalid_adapter_raises_value_error(self):
        with self.assertRaises(ValueError):
            mod.init_workspace(self.root, adapters=['unknown'])
        self.assertFalse(self.root.exists())

    def test_safe_target_rejects_invalid_and_link_paths(self):
        self.root.mkdir(parents=True)
        bad_paths = [
            '',
            '.',
            '..',
            '../escape',
            'sub/../../escape',
            'sub\\..\\..\\escape',
            '/etc/passwd',
            str(self.root / 'AGENTS.md'),
            'C:foo',
            'C:',
            '\\rooted',
            '\\\\server\\share\\x',
        ]
        for bad in bad_paths:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    mod.safe_target(self.root, bad)

        self.assertEqual(
            mod.safe_target(self.root, 'firmware/AGENTS.md'),
            self.root / 'firmware' / 'AGENTS.md',
        )

        fw_dir = self.root / 'firmware'
        fw_dir.mkdir()
        with mock.patch.object(mod, '_is_link', side_effect=lambda p: p == fw_dir):
            with self.assertRaises(ValueError):
                mod.safe_target(self.root, 'firmware/AGENTS.md')

        with mock.patch.object(Path, 'resolve', side_effect=NotADirectoryError('not a dir')):
            with self.assertRaises(ValueError):
                mod.safe_target(self.root, 'AGENTS.md')

        with mock.patch.object(Path, 'resolve', side_effect=RuntimeError('Symlink loop')):
            with self.assertRaises(ValueError):
                mod.safe_target(self.root, 'AGENTS.md')

    def test_prevalidation_atomicity_and_dry_run_parity(self):
        base = Path(self.temp.name).resolve()

        # 1. root is a file
        file_root = base / 'file-root'
        file_root.write_text('not a dir\n', encoding='utf-8')
        for dry_run in (True, False):
            with self.subTest(case='root-is-file', dry_run=dry_run):
                with self.assertRaises(ValueError):
                    mod.init_workspace(file_root, dry_run=dry_run)

        # 2. ancestor of root is a file
        nested_under_file = file_root / 'subws'
        for dry_run in (True, False):
            with self.subTest(case='ancestor-is-file', dry_run=dry_run):
                with self.assertRaises(ValueError):
                    mod.init_workspace(nested_under_file, dry_run=dry_run)

        # 3. CORE_DIRS collision: firmware is a file (must not create partial dirs)
        fw_file_ws = base / 'fw-is-file'
        fw_file_ws.mkdir()
        (fw_file_ws / 'firmware').write_text('blocker\n', encoding='utf-8')
        for dry_run in (True, False):
            with self.subTest(case='firmware-is-file', dry_run=dry_run):
                with self.assertRaises(ValueError):
                    mod.init_workspace(fw_file_ws, dry_run=dry_run)
                self.assertEqual(sorted(p.name for p in fw_file_ws.iterdir()), ['firmware'])

        # 4. Target file collision: README.md is a directory (must not create partial dirs/files)
        readme_dir_ws = base / 'readme-is-dir'
        readme_dir_ws.mkdir()
        (readme_dir_ws / 'README.md').mkdir()
        for dry_run in (True, False):
            with self.subTest(case='readme-is-dir', dry_run=dry_run):
                with self.assertRaises(ValueError):
                    mod.init_workspace(readme_dir_ws, dry_run=dry_run)
                self.assertEqual(sorted(p.name for p in readme_dir_ws.iterdir()), ['README.md'])

        # 4b. Target .gitattributes collision: .gitattributes is a directory
        attrs_dir_ws = base / 'attrs-is-dir'
        attrs_dir_ws.mkdir()
        (attrs_dir_ws / '.gitattributes').mkdir()
        for dry_run in (True, False):
            with self.subTest(case='gitattributes-is-dir', dry_run=dry_run):
                with self.assertRaises(ValueError):
                    mod.init_workspace(attrs_dir_ws, dry_run=dry_run)
                self.assertEqual(sorted(p.name for p in attrs_dir_ws.iterdir()), ['.gitattributes'])

        # 5. Symlink loop RuntimeError is converted to ValueError (dry_run and apply)
        loop_ws = base / 'loop-ws'
        with mock.patch.object(Path, 'resolve', side_effect=RuntimeError('Symlink loop')):
            for dry_run in (True, False):
                with self.subTest(case='symlink-loop', dry_run=dry_run):
                    with self.assertRaises(ValueError):
                        mod.init_workspace(loop_ws, dry_run=dry_run)

        # 6. Non-existent root anchor (e.g. missing Windows drive) fails both dry_run and apply
        if os.name == 'nt':
            missing_drive = next(
                (f'{letter}:\\' for letter in reversed(string.ascii_uppercase) if not os.path.exists(f'{letter}:\\')),
                None,
            )
            if missing_drive is not None:
                missing_root = Path(missing_drive) / 'missing-parent' / 'ws'
                for dry_run in (True, False):
                    with self.subTest(case='missing-drive', dry_run=dry_run):
                        with self.assertRaises(ValueError):
                            mod.init_workspace(missing_root, dry_run=dry_run)

    def test_symlink_root_rejection(self):
        with mock.patch.object(Path, 'is_symlink', return_value=True):
            for dry_run in (True, False):
                with self.assertRaises(ValueError):
                    mod.init_workspace(self.root, dry_run=dry_run)

    def test_junction_detection_via_reparse_tag_fallback(self):
        fake_mount_point = SimpleNamespace(st_reparse_tag=0xA0000003)
        with mock.patch.object(Path, 'is_symlink', return_value=False):
            with mock.patch.object(Path, 'is_junction', return_value=False, create=True):
                with mock.patch.object(os, 'lstat', return_value=fake_mount_point):
                    self.assertTrue(mod._is_link(self.root))
                    for dry_run in (True, False):
                        with self.assertRaises(ValueError):
                            mod.init_workspace(self.root, dry_run=dry_run)

                with mock.patch.object(os, 'lstat', return_value=SimpleNamespace(st_reparse_tag=0)):
                    self.assertFalse(mod._is_link(self.root))

                with mock.patch.object(os, 'lstat', side_effect=FileNotFoundError):
                    self.assertFalse(mod._is_link(self.root))

    @unittest.skipUnless(os.name == 'nt', 'Windows NTFS junction test')
    def test_live_windows_junction_rejection(self):
        base = Path(self.temp.name).resolve()
        real_dir = base / 'real-target'
        real_dir.mkdir()

        # Root itself is a junction (direct path and via CWD='.')
        root_junction = base / 'root-junction'
        self._create_windows_junction(root_junction, real_dir)
        self.assertTrue(mod._is_link(root_junction))
        for dry_run in (True, False):
            with self.assertRaises(ValueError):
                mod.init_workspace(root_junction, dry_run=dry_run)

        old_cwd = os.getcwd()
        try:
            os.chdir(root_junction)
            for dry_run in (True, False):
                with self.assertRaises(ValueError):
                    mod.init_workspace(Path('.'), dry_run=dry_run)
        finally:
            os.chdir(old_cwd)

        # Internal junction inside workspace (dir and target file)
        ws = base / 'ws-with-junction'
        ws.mkdir()
        fw_junction = ws / 'firmware'
        self._create_windows_junction(fw_junction, real_dir)
        with self.assertRaises(ValueError):
            mod.safe_target(ws, 'firmware/AGENTS.md')
        for dry_run in (True, False):
            with self.assertRaises(ValueError):
                mod.init_workspace(ws, dry_run=dry_run)
            self.assertEqual(sorted(p.name for p in ws.iterdir()), ['firmware'])

        ws_file_junc = base / 'ws-with-file-junction'
        ws_file_junc.mkdir()
        readme_junction = ws_file_junc / 'README.md'
        self._create_windows_junction(readme_junction, real_dir)
        for dry_run in (True, False):
            with self.assertRaises(ValueError):
                mod.init_workspace(ws_file_junc, dry_run=dry_run)
            self.assertEqual(sorted(p.name for p in ws_file_junc.iterdir()), ['README.md'])

        # Dangling junction (root, ancestor, and internal dir) must never resurrect deleted targets
        deleted_target = base / 'deleted-target'
        deleted_target.mkdir()
        dangling_junc = base / 'dangling-junction'
        self._create_windows_junction(dangling_junc, deleted_target)
        deleted_target.rmdir()
        for candidate in (dangling_junc, dangling_junc / 'subws'):
            for dry_run in (True, False):
                with self.subTest(candidate=str(candidate), dry_run=dry_run):
                    with self.assertRaises(ValueError):
                        mod.init_workspace(candidate, dry_run=dry_run)
                    self.assertFalse(deleted_target.exists())

        ws_dangling_fw = base / 'ws-dangling-fw'
        ws_dangling_fw.mkdir()
        fw_deleted_target = base / 'fw-deleted-target'
        fw_deleted_target.mkdir()
        dangling_fw = ws_dangling_fw / 'firmware'
        self._create_windows_junction(dangling_fw, fw_deleted_target)
        fw_deleted_target.rmdir()
        for dry_run in (True, False):
            with self.assertRaises(ValueError):
                mod.init_workspace(ws_dangling_fw, dry_run=dry_run)
            self.assertEqual(sorted(p.name for p in ws_dangling_fw.iterdir()), ['firmware'])

    def test_cli_execution_errors_idempotency_and_cp1252(self):
        base = Path(self.temp.name).resolve()
        cli_root = base / 'cli-ws'

        dry = subprocess.run(
            [sys.executable, '-B', str(SCRIPT), str(cli_root), '--dry-run'],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertIn('Would create', dry.stdout)
        self.assertFalse(cli_root.exists())

        apply = subprocess.run(
            [
                sys.executable,
                '-B',
                str(SCRIPT),
                str(cli_root),
                '--adapter',
                'claude',
                '--adapter',
                'gemini',
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(apply.returncode, 0, apply.stderr)
        self.assertTrue((cli_root / 'CLAUDE.md').is_file())
        self.assertTrue((cli_root / 'firmware/CLAUDE.md').is_file())
        self.assertTrue((cli_root / 'GEMINI.md').is_file())
        self.assertTrue((cli_root / 'firmware/GEMINI.md').is_file())
        self.assertTrue((cli_root / 'firmware/AGENTS.md').is_file())
        self.assertTrue((cli_root / '.gitattributes').is_file())

        second = subprocess.run(
            [
                sys.executable,
                '-B',
                str(SCRIPT),
                str(cli_root),
                '--adapter',
                'claude',
                '--adapter',
                'gemini',
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn('No changes needed', second.stdout)

        # CLI --reset-rules --dry-run and --reset-rules preserve README.md
        (cli_root / 'AGENTS.md').write_text('stale rules\n', encoding='utf-8')
        (cli_root / 'README.md').write_text('keep me\n', encoding='utf-8')
        reset_dry = subprocess.run(
            [sys.executable, '-B', str(SCRIPT), str(cli_root), '--reset-rules', '--dry-run'],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(reset_dry.returncode, 0, reset_dry.stderr)
        self.assertIn('Would update', reset_dry.stdout)
        self.assertIn('~ AGENTS.md', reset_dry.stdout)
        self.assertEqual((cli_root / 'AGENTS.md').read_text(encoding='utf-8'), 'stale rules\n')

        reset_apply = subprocess.run(
            [sys.executable, '-B', str(SCRIPT), str(cli_root), '--reset-rules'],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(reset_apply.returncode, 0, reset_apply.stderr)
        self.assertIn('Updated', reset_apply.stdout)
        self.assertIn('~ AGENTS.md', reset_apply.stdout)
        self.assertEqual((cli_root / 'README.md').read_text(encoding='utf-8'), 'keep me\n')
        self.assertNotEqual((cli_root / 'AGENTS.md').read_text(encoding='utf-8'), 'stale rules\n')

        # Error exit code 1 + stderr ERROR:
        blocker = base / 'cli-blocker'
        blocker.write_text('file\n', encoding='utf-8')
        err = subprocess.run(
            [sys.executable, '-B', str(SCRIPT), str(blocker)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(err.returncode, 1)
        self.assertIn('ERROR:', err.stderr)

        # Non-ASCII path under cp1252 pipe encoding (stdout and stderr)
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'cp1252'
        non_ascii_ws = base / '\u8d44\u6599 \u6d4b\u8bd5'
        cp1252_ok = subprocess.run(
            [sys.executable, '-B', str(SCRIPT), str(non_ascii_ws)],
            capture_output=True,
            env=env,
            check=False,
        )
        self.assertEqual(
            cp1252_ok.returncode,
            0,
            cp1252_ok.stderr.decode('cp1252', errors='replace'),
        )
        self.assertNotIn(b'UnicodeEncodeError', cp1252_ok.stderr)
        self.assertIn(b'Created in ', cp1252_ok.stdout)
        self.assertIn(b'?? ??', cp1252_ok.stdout)
        self.assertTrue((non_ascii_ws / 'AGENTS.md').is_file())

        non_ascii_file = base / '\u963b\u585e\u6587\u4ef6'
        non_ascii_file.write_text('file\n', encoding='utf-8')
        cp1252_err = subprocess.run(
            [sys.executable, '-B', str(SCRIPT), str(non_ascii_file)],
            capture_output=True,
            env=env,
            check=False,
        )
        self.assertEqual(cp1252_err.returncode, 1)
        self.assertIn(b'ERROR:', cp1252_err.stderr)
        self.assertNotIn(b'UnicodeEncodeError', cp1252_err.stderr)

    def test_main_handles_non_reconfigurable_stdio_streams(self):
        class NonReconfigurableStream(io.StringIO):
            def reconfigure(self, **kwargs):
                raise io.UnsupportedOperation('reconfigure unsupported')

        out = NonReconfigurableStream()
        err = NonReconfigurableStream()
        with mock.patch.object(sys, 'stdout', out), mock.patch.object(sys, 'stderr', err):
            rc = mod.main([str(self.root), '--dry-run'])
        self.assertEqual(rc, 0)
        self.assertIn('Would create in ', out.getvalue())
        self.assertEqual(err.getvalue(), '')


if __name__ == '__main__':
    unittest.main()
