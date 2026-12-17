#!/usr/bin/env python3
"""Root-only, offline WebKit component and StateDirectory lifecycle for R7-P4."""
import argparse
import contextlib
import fcntl
import gzip
import hashlib
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile

VLIB = Path("/var/lib")
PRIVATE = VLIB / "private"
ROOTFS = Path("/opt/csqtt-core/browser/rootfs")
NAMES = ("csqtt-core-vk-auto", "csqtt-core-vk-manual", "csqtt-core-vk-auto-2", "csqtt-core-vk-manual-2")
PIN = "664dafc082eaa50e6ca4f6cd554368529bca301e65385425ab5189e18437fc59"
MARKER = ".csqtt-r7-p4-rootfs-sha256"
REQUIRED = ("usr/bin/Xvfb", "usr/bin/x11vnc", "usr/bin/python3")
MAX_BYTES = 2 * 1024**3

def require(test, error):
    if not test:
        raise ValueError(error)

def available(p):
    return os.path.lexists(p)

def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def lmode(p):
    return p.lstat().st_mode

def private_root(create=False):
    if not available(PRIVATE):
        if not create:
            return False
        PRIVATE.mkdir(mode=0o700)
    st = PRIVATE.lstat()
    require(stat.S_ISDIR(st.st_mode) and st.st_uid == st.st_gid == 0
            and not st.st_mode & 0o077, "unsafe systemd private state directory")
    return True

def walk_profile(p, dev):
    st = p.lstat()
    require(st.st_dev == dev and not os.path.ismount(p), "profile contains a mount")
    require(not st.st_mode & 0o077, "profile contains group/other-accessible data")
    if stat.S_ISDIR(st.st_mode):
        for child in sorted(p.iterdir()):
            yield from walk_profile(child, dev)
    else:
        require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, "profile contains an unsafe file")
    yield p

