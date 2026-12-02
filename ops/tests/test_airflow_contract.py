import ast
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_dag_is_manual_and_orders_four_gates() -> None:
    source = (ROOT / "ops/airflow/dags/banking_analytics.py").read_text(
        encoding="utf-8"
    )
    tree = ast.parse(source)
    dags = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "banking_pipeline"
    ]
    assert len(dags) == 1
    decorator = next(
        item for item in dags[0].decorator_list if isinstance(item, ast.Call)
    )
    keywords = {item.arg: item.value for item in decorator.keywords}
    assert (
        isinstance(keywords["schedule"], ast.Constant)
        and keywords["schedule"].value is None
    )
    assert (
        isinstance(keywords["catchup"], ast.Constant)
        and keywords["catchup"].value is False
    )
    tasks = [node.name for node in dags[0].body if isinstance(node, ast.FunctionDef)]
    assert tasks == ["preflight", "build", "reconcile", "publish"]
    assert "max_active_runs=1" in source
    assert "on_failure_callback=record_failure" in source


def test_compose_only_starts_local_manual_airflow() -> None:
    compose = yaml.safe_load(
        (ROOT / "ops/airflow/compose.yml").read_text(encoding="utf-8")
    )
    services = compose["services"]
    assert list(services) == ["airflow"]
    assert services["airflow"]["command"] == "standalone"
    assert "cron" not in str(compose).lower()
