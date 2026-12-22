# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Which cookies belong to which site.

A download carries the cookies of the site it downloads from and nothing
else (before, every attempt carried every site the person was signed in
to). "The site" is a FAMILY when signing in spans domains, else the link's
registrable domain.

`site_for(target)` takes a link, a bare host, or a yt-dlp search key
("ytsearch15:cats") and answers a `Site`; `Site.owns(cookie_domain)` says
whether a cookie may go with it. Matching is on whole labels: notyoutube.com
and youtube.com.evil.com are not youtube.com. International names are
compared in punycode, the way browsers store their cookies.

A link can lead to another site in the same yt-dlp call (a Reddit post that
links a YouTube video, a tweet whose media is a link, a short link). The
engine then carries both sites' cookies: `SHORT_LINK_HOSTS` names the links
it resolves first, `site_of_extractor` names the site a failing extractor
belongs to.
"""
from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

# One row per family: the domains whose cookies a download from any of them
# may carry. Short links are rows too, so a youtu.be link gets YouTube's
# cookies. Where each row comes from (yt-dlp = yt_dlp/extractor/<file>):
FAMILIES: dict[str, tuple[str, ...]] = {
    # yt-dlp youtube/_base.py reads www.youtube.com's SAPISID / LOGIN_INFO (`_youtube_cookies`);
    # youtu.be and youtube-nocookie.com are its link hosts (youtube/_video.py, our api/channels.py).
    # Not google.com: yt-dlp sends nothing there for a YouTube video, so the person's Google
    # account cookies stay out of every download.
    "youtube": ("youtube.com", "youtu.be", "youtube-nocookie.com"),
    # twitter.py: (twitter|x).com pages, auth_token / ct0 read for api.x.com; t.co is TwitterShortenerIE.
    "x": ("x.com", "twitter.com", "t.co"),
    # facebook.py reads www.facebook.com, instagram.py www.instagram.com (sessionid, csrftoken);
    # one Meta sign-in (Accounts Center). fb.watch / instagr.am are their share links.
    "meta": ("facebook.com", "fb.watch", "fb.com", "instagram.com", "instagr.am"),
    # tiktok.py: www.tiktok.com (_WEBPAGE_HOST); sid_tt is copied to the app API on *.tiktokv.com
    # (_API_HOSTNAME); vm./vt.tiktok.com short links are TikTokVMIE.
    "tiktok": ("tiktok.com", "tiktokv.com"),
    # tiktok.py DouyinIE: www.douyin.com (_WEBPAGE_HOST); v.douyin.com and iesdouyin.com are share links.
    "douyin": ("douyin.com", "iesdouyin.com"),
    # bilibili.py: SESSDATA read for api.bilibili.com, set on .bilibili.com; b23.tv is its share
    # link (our opts.RANGED_HOSTS). bilibili.tv (BiliIntlIE) is a separate account: its own row.
    "bilibili": ("bilibili.com", "b23.tv"),
    "bilibili_intl": ("bilibili.tv", "biliintl.com"),
    # weibo.py: weibo.com, m.weibo.cn, visitor cookies from passport.weibo.com; Weibo signs in through
    # Sina's passport (sina.com.cn; sina.py is video.sina.com.cn); t.cn is Sina's short link.
    "weibo": ("weibo.com", "weibo.cn", "sina.com.cn", "sina.cn", "t.cn"),
    # vk.py: vk.com, vk.ru, vkvideo.ru; odnoklassniki.py: ok.ru, odnoklassniki.ru; one VK ID; vk.cc short links.
    "vk": ("vk.com", "vk.ru", "vkvideo.ru", "ok.ru", "odnoklassniki.ru", "vk.cc"),
    # niconico.py: user_session read for www.nicovideo.jp; nico.ms in its _VALID_URLs.
    "niconico": ("nicovideo.jp", "nico.ms"),
    # twitch.py: auth-token read for gql.twitch.tv.
    "twitch": ("twitch.tv",),
    # reddit.py: reddit_session / token_v2 on www.reddit.com, media on v.redd.it, redditmedia.com in _VALID_URL.
    "reddit": ("reddit.com", "redd.it", "redditmedia.com"),
    # vimeo.py: cookies read for vimeo.com (player.vimeo.com is under it).
    "vimeo": ("vimeo.com",),
    # linkedin.py: JSESSIONID / li_at for www.linkedin.com; lnkd.in is its short link.
    "linkedin": ("linkedin.com", "lnkd.in"),
    # naver.py: tv.naver.com (NID_AUT); weverse.py reads we2_access_token from weverse.io and calls
    # global.apis.naver.com with it; naver.me is Naver's short link.
    "naver": ("naver.com", "naver.me", "weverse.io"),
}

# Links that only send you elsewhere, usually to another site: the engine resolves one
# of these once, without cookies, before it picks the probe's cookies (engine.probe).
# t.co is X's (twitter.py TwitterShortenerIE) but mostly leads off X; lnkd.in, t.cn and
# vk.cc are the same for LinkedIn, Weibo and VK. A family's own share links (youtu.be,
# b23.tv, vm.tiktok.com) are not here: they stay inside the family.
SHORT_LINK_HOSTS = frozenset({
    "t.co", "bit.ly", "pin.it", "xhslink.com", "tinyurl.com", "ow.ly", "buff.ly", "is.gd",
    "rebrand.ly", "cutt.ly", "t.ly", "tiny.cc", "shorturl.at", "dlvr.it", "lnkd.in", "t.cn", "vk.cc",
})

# How a yt-dlp extractor's name starts (lowercased: "youtube:tab", "BiliBiliBangumi") -> the
# family it reads cookies for; the longest match wins. None: another site with such a name. A failed attempt names its extractor (classify.extractor_of): when
# that is another site than the link's, its cookies go with the refresh too.
EXTRACTOR_FAMILIES = {
    "youtube": "youtube", "twitter": "x", "facebook": "meta", "instagram": "meta",
    "tiktok": "tiktok", "douyin": "douyin", "bilibili": "bilibili", "biliintl": "bilibili_intl",
    "weibo": "weibo", "vk": "vk", "niconico": "niconico", "twitch": "twitch", "reddit": "reddit",
    "vimeo": "vimeo", "linkedin": "linkedin", "naver": "naver", "weverse": "naver",
    "bililive": "bilibili", "odnoklassniki": "vk", "sina": "weibo",
    "vkplay": None, "niconicochannelplus": None,
}

# yt-dlp search keys (each extractor's _SEARCH_KEY) -> the site they search.
SEARCH_SITES = {
    "ytsearch": "youtube.com",      # youtube/_search.py
    "bilisearch": "bilibili.com",   # bilibili.py BiliBiliSearchIE
    "nicosearch": "nicovideo.jp",   # niconico.py (also nicosearchdate)
    "scsearch": "soundcloud.com",   # soundcloud.py
}
_SEARCH_RE = re.compile(r"^([a-z]+search)(?:date|all|\d+)*:")

# Second-level labels that are public under a country code: bbc.co.uk, globo.com.br, nhk.or.jp, qq.com.cn.
_PUBLIC_SECOND_LEVEL = frozenset({
    "co", "com", "net", "org", "gov", "edu", "ac", "or", "ne", "go", "gob", "mil", "nic", "ltd", "plc",
    "sch", "nom", "gen", "biz", "info", "web", "firm", "int", "ad", "ed", "gr", "lg",
})
# Country codes that also have public suffixes one level down that this list can't name (city and
# state suffixes). Under these, a second-level label we don't know may be public, so a host keeps
# its third label too: fewer cookies when unsure, never more.
_DEEP_CCTLDS = frozenset({
    "uk", "jp", "br", "cn", "au", "nz", "za", "kr", "tw", "hk", "in", "il", "th", "id", "my", "sg",
    "ar", "mx", "tr", "ua", "pk", "ng", "vn", "ph", "pe", "eg", "sa", "ru", "us", "it", "pl", "no", "es",
})
# Hosting domains where every subdomain is somebody else's site.
_SHARED_HOSTS = frozenset({
    "github.io", "blogspot.com", "appspot.com", "herokuapp.com", "netlify.app", "vercel.app",
    "pages.dev", "workers.dev", "web.app", "firebaseapp.com", "azurewebsites.net", "cloudfront.net",
})


@dataclass(frozen=True)
class Site:
    key: str                          # the family's name, or the registrable domain
    domains: tuple[str, ...]          # cookies on these, or under them, belong here
    host: str = ""                    # a link with no family: cookies a browser would send to this host belong too

    def owns(self, cookie_domain: str) -> bool:
        d = _norm(cookie_domain)
        if "." not in d:
            return False
        if any(d == x or d.endswith("." + x) for x in self.domains):
            return True
        return bool(self.host) and (self.host == d or self.host.endswith("." + d)) and not _is_public_suffix(d)


def _norm(domain: str) -> str:
    domain = (domain or "").strip()
    if domain.startswith("#HttpOnly_"):
        domain = domain[len("#HttpOnly_"):]
    domain = domain.lower().strip(".")
    if not domain.isascii():
        # Browsers store xn-- names; and a Unicode name must never collapse into
        # another one's file name (`_` for every letter) in the store.
        try:
            ascii_name = domain.encode("idna").decode("ascii")
            # This codec folds some letters (faß.de -> fass.de): that is somebody else's site.
            domain = ascii_name if ascii_name.encode("ascii").decode("idna") == domain else ""
        except UnicodeError:
            return ""                 # not a name we can match: no site, no cookies
    return domain


def _family_of(host: str) -> str | None:
    for name, domains in FAMILIES.items():
        if any(host == d or host.endswith("." + d) for d in domains):
            return name
    return None


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return True


def _is_public_suffix(name: str) -> bool:
    labels = name.split(".")
    return name in _SHARED_HOSTS or (len(labels) == 2 and len(labels[1]) == 2 and labels[0] in _PUBLIC_SECOND_LEVEL)


def registrable_domain(host: str) -> str:
    """The name a site owns under its public suffix. Where the suffix can't be
    known without the full public-suffix list, the longer name: fewer cookies."""
    host = _norm(host)
    labels = host.split(".")
    if _is_ip(host) or len(labels) <= 2:
        return host
    tld, second = labels[-1], labels[-2]
    if len(tld) == 2 and (second in _PUBLIC_SECOND_LEVEL or tld in _DEEP_CCTLDS):
        return ".".join(labels[-3:])
    two = ".".join(labels[-2:])
    return ".".join(labels[-3:]) if two in _SHARED_HOSTS else two


def _host(target: str) -> str:
    try:
        return _norm(urlsplit(target if "://" in target else "//" + target).hostname or "")
    except ValueError:
        return ""


def site_for(target: str | None) -> Site | None:
    """The site a link, host or search key belongs to; None when there is no host."""
    target = (target or "").strip()
    search = _SEARCH_RE.match(target.lower())
    if search:
        target = SEARCH_SITES.get(search.group(1), "")
    if not target:
        return None
    host = _host(target)
    if not host:
        return None
    family = _family_of(host)
    if family:
        return Site(family, FAMILIES[family])
    if _is_ip(host):
        return Site(host, (), host)
    if "." not in host:
        return None                   # "localhost", an intranet name: no site to carry cookies for
    reg = registrable_domain(host)
    return Site(reg, () if _is_public_suffix(reg) else (reg,), host)


def site_by_key(key: str) -> Site | None:
    """The site a stored key names (a family's name, or a registrable domain)."""
    if key in FAMILIES:
        return Site(key, FAMILIES[key])
    return site_for(key)


def is_short_link(url: str | None) -> bool:
    """A link on a host in `SHORT_LINK_HOSTS` (or under one)."""
    host = _host((url or "").strip())
    return any(host == d or host.endswith("." + d) for d in SHORT_LINK_HOSTS)


def site_of_extractor(name: str | None) -> str | None:
    """A host of the family yt-dlp's extractor `name` belongs to ("youtube:tab" ->
    "youtube.com"); None for the generic extractor and every site without a family."""
    name = (name or "").lower()
    known = max((start for start in EXTRACTOR_FAMILIES if name.startswith(start)), key=len, default="")
    family = EXTRACTOR_FAMILIES.get(known)
    return FAMILIES[family][0] if family else None