@contextlib.contextmanager
def profiles_locked():
    has_private = private_root()
    with contextlib.ExitStack() as locks:
        states = {}
        for name in NAMES:
            path, alias = PRIVATE / name, VLIB / name
            if available(alias):
                require(alias.is_symlink() and os.readlink(alias) in
                        (str(path), "private/" + name), "unexpected systemd profile alias")
                require(alias.lstat().st_uid == 0, "unexpected profile alias owner")
            if not has_private or not available(path):
                continue
            st = path.lstat()
            require(stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o700
                    and not os.path.ismount(path), "unsafe profile state directory")
            lock = path / "profile.lock"
            if available(lock):
                fd = os.open(lock, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
                locks.callback(os.close, fd)
                fl = os.fstat(fd)
                require(stat.S_ISREG(fl.st_mode) and fl.st_nlink == 1, "unsafe WebKit lock")
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            trees = list(walk_profile(path, st.st_dev))
            states[name] = (path, trees)
        yield states

def clean_name(name, roots):
    p = PurePosixPath(name)
    require(not p.is_absolute() and p.parts and p.parts[0] in roots
            and ".." not in p.parts and p.as_posix() == name.rstrip("/")
            and all(ord(c) >= 32 and ord(c) != 127 for c in name), "unsafe archive member path")
    return p

def inspect_archive(archive, roots, allow_runtime_links=False):
    seen = {}; total = 0
    for m in archive:
        p = clean_name(m.name, roots)
        require(p not in seen and len(seen) < 100000, "duplicate or excessive archive members")
        require(m.isdir() or m.isreg() or (allow_runtime_links and (m.issym() or m.islnk())),
                "unsupported archive member type")
        require(0 <= m.size <= MAX_BYTES and 0 <= m.uid <= 2**31-1 and 0 <= m.gid <= 2**31-1,
                "invalid archive metadata")
        total += m.size
        require(total <= MAX_BYTES, "expanded archive too large")
        if not allow_runtime_links:
            require(not m.mode & 0o7077, "unsafe profile archive permissions")
        seen[p] = m
    for p, m in seen.items():
        parents = [seen.get(k) for k in p.parents if k.parts]
        require(all(k is not None and k.isdir() for k in parents), "archive member has a non-directory ancestor")
        if p.name in roots and len(p.parts) == 1:
            require(m.isdir(), "archive root must be a directory")
        if m.islnk():
            dest = clean_name(m.linkname, roots)
            require(dest in seen and seen[dest].isreg(), "unsafe runtime hard link")
        # Absolute symlinks are legitimate Debian links inside this chroot. They
        # are not followed on extraction or during host-side preflight.
        if m.issym():
            require(m.linkname and all(ord(c) >= 32 for c in m.linkname), "unsafe runtime symlink")
            depth = 1 if m.linkname.startswith("/") else len(p.parts) - 1
            for part in PurePosixPath(m.linkname).parts:
                if part in ("", "/", "."):
                    continue
                depth += -1 if part == ".." else 1
                require(depth >= 1, "runtime symlink would leave the chroot")
    return seen

def unpack_profiles(src, to):
    with tarfile.open(src, "r:gz") as t:
        members = inspect_archive(t, NAMES)
        dirs = []
        for p, m in sorted(members.items(), key=lambda item: len(item[0].parts)):
            path = to / p
            if m.isdir():
                path.mkdir(mode=0o700)
                dirs.append((path, m))
            else:
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                with os.fdopen(fd, "wb") as out, t.extractfile(m) as data:
                    shutil.copyfileobj(data, out)
                    os.fchown(out.fileno(), m.uid, m.gid)
                    os.fchmod(out.fileno(), m.mode)
                os.utime(path, (m.mtime, m.mtime), follow_symlinks=False)
        for path, m in reversed(dirs):
            os.chown(path, m.uid, m.gid, follow_symlinks=False)
            os.chmod(path, m.mode)
            os.utime(path, (m.mtime, m.mtime), follow_symlinks=False)

def backup(dst):
    with profiles_locked() as states:
        # Store absence too: an empty, valid archive means neither profile existed.
        need = sum(entry.lstat().st_blocks * 512 for _, entries in states.values() for entry in entries)
        require(shutil.disk_usage(dst.parent).free > need + 16 * 1024**2, "insufficient space for profile snapshot")
        fd, tmp = tempfile.mkstemp(prefix=".vk-profiles-", dir=dst.parent)
        try:
            with os.fdopen(fd, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as zipped:
                with tarfile.open(fileobj=zipped, mode="w|") as t:
                    for name, (path, entries) in states.items():
                        for entry in entries:
                            t.add(entry, arcname=str(Path(name) / entry.relative_to(path)), recursive=False)
            with tarfile.open(tmp, "r:gz") as t:
                inspect_archive(t, NAMES)
            os.replace(tmp, dst)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

def apply_profiles(src=None):
    private_root(create=True)
    with profiles_locked() as states, tempfile.TemporaryDirectory(prefix=".csqtt-vk-", dir=PRIVATE) as work:
        stage = Path(work)
        fresh, past = stage / "new", stage / "old"
        fresh.mkdir(mode=0o700); past.mkdir(mode=0o700)
        if src is not None:
            unpack_profiles(src, fresh)
        removed, added = [], []
        try:
            for name in NAMES:
                dest = PRIVATE / name
                if name in states:
                    dest.rename(past / name)
                    removed.append(name)
                if (fresh / name).is_dir():
                    (fresh / name).rename(dest)
                    added.append(name)
            # On purge remove only the known matching symlinks, never external paths.
            # Restore leaves systemd to recreate aliases if they are absent.
            if src is None:
                for name in NAMES:
                    (VLIB / name).unlink(missing_ok=True)
        except Exception:
            for name in reversed(added):
                (PRIVATE / name).rename(fresh / name)
            for name in reversed(removed):
                (past / name).rename(PRIVATE / name)
            raise

def safe_parent(p, create=False):
    for parent in reversed(p.parents):
        if not available(parent) and create:
            parent.mkdir(mode=0o755)
        if not available(parent):
            return False
        st = parent.lstat()
        require(stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o022,
                "unsafe runtime parent directory")
    return True

def root_present():
    if not safe_parent(ROOTFS) or not available(ROOTFS):
        return False
    st = ROOTFS.lstat()
    require(stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o022,
            "unsafe existing runtime path")
    return True

def runtime_check(path, mutation=False):
    if path is None:
        return runtime_checked(None, mutation)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as src:
        st = os.fstat(fd)
        require(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o022,
                "offline runtime archive must be root-owned and not writable by others")
        require(hashlib.file_digest(src, "sha256").hexdigest() == PIN,
                "incorrect offline WebKit runtime SHA-256")
        src.seek(0)
        return runtime_checked(src, mutation)

def runtime_checked(src, mutation):
    exists = root_present()
    mark = ROOTFS / MARKER
    if exists and available(mark):
        st = mark.lstat()
        require(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and stat.S_IMODE(st.st_mode) == 0o444
                and mark.read_text() == PIN + "\n", "untrusted registration of existing WebKit runtime")
        for member in REQUIRED:
            require(available(ROOTFS / member), "registered WebKit runtime is incomplete")
        return
    require(src is not None, "pass --webkit-archive with the pinned offline WebKit runtime")
    with tarfile.open(fileobj=src, mode="r:gz") as t:
        members = inspect_archive(t, ("rootfs",), True)
        require(all(PurePosixPath("rootfs") / k in members for k in REQUIRED), "offline WebKit runtime is incomplete")
        require(PurePosixPath("rootfs") / MARKER not in members, "unexpected registration in runtime archive")
        if exists:
            # Adopt only an unchanged manually unpacked P3 tree, with no extras,
            # using lstat before any read of a regular path.
            for p, m in members.items():
                target = ROOTFS.parent / p
                st = target.lstat()
                if m.isdir():
                    require(stat.S_ISDIR(st.st_mode), "existing WebKit runtime tree differs")
                elif m.issym():
                    require(stat.S_ISLNK(st.st_mode) and os.readlink(target) == m.linkname,
                            "existing WebKit runtime link differs")
                else:
                    require(stat.S_ISREG(st.st_mode), "existing WebKit runtime file differs")
                    actual_member = members[PurePosixPath(m.linkname)] if m.islnk() else m
                    with t.extractfile(actual_member) as f:
                        require(digest(target) == hashlib.file_digest(f, "sha256").hexdigest(),
                                "existing WebKit runtime contents differ")
                require(st.st_uid == m.uid and st.st_gid == m.gid
                        and (m.issym() or stat.S_IMODE(st.st_mode) == m.mode),
                        "existing WebKit runtime permissions differ")
            present = sum(1 + len(files) + sum((Path(parent) / d).is_symlink() for d in dirs)
                          for parent, dirs, files in os.walk(ROOTFS, followlinks=False))
            require(present == len(members), "existing WebKit runtime contains unexpected files")
    if not mutation:
        return
    if exists:
        fd = os.open(mark, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o444)
        with os.fdopen(fd, "w") as out:
            out.write(PIN + "\n")
        return
    safe_parent(ROOTFS, create=True)
    need = sum(m.size for m in members.values() if m.isreg())
    require(shutil.disk_usage(ROOTFS.parent).free > need + 128 * 1024**2, "insufficient space for WebKit runtime")
    with tempfile.TemporaryDirectory(prefix=".webkit-r7-p4-", dir=ROOTFS.parent) as tmp:
        # GNU tar preserves exact Debian owners, modes, links and file times.
        # The input is the pinned immutable bytes and all members were validated.
        src.seek(0)
        subprocess.run(["tar", "-xzpf", "-", "--numeric-owner", "-C", tmp], stdin=src, check=True)
        staged = Path(tmp) / "rootfs"
        marker = staged / MARKER
        marker.write_text(PIN + "\n")
        marker.chmod(0o444)
        require(not available(ROOTFS), "runtime destination changed while staging")
        staged.rename(ROOTFS)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("op", choices=("backup", "verify", "restore", "purge", "runtime-check", "runtime-install"))
    parser.add_argument("file", nargs="?", type=Path)
    a = parser.parse_args()
    require(os.geteuid() == 0, "WebKit lifecycle must run as root")
    if a.op in ("backup", "verify", "restore"):
        require(a.file is not None, "profile archive path required")
    if a.op == "backup":
        backup(a.file)
    elif a.op == "verify":
        with tarfile.open(a.file, "r:gz") as t:
            inspect_archive(t, NAMES)
    elif a.op == "restore":
        apply_profiles(a.file)
    elif a.op == "purge":
        apply_profiles()
    else:
        runtime_check(a.file, a.op == "runtime-install")

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, tarfile.TarError, subprocess.SubprocessError) as err:
        # Never output profile paths, which can expose visited domains.
        reason = str(err) if isinstance(err, ValueError) else type(err).__name__
        print("WebKit lifecycle refused: " + reason, file=sys.stderr)
        sys.exit(1)
