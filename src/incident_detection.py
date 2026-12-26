
from pathlib import Path
import sys
import pandas as pd

# Allow this file to import ingestion.py when run directly.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from ingestion import run_ingestion


def get_dataset(datasets, name):
    """Return a dataset or an empty DataFrame if unavailable."""
    return datasets.get(name, pd.DataFrame())


def add_incident(incidents, incident_id, title, severity,
                 description, evidence, metrics, recommended_action):
    """Store one detected incident in a consistent structure."""
    incidents.append({
        "incident_id": incident_id,
        "title": title,
        "severity": severity,
        "status": "DETECTED",
        "description": description,
        "evidence": evidence,
        "metrics": metrics,
        "recommended_action": recommended_action
    })


def detect_partial_load(datasets, incidents):
    runs = get_dataset(datasets, "pipeline_runs")
    tasks = get_dataset(datasets, "pipeline_tasks")

    if runs.empty:
        return

    for _, run in runs.iterrows():
        source = int(run.get("source_count", 0))
        loaded = int(run.get("loaded_count", 0))
        processed = int(run.get("processed_count", 0))
        run_id = str(run.get("run_id", "UNKNOWN"))
        status = str(run.get("status", "")).upper()

        run_tasks = tasks[tasks["run_id"].astype(str) == run_id] if (
            not tasks.empty and "run_id" in tasks.columns
        ) else pd.DataFrame()

        failed_tasks = []
        if not run_tasks.empty:
            failed_tasks = run_tasks[
                run_tasks["task_status"].astype(str).str.upper().isin(
                    ["FAILED", "ERROR"]
                )
            ]["task_name"].astype(str).tolist()

        if source > loaded or status in ["FAILED", "PARTIAL", "WARNING"]:
            missing = max(source - loaded, 0)

            severity = "CRITICAL" if missing > 0 else "HIGH"

            add_incident(
                incidents,
                "INC-01",
                "Partial Pipeline Load",
                severity,
                "The pipeline did not load all expected source records.",
                [
                    f"Run ID: {run_id}",
                    f"Pipeline status: {status}",
                    f"Source records: {source}",
                    f"Loaded records: {loaded}",
                    f"Processed records: {processed}",
                    f"Failed tasks: {failed_tasks}"
                ],
                {
                    "source_count": source,
                    "loaded_count": loaded,
                    "missing_records": missing,
                    "load_completion_percentage": round(
                        loaded / source * 100, 2
                    ) if source else 0
                },
                "Inspect the failed task and target batch. Stage and validate "
                "the missing records before requesting an approved restart."
            )


def detect_duplicates(datasets, incidents):
    target = get_dataset(datasets, "orders_target")

    if target.empty or "order_id" not in target.columns:
        return

    duplicate_mask = target.duplicated(
        subset=["order_id"], keep=False
    )

    duplicate_rows = target[duplicate_mask]
    duplicate_ids = (
        duplicate_rows["order_id"].dropna().astype(str).unique().tolist()
    )

    if duplicate_ids:
        add_incident(
            incidents,
            "INC-02",
            "Duplicate Orders in Target",
            "HIGH",
            "The target dataset contains repeated order business keys.",
            [
                f"Target rows: {len(target)}",
                f"Rows involved in duplicates: {len(duplicate_rows)}",
                f"Duplicate order IDs: {duplicate_ids[:20]}"
            ],
            {
                "target_rows": len(target),
                "duplicate_rows": len(duplicate_rows),
                "unique_duplicate_order_ids": len(duplicate_ids)
            },
            "Review duplicate records and deduplicate a staging copy using "
            "order_id. Preserve the raw target and require approval."
        )


def detect_payment_mismatch(datasets, incidents):
    orders = get_dataset(datasets, "orders_batch")
    payments = get_dataset(datasets, "payments_batch")

    if orders.empty or payments.empty:
        return

    if "order_id" not in orders.columns or "order_id" not in payments.columns:
        return

    order_ids = set(orders["order_id"].dropna().astype(str))
    payment_ids = payments["order_id"].dropna().astype(str)

    successful_statuses = ["SUCCESS", "SUCCESSFUL", "PAID", "COMPLETED"]

    successful = payments[
        payments["payment_status"].astype(str).str.upper().isin(
            successful_statuses
        )
    ].copy()

    successful_ids = successful["order_id"].astype(str)

    missing_payment_ids = sorted(order_ids - set(successful_ids))
    duplicate_payment_ids = (
        successful_ids[successful_ids.duplicated(keep=False)]
        .unique().tolist()
    )

    orphan_payment_ids = sorted(set(payment_ids) - order_ids)

    if missing_payment_ids or duplicate_payment_ids or orphan_payment_ids:
        add_incident(
            incidents,
            "INC-03",
            "Payment Reconciliation Mismatch",
            "HIGH",
            "Order and successful payment references do not reconcile.",
            [
                f"Incoming orders: {len(order_ids)}",
                f"Successful payment records: {len(successful)}",
                f"Orders without successful payment: {missing_payment_ids[:20]}",
                f"Orders with repeated successful payments: {duplicate_payment_ids[:20]}",
                f"Payments referencing unknown orders: {orphan_payment_ids[:20]}"
            ],
            {
                "order_count": len(order_ids),
                "successful_payment_count": len(successful),
                "orders_without_successful_payment": len(missing_payment_ids),
                "duplicate_payment_order_ids": len(duplicate_payment_ids),
                "orphan_payment_references": len(orphan_payment_ids)
            },
            "Reconcile payment references by order_id. Investigate missing, "
            "duplicate and orphan payment records before financial reporting."
        )


