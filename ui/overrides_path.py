from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OVERRIDES_PATH = PROJECT_ROOT / "llm" / "expert_overrides.jsonl"


def resolve_overrides_path(override_path: Path | str | None = None) -> Path:
    """Resolve the single source-of-truth path for llm\\expert_overrides.jsonl."""
    if override_path is not None:
        return Path(override_path).resolve()

    env_path = os.getenv("EXPERT_OVERRIDES_PATH", "").strip()
    if env_path:
        return Path(env_path).resolve()

    return DEFAULT_OVERRIDES_PATH.resolve()