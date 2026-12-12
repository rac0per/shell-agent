"""Download one explicitly named public HTTPS resource without ambient credentials."""
from contextlib import contextmanager
import http.client
import ipaddress
import queue
import re
import socket
import ssl
import threading
import time
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict

from .windows_sandbox import EXPORT_LIMIT


TIME_LIMIT = 15
URL_TOKEN = re.compile(r"""https://[^\s<>"'`，。；、]+""")


class FetchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    url: str
    destination: str

    def validate_scope(self, request):
        urls = [m.group() for m in URL_TOKEN.finditer(request)]
        if self.url not in urls and self.url not in [url.rstrip(").,;") for url in urls]:
            raise ValueError("Include the exact HTTPS URL in the request.")
        names = URL_TOKEN.sub(" ", request)
        if not re.search(r"(?<![\w./\\-])" + re.escape(self.destination) + r"(?![\w/\\-]|\.[\w-])",
                         names, flags=re.ASCII):
            raise ValueError("Name the new workspace file separately from the URL.")
        return parse_url(self.url)


def parse_url(url):
    if not url.isascii() or any(ch.isspace() or not ch.isprintable() for ch in url) or "\\" in url:
        raise ValueError("Use an ASCII HTTPS URL with percent-encoded path characters.")
    parts = urlsplit(url)
    if (parts.scheme != "https" or not parts.hostname or parts.username is not None
            or parts.fragment or "%" in parts.netloc or parts.port == 0):
        raise ValueError("Use an HTTPS URL without credentials, fragments, or an interface identifier.")
    return parts


def public_ip(value):
    ip = ipaddress.ip_address(value)
    if not ip.is_global or ip.is_multicast or ip.is_reserved:
        return False
    if ip.version == 6:
        return (ip in ipaddress.ip_network("2000::/3") and ip.sixtofour is None and ip.teredo is None
                and ip not in ipaddress.ip_network("2001::/23") and ip not in ipaddress.ip_network("3fff::/20"))
    return ip not in ipaddress.ip_network("192.0.0.0/24")


def remaining(deadline, cancelled):
    if cancelled and cancelled():
        raise InterruptedError("Download cancelled.")
    seconds = deadline - time.monotonic()
    if seconds <= 0:
        raise TimeoutError("Download time limit exceeded.")
    return seconds


def resolve_public(host, port, deadline, cancelled):
    # OS name resolution does not take a timeout. Only the caller may connect.
    result = queue.Queue(maxsize=1)

    def resolve():
        try:
            result.put(socket.getaddrinfo(host, port, type=socket.SOCK_STREAM))
        except OSError as error:
            result.put(error)

    threading.Thread(target=resolve, daemon=True).start()
    while True:
        try:
            addresses = result.get(timeout=min(0.1, remaining(deadline, cancelled)))
            break
        except queue.Empty:
            continue
    if isinstance(addresses, OSError):
        raise addresses
    if not addresses or not all(public_ip(item[4][0]) for item in addresses):
        raise ValueError("Downloads require a public Internet address.")
    family, _, _, _, address = addresses[0]
    return family, address


@contextmanager
def bounded_reads(sock, deadline, cancelled):
    # A per-read timeout alone permits a server to drip headers indefinitely.
    finished = threading.Event()

    def stop_on_deadline():
        while not finished.wait(0.05):
            if time.monotonic() >= deadline or (cancelled and cancelled()):
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                return

    watcher = threading.Thread(target=stop_on_deadline, daemon=True)
    watcher.start()
    try:
        yield
    finally:
        finished.set()
        watcher.join()
        remaining(deadline, cancelled)


def download(parts, cancelled=None):
    """Pin a vetted IP for TCP while validating TLS for the original hostname."""
    deadline = time.monotonic() + TIME_LIMIT
    port = parts.port or 443
    family, address = resolve_public(parts.hostname, port, deadline, cancelled)
    # create_default_context also honors SSLKEYLOGFILE, which can write outside the workspace.
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_default_certs()
    with socket.socket(family, socket.SOCK_STREAM) as raw:
        raw.settimeout(remaining(deadline, cancelled))
        raw.connect(address)
        raw.settimeout(remaining(deadline, cancelled))
        with context.wrap_socket(raw, server_hostname=parts.hostname) as stream:
            with bounded_reads(stream, deadline, cancelled):
                remaining(deadline, cancelled)
                connection = http.client.HTTPSConnection(parts.hostname, port, context=context)
                connection.auto_open = False
                connection.sock = stream
                try:
                    path = parts.path or "/"
                    connection.request("GET", path + ("?" + parts.query if parts.query else ""),
                                       headers={"Connection": "close"})
                    with connection.getresponse() as response:
                        if response.status != 200:
                            raise ValueError(f"HTTP {response.status}. Only 200 is accepted; redirects are disabled.")
                        if response.getheader("Content-Encoding", "identity").lower() != "identity":
                            raise ValueError("Compressed downloads are not supported.")
                        length = response.getheader("Content-Length")
                        if length is not None and (not re.fullmatch(r"[0-9]+", length)
                                                   or int(length) > EXPORT_LIMIT):
                            raise ValueError("Invalid download length or file too large.")
                        data = response.read(EXPORT_LIMIT + 1)
                        if len(data) > EXPORT_LIMIT:
                            raise ValueError("The download exceeds the file size limit.")
                        if length is not None and len(data) != int(length):
                            raise ValueError("The download ended before its declared length.")
                        return data
                finally:
                    connection.close()
