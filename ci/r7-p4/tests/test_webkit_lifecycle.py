#!/usr/bin/env python3
"""Synthetic profiles only. Never uses the running controller or its files."""
import fcntl
import gzip
import importlib.util
import io
import os
from pathlib import Path
import tempfile
import tarfile
import unittest

p = Path(__file__).resolve().parents[1] / "packaging" / "webkit-lifecycle.py"
spec = importlib.util.spec_from_file_location("webkit_lifecycle", p)
wk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wk)


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.vlib, wk.VLIB = wk.VLIB, self.root / "lib"
        self.prv, wk.PRIVATE = wk.PRIVATE, wk.VLIB / "private"
        self.fs, wk.ROOTFS = wk.ROOTFS, self.root / "opt" / "rootfs"
        self.addCleanup(setattr, wk, "ROOTFS", self.fs)
        self.addCleanup(setattr, wk, "PRIVATE", self.prv)
        self.addCleanup(setattr, wk, "VLIB", self.vlib)
        wk.VLIB.mkdir(mode=0o755)
        wk.PRIVATE.mkdir(mode=0o700)
        self.backup = self.root / "profiles.tgz"

    def profile(self, name):
        path = wk.PRIVATE / name
        path.mkdir(mode=0o700)
        (wk.VLIB / name).symlink_to("private/" + name)
        (path / "profile.lock").touch(mode=0o600)
        profile = path / "profile"
        profile.mkdir(mode=0o700)
        for key in ("cookies-test", "local-storage-test", "indexeddb-test"):
            f = profile / key
            f.touch(mode=0o600)
            f.write_text(name)
        return path

    def test_backup_restore_and_purge(self):
        paths = [self.profile(name) for name in wk.NAMES]
        wk.backup(self.backup)
        self.assertEqual(self.backup.stat().st_mode & 0o777, 0o600)
        for p in paths:
            (p / "profile/cookies-test").write_text("changed")
        wk.apply_profiles(self.backup)
        for p in paths:
            for key in ("cookies-test", "local-storage-test", "indexeddb-test"):
                self.assertEqual((p / "profile" / key).read_text(), p.name)
        wk.apply_profiles()
        for p in paths:
            self.assertFalse(p.exists())
            self.assertFalse(os.path.lexists(wk.VLIB / p.name))
        self.assertTrue(self.backup.is_file(), "do not erase protected historical snapshots")

    def test_empty_snapshot_restores_absence(self):
        wk.backup(self.backup)
        path = self.profile(wk.NAMES[1])
        wk.apply_profiles(self.backup)
        self.assertFalse(path.exists())

    def test_locked_profile_refuses_capture(self):
        path = self.profile(wk.NAMES[0])
        with (path / "profile.lock").open("rb") as f:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaises(BlockingIOError):
                wk.backup(self.backup)
        self.assertFalse(self.backup.exists())

    def test_improper_alias_and_permissions_are_refused(self):
        path = self.profile(wk.NAMES[0])
        alias = wk.VLIB / path.name
        alias.unlink()
        alias.symlink_to(self.root)
        with self.assertRaises(ValueError):
            wk.backup(self.backup)
        alias.unlink()
        alias.symlink_to(path)
        path.chmod(0o755)
        with self.assertRaises(ValueError):
            wk.backup(self.backup)

    def test_invalid_archive_leaves_current_profile_intact(self):
        path = self.profile(wk.NAMES[0])
        self.backup.write_bytes(b"not an archive")
        with self.assertRaises(tarfile.TarError):
            wk.apply_profiles(self.backup)
        self.assertTrue((path / "profile/cookies-test").is_file())

    def test_unowned_paths_and_duplicate_records_refused(self):
        for names in (["unmanaged-source/file"], [wk.NAMES[0], wk.NAMES[0]]):
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w") as archive:
                for name in names:
                    t = tarfile.TarInfo(name)
                    t.type = tarfile.DIRTYPE
                    t.mode = 0o700
                    archive.addfile(t)
            buf.seek(0)
            with tarfile.open(fileobj=buf) as archive, self.assertRaises(ValueError):
                wk.inspect_archive(archive, wk.NAMES)

    def test_wrong_runtime_pin_has_no_side_effect(self):
        self.backup.write_bytes(b"wrong digest")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            wk.runtime_check(self.backup, True)
        self.assertFalse(wk.ROOTFS.exists())


if __name__ == "__main__":
    if os.geteuid() != 0:
        raise SystemExit("use sudo for isolated ownership tests")
    unittest.main(verbosity=2)
