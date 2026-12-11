"""Idempotent embedded product workspace initializer; Python 3.9+, stdlib only."""
from __future__ import annotations

import argparse
import os
from pathlib import Path, PureWindowsPath
import stat
import sys
import tempfile
from typing import Sequence

CORE_DIRS = ('requirements', 'hardware', 'firmware', 'software', 'docs')
TEMPLATES = (
    ('AGENTS.md', 'AGENTS.md'),
    ('firmware-AGENTS.md', 'firmware/AGENTS.md'),
    ('workspace-readme.md', 'README.md'),
)
DEFAULT_GITIGNORE = '.DS_Store\nThumbs.db\n*.tmp\n*.bak\n~$*\n*.swp\n'
DEFAULT_GITATTRIBUTES = (
    '* text=auto eol=lf\n'
    '*.sh text eol=lf\n'
    '*.bat text eol=crlf\n'
    '*.cmd text eol=crlf\n'
    '*.hex -text\n'
    '*.s19 -text\n'
    '*.srec -text\n'
    '*.bin binary\n'
    '*.elf binary\n'
    '*.axf binary\n'
    '*.uf2 binary\n'
)
ADAPTER_FILES = {
    'claude': (
        ('CLAUDE.md', '@AGENTS.md\n'),
        ('firmware/CLAUDE.md', '@AGENTS.md\n'),
    ),
    'gemini': (
        ('GEMINI.md', '@./AGENTS.md\n'),
        ('firmware/GEMINI.md', '@./AGENTS.md\n'),
    ),
}
IO_REPARSE_TAG_MOUNT_POINT = getattr(stat, 'IO_REPARSE_TAG_MOUNT_POINT', 0xA0000003)
PROTECTED_ON_RESET = frozenset({'README.md'})


def _write_atomic(target: Path, content: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=target.parent,
            prefix=f'.{target.name}.',
            suffix='.tmp',
            delete=False,
        ) as handle:
            tmp_path = Path(handle.name)
            handle.write(content)
        os.replace(tmp_path, target)
    except BaseException:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


def _is_link(path: Path) -> bool:
    if path.is_symlink():
        return True
    if hasattr(path, 'is_junction') and path.is_junction():
        return True
    try:
        reparse_tag = getattr(os.lstat(path), 'st_reparse_tag', 0)
    except OSError:
        return False
    return reparse_tag == IO_REPARSE_TAG_MOUNT_POINT


def safe_target(root: Path, relative: str) -> Path:
    rel = Path(relative)
    win_rel = PureWindowsPath(relative)
    if (
        not rel.parts
        or rel.is_absolute()
        or bool(rel.drive)
        or bool(rel.anchor)
        or bool(win_rel.drive)
        or bool(win_rel.anchor)
        or '..' in rel.parts
        or '..' in win_rel.parts
    ):
        raise ValueError(f'Invalid relative path: {relative}')
    try:
        base = root.resolve()
    except (NotADirectoryError, RuntimeError) as error:
        raise ValueError(f'Invalid workspace root: {root}') from error
    candidate = base / rel
    for part in (candidate, *candidate.parents):
        if part == base:
            break
        if _is_link(part):
            raise ValueError(f'Link traversal refused: {relative}')
    try:
        resolved = candidate.resolve()
    except (NotADirectoryError, RuntimeError) as error:
        raise ValueError(f'Invalid target path: {relative}') from error
    if not resolved.is_relative_to(base) or resolved == base:
        raise ValueError(f'Path escapes workspace: {relative}')
    return candidate


