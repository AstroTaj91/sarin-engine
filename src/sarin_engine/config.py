"""Bring-your-own-keys configuration.

Keys are read only from the user's environment (or a local .env file they create).
The engine never stores, logs, prints or transmits keys anywhere except to the
provider they belong to. Every physics feature works with no keys at all.

    ANTHROPIC_API_KEY   enables the agent layer (idea generation, novelty checks, red team)
    ADS_DEV_KEY         enables NASA ADS literature search (https://ui.adsabs.harvard.edu)
    GMAT_ROOT           path to a GMAT R2025a/R2026a install, for independent verification
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Default model per agent role. Users can override each with an environment variable.
DEFAULT_MODELS = {
    "ideas": "claude-opus-5-5",       # SARIN_MODEL_IDEAS
    "red_team": "claude-opus-5-5",    # SARIN_MODEL_RED_TEAM
    "novelty": "claude-fable-5-2",    # SARIN_MODEL_NOVELTY
    "triage": "claude-haiku-5-5",     # SARIN_MODEL_TRIAGE
    "reports": "claude-sonnet-5-5",   # SARIN_MODEL_REPORTS
}


def _load_dotenv(path: Path = Path(".env")) -> None:
    """Minimal .env reader (KEY=VALUE lines). Existing environment variables win."""
    if not path.is_file():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Settings:
    anthropic_key_present: bool
    ads_key_present: bool
    gmat_root: str | None
    models: dict

    @property
    def agents_enabled(self) -> bool:
        return self.anthropic_key_present

    @property
    def literature_enabled(self) -> bool:
        return self.ads_key_present


def settings() -> Settings:
    _load_dotenv()
    models = {role: os.environ.get(f"SARIN_MODEL_{role.upper()}", m) for role, m in DEFAULT_MODELS.items()}
    return Settings(
        anthropic_key_present=bool(os.environ.get("ANTHROPIC_API_KEY")),
        ads_key_present=bool(os.environ.get("ADS_DEV_KEY")),
        gmat_root=os.environ.get("GMAT_ROOT"),
        models=models,
    )


def require_key(name: str) -> str:
    """Return a key for immediate use by a provider client. Never log the result."""
    _load_dotenv()
    val = os.environ.get(name)
    if not val:
        raise RuntimeError(
            f"{name} is not set. This feature is optional; set {name} in your environment "
            f"or in a local .env file (see .env.example). Physics features work without it."
        )
    return val
