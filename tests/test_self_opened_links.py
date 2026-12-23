# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Links the app opens for itself: no local addresses, no patterns that hang.

GitHub's code scan (2026-12-23) found a search link that froze the app, an
article reader that followed any address, and a slow composition check.
"""
import functools
import socket
import time

import httpx
import pytest

from backend.api import news as news_api
from backend.core import task_runner as analysis
from backend.core.http_utils import _is_local_address, host_is
from backend.download import cookie_sites
from backend.services import news_scraper
from backend.services.studio_service import StudioService

NAMES = {
    "public.example": "93.184.216.34",
    "router.example": "192.168.1.1",
    "vpn.example": "198.18.0.7",
    "mixed.example": ("93.184.216.34", "10.0.0.9"),
    "localhost.": "127.0.0.1",
}


@pytest.fixture
def web(monkeypatch):
    """A pretend web: `web.pages[url]` answers, `web.asked` is what was requested."""
    class Web:
        pages: dict = {}
        asked: list = []

    w = Web()
    w.pages, w.asked = {}, []

    def handler(request):
        w.asked.append(str(request.url))
        return w.pages.get(str(request.url), httpx.Response(404))

    def lookup(host, *a, **k):
        is_str = isinstance(host, str)
        host = host if is_str else host.decode()
        host.encode("idna") if is_str else None      # as the real one does with a str
        try:
            ip = socket.inet_ntoa(socket.inet_aton(host))
        except OSError:
            ip = host if ":" in host else NAMES.get(host)
        if ip is None:
            raise socket.gaierror("unknown name")
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (one, 0)) for one in ([ip] if isinstance(ip, str) else ip)]

    monkeypatch.setattr(socket, "getaddrinfo", lookup)
    monkeypatch.setattr(httpx, "AsyncClient",
                        functools.partial(httpx.AsyncClient, transport=httpx.MockTransport(handler)))
    return w


@pytest.mark.asyncio
@pytest.mark.parametrize("url", [
    "http://192.168.1.1/admin", "http://127.0.0.1:16888/api/settings", "http://[::1]/",
    "http://169.254.169.254/latest/meta-data/", "http://router.example/",
])
async def test_the_article_reader_never_asks_a_local_address(web, url):
    web.pages[url] = httpx.Response(200, text="secret")
    assert await news_scraper._fetch_html(url) is None
    assert web.asked == []


@pytest.mark.asyncio
async def test_a_redirect_to_a_local_address_is_not_followed(web):
    web.pages["http://public.example/a"] = httpx.Response(302, headers={"location": "http://192.168.1.1/reboot"})
    web.pages["http://192.168.1.1/reboot"] = httpx.Response(200, text="done")
    assert await news_scraper._fetch_html("http://public.example/a") is None
    assert web.asked == ["http://public.example/a"]


@pytest.mark.asyncio
@pytest.mark.parametrize("host", [
    "public.example",
    "vpn.example",          # Clash and similar: every site resolves to a 198.18.x.x placeholder
    "only-the-proxy-knows.example",
])
async def test_ordinary_links_still_open(web, host):
    web.pages[f"http://{host}/a"] = httpx.Response(301, headers={"location": f"http://{host}/b"})
    web.pages[f"http://{host}/b"] = httpx.Response(200, text="<html>ok</html>")
    assert await news_scraper._fetch_html(f"http://{host}/a") == "<html>ok</html>"


@pytest.mark.asyncio
async def test_an_article_picture_is_not_fetched_from_a_local_address(web, monkeypatch, tmp_path):
    monkeypatch.setattr(type(news_api.settings), "THUMBNAILS_DIR", tmp_path)
    for url in ("http://192.168.1.1/x.png", "http://public.example/x.png"):
        web.pages[url] = httpx.Response(200, content=b"png", headers={"content-type": "image/png"})
    assert await news_api._download_image("http://192.168.1.1/x.png", "a1") is None
    assert web.asked == []
    assert await news_api._download_image("http://public.example/x.png", "a2")


@pytest.mark.parametrize("ip, local", [
    ("8.8.8.8", False), ("2001:4860:4860::8888", False), ("198.18.0.7", False), ("fc00::7", False),
    ("64:ff9b::808:808", False), ("::ffff:8.8.8.8", False),
    ("10.0.0.1", True), ("172.16.0.1", True), ("100.64.0.1", True), ("0.0.0.0", True), ("224.0.0.1", True),
    ("fd00::1", True), ("fe80::1%en0", True), ("::ffff:127.0.0.1", True), ("64:ff9b::c0a8:101", True),
])
def test_which_addresses_are_local(ip, local):
    assert _is_local_address(ip) is local


@pytest.mark.parametrize("url, tiktok", [
    ("https://www.tiktok.com/@nasa", True), ("tiktok.com/@nasa", True), ("https://VM.TikTok.com/x", True),
    (" https://www.tiktok.com/@nasa\n", True),
    ("https://www.youtube.com/@tiktok.com", False), ("https://youtube.com/results?q=tiktok.com", False),
    ("https://nottiktok.com/@nasa", False), ("https://tiktok.com.evil.example/", False),
    ("tiktok.com/@nasa?next=https://x.example/", True),
    ("", False), ("http://[broken", False),
])
def test_the_site_is_read_from_the_host(url, tiktok):
    assert host_is(url, "tiktok.com") is tiktok


def test_a_broken_search_link_does_not_freeze():
    started = time.monotonic()
    assert cookie_sites._SEARCH_RE.match("ytsearch" + "1" * 26) is None      # 3 s before the fix
    assert time.monotonic() - started < 1
    assert cookie_sites._SEARCH_RE.match("ytsearch" + "1" * 5000) is None
    for link in ("ytsearch:cats", "ytsearch10:cats", "ytsearchall:cats", "ytsearchdate5:cats", "nicosearchdate:x"):
        assert cookie_sites._SEARCH_RE.match(link), link


@pytest.mark.parametrize("junk", ["<script", "<link", "<img", "<script src=", "import" + " " * 40])
def test_the_composition_check_is_quick_on_broken_html(junk):
    started = time.monotonic()
    assert not [i for i in StudioService._composition_issues(junk * (200_000 // len(junk))) if "external" in i]
    assert time.monotonic() - started < 2


@pytest.mark.parametrize("html, external", [
    ('<script defer src="https://cdn.example/gsap.js"></script>', True),
    ('<LINK rel="stylesheet"\n href="http://fonts.example/a.css">', True),
    ('<p>1</p><img alt="a < b" src="https://x.example/a.png">', True),
    ('<source srcset="https://x.example/a.png">', True),
    ('<script src="assets/gsap.min.js"></script><p>src="https://x.example"</p>', False),
    ('<img src="assets/a.png"> <a href="https://x.example">', False),
])
def test_the_composition_check_still_finds_external_files(html, external):
    assert any("external" in i for i in StudioService._composition_issues(html)) is external


@pytest.mark.asyncio
@pytest.mark.parametrize("url", [
    "http://0x" + "0" * 70 + "7f.1/",    # 127.0.0.1; Python's own name codec refuses labels this long
    "http://" + "0" * 70 + "177.1/", "http://2130706433/", "http://127.1/", "http://localhost./",
    "http://198.18.0.1:9090/",           # spelled out, it is the VPN tool on this computer
    "http://0xc6.0x12.0.1/", "http://[fc00::1]/",
    "http://mixed.example/",             # one public answer, one local
])
async def test_other_ways_to_write_a_local_address(web, url):
    web.pages[url] = httpx.Response(200, text="secret")
    assert await news_scraper._fetch_html(url) is None
    assert web.asked == []


def test_a_page_of_broken_meta_tags_does_not_freeze_the_reader():
    for junk in ('<meta content="a"', '<meta property="og:title"', "<title", "<meta a='", '<meta a="b" c'):
        page = junk * (200_000 // len(junk))
        started = time.monotonic()
        news_scraper._extract_og_meta(page, "og:title")
        news_scraper._extract_meta_description(page)
        news_scraper._extract_html_title(page)
        assert time.monotonic() - started < 3, junk


@pytest.mark.parametrize("tag, title", [
    ('<meta property="og:title" content="A">', "A"),
    ("<META data-x='1' content='A > B' property='og:title' />", "A > B"),
    ('<meta property="og:title" content="Don\'t stop &amp; go">', "Don't stop & go"),
    ('<meta property=og:title content=Short>', "Short"),
    ('<meta property="og:title" content=""><meta property="og:title" content="Second">', "Second"),
    ('<meta property="og:title:alt" content="A">', None),
    ('<metadata property="og:title" content="A">', None),
    ('<meta property="og:title"><p content="A">', None),
])
def test_meta_tags_are_read_whole(tag, title):
    assert news_scraper._extract_og_meta(f"<head>{tag}</head>", "og:title") == title


def test_the_composition_shape_is_read_quickly(tmp_path):
    from backend.services.motion_render_service import _composition_aspect
    page = tmp_path / "index.html"
    page.write_text('<body><DIV data-composition-id="main" data-width="1080" data-height="1080"></div>')
    assert _composition_aspect(tmp_path, "9:16") == "1:1"
    page.write_text("<" * 200_000)
    started = time.monotonic()
    assert _composition_aspect(tmp_path, "9:16") == "9:16"
    assert time.monotonic() - started < 1


@pytest.mark.asyncio
async def test_connecting_a_tiktok_channel_opens_tiktok_only(monkeypatch):
    from fastapi import HTTPException

    from backend.api import channels
    from backend.services import channel_reader

    class Opened(BaseException):     # stops the endpoint before it writes to the database
        pass

    async def info(url):
        raise Opened(url)

    monkeypatch.setattr(channel_reader, "get_tiktok_channel_info", info)
    for url in ("http://192.168.1.1/", "https://evil.example/tiktok.com/@x", "https://nottiktok.com/@x"):
        with pytest.raises(HTTPException) as refused:
            await channels.connect_channel({"platform": "tiktok", "url": url})
        assert refused.value.status_code == 400
    for given, opened in (("@nasa", "https://www.tiktok.com/@nasa"), ("nasa", "https://www.tiktok.com/@nasa"),
                          ("https://www.tiktok.com/@nasa", "https://www.tiktok.com/@nasa")):
        with pytest.raises(Opened) as got:
            await channels.connect_channel({"platform": "tiktok", "url": given})
        assert str(got.value) == opened


def test_the_site_name_keeps_its_first_letter():
    from backend.core.task_runner import _detect_platform
    assert _detect_platform("https://weibo.com/tv/show/1") == "weibo"
    assert _detect_platform("https://www.bilibili.com/video/BV1") == "bilibili"


@pytest.mark.asyncio
@pytest.mark.parametrize("url, tiktok", [
    ("https://www.tiktok.com/@nasa", True), ("https://www.youtube.com/@nasa?from=tiktok.com", False),
])
async def test_channel_analysis_reads_the_site(monkeypatch, url, tiktok):
    from backend.agents import job_helper
    from backend.core.ws_manager import ws_manager

    class Read(BaseException):
        pass

    def reader(name):
        async def read(_url):
            raise Read(name)
        return read

    async def nothing(*a, **k):
        return None

    monkeypatch.setattr(job_helper, "update_job_status", nothing)
    monkeypatch.setattr(ws_manager, "send_progress", nothing)
    monkeypatch.setattr(analysis, "_analyze_tiktok_channel", reader("tiktok"))
    monkeypatch.setattr(analysis, "_analyze_youtube_channel", reader("youtube"))
    with pytest.raises(Read) as got:
        await analysis.run_analyze_channel("job", url)
    assert (str(got.value) == "tiktok") is tiktok
