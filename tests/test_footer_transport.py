"""Offline transport tests for footer.py HTTPS boundary and HEAD-only redirects."""
from __future__ import annotations

import copy
import email.message
import io
import socket
import urllib.error
import urllib.request

import pytest

from ctshowcase import footer
from ctshowcase.config import Brand

LIGHT = "https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo.png"
DARK = "https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo-dark.png"


def _brand_with_urls(brand: Brand, light: str, dark: str) -> Brand:
    raw = copy.deepcopy(brand.raw)
    raw["footer"]["logo_light_url"] = light
    raw["footer"]["logo_dark_url"] = dark
    return Brand(raw, brand.path)


def _headers(mapping: dict[str, str]) -> email.message.Message:
    msg = email.message.Message()
    for key, value in mapping.items():
        msg[key] = value
    return msg


class _FakeResponse(io.BytesIO):
    def __init__(self, status: int, url: str, headers: dict[str, str] | None = None):
        super().__init__(b"")
        self.status = status
        self.code = status
        self.msg = f"HTTP {status}"
        self.url = url
        self.headers = _headers(headers or {})

    def info(self):
        return self.headers

    def geturl(self):
        return self.url

    def getcode(self):
        return self.status


def _install_fake_transport(monkeypatch, responses: dict[str, object]):
    """Patch urllib.request.build_opener with an offline HTTPSHandler and record every dispatched request."""
    dispatched: list[tuple[str, str, float | None]] = []

    class FakeHTTPSHandler(urllib.request.HTTPSHandler):
        def https_open(self, req):
            dispatched.append((req.get_method(), req.full_url, req.timeout))
            outcome = responses.get(req.full_url)
            if outcome is None:
                raise AssertionError(f"unexpected request to {req.full_url}")
            if isinstance(outcome, BaseException):
                raise outcome
            status, hdrs = outcome
            resp = _FakeResponse(status, req.full_url, hdrs)
            if 300 <= status < 400 or status >= 400:
                return resp
            return resp

    class ForbiddenHandler(urllib.request.BaseHandler):
        handler_order = 100

        def _forbid(self, req):
            raise AssertionError(f"forbidden scheme dispatched: {req.full_url}")

        http_open = _forbid
        ftp_open = _forbid
        file_open = _forbid

    real_build_opener = urllib.request.build_opener

    def fake_build_opener(*handlers):
        # Replace default network handlers with our offline handlers while preserving
        # the exact redirect handler passed by footer._head.
        return real_build_opener(*handlers, FakeHTTPSHandler(), ForbiddenHandler())

    monkeypatch.setattr(urllib.request, "build_opener", fake_build_opener)
    return dispatched


BAD_URLS = [
    "http://example.test/logo.png",
    "ftp://example.test/logo.png",
    "file:///etc/passwd",
    "javascript:alert(1)",
    "https:///logo.png",
    "https://",
    "https:example.test/logo.png",
    "https://:443/logo.png",
    "https://[]/logo.png",
    "https://example.test:0/logo.png",
    "https://example.test:65536/logo.png",
    "https://example.test:abc/logo.png",
    "https://example.test:/logo.png",
    "https://[::1]:/logo.png",
    "https://user:pass@example.test/logo.png",
    "https://user@example.test/logo.png",
    "https://@example.test/logo.png",
    r"https://example.test\@evil.test/logo.png",
    " https://example.test/logo.png",
    "https://example.test/logo.png\r\nX-Test: 1",
    "",
    None,
]


@pytest.mark.parametrize("bad_url", BAD_URLS)
def test_head_rejects_malformed_url_without_dispatch(monkeypatch, bad_url):
    dispatched = _install_fake_transport(monkeypatch, {})
    assert footer._head(bad_url) is None
    assert dispatched == []


@pytest.mark.parametrize("bad_url", BAD_URLS)
def test_online_rejects_malformed_url_without_calling_head(brand, bad_url):
    seen = []

    def head(url):
        seen.append(url)
        return 200

    cfg = _brand_with_urls(brand, bad_url, DARK)
    status, rows = footer.online(cfg, head=head)
    assert status == "fail:offline"
    assert rows == [
        {"url": bad_url, "status": None, "result": "fail"},
        {"url": DARK, "status": 200, "result": "pass"},
    ]
    assert seen == [DARK]


