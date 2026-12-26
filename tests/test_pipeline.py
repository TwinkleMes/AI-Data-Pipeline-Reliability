
import sys
import pandas as pd
from pathlib import Path

import pytest

# Allow Python to import modules from the project root
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.ingestion import run_ingestion
from src.incident_detection import detect_incidents


def test_ingestion_loads_datasets():
    """Check that the project can load its input datasets."""

    datasets, _, _ = run_ingestion()

    assert isinstance(datasets, dict)
    assert len(datasets) > 0

    expected_datasets = [
        "orders_batch",
        "orders_target",
        "payments_batch",
        "inventory_snapshot",
    ]

    for dataset in expected_datasets:
        assert dataset in datasets, f"Missing dataset: {dataset}"
        assert datasets[dataset] is not None


def test_incident_detection_returns_list():
    """Check that incident detection returns a list."""

    datasets, _, _ = run_ingestion()

    incidents = detect_incidents(datasets)

    assert isinstance(incidents, list)


def test_incident_structure():
    """Check that detected incidents contain required information."""

    datasets, _, _ = run_ingestion()
    incidents = detect_incidents(datasets)

    required_fields = [
        "incident_id",
        "title",
        "severity",
        "status",
        "description",
        "evidence",
        "metrics",
        "recommended_action",
    ]

    for incident in incidents:
        for field in required_fields:
            assert field in incident, f"Missing incident field: {field}"




def test_partial_pipeline_load_detection():
    datasets = {
        "pipeline_runs": pd.DataFrame([{
            "run_id": "R1",
            "source_count": 100,
            "loaded_count": 80,
            "processed_count": 90,
            "status": "PARTIAL"
        }])
    }

    incidents = detect_incidents(datasets)
    assert "INC-01" in [i["incident_id"] for i in incidents]


def test_duplicate_order_detection():
    datasets = {
        "orders_target": pd.DataFrame({
            "order_id": ["O1", "O1", "O2"]
        })
    }

    incidents = detect_incidents(datasets)
    assert "INC-02" in [i["incident_id"] for i in incidents]


def test_payment_mismatch_detection():
    datasets = {
        "orders_batch": pd.DataFrame({
            "order_id": ["O1", "O2"]
        }),
        "payments_batch": pd.DataFrame({
            "order_id": ["O1", "O3"],
            "payment_status": ["SUCCESS", "SUCCESS"]
        })
    }

    incidents = detect_incidents(datasets)
    assert "INC-03" in [i["incident_id"] for i in incidents]


def test_schema_drift_detection():
    datasets = {
        "orders_batch": pd.DataFrame({
            "order_id": ["O1"],
            "order_date": ["2026-01-01"]
        }),
        "orders_schema_drift": pd.DataFrame({
            "order_id": ["O1"],
            "event_date": ["2026-01-01"]
        })
    }

    incidents = detect_incidents(datasets)
    assert "INC-04" in [i["incident_id"] for i in incidents]


def test_late_arriving_data_detection():
    datasets = {
        "orders_batch": pd.DataFrame({
            "order_id": ["O1", "O2"],
            "order_date": ["2026-01-01", "2026-01-15"]
        }),
        "orders_target": pd.DataFrame({
            "order_id": ["O2"],
            "order_date": ["2026-01-15"]
        })
    }

    incidents = detect_incidents(datasets)
    assert "INC-05" in [i["incident_id"] for i in incidents]


def test_data_quality_breach_detection():
    datasets = {
        "data_quality_results": pd.DataFrame([{
            "rule_name": "Null Check",
            "checked_count": 100,
            "failed_count": 10,
            "status": "FAILED"
        }])
    }

    incidents = detect_incidents(datasets)
    assert "INC-06" in [i["incident_id"] for i in incidents]
