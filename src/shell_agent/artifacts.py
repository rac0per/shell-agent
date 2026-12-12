"""Recognize affirmative requests for multiple built-in workflow artifacts."""

import os
import re

from .listeners import pinned_workspace
from .log_archive import local_file, source_identity, stream_digest
from .workspace_files import open_readonly


CLAUSES = re.compile(
    r'(?P<quoted>"[^"]*"|`[^`]*`|“[^”]*”|「[^」]*」)'
    r"|(?P<separator>[,，;；]|\b(?:and\s+then|and|then|plus|as\s+well\s+as)\b|然后|以及|并且|外加|加上|再(?=把|将|导出|归档|打包)"
    r"|和(?=\s*(?:本机|本地|TCP|日志|过去|最近|近)))", re.IGNORECASE,
)
CREATE = re.compile(r"\b(?:export|save|generate|create|produce|write|make)\b|导出|保存|存成|生成|写入|输出",
                    re.IGNORECASE)
NEGATED = re.compile(r"\b(?:do not|don't|never|without)\b|不要|无需|不用|不必", re.IGNORECASE)
ARCHIVE = re.compile(r"^(?:please\s+)?(?:archive|zip|package|bundle|compress)\b|打包|归档|压缩",
                     re.IGNORECASE)
TCP = re.compile(r"(?<![a-z0-9_])tcp(?![a-z0-9_])|\b(?:listeners?|listening\s+ports?)\b|监听|侦听",
                 re.IGNORECASE)
LOGS = re.compile(r"\b(?:logs?|logfiles?)\b|日志", re.IGNORECASE)
REPORT_LABEL = re.compile(r"\breport\b|报告|报表", re.IGNORECASE)
ARCHIVE_LABEL = re.compile(r"(?<![a-z0-9_.])zip(?![a-z0-9_])|\barchives?\b|压缩包|归档", re.IGNORECASE)
DESTINATION = re.compile(r"(?:\b(?:to|as|into|named|called)\s+|(?:为|成|到)\s*)$", re.IGNORECASE)
OUTPUT_REQUEST = re.compile(
    r"\b(?:need|want|would like|'d like|deliver|provide|produce|give me)\b|需要|想要|交付|给我", re.IGNORECASE,
)
INPUT_CONTEXT = re.compile(r"(?:\b(?:from|using|based on|instead of)\s+|(?:来源于|读取自|来自)\s*)$", re.IGNORECASE)
READ_ONLY = re.compile(
    r"^(?:(?:please|i (?:need|want) to)\s+)?(?:read|open|inspect|compare|check|verify|look at)\b"
    r"|^(?:请|我想|需要)?(?:读取|打开|核对|比较)",
    re.IGNORECASE,
)
FILENAME = re.compile(
    r'["`“「]([^"`”」<>:/\\\r\n]+\.(?:json|zip))["`”」]'
    r'|([^\s<>"`“”「」\'/:\\，。；、,;!?()]+\.(?:json|zip))(?=$|[\s.,;!?，。；、)"`”」])',
    re.IGNORECASE,
)
VERIFICATION = {
    "export": "report_read_back_and_published",
    "log_archive": "archive_read_back_and_published",
}
LABELS = {"export": "TCP listener JSON report", "log_archive": "log ZIP archive"}


def output_clauses(request):
    start = 0
    for match in CLAUSES.finditer(request):
        if match["separator"] is not None:
            yield request[start:match.start()].strip()
            start = match.end()
    yield request[start:].strip()


def named_outputs(clause):
    for match in FILENAME.finditer(clause):
        prefix = clause[:match.start()]
        explicit = bool(DESTINATION.search(prefix))
        if explicit or not (INPUT_CONTEXT.search(prefix) or READ_ONLY.search(prefix) and not CREATE.search(prefix)):
            yield match[1] or match[2], explicit


def required_named_pair(clauses):
    """Collect named deliverables independently of the imperative clause grammar."""
    affirmative = [clause for clause in clauses if not NEGATED.search(clause)]
    text = " ".join(affirmative)
    if not (TCP.search(text) and LOGS.search(text) and (OUTPUT_REQUEST.search(text) or CREATE.search(text))):
        return []
    candidates = []
    for clause in affirmative:
        for filename, _ in named_outputs(clause):
            operation = "export" if filename.casefold().endswith(".json") else "log_archive"
            candidates.append((operation, filename))
    return candidates if {operation for operation, _ in candidates} == set(VERIFICATION) else []


def requested_artifacts(request):
    """Treat clear output clauses as requirements while leaving execution to the planner."""
    requirements = []
    shared_creation = False
    clauses = list(output_clauses(request))
    for clause in clauses:
        if NEGATED.search(clause) or (READ_ONLY.search(clause) and not CREATE.search(clause)):
            shared_creation = False
            continue
        creates = bool(CREATE.search(clause) or OUTPUT_REQUEST.search(clause))
        if TCP.search(clause) and (creates or shared_creation and REPORT_LABEL.search(clause)):
            operation, extension = "export", ".json"
        elif LOGS.search(clause) and (
            ARCHIVE.search(clause) or (creates or shared_creation) and ARCHIVE_LABEL.search(clause)
        ):
            operation, extension = "log_archive", ".zip"
        else:
            bare_name = FILENAME.fullmatch(clause.rstrip(".。")) if shared_creation else None
            if bare_name and requirements:
                name = bare_name[1] or bare_name[2]
                if name.casefold().endswith(extension):
                    requirements.append((operation, name))
                    continue
            shared_creation = creates
            continue
        names = [(name, explicit) for name, explicit in named_outputs(clause) if name.casefold().endswith(extension)]
        destinations = [name for name, explicit in names if explicit]
        requirements.extend((operation, name) for name in destinations or [name for name, _ in names] or [None])
        shared_creation = True
    named_pair = required_named_pair(clauses)
    if named_pair:
        # A named output is more specific than the same workflow's generic requirement.
        requirements = named_pair + [(operation, name) for operation, name in requirements if name is not None]
    unique = list(dict.fromkeys(requirements))
    return unique if len(unique) > 1 else []


def publication_matches(workspace, result):
    proof = result["publication"]
    try:
        directory = workspace.stat()
        if [directory.st_dev, directory.st_ino] != proof["directory_id"]:
            return False
        with pinned_workspace(workspace, directory) as pinned:
            target = pinned / result["artifact"]
            with os.fdopen(open_readonly(target), "rb") as stream:
                fd = stream.fileno()
                initial = os.fstat(fd)
                if not local_file(initial) or [initial.st_dev, initial.st_ino] != proof["file_id"]:
                    return False
                identity = source_identity(initial, fd=fd)
                return (stream_digest(stream) == proof["sha256"]
                        and identity == source_identity(os.fstat(fd), fd=fd)
                        and os.path.samestat(initial, target.lstat()))
    except (ValueError, OSError):
        return False


def missing_artifacts(requirements, observed, workspace, *, final=False):
    if not requirements and not final:
        return []
    published = {}
    missing = []
    for result in observed:
        operation = result["operation"]
        filename = result.get("artifact")
        if operation in VERIFICATION and filename and result.get("verification") == VERIFICATION[operation]:
            if publication_matches(workspace, result):
                published.setdefault(operation, set()).add(filename)
            elif final:
                missing.append(filename)
    for operation, filename in sorted(requirements, key=lambda item: item[1] is None):
        available = published.get(operation, set())
        if filename is None and available:
            available.pop()
        elif filename in available:
            available.remove(filename)
        else:
            missing.append(filename or LABELS[operation])
    return list(dict.fromkeys(missing))
