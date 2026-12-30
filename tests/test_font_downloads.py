"""Tests for pinned HTTPS font downloads, staging, digest verification, and offline checks."""
from __future__ import annotations

import hashlib
import http.client
import io
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ctshowcase import fonts  # noqa: E402

VALID_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/poppins/Poppins-Regular.ttf"
VALID_DERIVED_URL = (
    "https://raw.githubusercontent.com/google/fonts/main/ofl/fraunces/Fraunces%5BSOFT,WONK,opsz,wght%5D.ttf"
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class _FakeResponse:
    def __init__(self, data: bytes, *, url: str = VALID_URL, error: Exception | None = None, code: int = 200):
        self._data = data
        self._url = url
        self._error = error
        self.code = code
        self.msg = "OK"

    def read(self) -> bytes:
        if self._error is not None:
            raise self._error
        return self._data

    def geturl(self) -> str:
        return self._url

    def info(self) -> http.client.HTTPMessage:
        return http.client.HTTPMessage()

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *args) -> bool:
        return False


class _FakeOpener:
    def __init__(self, handler, redirect_handler=None):
        self._handler = handler
        self._redirect_handler = redirect_handler
        self.calls: list[tuple[str, int | None]] = []

    def open(self, req: urllib.request.Request, timeout: int | None = None):
        self.calls.append((req.full_url, timeout))
        return self._handler(req, self._redirect_handler, timeout)


def _write_manifest(tmp_path: Path, entries: list[dict], monkeypatch: pytest.MonkeyPatch) -> Path:
    font_dir = tmp_path / "fonts"
    font_dir.mkdir(exist_ok=True)
    manifest_path = font_dir / "FONTS.json"
    manifest_path.write_text(json.dumps({"schema": 1, "fonts": entries}), encoding="utf-8")
    monkeypatch.setattr(fonts, "FONT_DIR", font_dir)
    monkeypatch.setattr(fonts, "MANIFEST", manifest_path)
    return font_dir


def _assert_no_stage_dirs(font_dir: Path) -> None:
    assert [p for p in font_dir.iterdir() if p.name.startswith(".font-stage-")] == []


def test_valid_direct_download(tmp_path, monkeypatch):
    payload = b"direct-font-bytes-v1"
    font_dir = _write_manifest(
        tmp_path,
        [{"file": "Test-Regular.ttf", "sha256": _sha256(payload), "source_url": VALID_URL, "license": "Test-OFL.txt"}],
        monkeypatch,
    )
    seen_opener: list[_FakeOpener] = []

    def fake_build_opener(*handlers):
        redirect_handler = next(h for h in handlers if isinstance(h, fonts._PinnedHTTPSRedirectHandler))
        opener = _FakeOpener(lambda req, _rh, _t: _FakeResponse(payload, url=req.full_url), redirect_handler)
        seen_opener.append(opener)
        return opener

    monkeypatch.setattr(urllib.request, "build_opener", fake_build_opener)

    rows = fonts.fetch()

    assert rows == [{"file": "Test-Regular.ttf", "result": "fetched"}]
    assert (font_dir / "Test-Regular.ttf").read_bytes() == payload
    assert seen_opener[0].calls == [(VALID_URL, 60)]
    _assert_no_stage_dirs(font_dir)


def test_valid_derived_download_stages_privately(tmp_path, monkeypatch):
    source_bytes = b"variable-font-source"
    derived_bytes = b"instantiated-font-output"
    font_dir = _write_manifest(
        tmp_path,
        [
            {
                "file": "Fraunces-SemiBold.ttf",
                "sha256": _sha256(derived_bytes),
                "source_url": VALID_DERIVED_URL,
                "license": "Fraunces-OFL.txt",
                "derived": "instancer stub",
            }
        ],
        monkeypatch,
    )
    final_path = font_dir / "Fraunces-SemiBold.ttf"
    final_path.write_bytes(b"stale-bytes")
    derive_calls: list[tuple[Path, Path, bytes]] = []

    def fake_derive(src_path: Path, dst_path: Path) -> None:
        assert src_path.read_bytes() == source_bytes
        assert dst_path != final_path
        assert dst_path.parent.parent == font_dir
        assert dst_path.parent.name.startswith(".font-stage-")
        assert final_path.read_bytes() == b"stale-bytes"
        dst_path.write_bytes(derived_bytes)
        derive_calls.append((src_path, dst_path, source_bytes))

    monkeypatch.setattr(fonts, "_derive_font", fake_derive)
    monkeypatch.setattr(
        urllib.request,
        "build_opener",
        lambda *h: _FakeOpener(lambda req, _rh, _t: _FakeResponse(source_bytes, url=req.full_url)),
    )

    rows = fonts.fetch()

    assert rows == [{"file": "Fraunces-SemiBold.ttf", "result": "fetched"}]
    assert len(derive_calls) == 1
    assert final_path.read_bytes() == derived_bytes
    _assert_no_stage_dirs(font_dir)


