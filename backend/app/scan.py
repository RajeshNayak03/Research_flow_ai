"""Malware scanning of uploads with ClamAV (workflow §15), when CLAMAV_HOST points at a clamd daemon.
Uses clamd's INSTREAM command over TCP: 4-byte big-endian chunk lengths, a zero-length chunk to finish."""
import socket
import struct

from . import config

CHUNK = 64 * 1024


class ScanUnavailable(Exception):
    """clamd could not be reached or answered oddly: the upload is refused rather than let through unscanned."""


def scan(data: bytes, timeout: float = 60) -> str | None:
    """None when clean or when scanning is off; the signature name when clamd found something."""
    if not config.CLAMAV:
        return None
    host, _, port = config.CLAMAV.partition(":")
    try:
        with socket.create_connection((host, int(port or 3310)), timeout=timeout) as s:
            s.sendall(b"zINSTREAM\0")
            for i in range(0, len(data), CHUNK):
                part = data[i:i + CHUNK]
                s.sendall(struct.pack("!L", len(part)) + part)
            s.sendall(struct.pack("!L", 0))
            reply = b""
            while not reply.endswith(b"\0") and (got := s.recv(4096)):
                reply += got
    except OSError as e:
        raise ScanUnavailable(f"virus scanner unreachable: {e}") from e
    text = reply.rstrip(b"\0").decode(errors="replace").strip()  # "stream: OK" | "stream: <name> FOUND" | "... ERROR"
    if text.endswith("OK"):
        return None
    if text.endswith("FOUND"):
        return text.removeprefix("stream:").removesuffix("FOUND").strip() or "malware"
    raise ScanUnavailable(f"virus scanner error: {text[:200]}")
