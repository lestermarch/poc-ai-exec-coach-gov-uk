"""Store factory — Cosmos when configured, else the in-memory store.

Mirrors the LLM-client selection: ``COSMOS_ENDPOINT`` present → ``CosmosCoachStore`` (lazy SDK
import), else ``InMemoryCoachStore`` so offline dev and the test suite run with no Azure SDK.
"""

from __future__ import annotations

import os

from .base import CoachStore
from .memory_store import InMemoryCoachStore

_STORE: CoachStore | None = None


def get_store() -> CoachStore:
    global _STORE
    if _STORE is None:
        if os.environ.get("COSMOS_ENDPOINT"):
            from .cosmos_store import CosmosCoachStore

            _STORE = CosmosCoachStore()
        else:
            _STORE = InMemoryCoachStore()
    return _STORE


def reset_store() -> None:
    """Test hook: drop the singleton so a fresh store can be built."""
    global _STORE
    _STORE = None
