# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Small shared helpers for the download package."""
from __future__ import annotations

import ipaddress
from urllib.parse import urljoin, urlparse


def host_of(url: str | None) -> str:
    """The URL's host, lowercased, without a port; "unknown" when there is none."""
    if not url:
        return "unknown"
    try:
        host = (urlparse(url).netloc or "").lower().split(":", 1)[0]
    except ValueError:
        return "unknown"
    return host or "unknown"


def _web_link(link: str) -> bool:
    """http(s) with a host that isn't a private, loopback or link-local address."""
    parts = urlparse(link)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    try:
        return ipaddress.ip_address(parts.hostname).is_global
    except ValueError:
        return True                                   # a name, not an address


def _location(url: str, timeout: float) -> str | None:
    """The Location of ONE request to `url` (HEAD, no cookies, no redirect followed)."""
    import urllib.error
    import urllib.request

    class _Stop(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None                               # report the redirect, don't follow it

    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.build_opener(_Stop).open(request, timeout=timeout):
            return None                               # no redirect
    except urllib.error.HTTPError as e:
        return e.headers.get("Location") if 300 <= e.code < 400 else None


def short_link_target(url: str, timeout: float) -> str | None:
    """Where a short link sends you, one hop, for picking its cookies only: the
    target is never requested here (yt-dlp follows the link itself). None on
    anything but a redirect to a web page (the caller goes on with the link as
    it is). Sync: one request, so call it off the event loop, under a wall clock."""
    try:
        location = _location(url, timeout) if _web_link(url) else None
        target = urljoin(url, location) if location else None
        return target if target and _web_link(target) else None
    except Exception:  # noqa: BLE001 — any failure: the link as it is
        return None
