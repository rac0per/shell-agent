"""Select and archive workspace logs without interpreting their contents."""

from hashlib import sha256
from pathlib import Path
import os
from shutil import copyfileobj
import stat
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile


READ_FLAGS = os.O_RDONLY | (os.O_BINARY if os.name == "nt" else os.O_NOFOLLOW | os.O_NONBLOCK)


class ArchiveCancelled(Exception):
    """The archive was cancelled before publication."""


def windows_change_time(fd):
    import ctypes
    from ctypes import wintypes
    import msvcrt

    class FileBasicInfo(ctypes.Structure):
        _fields_ = [
            ("creation_time", ctypes.c_longlong), ("last_access_time", ctypes.c_longlong),
            ("last_write_time", ctypes.c_longlong), ("change_time", ctypes.c_longlong),
            ("attributes", wintypes.DWORD),
        ]

    query = ctypes.WinDLL("kernel32", use_last_error=True).GetFileInformationByHandleEx
    query.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.POINTER(FileBasicInfo), wintypes.DWORD)
    query.restype = wintypes.BOOL
    basic = FileBasicInfo()
    if not query(msvcrt.get_osfhandle(fd), 0, ctypes.byref(basic), ctypes.sizeof(basic)):
        raise ctypes.WinError(ctypes.get_last_error())
    return basic.change_time


def source_identity(info, *, fd=None):
    # Older CPython releases expose creation time in st_ctime on Windows.
    changed = windows_change_time(fd) if os.name == "nt" and fd is not None else info.st_ctime_ns
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_nlink, changed)


def local_file(info):
    return (stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            and not (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT))


def select_logs(folder, start_ns, end_ns):
    sources = {}
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() == ".log" and not any(c in path.name for c in "\\:"):
            info = path.lstat()
            if local_file(info) and start_ns <= info.st_mtime_ns <= end_ns:
                identity = source_identity(info)
                if os.name == "nt":
                    with os.fdopen(os.open(path, READ_FLAGS), "rb") as stream:
                        opened = os.fstat(stream.fileno())
                        if not local_file(opened) or source_identity(opened)[:-1] != identity[:-1]:
                            raise ValueError("A log changed during selection. Retry the task.")
                        identity = source_identity(opened, fd=stream.fileno())
                sources[path.name] = identity
    return sources


def stream_digest(stream):
    digest = sha256()
    for block in iter(lambda: stream.read(256 * 1024), b""):
        digest.update(block)
    return digest.hexdigest()


def publish_archive(folder, filename, sources, start_ns, end_ns, cancelled):
    destination = folder / filename
    with NamedTemporaryFile(dir=folder, prefix=".shell-agent-", delete=False) as stream:
        staged = Path(stream.name)
    try:
        if select_logs(folder, start_ns, end_ns) != sources:
            raise ValueError("Log selection changed after review. Request a new approval.")
        with ZipFile(staged, "w", compression=ZIP_DEFLATED) as archive:
            for name, reviewed in sources.items():
                if cancelled is not None and cancelled():
                    raise ArchiveCancelled
                with os.fdopen(os.open(folder / name, READ_FLAGS), "rb") as source:
                    fd = source.fileno()
                    info = os.fstat(fd)
                    if not local_file(info) or source_identity(info, fd=fd) != reviewed:
                        raise ValueError("A log changed after review. Request a new approval.")
                    with archive.open(name, "w", force_zip64=True) as entry:
                        copyfileobj(source, entry)
                    if source_identity(os.fstat(fd), fd=fd) != reviewed:
                        raise ValueError("A log changed during archiving. Request a new approval.")
        with ZipFile(staged) as archive:
            entries = [(entry.filename, entry.file_size) for entry in archive.infolist()]
            if entries != [(name, info[2]) for name, info in sources.items()] or archive.testzip() is not None:
                raise ValueError("Staged archive failed verification.")
        if select_logs(folder, start_ns, end_ns) != sources:
            raise ValueError("Log selection changed during archiving. Request a new approval.")
        if cancelled is not None and cancelled():
            raise ArchiveCancelled
        with staged.open("rb") as source:
            info = os.fstat(source.fileno())
            proof = {"sha256": stream_digest(source), "file_id": [info.st_dev, info.st_ino]}
        os.link(staged, destination)
    except KeyboardInterrupt as error:
        if not destination.exists() or not destination.samefile(staged):
            raise ArchiveCancelled from error
    finally:
        staged.unlink(missing_ok=True)
    return proof