@pytest.mark.parametrize("code", [301, 302, 303, 307, 308])
@pytest.mark.parametrize(
    "location",
    [
        "http://example.test/logo.png",
        "file:///etc/passwd",
        "ftp://example.test/logo.png",
        "https:///logo.png",
        "https://example.test:99999/logo.png",
        "https://example.test:0/logo.png",
        "https://example.test:/logo.png",
        "https://user:pass@example.test/logo.png",
        "https://user@example.test/logo.png",
        "https://example.test/logo.png\r\nX-Injected: 1",
        " https://example.test/logo.png",
    ],
)
def test_redirect_to_disallowed_target_rejected_before_dispatch(monkeypatch, code, location):
    dispatched = _install_fake_transport(
        monkeypatch,
        {LIGHT: (code, {"Location": location})},
    )
    assert footer._head(LIGHT, timeout=7.5) is None
    assert dispatched == [("HEAD", LIGHT, 7.5)]


@pytest.mark.parametrize("code", [301, 302, 303, 307, 308])
def test_allowed_https_redirect_stays_head_only(monkeypatch, code):
    dest = "https://cdn.example.test/assets/logo.png"
    dispatched = _install_fake_transport(
        monkeypatch,
        {
            LIGHT: (code, {"Location": dest}),
            dest: (200, {}),
        },
    )
    assert footer._head(LIGHT, timeout=12.0) == 200
    assert dispatched == [("HEAD", LIGHT, 12.0), ("HEAD", dest, 12.0)]


def test_relative_and_scheme_relative_https_redirects_stay_head_only(monkeypatch):
    mid = "https://raw.githubusercontent.com/assets/logo.png"
    final = "https://cdn.example.test/final/logo.png"
    dispatched = _install_fake_transport(
        monkeypatch,
        {
            LIGHT: (302, {"Location": "/assets/logo.png"}),
            mid: (301, {"Location": "//cdn.example.test/final/logo.png"}),
            final: (200, {}),
        },
    )
    assert footer._head(LIGHT) == 200
    assert [(m, u) for m, u, _ in dispatched] == [
        ("HEAD", LIGHT),
        ("HEAD", mid),
        ("HEAD", final),
    ]


def test_ipv6_https_target_allowed(monkeypatch):
    url = "https://[::1]:8443/logo.png"
    dispatched = _install_fake_transport(monkeypatch, {url: (200, {})})
    assert footer._head(url, timeout=5.0) == 200
    assert dispatched == [("HEAD", url, 5.0)]


def test_timeout_and_transport_errors_return_none(monkeypatch):
    for exc in (TimeoutError("timed out"), socket.timeout("timed out"), urllib.error.URLError("down"), OSError("boom")):
        dispatched = _install_fake_transport(monkeypatch, {LIGHT: exc})
        assert footer._head(LIGHT, timeout=3.0) is None
        assert dispatched == [("HEAD", LIGHT, 3.0)]


def test_non_200_statuses_and_partial_logo_failure(monkeypatch, brand):
    dispatched = _install_fake_transport(
        monkeypatch,
        {
            LIGHT: (200, {}),
            DARK: (404, {}),
        },
    )
    status, rows = footer.online(brand)
    assert status == "fail:offline"
    assert rows == [
        {"url": LIGHT, "status": 200, "result": "pass"},
        {"url": DARK, "status": 404, "result": "fail"},
    ]
    assert [(m, u) for m, u, _ in dispatched] == [("HEAD", LIGHT), ("HEAD", DARK)]


def test_non_200_204_fails_online_gate(monkeypatch, brand):
    _install_fake_transport(monkeypatch, {LIGHT: (200, {}), DARK: (204, {})})
    status, rows = footer.online(brand)
    assert status == "fail:offline"
    assert rows == [
        {"url": LIGHT, "status": 200, "result": "pass"},
        {"url": DARK, "status": 204, "result": "fail"},
    ]


def test_online_passes_when_both_configured_urls_return_200(monkeypatch, brand):
    dispatched = _install_fake_transport(monkeypatch, {LIGHT: (200, {}), DARK: (200, {})})
    status, rows = footer.online(brand)
    assert status == "pass"
    assert rows == [
        {"url": LIGHT, "status": 200, "result": "pass"},
        {"url": DARK, "status": 200, "result": "pass"},
    ]
    assert [(m, u) for m, u, _ in dispatched] == [("HEAD", LIGHT), ("HEAD", DARK)]


def test_online_one_timeout_alongside_success(monkeypatch, brand):
    _install_fake_transport(monkeypatch, {LIGHT: TimeoutError("timed out"), DARK: (200, {})})
    status, rows = footer.online(brand)
    assert status == "fail:offline"
    assert rows == [
        {"url": LIGHT, "status": None, "result": "fail"},
        {"url": DARK, "status": 200, "result": "pass"},
    ]