def init_workspace_changes(
    root: Path,
    *,
    dry_run: bool = False,
    adapters: Sequence[str] = (),
    reset_rules: bool = False,
) -> tuple[list[str], list[str]]:
    abs_root = Path(os.path.abspath(root))
    if _is_link(root) or _is_link(abs_root):
        raise ValueError('Workspace root must not be a link')
    for ancestor in abs_root.parents:
        if _is_link(ancestor) and not ancestor.is_dir():
            raise ValueError(f'Workspace root path contains invalid link: {ancestor}')

    selected_adapters: list[str] = []
    for name in adapters:
        if name not in ADAPTER_FILES:
            raise ValueError(f'Unsupported adapter: {name}')
        if name not in selected_adapters:
            selected_adapters.append(name)

    try:
        resolved_root = root.resolve()
    except (NotADirectoryError, RuntimeError) as error:
        raise ValueError(f'Workspace root path is not a directory: {root}') from error

    if _is_link(resolved_root):
        raise ValueError('Workspace root must not be a link')
    for ancestor in (resolved_root, *resolved_root.parents):
        if ancestor.exists() or _is_link(ancestor):
            if not ancestor.is_dir():
                raise ValueError(f'Workspace root path is not a directory: {ancestor}')
            break
    else:
        raise ValueError(
            f'Workspace root anchor does not exist: {resolved_root.anchor or resolved_root}'
        )

    dir_targets: list[tuple[str, Path]] = []
    for directory in CORE_DIRS:
        target = safe_target(resolved_root, directory)
        if target.exists():
            if not target.is_dir():
                raise ValueError(f'Expected directory, found non-directory: {directory}')
        else:
            dir_targets.append((directory, target))

    assets_dir = Path(__file__).resolve().parents[1] / 'assets'
    file_entries: list[tuple[str, bytes]] = [
        (dst_rel, (assets_dir / tpl).read_bytes().replace(b'\r\n', b'\n'))
        for tpl, dst_rel in TEMPLATES
    ]
    file_entries.append(('.gitignore', DEFAULT_GITIGNORE.encode('utf-8')))
    file_entries.append(('.gitattributes', DEFAULT_GITATTRIBUTES.encode('utf-8')))
    for name in selected_adapters:
        for rel, content in ADAPTER_FILES[name]:
            file_entries.append((rel, content.encode('utf-8')))

    file_create_targets: list[tuple[str, Path, bytes]] = []
    file_update_targets: list[tuple[str, Path, bytes]] = []
    for rel, content in file_entries:
        rel_posix = Path(rel).as_posix()
        target = safe_target(resolved_root, rel)
        if target.exists():
            if not target.is_file():
                raise ValueError(f'Expected file, found non-file: {rel}')
            if reset_rules and rel_posix not in PROTECTED_ON_RESET:
                if target.read_bytes() != content:
                    file_update_targets.append((rel_posix, target, content))
        else:
            for parent in target.parents:
                if parent == resolved_root:
                    break
                if parent.exists() and not parent.is_dir():
                    rel_parent = parent.relative_to(resolved_root).as_posix()
                    raise ValueError(f'Expected directory, found non-directory: {rel_parent}')
            file_create_targets.append((rel_posix, target, content))

    created: list[str] = []
    updated: list[str] = []
    if not dry_run:
        resolved_root.mkdir(parents=True, exist_ok=True)

    for directory, target in dir_targets:
        if not dry_run:
            target.mkdir(parents=True, exist_ok=True)
        created.append(f'{directory}/')

    for rel_posix, target, content in file_create_targets:
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as handle:
                handle.write(content)
        created.append(rel_posix)

    for rel_posix, target, content in file_update_targets:
        if not dry_run:
            _write_atomic(target, content)
        updated.append(rel_posix)

    return created, updated


def init_workspace(
    root: Path,
    *,
    dry_run: bool = False,
    adapters: Sequence[str] = (),
    reset_rules: bool = False,
) -> list[str]:
    created, updated = init_workspace_changes(
        root,
        dry_run=dry_run,
        adapters=adapters,
        reset_rules=reset_rules,
    )
    return created + updated


def main(argv: Sequence[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            try:
                stream.reconfigure(errors='replace')
            except (AttributeError, ValueError, OSError):
                pass

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='Target workspace root directory')
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Print paths that would be created without writing',
    )
    parser.add_argument(
        '--adapter',
        action='append',
        choices=sorted(ADAPTER_FILES),
        default=[],
        help='Optional agent adapter entry points to generate',
    )
    parser.add_argument(
        '--reset-rules',
        action='store_true',
        help='Overwrite managed rule/config files when changed; never overwrites README.md',
    )
    args = parser.parse_args(argv)
    try:
        created, updated = init_workspace_changes(
            args.root,
            dry_run=args.dry_run,
            adapters=args.adapter,
            reset_rules=args.reset_rules,
        )
    except (ValueError, OSError) as error:
        print(f'ERROR: {error}', file=sys.stderr)
        return 1

    if not created and not updated:
        print('No changes needed (existing files preserved).')
        return 0

    if updated:
        prefix = 'Would update' if args.dry_run else 'Updated'
    else:
        prefix = 'Would create' if args.dry_run else 'Created'
    print(f'{prefix} in {args.root.resolve()}:')
    for item in created:
        print(f'  + {item}')
    for item in updated:
        print(f'  ~ {item}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
