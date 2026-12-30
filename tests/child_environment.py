"""Build clean environments for subprocesses launched by tests.

Only variables needed to locate and start platform programs are inherited.
Test-specific settings must be passed as explicit overrides so ambient user or
CI configuration cannot silently change a child process.
"""
from __future__ import annotations

import os
from collections.abc import Mapping


_COMMON_ESSENTIALS = ("PATH", "TMP", "TEMP")
_WINDOWS_ESSENTIALS = ("SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT")


def child_environment(overrides: Mapping[str, str] | None = None) -> dict[str, str]:
    """Return a subprocess environment with platform essentials and overrides.

    The result is independent of ``os.environ``. In particular, application
    variables, registry selectors, sign-off paths, and user Git configuration
    are not propagated unless a test supplies them explicitly.
    """
    names = _COMMON_ESSENTIALS
    if os.name == "nt":
        names += _WINDOWS_ESSENTIALS

    environment = {name: os.environ[name] for name in names if name in os.environ}
    if overrides is not None:
        environment.update(overrides)
    return environment
