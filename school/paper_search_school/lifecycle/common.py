"""Shared I/O for the AUFE literature skill."""
import hashlib
import ipaddress
import json
import os
import re
import tempfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

SKILL = Path(__file__).resolve().parent


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_text(path, content):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                     dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(content)
        except BaseException:
            stream.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def write_json(path, value):
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pdf_digest(path):
    path = Path(path)
    if path.suffix.lower() != ".pdf":
        raise ValueError("Use a complete PDF obtained through a permitted route.")
    with path.open("rb") as stream:
        if not stream.read(1024).lstrip().startswith(b"%PDF-"):
            raise ValueError("The file does not have a PDF header.")
        stream.seek(0)
        return hashlib.file_digest(stream, "sha256").hexdigest()


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def timestamp(text):
    value = datetime.fromisoformat(text)
    if value.utcoffset() is None:
        raise ValueError("Use a timestamp with a timezone offset.")
    return value


def identifier(text):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", text):
        raise ValueError("Use a lowercase identifier with digits and hyphens.")
    return text


def public_url(url):
    bits = urlsplit(url)
    host = bits.hostname or ""
    if (bits.scheme != "https" or not host or "." not in host or bits.username
            or bits.password or re.search(r"(^|\.)(?:vpn\d*|webvpn)\.[a-z0-9-]+\.edu\.cn$", host)
            or re.match(r"^/(?:https?|http-\d+|https-\d+)/[0-9a-f]{34,}(/|$)", bits.path, re.I)
            or host.endswith((".local", ".internal", ".localhost"))):
        raise ValueError("Provide a public HTTPS source URL without a VPN session.")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address and not address.is_global:
        raise ValueError("Private network address in source URL.")
    for key, _ in parse_qsl(bits.query):
        if re.search(r"token|ticket|session|sessid|password|secret|signature|mhenc|(^|[-_])uid$|api[-_]?key", key, re.I):
            raise ValueError("Session or credential parameter in source URL.")
    return url


@contextmanager
def writer_lock(folder):
    """Prevent interleaved edits by separate invocations of the CLI."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    lock = folder / ".writer.lock"
    try:
        with lock.open("x", encoding="utf-8") as stream:
            stream.write(f"{os.getpid()}\n")
    except FileExistsError as error:
        raise ValueError(f"Another writer holds {lock}. Check its PID before recovering a stale lock.") from error
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)
