"""Offline regressions for the shared content outbound request policy."""
from __future__ import annotations

import socket
import urllib.request
from pathlib import Path

from ctshowcase import content as C


def _public_resolve(host, port, type=socket.SOCK_STREAM):
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))]


def _private_resolve(host, port, type=socket.SOCK_STREAM):
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))]


def _tree(tmp_path: Path, readme: str):
    (tmp_path / "README.md").write_text(readme, encoding="utf-8")
    return C.Tree(tmp_path)


def test_links_and_images_share_host_policy_and_offline_default(tmp_path):
    calls = []
    fetcher = C.Fetcher(opener=lambda url, method: calls.append((url, method)) or (200, url, None),
                        resolve=_public_resolve)
    tree = _tree(tmp_path, "[local](http://localhost/a) [unspecified](http://0.0.0.0/a) "
                 "[example](https://sub.example.com/a) ![local](http://localhost/local.png) "
                 "![unspecified](http://0.0.0.0/unspecified.png) ![alt](https://example.org/a.png) "
                 "[public](https://public.test/a) ![remote](https://public.test/a.png)\n")

    offline = C.links_report(tree, ["README.md"], online=False, fetcher=fetcher)
    offline_by_target = {row["target"]: row for row in offline["findings"]}
    assert offline_by_target["https://public.test/a"]["status"] == "unchecked"
    assert offline_by_target["https://sub.example.com/a"]["status"] == "allowlisted"
    assert calls == []

    online = C.links_report(tree, ["README.md"], online=True, fetcher=fetcher)
    by_target = {row["target"]: row for row in online["findings"]}
    assert by_target["http://localhost/a"]["status"] == "allowlisted"
    assert by_target["http://0.0.0.0/a"]["status"] == "allowlisted"
    assert by_target["https://sub.example.com/a"]["status"] == "allowlisted"
    assert calls == [("https://public.test/a", "HEAD"), ("https://public.test/a.png", "HEAD")]

    image_calls = []
    image_fetcher = C.Fetcher(opener=lambda url, method: image_calls.append((url, method)) or (200, url, None),
                              resolve=_public_resolve)
    images = C.images_report(tree, ["README.md"], fetcher=image_fetcher)
    assert len(images["remote"]) == 4
    assert image_calls == [("https://public.test/a.png", "HEAD")]
    image_by_target = {row["target"]: row for row in images["remote"]}
    for target in ("http://localhost/local.png", "http://0.0.0.0/unspecified.png", "https://example.org/a.png"):
        assert image_by_target[target]["rejected"] is True
        assert image_by_target[target]["error"].startswith("destination:")


def test_rejected_destinations_are_structured_and_do_not_retry(tmp_path):
    calls = []
    fetcher = C.Fetcher(opener=lambda url, method: calls.append((url, method)) or (405, url, None),
                        resolve=_private_resolve)
    for url in ("file:///etc/passwd", "https://user:pass@public.test/", "https://public.test:99999/",
                "https://public.test/private"):
        result = fetcher.check(url)
        assert result["rejected"] is True
        assert result["error"].startswith("destination:")
    assert calls == []

    tree = _tree(tmp_path, "[private](https://private.test/a) ![private](https://private.test/a.png)\n")
    links = C.links_report(tree, ["README.md"], online=True, fetcher=fetcher)
    assert next(row for row in links["findings"] if row["target"].endswith("/a")).get("status") == "unverified"
    calls.clear()
    C.images_report(tree, ["README.md"], fetcher=fetcher)
    assert calls == []


def test_redirect_policy_rejects_local_and_allows_public_and_head_fallback(monkeypatch):
    monkeypatch.setattr(C, "_destination_policy", lambda url, resolve=socket.getaddrinfo:
                        "allowlisted-host" if "localhost" in url else None)
    handler = C._SafeRedirect()
    req = urllib.request.Request("https://public.test/start")
    try:
        handler.redirect_request(req, None, 302, "Found", {}, "http://localhost/private")
    except C._RejectedDestination as exc:
        assert str(exc) == "allowlisted-host"
    else:
        raise AssertionError("local redirect was accepted")
    assert handler.redirect_request(req, None, 302, "Found", {}, "https://other.test/end") is not None

    calls = []
    rejected = C.Fetcher(opener=lambda url, method: calls.append(method) or
                         (405, "http://localhost/private", None), resolve=_public_resolve)
    result = rejected.check("https://public.test/redirect")
    assert result["rejected"] is True and result["error"] == "destination:allowlisted-host"
    assert calls == ["HEAD"]

    calls.clear()
    fetcher = C.Fetcher(opener=lambda url, method: calls.append(method) or
                        ((405 if method == "HEAD" else 200), url, None), resolve=_public_resolve)
    assert fetcher.check("https://public.test/fallback")["status"] == 200
    assert calls == ["HEAD", "GET"]
