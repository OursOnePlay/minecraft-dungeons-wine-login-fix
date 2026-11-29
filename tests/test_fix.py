import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import fix


class PatchTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / 'advapi32.dll'
        self.original = b'header' + fix.SIGNATURE + b'tail'
        self.patched = self.original[:6] + fix.REPLACEMENT + self.original[9:]
        self.path.write_bytes(self.original)
        for name, value in [('ORIGINAL', fix.digest(self.original)),
                            ('PATCHED', fix.digest(self.patched)), ('OFFSET', 6)]:
            context = patch.object(fix, name, value)
            context.start()
            self.addCleanup(context.stop)

    def test_inspect_does_not_write(self):
        fix.change(self.path, 'inspect')
        self.assertEqual(self.path.read_bytes(), self.original)
        self.assertEqual(len(list(self.path.parent.iterdir())), 1)

    def test_roundtrip_and_idempotence(self):
        fix.change(self.path, 'apply')
        self.assertEqual(self.path.read_bytes(), self.patched)
        backup = self.path.with_name(self.path.name + '.before-dungeons-login-fix')
        self.assertEqual(backup.read_bytes(), self.original)
        fix.change(self.path, 'apply')
        fix.change(self.path, 'restore')
        self.assertEqual(self.path.read_bytes(), self.original)
        self.assertEqual(backup.read_bytes(), self.original)
        fix.change(self.path, 'restore')

    def test_unknown_build_is_untouched(self):
        self.path.write_bytes(b'unknown build')
        with self.assertRaises(ValueError):
            fix.change(self.path, 'apply')
        self.assertEqual(self.path.read_bytes(), b'unknown build')

    def test_corrupt_existing_backup_blocks_apply(self):
        self.path.with_name(self.path.name + '.before-dungeons-login-fix').write_bytes(b'bad')
        with self.assertRaises(ValueError):
            fix.change(self.path, 'apply')
        self.assertEqual(self.path.read_bytes(), self.original)

    def test_corrupt_backup_blocks_restore(self):
        fix.change(self.path, 'apply')
        self.path.with_name(self.path.name + '.before-dungeons-login-fix').write_bytes(b'bad')
        with self.assertRaises(ValueError):
            fix.change(self.path, 'restore')
        self.assertEqual(self.path.read_bytes(), self.patched)

    def test_symlink_target_is_rejected(self):
        link = self.path.with_name('link.dll')
        link.symlink_to(self.path)
        with self.assertRaises(ValueError):
            fix.change(link, 'apply')
        self.assertEqual(self.path.read_bytes(), self.original)

    def test_hardlink_is_rejected(self):
        import os
        os.link(self.path, self.path.with_name('linked.dll'))
        with self.assertRaises(ValueError):
            fix.change(self.path, 'apply')


if __name__ == '__main__':
    unittest.main()
