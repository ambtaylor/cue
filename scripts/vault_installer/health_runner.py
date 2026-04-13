"""Orchestrate per-service health checks during the install flow."""

from __future__ import annotations

import sys
from typing import Any

# Add lib/ to path so we can import cue_vault
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent.parent / "lib"))

from cue_vault.health import HealthResult, HealthStatus, run_health_check  # noqa: E402

from .renderer import health_result_line  # noqa: E402


def check_service(
    service_key: str,
    health_config: dict[str, Any],
    credentials: dict[str, Any],
) -> HealthResult:
    """Run a single service health check and print the result."""
    result = run_health_check(service_key, health_config, credentials)

    print(f"  Verifying {service_key}... ", end="", flush=True)
    if result.status == HealthStatus.PASS:
        suffix = ""
        if result.status_code is not None:
            suffix = f" ({result.status_code}"
            if result.latency_ms is not None:
                suffix += f", {result.latency_ms}ms)"
            else:
                suffix += ")"
        print(f"OK{suffix}")
    elif result.status == HealthStatus.SKIP:
        print(f"SKIPPED — {result.error or 'no checker'}")
    else:
        print(f"FAILED — {result.error or 'unknown error'}")

    return result


def print_summary(
    results: list[HealthResult],
    services: dict[str, dict[str, Any]],
) -> None:
    """Print the aggregate health check results table."""
    print("\n=== Results ===")
    for r in results:
        name = services.get(r.service, {}).get("name", r.service)
        print(health_result_line(
            name,
            r.status.value,
            status_code=r.status_code,
            latency_ms=r.latency_ms,
            error=r.error,
        ))
    print()
