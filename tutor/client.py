"""Anthropic API access for the optional AI Tutor.

Keys are read from the environment (or .env, loaded in app.py). They are never displayed, logged or stored.
Milestone 2 provides key detection and a connection test; the tutor itself arrives in milestone 9.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import anthropic


@dataclass(frozen=True)
class KeyStatus:
    detected: bool
    source: str          # which variable holds it, or a hint when none


def key_status() -> KeyStatus:
    if os.environ.get("ANTHROPIC_API_KEY", "").strip():
        return KeyStatus(True, "ANTHROPIC_API_KEY")
    if os.environ.get("ANTHROPIC_AUTH_TOKEN", "").strip():
        return KeyStatus(True, "ANTHROPIC_AUTH_TOKEN")
    return KeyStatus(False, "No key in the environment or .env. An `ant auth login` profile may still work: use Test connection.")


def resolve_model_id(settings: dict) -> str:
    return os.environ.get("MODEL_ID", "").strip() or settings["model"]["model_id"]


@dataclass(frozen=True)
class ConnectionResult:
    ok: bool
    message: str


def check_connection(model_id: str) -> ConnectionResult:
    """Look up the configured model via the Models API (costs no tokens)."""
    try:
        client = anthropic.Anthropic(max_retries=0, timeout=15.0)
        model = client.models.retrieve(model_id)
        return ConnectionResult(True, f"Connected. Model “{model.display_name}” ({model.id}) is available.")
    except anthropic.AuthenticationError:
        return ConnectionResult(False, "The API rejected the credentials (401). Check ANTHROPIC_API_KEY in your .env.")
    except anthropic.PermissionDeniedError:
        return ConnectionResult(False, "The key works but lacks permission for this model (403).")
    except anthropic.NotFoundError:
        return ConnectionResult(False, f"Model “{model_id}” was not found (404). Check MODEL_ID / Settings.")
    except anthropic.RateLimitError:
        return ConnectionResult(False, "Rate limited (429). Wait a moment and try again.")
    except anthropic.APIStatusError as exc:
        return ConnectionResult(False, f"The API returned an error ({exc.status_code}).")
    except anthropic.APIConnectionError:
        return ConnectionResult(False, "Couldn't reach the API. Check your internet connection or proxy.")
    except anthropic.AnthropicError as exc:
        return ConnectionResult(False, f"Not configured: {type(exc).__name__}. Add ANTHROPIC_API_KEY to .env.")
    except TypeError as exc:
        # The SDK raises TypeError when no credentials can be resolved at all.
        if "authentication" in str(exc).lower():
            return ConnectionResult(
                False, "No credentials found. Run `ant auth login`, or add ANTHROPIC_API_KEY to .env, then restart the app."
            )
        raise
