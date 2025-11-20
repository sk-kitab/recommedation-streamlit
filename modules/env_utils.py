"""Utilities for loading required environment variables."""

from __future__ import annotations

import os
from functools import lru_cache

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    # python-dotenv is optional; skip if unavailable
    pass


@lru_cache(maxsize=None)
def require_env(var_name: str) -> str:
    """
    Fetch an environment variable or raise a helpful error if it is missing.

    Parameters
    ----------
    var_name:
        The environment variable to look up.
    """
    value = os.getenv(var_name)
    if value:
        return value
    raise RuntimeError(
        f"Environment variable '{var_name}' is required but was not provided."
    )