def test_already_verified_font_uses_fast_path_without_network(tmp_path, monkeypatch):
    payload = b"already-verified-font"
    font_dir = _write_manifest(
        tmp_path,
        [
            {
                "file": "Present.ttf",
                "sha256": _sha256(payload),
                "source_url": "http://insecure.example/should-not-be-checked.ttf",
                "license": "OFL.txt",
            }
        ],
        monkeypatch,
    )
    (font_dir / "Present.ttf").write_bytes(payload)

    def forbid(*args, **kwargs):
        raise AssertionError("network must not be called for verified fonts")

    monkeypatch.setattr(urllib.request, "build_opener", forbid)
    monkeypatch.setattr(urllib.request, "urlopen", forbid)

    rows = fonts.fetch()

    assert rows == [{"file": "Present.ttf", "result": "present"}]
    _assert_no_stage_dirs(font_dir)


@pytest.mark.parametrize(
    "bad_url",
    [
        "",
        "http://raw.githubusercontent.com/google/fonts/main/ofl/poppins/Poppins-Regular.ttf",
        "file:///etc/passwd",
        "ftp://raw.githubusercontent.com/google/fonts/main/ofl/poppins/Poppins-Regular.ttf",
        "https://evil.example/Poppins-Regular.ttf",
        "https://raw.githubusercontent.com.evil.example/Poppins-Regular.ttf",
        "https://raw.githubusercontent.com@evil.example/Poppins-Regular.ttf",
        "https://raw.githubusercontent.com:8443/google/fonts/main/ofl/poppins/Poppins-Regular.ttf",
        "https://raw.githubusercontent.com/google/fonts/main/font.ttf\r\nX-Injected: 1",
    ],
)
def test_rejected_source_urls_do_not_open_network_and_preserve_existing(tmp_path, monkeypatch, bad_url):
    font_dir = _write_manifest(
        tmp_path,
        [{"file": "Test.ttf", "sha256": _sha256(b"expected"), "source_url": bad_url, "license": "OFL.txt"}],
        monkeypatch,
    )
    existing = b"existing-local-bytes"
    (font_dir / "Test.ttf").write_bytes(existing)

    def forbid(*args, **kwargs):
        raise AssertionError("network must not be opened for rejected source URL")

    monkeypatch.setattr(urllib.request, "build_opener", forbid)
    monkeypatch.setattr(urllib.request, "urlopen", forbid)

    rows = fonts.fetch()

    assert len(rows) == 1
    assert rows[0]["file"] == "Test.ttf"
    assert rows[0]["result"] == "fail"
    assert "rejected source url" in rows[0]["problem"]
    assert (font_dir / "Test.ttf").read_bytes() == existing
    _assert_no_stage_dirs(font_dir)


def _make_headers(**items: str) -> http.client.HTTPMessage:
    headers = http.client.HTTPMessage()
    for key, value in items.items():
        headers[key] = value
    return headers


