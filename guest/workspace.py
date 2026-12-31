"""File operations for Cove Live. Operate relative to an opened Projects directory."""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import secrets
import stat
import threading

LIMIT = 512 * 1024
DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
WRITE_LOCK = threading.Lock()


class Conflict(Exception):
    pass


def parts(path):
    if not isinstance(path, str) or len(path) > 1536:
        raise ValueError("Invalid path")
    items = path.split("/") if path else []
    for part in items:
        if (part.startswith(".") or not part.strip() or len(part.encode()) > 255
                or "\\" in part or any(not c.isprintable() for c in part)):
            raise ValueError("Use a visible name without slashes or control characters.")
    return items


@contextmanager
def directory(root, path):
    fd = os.open(root, DIRECTORY)
    try:
        for part in parts(path):
            child = os.open(part, DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def stamp(data):
    return hashlib.sha256(data).hexdigest()


def checked(info):
    return stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.getuid()


def read_at(fd, name):
    if not checked(os.stat(name, dir_fd=fd, follow_symlinks=False)):
        raise ValueError("Only regular files owned by you are supported.")
    stream = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    with os.fdopen(stream, "rb") as f:
        info = os.fstat(f.fileno())
        if not checked(info):
            raise ValueError("This file changed. Refresh the folder.")
        data = f.read(LIMIT+1)
        if len(data) > LIMIT or b"\0" in data:
            raise ValueError("Open binary files and files over 512 KiB in Linux Files.")
        try:
            text = data.decode("utf-8")
        except UnicodeError:
            raise ValueError("Open non-UTF-8 files in Linux Files.") from None
        return text, stamp(data), info


def file_parts(path):
    if not parts(path):
        raise ValueError("Enter a filename.")
    folder, _, name = path.rpartition("/")
    return folder, name


def read(root, path):
    folder, name = file_parts(path)
    with directory(root, folder) as fd:
        text, version, _ = read_at(fd, name)
    return dict(text=text, version=version)


def write(root, path, text, expected):
    folder, name = file_parts(path)
    if not isinstance(text, str) or "\0" in text or len(text.encode()) > LIMIT:
        raise ValueError("Use a UTF-8 text file up to 512 KiB.")
    data = text.encode()
    with WRITE_LOCK, directory(root, folder) as fd:
        mode = 0o600
        if expected is not None:
            try:
                _, current, info = read_at(fd, name)
            except FileNotFoundError:
                raise Conflict("This file was removed. Save a copy.") from None
            if not secrets.compare_digest(current, expected):
                raise Conflict("This file changed on disk. Reload it or save a copy.")
            mode = info.st_mode & 0o777
        tmp = ".cove-" + secrets.token_hex(12)
        stream = os.open(tmp, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600, dir_fd=fd)
        try:
            with os.fdopen(stream, "wb") as f:
                f.write(data)
                f.flush()
                os.fchmod(f.fileno(), mode)
                os.fsync(f.fileno())
            if expected is None:
                os.link(tmp, name, src_dir_fd=fd, dst_dir_fd=fd)
            else:
                now = os.stat(name, dir_fd=fd, follow_symlinks=False)
                if (info.st_ino, info.st_ctime_ns) != (now.st_ino, now.st_ctime_ns):
                    raise Conflict("The file changed during save. Reload or save a copy.")
                os.replace(tmp, name, src_dir_fd=fd, dst_dir_fd=fd)
            os.fsync(fd)
        finally:
            try:
                os.unlink(tmp, dir_fd=fd)
            except FileNotFoundError:
                pass
    return dict(version=stamp(data))


def mkdir(root, path):
    folder, name = file_parts(path)
    with directory(root, folder) as fd:
        os.mkdir(name, mode=0o700, dir_fd=fd)
    return {}


def listing(root, path):
    rows = []
    with directory(root, path) as fd:
        for name in os.listdir(fd):
            try:
                parts(name)
                info = os.stat(name, dir_fd=fd, follow_symlinks=False)
            except (ValueError, OSError):
                continue
            folder = stat.S_ISDIR(info.st_mode)
            if folder or checked(info):
                rows.append(dict(name=name, folder=folder, size=info.st_size, time=int(info.st_mtime*1000)))
    rows.sort(key=lambda item: (not item["folder"], item["name"].casefold()))
    return dict(items=rows[:2000], total=len(rows))


def preview(root, path):
    import base64
    folder, name = file_parts(path)
    with directory(root,folder) as fd:
        if not checked(os.stat(name, dir_fd=fd, follow_symlinks=False)):
            raise ValueError("Only regular images can be previewed.")
        stream = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        with os.fdopen(stream, "rb") as f:
            if not checked(os.fstat(stream)):
                raise ValueError("Unavailable image.")
            data = f.read(5*1024**2+1)
    if len(data)>5*1024**2:
        raise ValueError("Open images over 5 MiB in Linux Files.")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        kind = "png"
    elif data.startswith(b"\xff\xd8\xff"):
        kind = "jpeg"
    else:
        raise ValueError("Choose a PNG or JPEG image.")
    return "data:image/"+kind+";base64,"+base64.b64encode(data).decode()
