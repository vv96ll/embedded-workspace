"""Update an installed embedded-workspace skill from upstream or a local checkout; Python 3.9+, stdlib only."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from typing import Sequence

DEFAULT_REPO = 'https://github.com/vv96ll/embedded-workspace.git'
DEFAULT_REF = 'main'
DEFAULT_TIMEOUT = 60
REQUIRED_SOURCE_FILES = ('SKILL.md', 'scripts/init_workspace.py', 'assets/AGENTS.md')
IGNORED_DIR_NAMES = frozenset({'.git', '__pycache__'})
IGNORED_FILE_NAMES = frozenset({'.DS_Store', 'Thumbs.db'})
IGNORED_SUFFIXES = ('.pyc', '.pyo')
IO_REPARSE_TAG_MOUNT_POINT = getattr(stat, 'IO_REPARSE_TAG_MOUNT_POINT', 0xA0000003)


class _GitNotFoundError(ValueError):
    """Raised when the git executable cannot be found on PATH."""


@dataclass
class SyncPlan:
    source_commit: str | None
    added: list[str]
    updated: list[str]
    unchanged: list[str]
    extra: list[str]
    pruned: list[str]
    dirty_git: bool = False


def _is_hex_sha(value: str) -> bool:
    return 7 <= len(value) <= 64 and all(ch in '0123456789abcdefABCDEF' for ch in value)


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


def _rmtree_force(path: Path) -> None:
    if not path.exists():
        return

    def _on_error(func, failed_path, _exc_info) -> None:
        os.chmod(failed_path, stat.S_IWRITE)
        func(failed_path)

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_on_error)
    else:
        shutil.rmtree(path, onerror=_on_error)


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


def _validate_git_arg(value: str, label: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f'{label} must not be empty')
    if cleaned.startswith('-'):
        raise ValueError(f'Invalid {label}: {value}')
    return cleaned


def _remaining_timeout(deadline: float, *, cap: float | None = None) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise ValueError('git command timed out')
    return min(remaining, cap) if cap is not None else remaining


def _run_git(args: Sequence[str], *, cwd: Path | None = None, timeout: float) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ['git', *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as error:
        raise _GitNotFoundError('git executable is required but was not found on PATH') from error
    except subprocess.TimeoutExpired as error:
        raise ValueError(f'git command timed out after {timeout:.0f}s') from error


def _is_dirty_git_target(target: Path, timeout: float) -> bool:
    try:
        inside = _run_git(['-C', str(target), 'rev-parse', '--is-inside-work-tree'], timeout=timeout)
    except _GitNotFoundError:
        return False
    if inside.returncode != 0 or inside.stdout.strip().lower() != 'true':
        return False
    status = _run_git(['-C', str(target), 'status', '--porcelain', '--', '.'], timeout=timeout)
    if status.returncode != 0:
        detail = (status.stderr or status.stdout).strip() or f'exit code {status.returncode}'
        raise ValueError(f'Failed to inspect Git status for target: {detail}')
    return bool(status.stdout.strip())


def _get_git_short_commit(path: Path, timeout: float) -> str | None:
    try:
        result = _run_git(['-C', str(path), 'rev-parse', '--short', 'HEAD'], timeout=timeout)
    except ValueError:
        return None
    if result.returncode == 0:
        commit = result.stdout.strip()
        return commit or None
    return None


def _checkout_remote_ref(repo: str, ref: str, clone_dir: Path, *, timeout: int) -> None:
    deadline = time.monotonic() + timeout
    clone_dir.mkdir(parents=True, exist_ok=True)
    init_res = _run_git(['init'], cwd=clone_dir, timeout=_remaining_timeout(deadline, cap=15))
    if init_res.returncode != 0:
        detail = (init_res.stderr or init_res.stdout).strip() or f'exit code {init_res.returncode}'
        raise ValueError(f'Failed to initialize temporary Git repository: {detail}')

    fetch = _run_git(
        ['-c', 'core.autocrlf=false', 'fetch', '--depth', '1', '--', repo, ref],
        cwd=clone_dir,
        timeout=_remaining_timeout(deadline),
    )
    if fetch.returncode == 0:
        checkout = _run_git(
            ['-c', 'core.autocrlf=false', 'checkout', '--detach', 'FETCH_HEAD'],
            cwd=clone_dir,
            timeout=_remaining_timeout(deadline, cap=15),
        )
        if checkout.returncode == 0:
            return
        detail = (checkout.stderr or checkout.stdout).strip() or f'exit code {checkout.returncode}'
        raise ValueError(f'Failed to check out {repo} ({ref}): {detail}')

    if _is_hex_sha(ref):
        _rmtree_force(clone_dir)
        partial = _run_git(
            ['-c', 'core.autocrlf=false', 'clone', '--no-checkout', '--filter=blob:none', '--', repo, str(clone_dir)],
            timeout=_remaining_timeout(deadline),
        )
        if partial.returncode != 0:
            detail = (partial.stderr or partial.stdout).strip() or f'exit code {partial.returncode}'
            raise ValueError(f'Failed to clone {repo} for {ref}: {detail}')
        checkout = _run_git(
            ['-c', 'core.autocrlf=false', 'checkout', '--detach', ref],
            cwd=clone_dir,
            timeout=_remaining_timeout(deadline),
        )
        if checkout.returncode == 0:
            return
        detail = (checkout.stderr or checkout.stdout).strip() or f'exit code {checkout.returncode}'
        raise ValueError(f'Failed to check out {repo} ({ref}): {detail}')

    detail = (fetch.stderr or fetch.stdout).strip() or f'exit code {fetch.returncode}'
    raise ValueError(f'Failed to fetch {repo} ({ref}): {detail}')


def _resolve_skill_source_dir(source: Path) -> Path:
    abs_source = Path(os.path.abspath(source))
    if _is_link(source) or _is_link(abs_source):
        raise ValueError(f'Source path must not be a link: {source}')
    if not source.exists() or not source.is_dir():
        raise ValueError(f'Source directory does not exist: {source}')
    if (source / 'SKILL.md').is_file():
        return source.resolve()
    nested = source / 'embedded-workspace'
    if _is_link(nested):
        raise ValueError(f'Source path must not be a link: {nested}')
    if nested.is_dir() and (nested / 'SKILL.md').is_file():
        return nested.resolve()
    raise ValueError(f'Source directory does not contain SKILL.md or embedded-workspace/SKILL.md: {source}')


def _collect_files(root: Path) -> dict[str, Path]:
    files: dict[str, Path] = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        current_dir = Path(dirpath)
        kept_dirs: list[str] = []
        for dirname in sorted(dirnames):
            if dirname in IGNORED_DIR_NAMES:
                continue
            sub = current_dir / dirname
            if _is_link(sub):
                raise ValueError(f'Link traversal refused: {sub.relative_to(root).as_posix()}')
            kept_dirs.append(dirname)
        dirnames[:] = kept_dirs

        for filename in sorted(filenames):
            if filename in IGNORED_FILE_NAMES or filename.endswith(IGNORED_SUFFIXES):
                continue
            file_path = current_dir / filename
            rel_posix = file_path.relative_to(root).as_posix()
            if _is_link(file_path):
                raise ValueError(f'Link traversal refused: {rel_posix}')
            if not file_path.is_file():
                raise ValueError(f'Expected regular file: {rel_posix}')
            files[rel_posix] = file_path
    return files


def sync_skill_dir(
    source_dir: Path,
    target_dir: Path,
    *,
    dry_run: bool = False,
    prune: bool = False,
    source_commit: str | None = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> SyncPlan:
    abs_target = Path(os.path.abspath(target_dir))
    if _is_link(target_dir) or _is_link(abs_target):
        raise ValueError('Target skill directory must not be a link')
    if not target_dir.exists() or not target_dir.is_dir():
        raise ValueError(f'Target skill directory does not exist: {target_dir}')
    if not (target_dir / 'SKILL.md').is_file():
        raise ValueError(f'Target directory does not look like an installed skill (missing SKILL.md): {target_dir}')

    resolved_target = target_dir.resolve()
    if _is_link(resolved_target):
        raise ValueError('Target skill directory must not be a link')

    resolved_source = _resolve_skill_source_dir(source_dir)
    if (
        resolved_source == resolved_target
        or resolved_source.is_relative_to(resolved_target)
        or resolved_target.is_relative_to(resolved_source)
    ):
        raise ValueError('Source and target skill directories must not be the same or overlap')

    dirty_git = _is_dirty_git_target(resolved_target, timeout=min(timeout, 15))
    if dirty_git and not dry_run:
        raise ValueError(
            'Target skill directory has uncommitted Git changes; commit or stash them first.'
        )

    src_files = _collect_files(resolved_source)
    missing_required = [rel for rel in REQUIRED_SOURCE_FILES if rel not in src_files]
    if missing_required:
        raise ValueError(f'Incomplete skill source (missing {", ".join(missing_required)})')

    dst_files = _collect_files(resolved_target)
    src_bytes = {rel: path.read_bytes() for rel, path in src_files.items()}

    for rel in src_files:
        target_path = resolved_target / rel
        if target_path.exists() and not target_path.is_file():
            raise ValueError(f'Expected file at target, found non-file: {rel}')
        for parent in target_path.parents:
            if parent == resolved_target:
                break
            if parent.exists() and not parent.is_dir():
                raise ValueError(
                    f'Expected directory at target, found non-directory: {parent.relative_to(resolved_target).as_posix()}'
                )

    added: list[str] = []
    updated: list[str] = []
    unchanged: list[str] = []
    for rel in sorted(src_files):
        if rel not in dst_files:
            added.append(rel)
        elif dst_files[rel].read_bytes() != src_bytes[rel]:
            updated.append(rel)
        else:
            unchanged.append(rel)

    extra = sorted(set(dst_files) - set(src_files))
    pruned = list(extra) if prune else []

    if not dry_run:
        for rel in added + updated:
            _write_atomic(resolved_target / rel, src_bytes[rel])
        if pruned:
            for rel in pruned:
                (resolved_target / rel).unlink()
            for rel in pruned:
                parent = (resolved_target / rel).parent
                while parent != resolved_target:
                    try:
                        parent.rmdir()
                    except OSError:
                        break
                    parent = parent.parent

    return SyncPlan(
        source_commit=source_commit,
        added=added,
        updated=updated,
        unchanged=unchanged,
        extra=extra,
        pruned=pruned,
        dirty_git=dirty_git,
    )


def update_skill(
    target_dir: Path,
    *,
    source: Path | None = None,
    repo: str = DEFAULT_REPO,
    ref: str | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    dry_run: bool = False,
    prune: bool = False,
) -> SyncPlan:
    if timeout <= 0:
        raise ValueError('Timeout must be a positive integer')

    if source is not None:
        if ref is not None:
            raise ValueError('--ref cannot be combined with --source')
        commit = _get_git_short_commit(source, timeout=min(timeout, 15))
        return sync_skill_dir(
            source,
            target_dir,
            dry_run=dry_run,
            prune=prune,
            source_commit=commit,
            timeout=timeout,
        )

    safe_repo = _validate_git_arg(repo, 'repository URL')
    safe_ref = _validate_git_arg(DEFAULT_REF if ref is None else ref, 'Git ref')
    tmp_parent = Path(tempfile.mkdtemp(prefix='embedded-workspace-update-'))
    clone_dir = tmp_parent / 'repo'
    try:
        _checkout_remote_ref(safe_repo, safe_ref, clone_dir, timeout=timeout)
        commit = _get_git_short_commit(clone_dir, timeout=min(timeout, 15))
        return sync_skill_dir(
            clone_dir,
            target_dir,
            dry_run=dry_run,
            prune=prune,
            source_commit=commit,
            timeout=timeout,
        )
    finally:
        _rmtree_force(tmp_parent)


def main(argv: Sequence[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            try:
                stream.reconfigure(errors='replace')
            except (AttributeError, ValueError, OSError):
                pass

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--target',
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help='Installed embedded-workspace skill directory to update (default: this skill root)',
    )
    source_group = parser.add_mutually_exclusive_group()
    source_group.add_argument(
        '--source',
        type=Path,
        help='Local repository or embedded-workspace directory to sync from instead of cloning',
    )
    source_group.add_argument(
        '--repo',
        default=DEFAULT_REPO,
        help=f'Upstream Git repository URL (default: {DEFAULT_REPO})',
    )
    parser.add_argument(
        '--ref',
        default=None,
        help=f'Upstream Git branch, tag, or commit SHA (default: {DEFAULT_REF})',
    )
    parser.add_argument(
        '--timeout',
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f'Git command timeout in seconds (default: {DEFAULT_TIMEOUT})',
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview updates without modifying the target skill directory',
    )
    parser.add_argument(
        '--prune',
        action='store_true',
        help='Remove local files not present in the upstream skill',
    )
    args = parser.parse_args(argv)

    try:
        plan = update_skill(
            args.target,
            source=args.source,
            repo=args.repo,
            ref=args.ref,
            timeout=args.timeout,
            dry_run=args.dry_run,
            prune=args.prune,
        )
    except (ValueError, OSError) as error:
        print(f'ERROR: {error}', file=sys.stderr)
        return 1

    if plan.source_commit:
        print(f'Source commit: {plan.source_commit}')

    if not plan.added and not plan.updated and not plan.pruned:
        print('Already up to date.')
        for item in plan.extra:
            print(f'  ! extra (kept): {item}')
        if args.dry_run and plan.dirty_git:
            print('  ! warning: target has uncommitted Git changes (commit or stash before applying)')
        return 0

    prefix = 'Would update' if args.dry_run else 'Updated'
    print(f'{prefix} in {args.target.resolve()}:')
    for item in plan.added:
        print(f'  + {item}')
    for item in plan.updated:
        print(f'  ~ {item}')
    for item in plan.pruned:
        print(f'  - {item}')
    if not args.prune:
        for item in plan.extra:
            print(f'  ! extra (kept): {item}')
    if args.dry_run and plan.dirty_git:
        print('  ! warning: target has uncommitted Git changes (commit or stash before applying)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
