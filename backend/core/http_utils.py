# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""
Centralized HTTP utilities for browser-like request headers.
Provides a rotating pool of realistic User-Agent strings covering
Chrome, Firefox, Safari, Edge, Brave, and Opera across multiple OS variants.
"""
import asyncio
import ipaddress
import random
import re
import socket
from urllib.parse import urlparse

# Realistic User-Agent strings — 6 browsers × multiple OS combos
# Versions reflect late-2025 / early-2026 browser releases.
_USER_AGENTS = [
    # ── Chrome (Windows / macOS / Linux) ──────────────────────────
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",

    # ── Firefox (Windows / macOS / Linux) ─────────────────────────
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:134.0) Gecko/20100101 Firefox/134.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:134.0) Gecko/20100101 Firefox/134.0",
    "Mozilla/5.0 (X11; Linux x86_64; rv:134.0) Gecko/20100101 Firefox/134.0",

    # ── Safari (macOS only) ───────────────────────────────────────
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15",

    # ── Edge (Windows / macOS) ────────────────────────────────────
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",

    # ── Brave (Windows / macOS) ───────────────────────────────────
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Brave/131",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Brave/131",

    # ── Opera (Windows / macOS) ───────────────────────────────────
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 OPR/116.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 OPR/116.0.0.0",
]

# Inter-download delay range (seconds) — generous spacing to avoid rate limiting
# YouTube/TikTok aggressively throttle rapid sequential downloads
INTER_DOWNLOAD_DELAY_MIN = 15
INTER_DOWNLOAD_DELAY_MAX = 30


def get_user_agent() -> str:
    """Return a random User-Agent string from the multi-browser pool."""
    return random.choice(_USER_AGENTS)


def get_default_headers() -> dict:
    """Return standard browser-like headers for HTTP requests."""
    return {
        "User-Agent": get_user_agent(),
        "Accept-Language": "en-US,en;q=0.9",
    }


def jittered_delay() -> float:
    """Return a randomized delay (seconds) for spacing out downloads."""
    return random.uniform(INTER_DOWNLOAD_DELAY_MIN, INTER_DOWNLOAD_DELAY_MAX)


def host_is(url: str, *domains: str) -> bool:
    """True when the link's HOST is one of `domains` or under one of them.

    `"tiktok.com" in url` also matched a YouTube link that mentions TikTok, and a
    bare `endswith("tiktok.com")` matches nottiktok.com. A link typed without
    `https://` counts too.
    """
    url = url.strip()
    try:
        has_scheme = re.match(r"[a-z][a-z0-9+.-]*://", url, re.I)
        host = (urlparse(url if has_scheme else f"https://{url}").hostname or "").rstrip(".")
    except ValueError:
        return False
    return any(host == d or host.endswith("." + d) for d in domains)


# Placeholder answers from VPN tools in "fake IP" mode (Clash, Surge, sing-box):
# every site resolves into these ranges and the tool connects to the real one.
# Nobody's home network lives here, and refusing them would refuse every site.
_FAKE_IP_NETS = (ipaddress.ip_network("198.18.0.0/15"), ipaddress.ip_network("fc00::/18"))
_NAT64_NET = ipaddress.ip_network("64:ff9b::/96")


def _is_ip_literal(host: str) -> bool:
    """An address rather than a name, in any form a connection takes (`127.1`, `0x7f.1`)."""
    if ":" in host:
        return True
    try:
        socket.inet_aton(host)
        return True
    except OSError:
        return False


def _is_local_address(raw: str, from_name: bool = True) -> bool:
    """True for an address on this computer or its own network. A placeholder
    counts as local when the link spells it out: the VPN tool itself answers there."""
    ip = ipaddress.ip_address(raw.split("%")[0])
    if ip.version == 6:
        if ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped
        elif ip in _NAT64_NET:      # an IPv6-only network's form of a plain IPv4 address
            ip = ipaddress.ip_address(int(ip) & 0xFFFFFFFF)
    if from_name and any(ip in net for net in _FAKE_IP_NETS):
        return False
    return not ip.is_global or ip.is_multicast


async def refuse_local_address(request) -> None:
    """httpx request hook: raise ValueError before a request to this computer or
    its own network leaves.

    For a client that opens links a web page or a model wrote:
    `event_hooks={"request": [refuse_local_address]}`. httpx calls it for the
    first request AND for every redirect, so a public page can't send the app on
    to a router or another local service.

    A name that doesn't resolve is let through: behind an HTTP proxy the proxy
    looks it up, and without one the request fails by itself. Not covered: a DNS
    answer that changes before the connection looks the name up again, and a
    local name behind a VPN tool's placeholder.
    """
    # Bytes, as the connection passes them. A str goes through Python's IDNA
    # codec, which rejects a label over 63 characters that the resolver reads:
    # `0x000…07f.1` is 127.0.0.1.
    raw_host = request.url.raw_host
    host = raw_host.decode("ascii")
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(raw_host, None, type=socket.SOCK_STREAM)
    except OSError:
        return
    from_name = not _is_ip_literal(host)
    if any(_is_local_address(info[4][0], from_name) for info in infos):
        raise ValueError(f"{host[:100]} is on this computer or its own network")
