"""Thin-client bridge from OrbitalSAR Reflex to keyless https://api.answerr.me/v1/decide.

Zero proprietary WERR boundary math is bundled in this repository. By default
(`cloud_enabled=False`), decisions stay 100% local offline with zero network calls.
When `cloud_enabled=True` or `ANSWERR_CLOUD=1`, normalized SAR anomaly telemetry is
dispatched to `https://api.answerr.me/v1/decide` for server-side WERR boundary
evaluation and cryptographic `policy_seal` receipts.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional
import urllib.request

DEFAULT_ANSWERR_API_URL = "https://api.answerr.me"


def query_answerr_decide(
    state: Dict[str, Any],
    *,
    api_url: Optional[str] = None,
    cloud_enabled: Optional[bool] = None,
    timeout_s: float = 3.5,
) -> Dict[str, Any]:
    """Dispatch a normalized telemetry state to api.answerr.me/v1/decide (offline by default)."""
    env_cloud = (os.environ.get("ANSWERR_CLOUD", "") or "").strip().lower() in {"1", "true", "yes"}
    use_cloud = env_cloud if cloud_enabled is None else bool(cloud_enabled)
    base_url = (api_url or os.environ.get("ANSWERR_API_URL") or DEFAULT_ANSWERR_API_URL).rstrip("/")

    if not use_cloud:
        risk = float(state.get("risk_score", 0.0))
        return {
            "ok": False,
            "engine_source": "local_offline",
            "verdict": "ALLOW" if risk < 0.45 else "REVIEW",
            "policy_seal": None,
            "api_url": base_url,
            "cloud_used": False,
        }

    req = urllib.request.Request(
        f"{base_url}/v1/decide",
        data=json.dumps({"state": state}).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "orbitalsar-thin-client/2.0.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        trace = data.get("trace") or {}
        seal = trace.get("policy_seal") or (trace.get("telemetry") or {}).get("policy_seal")
        return {
            "ok": True,
            "engine_source": "api.answerr.me",
            "verdict": str(data.get("verdict") or ("ALLOW" if data.get("decision") else "REVIEW")).upper(),
            "policy_seal": seal,
            "api_url": base_url,
            "cloud_used": True,
        }
    except Exception:
        return {
            "ok": False,
            "engine_source": "local_fail_closed_fallback",
            "verdict": "REVIEW",
            "policy_seal": None,
            "api_url": base_url,
            "cloud_used": True,
        }
