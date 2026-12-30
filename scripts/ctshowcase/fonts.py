"""Bundled OFL fonts: verify against FONTS.json (sha256) or fetch the pinned upstream files."""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from . import ASSETS

FONT_DIR = ASSETS / "fonts"
MANIFEST = FONT_DIR / "FONTS.json"
ALLOWED_HOSTS = frozenset({"raw.githubusercontent.com"})
DOWNLOAD_TIMEOUT = 60


def manifest() -> list[dict]:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))["fonts"]


def _validate_source_url(url: str) -> str:
    if not isinstance(url, str) or not url or url.strip() != url:
        raise ValueError("rejected source url: empty or malformed URL")
    if any(ch in url for ch in ("\r", "\n", "\x00", "\\")):
        raise ValueError("rejected source url: disallowed character in URL")
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https":
        raise ValueError(f"rejected source url: scheme {parsed.scheme!r} is not https")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("rejected source url: userinfo is not allowed")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("rejected source url: invalid port") from exc
    if port not in (None, 443):
        raise ValueError(f"rejected source url: port {port!r} is not allowed")
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise ValueError(f"rejected source url: host {host!r} is not pinned")
    if not parsed.path:
        raise ValueError("rejected source url: missing path")
    return url


class _PinnedHTTPSRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validate_source_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _download(url: str, timeout: int = DOWNLOAD_TIMEOUT) -> bytes:
    validated = _validate_source_url(url)
    opener = urllib.request.build_opener(_PinnedHTTPSRedirectHandler())
    req = urllib.request.Request(validated, method="GET")
    with opener.open(req, timeout=timeout) as r:
        return r.read()


def _derive_font(src_path: Path, dst_path: Path) -> None:
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer

    with TTFont(str(src_path)) as font:
        inst = instancer.instantiateVariableFont(
            font,
            {"wght": 600, "opsz": 72, "SOFT": 0, "WONK": 0},
            updateFontNames=True,
        )
        try:
            inst.save(str(dst_path))
        finally:
            if inst is not font:
                inst.close()


def check() -> list[dict]:
    out = []
    for e in manifest():
        p = FONT_DIR / e["file"]
        ok = p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == e["sha256"]
        lic = (FONT_DIR / e["license"]).is_file()
        out.append({"file": e["file"], "result": "pass" if ok and lic else "fail",
                    **({} if ok else {"problem": "missing or sha256 mismatch"}), **({} if lic else {"license": "missing"})})
    return out


def fetch() -> list[dict]:
    out = []
    for e in manifest():
        p = FONT_DIR / e["file"]
        if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == e["sha256"]:
            out.append({"file": e["file"], "result": "present"})
            continue
        try:
            data = _download(e["source_url"], timeout=DOWNLOAD_TIMEOUT)
        except ValueError as exc:
            out.append({"file": e["file"], "result": "fail", "problem": str(exc)})
            continue
        except (urllib.error.URLError, http.client.HTTPException, OSError) as exc:
            out.append({"file": e["file"], "result": "fail", "problem": f"download failed: {exc}"})
            continue
        with tempfile.TemporaryDirectory(dir=p.parent, prefix=".font-stage-") as tmpdir:
            stage_dir = Path(tmpdir)
            candidate_path = stage_dir / "candidate.ttf"
            if e.get("derived"):
                src_path = stage_dir / "source.ttf"
                src_path.write_bytes(data)
                try:
                    _derive_font(src_path, candidate_path)
                    data = candidate_path.read_bytes()
                except Exception as exc:
                    out.append({"file": e["file"], "result": "fail", "problem": f"derive failed: {exc}"})
                    continue
            if hashlib.sha256(data).hexdigest() != e["sha256"]:
                out.append({"file": e["file"], "result": "fail", "problem": "sha256 mismatch"})
                continue
            if not e.get("derived"):
                candidate_path.write_bytes(data)
            os.replace(candidate_path, p)
        out.append({"file": e["file"], "result": "fetched"})
    return out