@pytest.mark.parametrize(
    "redirect_target",
    [
        "http://raw.githubusercontent.com/google/fonts/main/ofl/poppins/Poppins-Regular.ttf",
        "https://evil.example/Poppins-Regular.ttf",
        "https://raw.githubusercontent.com.evil.example/Poppins-Regular.ttf",
        "file:///etc/passwd",
        "https://raw.githubusercontent.com:8443/google/fonts/main/ofl/poppins/Poppins-Regular.ttf",
    ],
)
def test_rejected_redirect_targets_fail_before_opening_target(tmp_path, monkeypatch, redirect_target):
    font_dir = _write_manifest(
        tmp_path,
        [{"file": "Redirected.ttf", "sha256": _sha256(b"expected"), "source_url": VALID_URL, "license": "OFL.txt"}],
        monkeypatch,
    )
    existing = b"keep-me-on-bad-redirect"
    (font_dir / "Redirected.ttf").write_bytes(existing)
    opened_urls: list[str] = []

    class _RedirectHandler(urllib.request.HTTPSHandler):
        def https_open(self, req):
            opened_urls.append(req.full_url)
            return self.parent.error(
                "http",
                req,
                io.BytesIO(b""),
                302,
                "Found",
                _make_headers(Location=redirect_target),
            )

    real_build_opener = urllib.request.build_opener
    monkeypatch.setattr(
        urllib.request,
        "build_opener",
        lambda *handlers: real_build_opener(*handlers, _RedirectHandler()),
    )

    rows = fonts.fetch()

    assert opened_urls == [VALID_URL]
    assert len(rows) == 1
    assert rows[0]["file"] == "Redirected.ttf"
    assert rows[0]["result"] == "fail"
    assert "rejected source url" in rows[0]["problem"] or "not allowed" in rows[0]["problem"]
    with pytest.raises(ValueError, match="rejected source url"):
        fonts._PinnedHTTPSRedirectHandler().redirect_request(
            urllib.request.Request(VALID_URL), io.BytesIO(b""), 302, "Found", _make_headers(), redirect_target
        )
    assert (font_dir / "Redirected.ttf").read_bytes() == existing
    _assert_no_stage_dirs(font_dir)


def test_allowed_redirect_within_pinned_host_succeeds(tmp_path, monkeypatch):
    payload = b"redirected-pinned-bytes"
    font_dir = _write_manifest(
        tmp_path,
        [{"file": "Ok.ttf", "sha256": _sha256(payload), "source_url": VALID_URL, "license": "OFL.txt"}],
        monkeypatch,
    )
    target = "https://raw.githubusercontent.com/google/fonts/main/ofl/poppins/Poppins-Medium.ttf"

    class _RedirectThenOk(urllib.request.HTTPSHandler):
        def __init__(self):
            super().__init__()
            self.seen: list[str] = []

        def https_open(self, req):
            self.seen.append(req.full_url)
            if req.full_url == VALID_URL:
                return self.parent.error(
                    "http",
                    req,
                    io.BytesIO(b""),
                    302,
                    "Found",
                    _make_headers(Location=target),
                )
            return _FakeResponse(payload, url=req.full_url)

    handler = _RedirectThenOk()
    real_build_opener = urllib.request.build_opener
    monkeypatch.setattr(
        urllib.request,
        "build_opener",
        lambda *handlers: real_build_opener(*handlers, handler),
    )

    rows = fonts.fetch()

    assert handler.seen == [VALID_URL, target]
    assert rows == [{"file": "Ok.ttf", "result": "fetched"}]
    assert (font_dir / "Ok.ttf").read_bytes() == payload
    _assert_no_stage_dirs(font_dir)


def test_bad_digest_direct_preserves_existing_file(tmp_path, monkeypatch):
    font_dir = _write_manifest(
        tmp_path,
        [{"file": "Bad.ttf", "sha256": _sha256(b"expected"), "source_url": VALID_URL, "license": "OFL.txt"}],
        monkeypatch,
    )
    existing = b"existing-good-fallback"
    (font_dir / "Bad.ttf").write_bytes(existing)
    monkeypatch.setattr(
        urllib.request,
        "build_opener",
        lambda *h: _FakeOpener(lambda req, _rh, _t: _FakeResponse(b"corrupt-bytes", url=req.full_url)),
    )

    rows = fonts.fetch()

    assert rows == [{"file": "Bad.ttf", "result": "fail", "problem": "sha256 mismatch"}]
    assert (font_dir / "Bad.ttf").read_bytes() == existing
    _assert_no_stage_dirs(font_dir)


def test_bad_digest_derived_preserves_existing_file_and_cleans_stage(tmp_path, monkeypatch):
    font_dir = _write_manifest(
        tmp_path,
        [
            {
                "file": "Derived.ttf",
                "sha256": _sha256(b"expected-derived"),
                "source_url": VALID_DERIVED_URL,
                "license": "OFL.txt",
                "derived": "instancer stub",
            }
        ],
        monkeypatch,
    )
    existing = b"existing-derived-file"
    final_path = font_dir / "Derived.ttf"
    final_path.write_bytes(existing)

    def fake_derive(src_path: Path, dst_path: Path) -> None:
        assert dst_path != final_path
        dst_path.write_bytes(b"wrong-derived-bytes")

    monkeypatch.setattr(fonts, "_derive_font", fake_derive)
    monkeypatch.setattr(
        urllib.request,
        "build_opener",
        lambda *h: _FakeOpener(lambda req, _rh, _t: _FakeResponse(b"source-bytes", url=req.full_url)),
    )

    rows = fonts.fetch()

    assert rows == [{"file": "Derived.ttf", "result": "fail", "problem": "sha256 mismatch"}]
    assert final_path.read_bytes() == existing
    _assert_no_stage_dirs(font_dir)


