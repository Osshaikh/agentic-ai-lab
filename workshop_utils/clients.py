"""Provider-agnostic chat client factory.

Set ONE environment variable in `.env` — `MODEL_PROVIDER` — and every lab
runs without changing any Python code.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

# Always look for `.env` starting from the repo root (and current directory).
_REPO_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(_REPO_ROOT / ".env")
load_dotenv()

__all__ = ["SUPPORTED_PROVIDERS", "current_provider", "get_chat_client"]

SUPPORTED_PROVIDERS = (
    "foundry",
    "azure-openai",
    "openrouter",
    "openai",
    "anthropic",
    "ollama",
    "bedrock",
    "gemini",
)


def _reject_placeholder(var_name: str, value: str | None) -> None:
    if value and ("<" in value or ">" in value):
        raise ValueError(
            f"{var_name} still contains a template placeholder ({value!r}). "
            "Open `.env` and replace `<...>` with your real endpoint/API key."
        )


def _strip_suffix(url: str, suffixes: tuple[str, ...]) -> str:
    cleaned = url.strip().rstrip("/")
    for suffix in suffixes:
        if cleaned.lower().endswith(suffix.lower()):
            cleaned = cleaned[: -len(suffix)].rstrip("/")
    return cleaned


def _azure_resource_root(endpoint: str) -> str:
    """Return the root Azure resource URL (https://<resource>.services.ai.azure.com/)."""
    from urllib.parse import urlparse

    parsed = urlparse(endpoint.strip())
    if parsed.scheme and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}/"
    return endpoint.strip()


def _ssl_verification_disabled() -> bool:
    return os.getenv("SSL_VERIFY", "true").strip().lower() in {"false", "0", "no", "off"}


def _disable_ssl_verification() -> None:
    import ssl

    original = ssl.create_default_context

    def unverified(*args: Any, **kwargs: Any) -> ssl.SSLContext:
        ctx = original(*args, **kwargs)
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx

    ssl.create_default_context = unverified  # type: ignore[assignment]
    ssl._create_default_https_context = unverified  # type: ignore[attr-defined]


if _ssl_verification_disabled():
    _disable_ssl_verification()


def current_provider() -> str:
    """Return the active provider name (defaults to 'foundry')."""
    return os.getenv("MODEL_PROVIDER", "foundry").strip().lower()


