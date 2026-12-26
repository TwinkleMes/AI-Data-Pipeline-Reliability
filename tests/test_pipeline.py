
import sys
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
