"""Inspect local TCP listeners and publish a verified snapshot."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import socket
import sys
from tempfile import NamedTemporaryFile

import psutil


def snapshot() -> dict:
    observed = datetime.now(timezone.utc).isoformat()
    partial = sys.platform.startswith("linux") and os.geteuid() != 0

    names = {}
    rows = []
    for conn in psutil.net_connections(kind="tcp"):
        if conn.status != psutil.CONN_LISTEN:
            continue
        pid = conn.pid
        if pid is not None and pid not in names:
            try:
                names[pid] = psutil.Process(pid).name()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                names[pid] = None
        name = names.get(pid)
        partial |= name is None
        rows.append({"family": "IPv6" if conn.family == socket.AF_INET6 else "IPv4",
                     "address": conn.laddr.ip, "port": conn.laddr.port,
                     "pid": pid, "process": name})
    rows.sort(key=lambda row: (row["family"], row["address"], row["port"], row["pid"] or 0))
    return {"observed_at": observed, "partial": partial, "listeners": rows}


def export_report(report: dict, destination: Path) -> None:
    stream = NamedTemporaryFile(dir=destination.parent, mode="w", encoding="utf-8",
                               prefix=".shell-agent-", delete=False)
    staged = Path(stream.name)
    try:
        with stream:
            json.dump(report, stream, indent=2)
            stream.write("\n")
        if json.loads(staged.read_text(encoding="utf-8")) != report:
            raise ValueError("Staged report failed verification.")
        os.link(staged, destination)
    finally:
        staged.unlink(missing_ok=True)