def detect_schema_drift(datasets, incidents):
    batch = get_dataset(datasets, "orders_batch")
    drift = get_dataset(datasets, "orders_schema_drift")

    if batch.empty or drift.empty:
        return

    expected_columns = set(batch.columns)
    actual_columns = set(drift.columns)

    added = sorted(actual_columns - expected_columns)
    removed = sorted(expected_columns - actual_columns)

    type_changes = []

    for column in sorted(expected_columns.intersection(actual_columns)):
        expected_type = str(batch[column].dtype)
        actual_type = str(drift[column].dtype)

        if expected_type != actual_type:
            type_changes.append({
                "column": column,
                "expected_type": expected_type,
                "actual_type": actual_type
            })

    if added or removed or type_changes:
        details = []

        if added:
            details.append(f"Added columns: {added}")

        if removed:
            details.append(f"Removed columns: {removed}")

        if type_changes:
            details.append(f"Type changes: {type_changes}")

        add_incident(
            incidents,
            "INC-04",
            "Schema Drift Detected",
            "HIGH",
            "The incoming schema differs from the baseline orders schema.",
            details,
            {
                "added_columns": added,
                "removed_columns": removed,
                "type_changes": type_changes
            },
            "Compare the changed schema with the schema contract. Validate "
            "renames and types before applying a compatibility mapping."
        )


def detect_late_arriving_data(datasets, incidents):
    batch = get_dataset(datasets, "orders_batch")
    target = get_dataset(datasets, "orders_target")

    if batch.empty or target.empty:
        return

    if "order_date" not in batch.columns or "order_date" not in target.columns:
        return

    batch_copy = batch.copy()
    target_copy = target.copy()

    batch_copy["parsed_date"] = pd.to_datetime(
        batch_copy["order_date"], errors="coerce"
    )
    target_copy["parsed_date"] = pd.to_datetime(
        target_copy["order_date"], errors="coerce"
    )

    valid_target_dates = target_copy["parsed_date"].dropna()

    if valid_target_dates.empty:
        return

    watermark = valid_target_dates.max()

    target_ids = set(target["order_id"].dropna().astype(str))
    missing_from_target = batch_copy[
        ~batch_copy["order_id"].astype(str).isin(target_ids)
    ]

    late_records = missing_from_target[
        missing_from_target["parsed_date"] <= watermark
    ]

    if not late_records.empty:
        late_ids = late_records["order_id"].dropna().astype(str).tolist()

        add_incident(
            incidents,
            "INC-05",
            "Potential Late-Arriving Records",
            "MEDIUM",
            "Incoming records are absent from the target and have dates "
            "at or before the latest date currently loaded in the target. "
            "This is a potential late-data signal, not proof of lateness.",
            [
                f"Target date watermark: {watermark}",
                f"Potential late records: {len(late_records)}",
                f"Example order IDs: {late_ids[:20]}"
            ],
            {
                "target_watermark": str(watermark),
                "potential_late_records": len(late_records)
            },
            "Verify the source event timestamps and ingestion history. "
            "If confirmed, backfill the missing records in a controlled "
            "staging batch."
        )


def detect_quality_breach(datasets, incidents):
    quality = get_dataset(datasets, "data_quality_results")

    if quality.empty:
        return

    failed = quality[
        quality["status"].astype(str).str.upper().isin(
            ["FAILED", "FAIL", "BREACH"]
        )
    ]

    if not failed.empty:
        evidence = []

        for _, row in failed.iterrows():
            evidence.append(
                f"Rule: {row.get('rule_name', 'Unknown')}; "
                f"Checked: {row.get('checked_count', 0)}; "
                f"Failed: {row.get('failed_count', 0)}"
            )

        total_failed = int(
            pd.to_numeric(failed["failed_count"], errors="coerce")
            .fillna(0).sum()
        )

        add_incident(
            incidents,
            "INC-06",
            "Data Quality Threshold Breach",
            "HIGH",
            "One or more data quality rules are marked as failed.",
            evidence,
            {
                "failed_quality_rules": len(failed),
                "total_failed_records_reported": total_failed
            },
            "Quarantine invalid records in a separate output, investigate "
            "the failed rules and validate the clean dataset before loading."
        )


def detect_incidents(datasets):
    incidents = []

    detect_partial_load(datasets, incidents)
    detect_duplicates(datasets, incidents)
    detect_payment_mismatch(datasets, incidents)
    detect_schema_drift(datasets, incidents)
    detect_late_arriving_data(datasets, incidents)
    detect_quality_breach(datasets, incidents)

    return incidents


def main():
    print("\n" + "=" * 65)
    print("NORTHSTAR - INCIDENT DETECTION ENGINE")
    print("=" * 65)

    datasets, configs, report = run_ingestion()

    incidents = detect_incidents(datasets)

    print(f"\nTotal incidents detected: {len(incidents)}")

    if not incidents:
        print("No incidents detected using the current detection rules.")

    for incident in incidents:
        print("\n" + "-" * 65)
        print(f"{incident['incident_id']} - {incident['title']}")
        print(f"Severity: {incident['severity']}")
        print(f"Description: {incident['description']}")

        print("\nEvidence:")
        for item in incident["evidence"]:
            print(" -", item)

        print("\nMetrics:")
        for key, value in incident["metrics"].items():
            print(f" - {key}: {value}")

        print("\nRecommended action:")
        print(incident["recommended_action"])

    output_path = PROJECT_ROOT / "recovery_output" / "incident_report.json"

    import json

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(incidents, file, indent=4, default=str)

    print("\nIncident report saved to:", output_path)
    print("=" * 65)


if __name__ == "__main__":
    main()
