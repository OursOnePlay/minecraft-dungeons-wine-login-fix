#!/usr/bin/env python3
"""Inspect, apply or restore one hash-pinned Wine compatibility patch."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import tempfile

ORIGINAL = '69001dcebabd6d4c931bac0e493edf192e7ab73b249f6085b5dab2bd5f2d6b68'
PATCHED = 'd9ee4b224986de2f2667796dd0959fd24cac6c60a0a82ee4e4bbe2a85cf2d7a7'
OFFSET = 138656
SIGNATURE = bytes.fromhex('4157415641554154555756534881ec980000000f297424600f297c2470440f29842480000000')
REPLACEMENT = bytes.fromhex('31c0c3')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def classify(data):
    value = digest(data)
    if value == ORIGINAL:
        return 'original'
    if value == PATCHED:
        return 'patched'
    raise ValueError('Unknown DLL hash; refusing this build. No bytes were changed.')


def atomic_write(path, data):
    fd, temporary = tempfile.mkstemp(prefix='.dungeons-fix-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        shutil.copystat(path, temporary)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    if path.read_bytes() != data:
        raise RuntimeError('Post-write verification failed.')


def change(path, action):
    if path.is_symlink():
        raise ValueError('Select the real DLL file, not a symbolic link.')
    if path.stat().st_nlink != 1:
        raise ValueError('Hard-linked DLL; refusing to affect another installation.')
    data = path.read_bytes()
    state = classify(data)
    print(f'DLL: {path.resolve()}\nState: {state}\nSHA256: {digest(data)}')
    backup = path.with_name(path.name + '.before-dungeons-login-fix')
    if action == 'inspect':
        return
    if action == 'restore':
        if state == 'original':
            print('Already original; unchanged.')
            return
        if backup.is_symlink():
            raise ValueError('Backup is a symbolic link; refusing restore.')
        original = backup.read_bytes()
        if digest(original) != ORIGINAL:
            raise ValueError('Backup hash mismatch; refusing restore.')
        atomic_write(path, original)
        print('Restored and verified. Backup retained.')
        return
    if state == 'patched':
        print('Already patched; unchanged.')
        return
    if data.count(SIGNATURE) != 1 or data[OFFSET:OFFSET + len(SIGNATURE)] != SIGNATURE:
        raise ValueError('Signature mismatch; refusing patch.')
    patched = data[:OFFSET] + REPLACEMENT + data[OFFSET + 3:]
    if digest(patched) != PATCHED:
        raise ValueError('Unexpected patch output; refusing write.')
    if backup.exists():
        if backup.is_symlink() or digest(backup.read_bytes()) != ORIGINAL:
            raise ValueError('Existing backup is not the expected original; refusing overwrite.')
    else:
        # Exclusive creation prevents overwriting an existing backup.
        with backup.open('xb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        shutil.copystat(path, backup)
    if digest(backup.read_bytes()) != ORIGINAL:
        raise ValueError('Backup verification failed; target unchanged.')
    atomic_write(path, patched)
    print(f'Patched and verified. Backup: {backup}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dll', type=Path, required=True, help='Exact DLL path observed with lsof')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--apply', action='store_true')
    group.add_argument('--restore', action='store_true')
    args = parser.parse_args()
    action = 'apply' if args.apply else 'restore' if args.restore else 'inspect'
    try:
        change(args.dll.expanduser(), action)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
