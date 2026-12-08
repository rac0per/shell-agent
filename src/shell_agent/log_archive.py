"""Select and archive workspace logs without interpreting their contents."""

from pathlib import Path
import os
from shutil import copyfileobj
import stat
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile


READ_FLAGS = os.O_RDONLY | (os.O_BINARY if os.name == "nt" else os.O_NOFOLLOW | os.O_NONBLOCK)


class ArchiveCancelled(Exception):
    """The archive was cancelled before publication."""


def source_identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_nlink, info.st_ctime_ns)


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
                    # Only the open handle reports NTFS change time consistently.
                    with os.fdopen(os.open(path, READ_FLAGS), "rb") as stream:
                        opened = os.fstat(stream.fileno())
                    if not local_file(opened) or source_identity(opened)[:-1] != identity[:-1]:
                        raise ValueError("A log changed during selection. Retry the task.")
                    identity = source_identity(opened)
                sources[path.name] = identity
    return sources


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
                    info = os.fstat(source.fileno())
                    if not local_file(info) or source_identity(info) != reviewed:
                        raise ValueError("A log changed after review. Request a new approval.")
                    with archive.open(name, "w", force_zip64=True) as entry:
                        copyfileobj(source, entry)
                    if source_identity(os.fstat(source.fileno())) != reviewed:
                        raise ValueError("A log changed during archiving. Request a new approval.")
        with ZipFile(staged) as archive:
            entries = [(entry.filename, entry.file_size) for entry in archive.infolist()]
            if entries != [(name, info[2]) for name, info in sources.items()] or archive.testzip() is not None:
                raise ValueError("Staged archive failed verification.")
        if select_logs(folder, start_ns, end_ns) != sources:
            raise ValueError("Log selection changed during archiving. Request a new approval.")
        if cancelled is not None and cancelled():
            raise ArchiveCancelled
        os.link(staged, destination)
    except KeyboardInterrupt as error:
        if not destination.exists() or not destination.samefile(staged):
            raise ArchiveCancelled from error
    finally:
        staged.unlink(missing_ok=True)
