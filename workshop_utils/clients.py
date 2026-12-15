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
    "openai",
    "azure-openai",
    "anthropic",
    "ollama",
    "bedrock",
    "gemini",
)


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

        if not os.getenv("FOUNDRY_PROJECT_ENDPOINT") and "project_endpoint" not in overrides:
            raise ValueError(
                "FOUNDRY_PROJECT_ENDPOINT is not set. Copy .env.example to .env and "
                "fill in your Azure AI Foundry project endpoint (see SETUP.md)."
            )
        if _ssl_verification_disabled():
            overrides.setdefault("connection_verify", False)
        return FoundryChatClient(
            credential=AzureCliCredential(tenant_id=os.getenv("AZURE_TENANT_ID")),
            **overrides,
        )

    if provider == "openai":
        # Non-reasoning models (e.g. gpt-4o) reject `reasoning.encrypted_content`
        # on the Responses API in agent-framework-openai>=1.11.0. Set
        # OPENAI_USE_CHAT_COMPLETIONS=true in .env if you hit HTTP 400 on gpt-4o.
        if os.getenv("OPENAI_USE_CHAT_COMPLETIONS", "").strip().lower() in {"1", "true", "yes"}:
            from agent_framework.openai import OpenAIChatCompletionClient

            return OpenAIChatCompletionClient(**overrides)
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
            params["azure_endpoint"] = endpoint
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
