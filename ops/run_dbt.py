"""Run a single dbt build and read its result artifact."""

import json
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


class DbtRunError(RuntimeError):
    """The dbt command or its result artifact did not pass validation."""


@dataclass(frozen=True)
class DbtRun:
    invocation_id: str
    duration_seconds: float
    models_succeeded: int
    tests_passed: int
    tests_failed: int
    target_dir: Path


def run_dbt_build(
    project_dir: Path,
    profiles_dir: Path,
    target_dir: Path,
    *,
    runner: Callable = subprocess.run,
    timeout_seconds: int = 5400,
) -> DbtRun:
    """Execute dbt with a per-run target directory and reject incomplete output."""
    artifact = target_dir / "run_results.json"
    previous = artifact.stat().st_mtime_ns if artifact.exists() else None
    command = [
        "dbt",
        "build",
        "--project-dir",
        str(project_dir),
        "--profiles-dir",
        str(profiles_dir),
        "--target-path",
        str(target_dir),
        "--log-path",
        str(target_dir / "logs"),
    ]
    try:
        result = runner(
            command, capture_output=True, text=True, timeout=timeout_seconds
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise DbtRunError(
            f"dbt build could not complete: {type(exc).__name__}"
        ) from exc
    if result.returncode != 0:
        raise DbtRunError(f"dbt build failed with exit code {result.returncode}")

    if (
        previous is not None
        and artifact.exists()
        and artifact.stat().st_mtime_ns == previous
    ):
        raise DbtRunError("dbt build left a stale run_results.json")
    try:
        data = json.loads(artifact.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DbtRunError("dbt build did not produce a valid run_results.json") from exc
    results = data.get("results")
    if not isinstance(results, list) or not results:
        raise DbtRunError("dbt build returned no result nodes")
    failures = [
        node
        for node in results
        if node.get("status") not in {"success", "pass", "warn"}
    ]
    if failures:
        raise DbtRunError(f"dbt build contained {len(failures)} nonpassing nodes")
    if not any(
        str(node.get("unique_id", "")).endswith(".agg_data_quality_summary")
        and node.get("status") == "success"
        for node in results
    ):
        raise DbtRunError("dbt build did not refresh the quality summary")
    metadata = data.get("metadata") or {}
    return DbtRun(
        invocation_id=str(metadata.get("invocation_id") or "unknown"),
        duration_seconds=float(data.get("elapsed_time") or 0),
        models_succeeded=sum(
            node.get("status") == "success"
            and str(node.get("unique_id", "")).startswith("model.")
            for node in results
        ),
        tests_passed=sum(
            node.get("status") in {"pass", "warn"}
            and str(node.get("unique_id", "")).startswith("test.")
            for node in results
        ),
        tests_failed=0,
        target_dir=target_dir,
    )
