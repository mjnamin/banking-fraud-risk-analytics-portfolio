import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_pull_request_validation_stays_offline() -> None:
    workflow = yaml.safe_load((ROOT / ".github/workflows/validate.yml").read_text())
    assert "pull_request" in workflow.get("on", workflow.get(True, {}))
    assert workflow["permissions"] == {"contents": "read"}
    commands = "\n".join(
        str(step.get("run", ""))
        for job in workflow["jobs"].values()
        for step in job["steps"]
    )
    assert "dbt parse --no-partial-parse" in commands
    assert "ruff format --check ops" in commands
    assert "dbt compile" not in commands
    assert "dbt build" not in commands
    assert "secrets." not in str(workflow)


def test_s3_preflight_policy_cannot_upload_or_list_bucket() -> None:
    policy = json.loads(
        (ROOT / "ops/s3-preflight-policy.json").read_text(encoding="utf-8")
    )
    statements = policy["Statement"]
    assert len(statements) == 1
    assert statements[0]["Action"] == "s3:GetObject"
    resources = statements[0]["Resource"]
    assert len(resources) == 2
    assert all(
        resource.endswith(("/transactions_raw.csv", "/users_raw.csv"))
        for resource in resources
    )
