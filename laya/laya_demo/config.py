"""Environment-driven configuration for the Laya classifier and the LLM gateway.

Lookup order for each variable:
1. Process environment (``os.environ``)
2. A local ``.env`` file (via python-dotenv)
3. Windows user/machine environment (registry) - helps when the shell was
   started before the variables were defined.
"""

from __future__ import annotations

import os
import sys
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

# Defaults - override with env vars of the same name (LAYA_MODEL, LLM_MODEL,
# EMBEDDING_MODEL). Gateways usually expose models under their own aliases,
# so set these in .env to match yours.
DEFAULT_LAYA_MODEL = "laya-classifier"
DEFAULT_LLM_MODEL = "claude-haiku"
DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"


def _windows_env(name: str) -> str | None:
    if sys.platform != "win32":
        return None
    import winreg

    locations = (
        (winreg.HKEY_CURRENT_USER, r"Environment"),
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
    )
    for hive, path in locations:
        try:
            with winreg.OpenKey(hive, path) as key:
                value, _ = winreg.QueryValueEx(key, name)
                if value:
                    return str(value)
        except OSError:
            continue
    return None


def get_env(name: str, default: str | None = None, *, required: bool = False) -> str | None:
    value = os.environ.get(name) or _windows_env(name) or default
    if required and not value:
        raise RuntimeError(f"Environment variable {name!r} is not set. See .env.example.")
    return value


def _v1(url: str) -> str:
    url = url.rstrip("/")
    return url if url.endswith("/v1") else f"{url}/v1"


# ---- Laya (decision model) -------------------------------------------------

def laya_base_url() -> str:
    return _v1(get_env("LITE_API", required=True))


def laya_api_key() -> str:
    return get_env("LITE_KEY", required=True)


def laya_model() -> str:
    return get_env("LAYA_MODEL", DEFAULT_LAYA_MODEL)


# ---- LLM gateway (chat + embeddings) ----------------------------------------

def llm_base_url() -> str:
    return _v1(get_env("LITELLM_API", required=True))


def llm_api_key() -> str:
    return get_env("LITELLM_KEY", required=True)


def llm_model() -> str:
    return get_env("LLM_MODEL", DEFAULT_LLM_MODEL)


def embedding_model() -> str:
    return get_env("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)


def get_chat_model(model: str | None = None, temperature: float = 0.2):
    """LangChain chat model pointed at the LiteLLM/OmniRoute gateway."""
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=model or llm_model(),
        base_url=llm_base_url(),
        api_key=llm_api_key(),
        temperature=temperature,
        # Some routed/combo models reject max_tokens < 16; keep a sane value.
        max_tokens=1024,
        timeout=120,
        max_retries=2,
    )


@lru_cache(maxsize=1)
def get_embeddings():
    """LangChain embeddings pointed at the gateway (e.g. text-embedding-3-small, 1536 dims)."""
    from langchain_openai import OpenAIEmbeddings

    return OpenAIEmbeddings(
        model=embedding_model(),
        base_url=llm_base_url(),
        api_key=llm_api_key(),
        # Send raw strings instead of tiktoken token arrays - proxies expect text.
        check_embedding_ctx_length=False,
    )
