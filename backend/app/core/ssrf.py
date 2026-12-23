from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpx

from app.core.config import get_settings

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata",
    "169.254.169.254",
}

ALLOWED_SCHEMES = {"http", "https"}


class SSRFBlockedError(ValueError):
    """Raised when an outbound URL resolves to a forbidden or internal address."""


def _is_ip_allowed(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str)
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        return False
    return True


def validate_safe_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise SSRFBlockedError(f"Disallowed URL scheme: {parsed.scheme!r}")
    if parsed.username or parsed.password:
        raise SSRFBlockedError("URLs containing embedded credentials are not allowed.")
    hostname = (parsed.hostname or "").strip().lower()
    if not hostname:
        raise SSRFBlockedError("URL hostname is missing.")
    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".internal") or hostname.endswith(".local"):
        raise SSRFBlockedError("Access to internal hostnames is blocked.")

    # Direct IP literal check
    try:
        ipaddress.ip_address(hostname)
        if not _is_ip_allowed(hostname):
            raise SSRFBlockedError("Access to non-public IP addresses is blocked.")
        return url
    except ValueError:
        pass

    # DNS resolution check
    try:
        infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise SSRFBlockedError(f"Could not resolve hostname: {hostname}") from exc

    if not infos:
        raise SSRFBlockedError("Hostname resolved to no addresses.")

    for info in infos:
        resolved_ip = info[4][0]
        if not _is_ip_allowed(resolved_ip):
            raise SSRFBlockedError("Hostname resolved to a non-public IP address.")

    return url


async def safe_fetch_text(url: str, max_bytes: int | None = None) -> tuple[str, str]:
    """Safely fetch text from an external public URL with SSRF, redirect, and size limits."""
    settings = get_settings()
    limit_bytes = max_bytes or settings.OUTBOUND_MAX_BYTES
    current_url = validate_safe_url(url)

    async with httpx.AsyncClient(
        timeout=settings.OUTBOUND_TIMEOUT_SECONDS,
        follow_redirects=False,
        headers={"User-Agent": "TRUTHGUARD-AI-Verifier/1.0 (+research-tool)"},
    ) as client:
        for _ in range(settings.OUTBOUND_MAX_REDIRECTS + 1):
            resp = await client.get(current_url)
            if resp.status_code in {301, 302, 303, 307, 308}:
                location = resp.headers.get("Location")
                if not location:
                    raise SSRFBlockedError("Redirect response missing Location header.")
                current_url = validate_safe_url(urljoin(current_url, location))
                continue
            resp.raise_for_status()
            content = resp.content[:limit_bytes]
            encoding = resp.encoding or "utf-8"
            return current_url, content.decode(encoding, errors="replace")

    raise SSRFBlockedError("Too many redirects.")
