"""Read a bounded selection of workspace files without starting a shell."""

from fnmatch import fnmatchcase
import json
import os
from pathlib import Path
import re
import stat
from time import time_ns
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator
from pydantic_core import PydanticCustomError

from .listeners import pinned_workspace
from .log_archive import READ_FLAGS, local_file, source_identity


TEXT_BYTES = 64 * 1024
SEARCH_FILES = 100
SIZE_ENTRIES = 1000
OUTPUT_BYTES = 32 * 1024


def planned_workspace_path(value, info):
    workspace = (info.context or {}).get("workspace")
    if workspace is None:
        return value
    path = Path(value)
    if ".." in path.parts or (path.anchor and not path.is_relative_to(workspace)):
        raise PydanticCustomError("outside_workspace", "The proposed read target is outside the selected workspace.")
    return str(path.relative_to(workspace)) if path.anchor else value


WorkspaceReadPath = Annotated[str, AfterValidator(planned_workspace_path)]


class FileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["list", "largest", "tail", "search", "size", "env_keys", "names"]
    path: WorkspaceReadPath = "."
    limit: Annotated[int, Field(strict=True, gt=0, le=100)] = 20
    older_than_days: Annotated[int, Field(strict=True, ge=0)] | None = None
    pattern: str | None = None
    query: str | None = None

    @model_validator(mode="after")
    def validate_action(self):
        path = Path(self.path)
        if not self.path or ":" in self.path or "\x00" in self.path or path.anchor or ".." in path.parts:
            raise ValueError("Choose a relative workspace path without parent traversal.")
        if self.older_than_days is not None and self.action != "list":
            raise ValueError("Date filtering requires a directory listing.")
        if self.action == "search":
            if not self.query or len(self.query) > 256 or any(c in self.query for c in "\r\n\x00"):
                raise ValueError("Search requires one literal text fragment up to 256 characters.")
        elif self.query is not None:
            raise ValueError("Only search accepts a query.")
        if self.pattern is not None and (
            not self.pattern or self.action == "tail" or any(c in self.pattern for c in "/\\:\x00")
        ):
            raise ValueError("Use a filename pattern only for a directory selection.")
        return self


def explicit_size_glob(text):
    """Recognize a single positive extension filter on a file-size request."""
    match = re.search(
        r"(?:\b(?:all|only|the)\s+(?:regular\s+)?|(?:所有|仅|只统计|只计算|只计)\s*)"
        r"(\*?\.[a-z0-9][a-z0-9_-]*)(?=\s*(?:regular\s+)?(?:files?\b|常规文件|文件))",
        text, re.IGNORECASE,
    )
    if match is None or re.search(r"(?:\bnot\s+|\bexclude\s+|排除\s*|不含\s*)$",
                                  text[:match.start()], re.IGNORECASE):
        return None
    extension = match[1].lstrip("*")
    extensions = set(re.findall(r"(?<![A-Za-z0-9_\\/.])\*?(\.[a-z0-9][a-z0-9_-]*)(?![a-z0-9_.-])",
                               text, re.IGNORECASE))
    return "*" + extension if extensions == {extension} else None


def local_directory(info):
    return (stat.S_ISDIR(info.st_mode)
            and not (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT))


def target_directory(workspace, request):
    parts = Path(request.path).parts
    target = workspace
    for part in parts[:-1]:
        target /= part
        if not local_directory(target.lstat()):
            raise ValueError("Choose a workspace directory without links.")
    if parts:
        target /= parts[-1]
    info = target.lstat()
    if request.action not in {"tail", "env_keys"} and local_directory(info):
        return target, info, None
    if request.action in {"tail", "search", "env_keys"} and request.pattern is None and local_file(info):
        return target.parent, target.parent.stat(), target.name
    raise ValueError("Choose a regular workspace file or directory for the requested operation.")


def identity(info, *, fd=None):
    signature = source_identity(info, fd=fd)
    return signature[:-1] if os.name == "nt" and fd is None else signature


def select_files(folder, request, single_name):
    selected = []
    paths = (folder / single_name,) if single_name is not None else folder.iterdir()
    cutoff = time_ns() - request.older_than_days * 86400 * 10**9 if request.older_than_days is not None else None
    for path in paths:
        if request.pattern and not fnmatchcase(path.name, request.pattern):
            continue
        info = path.lstat()
        is_file = local_file(info)
        if cutoff is not None and (not is_file or info.st_mtime_ns >= cutoff):
            continue
        if request.action in {"tail", "search"} and re.search(r"(?:^|\.)env(?:\.|$)", path.name, re.I):
            raise ValueError("Use the key-only reader for environment files.")
        if is_file or (request.action == "list" and local_directory(info)):
            selected.append((path.name, is_file, identity(info)))
        elif single_name is not None:
            raise ValueError("Choose a regular file without links.")
    if request.action == "largest":
        selected.sort(key=lambda entry: (-entry[2][2], entry[0]))
    else:
        selected.sort(key=lambda entry: entry[0])
    if (request.action == "names" or cutoff is not None) and len(selected) > request.limit:
        raise ValueError("Selection exceeds the review limit. Narrow the scope.")
    if request.action == "search" and len(selected) > SEARCH_FILES:
        raise ValueError("Too many search targets. Choose a filename pattern or a single file.")
    result = selected if request.action == "search" else selected[:request.limit]
    if os.name == "nt" and request.action in {"search", "tail", "env_keys"}:
        # Windows path stat lacks the handle change time needed to recognize same-size rewrites.
        for index, (name, _, signature) in enumerate(result):
            with os.fdopen(open_windows_file(folder / name, access=0x80), "rb") as stream:
                fd = stream.fileno()
                info = os.fstat(fd)
                if not local_file(info) or identity(info) != signature:
                    raise ValueError("The file selection changed. Request a new review.")
                result[index] = (name, True, identity(info, fd=fd))
    return result


