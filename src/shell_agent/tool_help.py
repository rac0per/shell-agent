"""Validate requests and option evidence for a named, installed tool."""
import os
from pathlib import Path
import re

from pydantic import BaseModel, ConfigDict, field_validator


class ToolRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    program: str
    subcommand: str | None = None

    @field_validator("program")
    @classmethod
    def valid_program(cls, value):
        if any(char in value for char in "\x00\r\n") or not (
            Path(value).is_absolute() or re.fullmatch(r"[\w][\w.+-]*", value)
        ):
            raise ValueError("Name a tool or provide its absolute executable path.")
        return value

    @field_validator("subcommand")
    @classmethod
    def valid_subcommand(cls, value):
        if value is not None and not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", value):
            raise ValueError("Provide one literal subcommand name.")
        return value


def explicitly_named(request, name):
    flags = re.IGNORECASE if os.name == "nt" else 0
    return re.search(r"(?<![A-Za-z0-9_.+/\\-])" + re.escape(name) + r"(?![A-Za-z0-9_.+/\\-])", request, flags) is not None


def binary_fingerprint(path):
    try:
        info = path.stat()
    except OSError:
        return None
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def approved_tool_arguments(argv, executable, subcommand, help_text):
    if Path(argv[0]) != executable or (subcommand and argv[1:2] != [subcommand]):
        raise ValueError("The proposal changed the inspected executable or subcommand.")
    documented = set(re.findall(r"(?<![\w-])(?:--[A-Za-z0-9][\w-]*|-[A-Za-z0-9])(?![\w-])", help_text))
    for argument in argv[2 if subcommand else 1:]:
        if argument == "--":
            break
        if argument.startswith("-") and argument != "-" and argument.split("=", 1)[0] not in documented:
            raise ValueError("The proposed option was not listed in the installed tool's help.")
    return [str(executable), *argv[1:]]
