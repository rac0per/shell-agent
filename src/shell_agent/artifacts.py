"""Recognize affirmative requests for multiple built-in workflow artifacts."""

import re


CLAUSES = re.compile(
    r'(?P<quoted>"[^"]*"|`[^`]*`|“[^”]*”|「[^」]*」)'
    r"|(?P<separator>[,，;；]|\b(?:and\s+then|and|then|as\s+well\s+as)\b|然后|以及|并且|再(?=把|将|导出|归档|打包)"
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
ARCHIVE_LABEL = re.compile(r"(?<![a-z0-9_])zip(?![a-z0-9_])|\barchives?\b|压缩包|归档", re.IGNORECASE)
DESTINATION = re.compile(r"(?:\b(?:to|as|into|named|called)\s+|(?:为|成|到)\s*)$", re.IGNORECASE)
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


def requested_artifacts(request):
    """Treat clear output clauses as requirements while leaving execution to the planner."""
    requirements = []
    shared_creation = False
    for clause in output_clauses(request):
        if NEGATED.search(clause):
            shared_creation = False
            continue
        creates = bool(CREATE.search(clause))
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
        names = [(match[1] or match[2], bool(DESTINATION.search(clause[:match.start()])))
                 for match in FILENAME.finditer(clause) if (match[1] or match[2]).casefold().endswith(extension)]
        destinations = [name for name, explicit in names if explicit]
        requirements.extend((operation, name) for name in destinations or [name for name, _ in names] or [None])
        shared_creation = True
    unique = list(dict.fromkeys(requirements))
    return unique if len(unique) > 1 else []


def missing_artifacts(requirements, observed, workspace):
    if not requirements:
        return []
    published = {}
    for result in observed:
        operation = result["operation"]
        filename = result.get("artifact")
        if operation in VERIFICATION and filename and result.get("verification") == VERIFICATION[operation]:
            path = workspace / filename
            if path.is_file() and not path.is_symlink():
                published.setdefault(operation, set()).add(filename)

    missing = []
    for operation, filename in sorted(requirements, key=lambda item: item[1] is None):
        available = published.get(operation, set())
        if filename is None and available:
            available.pop()
        elif filename in available:
            available.remove(filename)
        else:
            missing.append(filename or LABELS[operation])
    return missing
