"""Optional OpenTelemetry tracing helper that works cleanly in plain Python scripts.

Why we configure `TracerProvider` directly instead of calling
`agent_framework.observability.configure_otel_providers()`:
- `opentelemetry-sdk>=1.46` removed `LoggingHandler` from `opentelemetry.sdk._logs`,
  which causes `configure_otel_providers()` in `agent-framework-core==1.13.0` to fail
  with `ImportError`.
- Building the `TracerProvider` directly works for ALL backends (`console`, `phoenix`,
  `langfuse`, `otlp`, `none`) on OTel 1.39 through 1.46+.
- We also register an `atexit` flush so short-lived `.py` scripts deliver their spans
  before exiting.
"""

from __future__ import annotations

import atexit
import base64
import os
from pathlib import Path

from dotenv import load_dotenv

_REPO_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(_REPO_ROOT / ".env")
load_dotenv()

__all__ = [
    "SUPPORTED_TRACE_BACKENDS",
    "current_trace_backend",
    "flush_tracing",
    "setup_tracing",
]

SUPPORTED_TRACE_BACKENDS = ("console", "phoenix", "langfuse", "otlp", "none")
PHOENIX_DEFAULT_ENDPOINT = "http://localhost:6006"
LANGFUSE_DEFAULT_HOST = "https://cloud.langfuse.com"

_configured_backend: str | None = None
_configured_sensitive_data: bool | None = None
_tracer_provider = None


def current_trace_backend() -> str:
    """Return the active tracing backend (defaults to 'console')."""
    return os.getenv("TRACE_BACKEND", "console").strip().lower()


def flush_tracing(timeout_millis: int = 3000) -> None:
    """Flush pending spans before a short-lived Python script exits."""
    if _tracer_provider is not None and hasattr(_tracer_provider, "force_flush"):
        try:
            _tracer_provider.force_flush(timeout_millis)
        except Exception:
            pass


def _disable_tracing() -> None:
    try:
        from agent_framework.observability import disable_instrumentation

        disable_instrumentation()
    except Exception:
        pass


def _otlp_http_exporter(endpoint: str, headers: dict[str, str] | None = None):
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

    return OTLPSpanExporter(endpoint=endpoint, headers=headers or {}, timeout=2)


def setup_tracing(
    backend: str | None = None,
    *,
    enable_sensitive_data: bool = True,
    quiet: bool = False,
) -> str:
    """Enable optional OpenTelemetry tracing; never blocks a lab on failure."""
    global _configured_backend, _configured_sensitive_data

    selected = (backend if backend is not None else current_trace_backend()).strip().lower()
    if selected == "none":
        _disable_tracing()
        if not quiet:
            print("Tracing disabled (TRACE_BACKEND=none). Continue with the lab.")
        return "none"

    try:
        if _configured_backend is not None:
            if (selected, enable_sensitive_data) != (_configured_backend, _configured_sensitive_data):
                if not quiet:
                    print("Tracing settings changed: restart the kernel/process to apply them.")
            from agent_framework.observability import enable_instrumentation

            enable_instrumentation(enable_sensitive_data=bool(_configured_sensitive_data), force=True)
            if not quiet:
                print(f"Tracing → {_configured_backend} (already configured).")
            return _configured_backend

        result = _configure_tracing(selected, enable_sensitive_data=enable_sensitive_data, quiet=quiet)
        _configured_backend = result
        _configured_sensitive_data = enable_sensitive_data
        return result
    except Exception as exc:
        _disable_tracing()
        # Do not echo exporter exception text (may contain endpoints/tokens).
        if not quiet:
            print(
                f"Tracing unavailable ({type(exc).__name__}). Continue with the lab; "
                "agent execution does not require tracing."
            )
        return "none"


def _configure_tracing(backend: str, *, enable_sensitive_data: bool, quiet: bool = False) -> str:
    global _tracer_provider

    if backend not in SUPPORTED_TRACE_BACKENDS:
        raise ValueError(f"Unknown TRACE_BACKEND={backend!r}")

    from agent_framework.observability import enable_instrumentation
    from opentelemetry import trace as otel_trace
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import (
        BatchSpanProcessor,
        ConsoleSpanExporter,
        SimpleSpanProcessor,
    )

    if backend == "console":
        provider = TracerProvider(
            resource=Resource.create({"service.name": "agentic-ai-lab"})
        )
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
        msg = "Tracing → console. Spans will print below each agent run."

    elif backend == "phoenix":
        from openinference.instrumentation.agent_framework import (
            AgentFrameworkToOpenInferenceProcessor,
        )
        from openinference.semconv.resource import ResourceAttributes

        base = os.getenv("PHOENIX_COLLECTOR_ENDPOINT", PHOENIX_DEFAULT_ENDPOINT).rstrip("/")
        project = os.getenv("PHOENIX_PROJECT_NAME", "agentic-ai-lab")
        headers = {}
        if api_key := os.getenv("PHOENIX_API_KEY"):
            headers["Authorization"] = f"Bearer {api_key}"

        provider = TracerProvider(
            resource=Resource.create({ResourceAttributes.PROJECT_NAME: project})
        )
        provider.add_span_processor(AgentFrameworkToOpenInferenceProcessor())
        provider.add_span_processor(
            BatchSpanProcessor(_otlp_http_exporter(f"{base}/v1/traces", headers))
        )
        msg = f"Tracing → Phoenix at {base} (project '{project}')."

    elif backend == "langfuse":
        public_key = os.getenv("LANGFUSE_PUBLIC_KEY", "")
        secret_key = os.getenv("LANGFUSE_SECRET_KEY", "")
        if not (public_key and secret_key):
            raise ValueError("Set LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY in .env")
        host = os.getenv("LANGFUSE_HOST", LANGFUSE_DEFAULT_HOST).rstrip("/")
        auth = base64.b64encode(f"{public_key}:{secret_key}".encode()).decode()
        provider = TracerProvider(
            resource=Resource.create({"service.name": "agentic-ai-lab"})
        )
        provider.add_span_processor(
            BatchSpanProcessor(
                _otlp_http_exporter(
                    f"{host}/api/public/otel/v1/traces",
                    {"Authorization": f"Basic {auth}", "x-langfuse-ingestion-version": "4"},
                )
            )
        )
        msg = f"Tracing → Langfuse at {host}."

    else:  # otlp
        endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
        if not endpoint:
            raise ValueError("Set OTEL_EXPORTER_OTLP_ENDPOINT in .env")
        raw = os.getenv("OTEL_EXPORTER_OTLP_HEADERS", "")
        headers = dict(part.split("=", 1) for part in raw.split(",") if "=" in part)
        provider = TracerProvider(
            resource=Resource.create({"service.name": "agentic-ai-lab"})
        )
        provider.add_span_processor(
            BatchSpanProcessor(_otlp_http_exporter(f"{endpoint.rstrip('/')}/v1/traces", headers))
        )
        msg = f"Tracing → OTLP collector at {endpoint}."

    # Always register the TracerProvider BEFORE enabling instrumentation.
    otel_trace.set_tracer_provider(provider)
    enable_instrumentation(enable_sensitive_data=enable_sensitive_data, force=True)

    _tracer_provider = provider
    atexit.register(flush_tracing)

    if not quiet:
        print(msg)
    return backend
