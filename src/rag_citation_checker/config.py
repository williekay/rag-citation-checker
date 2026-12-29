"""Configuration from environment variables, validated at startup."""
from __future__ import annotations

import os
from dataclasses import dataclass

from .errors import ConfigError


def _num(env, name, default, cast):
    raw = env.get(name)
    if raw is None or raw == "":
        return default
    try:
        return cast(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a number, got {raw!r}") from exc


@dataclass(frozen=True)
class Settings:
    database_path: str = "rag-citation-checker.db"
    threshold: float = 0.35
    log_level: str = "WARNING"

    def __post_init__(self):
        if not (0.0 <= self.threshold <= 1.0):
            raise ConfigError("threshold must be between 0 and 1")

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env
        return cls(
            database_path=env.get("RCC_DATABASE_PATH", "rag-citation-checker.db"),
            threshold=_num(env, "RCC_THRESHOLD", 0.35, float),
            log_level=env.get("RCC_LOG_LEVEL", "WARNING"),
        )