def get_chat_client(**overrides: Any):
    """Build and return an Agent Framework chat client for MODEL_PROVIDER."""
    provider = current_provider()

    if provider == "foundry":
        endpoint = overrides.get("project_endpoint") or os.getenv("FOUNDRY_PROJECT_ENDPOINT")
        if not endpoint:
            raise ValueError(
                "FOUNDRY_PROJECT_ENDPOINT is not set. Copy .env.example to .env and "
                "fill in your Azure AI Foundry project endpoint (see SETUP.md)."
            )
        _reject_placeholder("FOUNDRY_PROJECT_ENDPOINT", endpoint)

        # If FOUNDRY_API_KEY is supplied, route to the same Foundry resource's
        # Responses API using key auth (no `az login` / RBAC needed).
        foundry_key = (os.getenv("FOUNDRY_API_KEY") or "").strip()
        _reject_placeholder("FOUNDRY_API_KEY", foundry_key)
        if foundry_key and "credential" not in overrides:
            from agent_framework.openai import OpenAIChatClient

            params: dict[str, Any] = {
                "azure_endpoint": _azure_resource_root(endpoint),
                "api_key": foundry_key,
            }
            if model := os.getenv("FOUNDRY_MODEL"):
                params["model"] = model
            params.update({k: v for k, v in overrides.items() if k != "project_endpoint"})
            return OpenAIChatClient(**params)

        try:
            from agent_framework.foundry import FoundryChatClient
            from azure.identity import AzureCliCredential
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError(
                f"Could not import Foundry provider ({exc}). "
                "Make sure you ran `uv pip install -e .` and that "
                "`agent-framework-openai>=1.12.0` is installed alongside "
                "`agent-framework-foundry==1.10.4`."
            ) from exc

        if _ssl_verification_disabled():
            overrides.setdefault("connection_verify", False)
        return FoundryChatClient(
            credential=AzureCliCredential(tenant_id=os.getenv("AZURE_TENANT_ID")),
            **overrides,
        )

    if provider == "openrouter":
        from agent_framework.openai import OpenAIChatCompletionClient

        api_key = (os.getenv("OPENROUTER_API_KEY") or "").strip()
        if not api_key and "api_key" not in overrides:
            raise ValueError(
                "OPENROUTER_API_KEY is not set. Copy .env.example to .env and "
                "fill in your OpenRouter API key."
            )
        _reject_placeholder("OPENROUTER_API_KEY", api_key)
        base_url = _strip_suffix(
            os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
            ("/chat/completions", "/responses"),
        )
        params = {
            "base_url": base_url,
            "api_key": api_key,
            "model": os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini"),
        }
        params.update(overrides)
        return OpenAIChatCompletionClient(**params)

    if provider == "openai":
        # Non-reasoning models (e.g. gpt-4o) reject `reasoning.encrypted_content`
        # on the Responses API in agent-framework-openai>=1.11.0. Set
        # OPENAI_USE_CHAT_COMPLETIONS=true in .env if you hit HTTP 400 on gpt-4o.
        if os.getenv("OPENAI_USE_CHAT_COMPLETIONS", "").strip().lower() in {"1", "true", "yes"}:
            from agent_framework.openai import OpenAIChatCompletionClient

            params = {}
            if model := (os.getenv("OPENAI_CHAT_MODEL") or os.getenv("OPENAI_MODEL")):
                params["model"] = model
            params.update(overrides)
            return OpenAIChatCompletionClient(**params)
        from agent_framework.openai import OpenAIChatClient

        return OpenAIChatClient(**overrides)

    if provider == "azure-openai":
        use_cc = os.getenv("OPENAI_USE_CHAT_COMPLETIONS", "").strip().lower() in {"1", "true", "yes"}
        if use_cc:
            from agent_framework.openai import OpenAIChatCompletionClient as ClientCls
        else:
            from agent_framework.openai import OpenAIChatClient as ClientCls

        params: dict[str, Any] = {}
        if endpoint := os.getenv("AZURE_OPENAI_ENDPOINT"):
            _reject_placeholder("AZURE_OPENAI_ENDPOINT", endpoint)
            params["azure_endpoint"] = _azure_resource_root(endpoint)
        _reject_placeholder("AZURE_OPENAI_API_KEY", os.getenv("AZURE_OPENAI_API_KEY"))
        api_version = (os.getenv("AZURE_OPENAI_API_VERSION") or "").strip()
        # Azure OpenAI's Responses API (/openai/v1/responses) rejects legacy date-pinned
        # Chat Completions api_version values like '2024-10-21' with HTTP 400.
        if api_version and (use_cc or api_version in {"v1", "preview"}):
            params["api_version"] = api_version
        if model := os.getenv("AZURE_OPENAI_MODEL"):
            params["model"] = model
        if not os.getenv("AZURE_OPENAI_API_KEY"):
            from azure.identity import AzureCliCredential

            params["credential"] = AzureCliCredential(tenant_id=os.getenv("AZURE_TENANT_ID"))
        params.update(overrides)
        return ClientCls(**params)

    if provider == "anthropic":
        try:
            from agent_framework.anthropic import AnthropicClient
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError(
                "Anthropic provider not installed. Run: uv pip install -e '.[anthropic]'"
            ) from exc
        return AnthropicClient(**overrides)

    if provider == "ollama":
        try:
            from agent_framework.ollama import OllamaChatClient
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError(
                "Ollama provider not installed. Run: uv pip install -e '.[ollama]'"
            ) from exc
        return OllamaChatClient(**overrides)

    if provider == "bedrock":
        try:
            from agent_framework.bedrock import BedrockChatClient
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError(
                "Bedrock provider not installed. Run: uv pip install -e '.[bedrock]'"
            ) from exc
        return BedrockChatClient(**overrides)

    if provider == "gemini":
        # Gemini's OpenAI-compatible endpoint implements Chat Completions (not Responses API).
        from agent_framework.openai import OpenAIChatCompletionClient

        params = {
            "base_url": os.getenv(
                "GEMINI_BASE_URL",
                "https://generativelanguage.googleapis.com/v1beta/openai/",
            ),
            "api_key": os.getenv("GEMINI_API_KEY", ""),
            "model": os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
        }
        params.update(overrides)
        return OpenAIChatCompletionClient(**params)

    raise ValueError(
        f"Unknown MODEL_PROVIDER={provider!r}. Supported: {', '.join(SUPPORTED_PROVIDERS)}."
    )
