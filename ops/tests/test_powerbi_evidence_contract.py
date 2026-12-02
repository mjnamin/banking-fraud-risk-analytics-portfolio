"""Structural contract checks for the PBIP model and report definitions."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "dashboards/powerbi/Banking_Fraud_Risk_Analytics.SemanticModel/definition"
EVIDENCE_TABLE = MODEL_DIR / "tables/AIRFLOW_DBT_RUN_EVIDENCE.tmdl"
FACT_TABLE = MODEL_DIR / "tables/FCT_TRANSACTIONS.tmdl"
MODEL = MODEL_DIR / "model.tmdl"
PAGE_DIR = (
    ROOT / "dashboards/powerbi/Banking_Fraud_Risk_Analytics.Report/definition/pages/portfolio_page_6"
)
PAGE = PAGE_DIR / "page.json"


class PowerBiEvidenceContractTests(unittest.TestCase):
    def test_evidence_table_uses_snowflake_directquery_and_expected_columns(self):
        table = EVIDENCE_TABLE.read_text(encoding="utf-8")

        self.assertIn('Source{[Name = "BANKING_ANALYTICS", Kind = "Database"]}', table)
        self.assertIn(
            '#"Navigation 1"{[Name = "ANALYTICS", Kind = "Schema"]}[Data]', table
        )
        self.assertIn(
            '[Name = "AIRFLOW_DBT_RUN_EVIDENCE", Kind = "Table"]', table
        )
        self.assertIn("mode: directQuery", table)
        for column in (
            "EXECUTION_ID",
            "STATUS",
            "STARTED_AT",
            "FINISHED_AT",
            "DURATION_SECONDS",
            "MODELS_SUCCEEDED",
            "TESTS_PASSED",
            "TESTS_FAILED",
            "CREATED_AT",
        ):
            self.assertIn(f"column {column}\n", table)

    def test_latest_run_measures_are_dynamic_and_old_status_is_removed(self):
        evidence = EVIDENCE_TABLE.read_text(encoding="utf-8")
        fact = FACT_TABLE.read_text(encoding="utf-8")

        for measure in (
            "Latest Run Status",
            "Latest Run Test Summary",
            "Latest Run Models",
            "Latest Run Duration",
            "Latest Run Finished UTC",
        ):
            self.assertIn(f"measure '{measure}'", evidence)
        self.assertNotIn("measure 'dbt Evidence' = \"Unverified\"", fact)
        self.assertIn("FINISHED_AT", evidence)
        self.assertIn("CREATED_AT", evidence)
        self.assertIn("No evidence", evidence)

    def test_model_references_the_evidence_table(self):
        model = MODEL.read_text(encoding="utf-8")

        self.assertIn("ref table AIRFLOW_DBT_RUN_EVIDENCE", model)

    def test_page_six_has_two_card_rows_without_history_table(self):
        page = json.loads(PAGE.read_text(encoding="utf-8"))
        visuals = [
            json.loads(path.read_text(encoding="utf-8"))
            for path in (PAGE_DIR / "visuals").glob("*/visual.json")
        ]
        measures = set()
        history_columns = set()
        card_bindings = {}
        all_visual_text = json.dumps(visuals)

        for visual in visuals:
            query_state = visual["visual"].get("query", {}).get("queryState", {})
            projections = query_state.get("Values", {}).get("projections", [])
            projections += query_state.get("Data", {}).get("projections", [])
            for projection in projections:
                field = projection.get("field", {})
                measure = field.get("Measure", {})
                if measure:
                    name = measure.get("Property")
                    measures.add(name)
                    entity = (
                        measure.get("Expression", {})
                        .get("SourceRef", {})
                        .get("Entity")
                    )
                    if visual["visual"].get("visualType") in ("card", "cardVisual"):
                        card_bindings[name] = (entity, visual["position"]["y"])
                column = field.get("Column", {})
                if column.get("Expression", {}).get("SourceRef", {}).get(
                    "Entity"
                ) == "AIRFLOW_DBT_RUN_EVIDENCE":
                    history_columns.add(column.get("Property"))

        for measure in (
            "Latest Run Status",
            "Latest Run Test Summary",
            "Latest Run Models",
            "Latest Run Duration",
            "Latest Run Finished UTC",
        ):
            self.assertIn(measure, measures)

        quality_cards = {
            "Fact Rows Snapshot",
            "Eligible Rows Snapshot",
            "Profile Match Snapshot",
            "Unknown Location Snapshot",
            "Date Coverage Snapshot",
        }
        self.assertTrue(quality_cards.issubset(card_bindings))
        quality_rows = {
            round(card_bindings[measure][1]) for measure in quality_cards
        }
        self.assertEqual(len(quality_rows), 1)
        for measure in (
            "Latest Run Status",
            "Latest Run Test Summary",
            "Latest Run Models",
            "Latest Run Duration",
            "Latest Run Finished UTC",
        ):
            self.assertIn(measure, card_bindings)
            self.assertEqual(card_bindings[measure][0], "AIRFLOW_DBT_RUN_EVIDENCE")
        run_rows = {
            round(card_bindings[measure][1])
            for measure in (
                "Latest Run Status",
                "Latest Run Test Summary",
                "Latest Run Models",
                "Latest Run Duration",
                "Latest Run Finished UTC",
            )
        }
        self.assertEqual(len(run_rows), 1)
        self.assertLess(next(iter(quality_rows)), next(iter(run_rows)))
        self.assertFalse(history_columns)
        self.assertNotIn("Unverified", all_visual_text)
        self.assertEqual(page["displayName"], "Pipeline Health & Data Quality")
        self.assertEqual((page["width"], page["height"]), (1440, 900))

    def test_page_six_visuals_stay_inside_canvas(self):
        paths = list((PAGE_DIR / "visuals").glob("*/visual.json"))
        visuals = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
        names = [visual["name"] for visual in visuals]

        self.assertEqual(len(names), len(set(names)))
        for path, visual in zip(paths, visuals, strict=True):
            self.assertEqual(visual["name"], path.parent.name)

        for visual in visuals:
            position = visual["position"]
            with self.subTest(visual=visual["name"]):
                self.assertGreaterEqual(position["x"], 0)
                self.assertGreaterEqual(position["y"], 0)
                self.assertLessEqual(position["x"] + position["width"], 1440)
                self.assertLessEqual(position["y"] + position["height"], 900)


if __name__ == "__main__":
    unittest.main()

