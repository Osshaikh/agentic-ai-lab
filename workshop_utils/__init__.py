"""Workshop helper utilities for plain Python scripts and notebooks."""

import sys

# Prevent Windows PowerShell / CMD (cp1252) from crashing with UnicodeEncodeError
# when printing arrows, dashes, currency symbols, or emoji from agent responses.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

from .clients import SUPPORTED_PROVIDERS, current_provider, get_chat_client
from .tracing import (
    SUPPORTED_TRACE_BACKENDS,
    current_trace_backend,
    flush_tracing,
    setup_tracing,
)

__all__ = [
    "SUPPORTED_PROVIDERS",
    "SUPPORTED_TRACE_BACKENDS",
    "current_provider",
    "current_trace_backend",
    "flush_tracing",
    "get_chat_client",
    "setup_tracing",
]