def reviewed_selection(directory, reviewed, request, single_name):
    if request.action != "size":
        with pinned_workspace(directory, reviewed) as pinned:
            return select_files(pinned, request, single_name)

    selected = []
    pending = [(directory, reviewed)]
    count = 0
    while pending:
        current, info = pending.pop()
        with pinned_workspace(current, info) as pinned:
            for item in pinned.iterdir():
                count += 1
                if count > SIZE_ENTRIES:
                    raise ValueError(f"Directory exceeds the {SIZE_ENTRIES}-entry review limit. Choose a smaller directory.")
                metadata = item.lstat()
                path = current / item.name
                if local_directory(metadata) and metadata.st_dev == reviewed.st_dev:
                    pending.append((path, metadata))
                elif local_file(metadata) and metadata.st_dev == reviewed.st_dev:
                    if not request.pattern or fnmatchcase(item.name, request.pattern):
                        selected.append((str(path.relative_to(directory)), True, identity(metadata)))
    return sorted(selected)


def open_readonly(path):
    if os.name != "nt":
        return os.open(path, READ_FLAGS)
    return open_windows_file(path, access=0x80000000)


def open_windows_file(path, *, access):
    import ctypes
    from ctypes import wintypes
    import msvcrt

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.restype = wintypes.HANDLE
    create.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    # Open the reparse point itself so a replacement link cannot redirect the read.
    handle = create(str(path), access, 7, None, 3, 0x00200000, None)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except OSError:
        kernel.CloseHandle(wintypes.HANDLE(handle))
        raise


def read_text(path, reviewed, *, tail):
    with os.fdopen(open_readonly(path), "rb") as stream:
        fd = stream.fileno()
        before = os.fstat(fd)
        initial = source_identity(before, fd=fd)
        if not local_file(before) or initial != reviewed:
            raise ValueError("A source file changed after review. Request a new approval.")
        offset = max(before.st_size - TEXT_BYTES, 0) if tail else 0
        stream.seek(offset)
        data = stream.read(TEXT_BYTES)
        if source_identity(os.fstat(fd), fd=fd) != initial:
            raise ValueError("A source file changed during reading. Request a new approval.")
    if b"\x00" in data:
        raise UnicodeError("Choose a UTF-8 text file.")
    if offset:
        data = data.partition(b"\n")[2]
    truncated = before.st_size > TEXT_BYTES
    if truncated and not tail:
        data = data[:data.rfind(b"\n") + 1]
    return data.decode("utf-8-sig").splitlines(), truncated


def file_results(folder, request, selected, *, single_name):
    rows = []
    partial = False
    skipped = 0
    if request.action == "size":
        return [{"file_count": len(selected), "total_bytes": sum(info[2] for _, _, info in selected)}], partial, skipped
    if request.action in {"list", "largest", "names"}:
        return [{"name": name, "kind": "file", "size": info[2]} if is_file else
                {"name": name, "kind": "directory"} for name, is_file, info in selected], partial, skipped
    for name, _, reviewed in selected:
        try:
            lines, truncated = read_text(folder / name, reviewed, tail=request.action == "tail")
        except UnicodeError:
            if single_name is not None:
                raise ValueError("Choose a UTF-8 text file.") from None
            skipped += 1
            continue
        partial |= truncated
        if request.action == "env_keys":
            if truncated:
                raise ValueError("Configuration exceeds the bounded reader limit.")
            for line in lines:
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                match = re.fullmatch(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z_0-9]*)\s*=(.*)", line)
                if not match:
                    raise ValueError("Expected simple KEY=value assignments.")
                value = match[2].strip()
                if value.startswith(("'", '"')):
                    quoted = re.fullmatch(r"""(['"])(.*?)\1\s*(?:#.*)?""", value)
                    if quoted is None:
                        raise ValueError("Expected a single-line quoted value.")
                    value = quoted[2]
                elif value.startswith("#"):
                    value = ""
                rows.append({"name": match[1], "empty": not value})
            continue
        if request.action == "tail":
            rows.extend({"file": name, "text": line} for line in lines[-request.limit:])
        else:
            rows.extend({"file": name, "line": index, "text": line}
                        for index, line in enumerate(lines, 1) if request.query in line)
            if len(rows) >= request.limit:
                return rows[:request.limit], True, skipped
    return rows, partial, skipped


def format_results(rows, partial, skipped):
    encoded = []
    budget = OUTPUT_BYTES - 128
    for row in rows:
        item = json.dumps(row)
        budget -= len(item) + 2
        if budget < 0:
            partial = True
            break
        encoded.append(item)
    return ('{"results": [' + ",\n".join(encoded) + '], "partial": ' + json.dumps(partial)
            + f', "non_utf8_files_skipped": {skipped}' + '}\n')
