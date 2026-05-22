"""Development-time namespace shim for running ``python -m mdcr_agent.cli``.

The installable package lives under ``src/mdcr_agent``. This small shim keeps
the CLI examples runnable from a fresh checkout before editable installation.
"""

from __future__ import annotations

from pathlib import Path

_src_pkg = Path(__file__).resolve().parents[1] / "src" / "mdcr_agent"
if _src_pkg.exists():
    __path__.append(str(_src_pkg))  # type: ignore[name-defined]

__version__ = "0.1.0"