def test_derive_error_preserves_existing_file_and_cleans_stage(tmp_path, monkeypatch):
    font_dir = _write_manifest(
        tmp_path,
        [
            {
                "file": "BrokenDerive.ttf",
                "sha256": _sha256(b"expected-derived"),
                "source_url": VALID_DERIVED_URL,
                "license": "OFL.txt",
                "derived": "instancer stub",
            }
        ],
        monkeypatch,
    )
    existing = b"existing-file"
    (font_dir / "BrokenDerive.ttf").write_bytes(existing)

    def fake_derive(src_path: Path, dst_path: Path) -> None:
        dst_path.write_bytes(b"partial-derived")
        raise RuntimeError("instancer boom")

    monkeypatch.setattr(fonts, "_derive_font", fake_derive)
    monkeypatch.setattr(
        urllib.request,
        "build_opener",
        lambda *h: _FakeOpener(lambda req, _rh, _t: _FakeResponse(b"source-bytes", url=req.full_url)),
    )

    rows = fonts.fetch()

    assert len(rows) == 1
    assert rows[0]["file"] == "BrokenDerive.ttf"
    assert rows[0]["result"] == "fail"
    assert "derive failed" in rows[0]["problem"]
    assert (font_dir / "BrokenDerive.ttf").read_bytes() == existing
    _assert_no_stage_dirs(font_dir)


@pytest.mark.parametrize(
    "error",
    [
        http.client.IncompleteRead(b"partial", 100),
        ConnectionResetError("connection reset"),
        TimeoutError("timed out"),
        urllib.error.URLError("dns failure"),
    ],
)
def test_interrupted_reads_and_network_errors_return_fail_and_preserve_existing(tmp_path, monkeypatch, error):
    font_dir = _write_manifest(
        tmp_path,
        [{"file": "Interrupted.ttf", "sha256": _sha256(b"expected"), "source_url": VALID_URL, "license": "OFL.txt"}],
        monkeypatch,
    )
    existing = b"keep-existing-on-interrupt"
    (font_dir / "Interrupted.ttf").write_bytes(existing)
    monkeypatch.setattr(
        urllib.request,
        "build_opener",
        lambda *h: _FakeOpener(lambda req, _rh, _t: _FakeResponse(b"", url=req.full_url, error=error)),
    )

    rows = fonts.fetch()

    assert len(rows) == 1
    assert rows[0]["file"] == "Interrupted.ttf"
    assert rows[0]["result"] == "fail"
    assert "download failed" in rows[0]["problem"]
    assert (font_dir / "Interrupted.ttf").read_bytes() == existing
    _assert_no_stage_dirs(font_dir)


def test_check_performs_zero_network_activity(tmp_path, monkeypatch):
    def forbid(*args, **kwargs):
        raise AssertionError("check() must never access the network")

    monkeypatch.setattr(urllib.request, "build_opener", forbid)
    monkeypatch.setattr(urllib.request, "urlopen", forbid)

    # Bundled manifest check
    bundled = fonts.check()
    assert bundled
    assert all(r["result"] == "pass" for r in bundled)

    # Temporary manifest check (pass and fail rows)
    good = b"good-font"
    font_dir = _write_manifest(
        tmp_path,
        [
            {"file": "Good.ttf", "sha256": _sha256(good), "source_url": VALID_URL, "license": "Good-OFL.txt"},
            {"file": "Missing.ttf", "sha256": _sha256(b"nope"), "source_url": VALID_URL, "license": "Missing-OFL.txt"},
        ],
        monkeypatch,
    )
    (font_dir / "Good.ttf").write_bytes(good)
    (font_dir / "Good-OFL.txt").write_text("OFL", encoding="utf-8")

    rows = fonts.check()

    assert rows == [
        {"file": "Good.ttf", "result": "pass"},
        {
            "file": "Missing.ttf",
            "result": "fail",
            "problem": "missing or sha256 mismatch",
            "license": "missing",
        },
    ]
