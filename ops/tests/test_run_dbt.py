import json
import subprocess
from pathlib import Path

import pytest

from ops.run_dbt import DbtRunError, run_dbt_build


def test_failed_build_does_not_read_stale_results(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    (target / "run_results.json").write_text('{"results": [{"status": "pass"}]}')

    def fail(command, **kwargs):
        return subprocess.CompletedProcess(command, 1, stdout="failed", stderr="")

    with pytest.raises(DbtRunError, match="dbt build failed"):
        run_dbt_build(tmp_path, tmp_path, target, runner=fail)


def test_successful_build_counts_models_and_tests(tmp_path: Path) -> None:
    target = tmp_path / "target"

    def succeed(command, **kwargs):
        assert "build" in command
        assert "--target-path" in command
        assert "--log-path" in command
        target.mkdir(exist_ok=True)
        (target / "run_results.json").write_text(
            json.dumps(
                {
                    "metadata": {"invocation_id": "example-invocation"},
                    "elapsed_time": 17.5,
                    "results": [
                        {"unique_id": "model.banking.fact", "status": "success"},
                        {
                            "unique_id": "model.banking.agg_data_quality_summary",
                            "status": "success",
                        },
                        {"unique_id": "test.banking.unique_fact", "status": "pass"},
                    ],
                }
            ),
            encoding="utf-8",
        )
        return subprocess.CompletedProcess(command, 0, stdout="done", stderr="")

    result = run_dbt_build(tmp_path, tmp_path, target, runner=succeed)
    assert result.invocation_id == "example-invocation"
    assert result.models_succeeded == 2
    assert result.tests_passed == 1
    assert result.tests_failed == 0
    assert result.duration_seconds == 17.5


def test_nonpassing_result_fails_even_with_zero_exit(tmp_path: Path) -> None:
    target = tmp_path / "target"

    def invalid(command, **kwargs):
        target.mkdir(exist_ok=True)
        (target / "run_results.json").write_text(
            json.dumps(
                {"results": [{"unique_id": "test.banking.x", "status": "fail"}]}
            ),
            encoding="utf-8",
        )
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    with pytest.raises(DbtRunError, match="nonpassing"):
        run_dbt_build(tmp_path, tmp_path, target, runner=invalid)


def test_missing_current_quality_model_cannot_validate_stale_snapshot(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"

    def incomplete(command, **kwargs):
        target.mkdir(exist_ok=True)
        (target / "run_results.json").write_text(
            json.dumps(
                {"results": [{"unique_id": "model.banking.fact", "status": "success"}]}
            ),
            encoding="utf-8",
        )
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    with pytest.raises(DbtRunError, match="quality summary"):
        run_dbt_build(tmp_path, tmp_path, target, runner=incomplete)


def test_success_exit_cannot_reuse_old_run_results(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    (target / "run_results.json").write_text(
        json.dumps(
            {
                "results": [
                    {
                        "unique_id": "model.banking.agg_data_quality_summary",
                        "status": "success",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    def no_artifact_update(command, **kwargs):
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    with pytest.raises(DbtRunError, match="stale"):
        run_dbt_build(tmp_path, tmp_path, target, runner=no_artifact_update)
