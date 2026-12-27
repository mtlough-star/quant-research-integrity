"""POSIX no-follow descriptor traversal. Fail closed on unsupported platforms."""
import hashlib
import os
import stat
import unicodedata
from pathlib import Path, PurePosixPath
from .result import InvalidInput

def relative_path(value):
    if type(value) is not str or not value or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise InvalidInput("UNSAFE_PATH")
    if "\\" in value or ":" in value or value.startswith("/") or unicodedata.normalize("NFC", value) != value:
        raise InvalidInput("UNSAFE_PATH")
    parts = value.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise InvalidInput("UNSAFE_PATH")
    return str(PurePosixPath(value))

def inventory(values, *, allow_empty=False):
    if isinstance(values, (str, bytes, dict)):
        raise InvalidInput("INVALID_INVENTORY")
    vals = [relative_path(x) for x in values]
    if (not vals and not allow_empty) or len(set(x.casefold() for x in vals)) != len(vals):
        raise InvalidInput("EMPTY_OR_DUPLICATE_PATHS")
    return sorted(vals)

def _supported():
    if not all(hasattr(os, x) for x in ("O_NOFOLLOW", "O_DIRECTORY", "O_NONBLOCK")) or os.open not in os.supports_dir_fd:
        raise InvalidInput("SAFE_RESOLUTION_UNSUPPORTED")

def _root(root):
    _supported()
    p = Path(root).absolute()
    if ".." in p.parts:
        raise InvalidInput("UNSAFE_ROOT")
    fd = os.open(p.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in p.parts[1:]:
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd); fd = nxt
        return fd
    except BaseException:
        os.close(fd)
        raise

def _open_file(root_fd, name):
    parts = relative_path(name).split("/")
    fd = os.dup(root_fd)
    try:
        for part in parts[:-1]:
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd); fd = nxt
        before = os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise InvalidInput("NONREGULAR_OR_HARDLINK")
        opened = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        try:
            if _identity(before) != _identity(os.fstat(opened)):
                raise InvalidInput("ARTIFACT_CHANGED_DURING_OPEN")
            return opened
        except BaseException:
            os.close(opened)
            raise
    finally:
        os.close(fd)

def _identity(st):
    return st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_nlink

def fingerprint(root, name):
    name = relative_path(name)
    root_fd = _root(root)
    fd = None
    try:
        fd = _open_file(root_fd, name)
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise InvalidInput("NONREGULAR_OR_HARDLINK")
        h = hashlib.sha256()
        size = 0
        with os.fdopen(os.dup(fd), "rb") as stream:
            while size < before.st_size:
                chunk = stream.read(min(1024 * 1024, before.st_size - size))
                if not chunk:
                    break
                h.update(chunk); size += len(chunk)
            if stream.read(1):
                raise InvalidInput("ARTIFACT_CHANGED_DURING_READ")
        after = os.fstat(fd)
        verify_fd = _open_file(root_fd, name)
        try:
            current = os.fstat(verify_fd)
        finally:
            os.close(verify_fd)
        # Check the originally named root still resolves to the opened root.
        current_root = _root(root)
        try:
            a, b = os.fstat(root_fd), os.fstat(current_root)
            same_root = (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)
        finally:
            os.close(current_root)
        if not same_root or _identity(before) != _identity(after) or _identity(before) != _identity(current) or size != before.st_size:
            raise InvalidInput("ARTIFACT_CHANGED_DURING_READ")
        return {"path": name, "size": size, "sha256": h.hexdigest()}
    finally:
        if fd is not None: os.close(fd)
        os.close(root_fd)
