
from pathlib import Path
import sys
import json
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from ingestion import run_ingestion


OUTPUT_DIR = PROJECT_ROOT / "recovery_output"
OUTPUT_DIR.mkdir(exist_ok=True)


def reconcile_orders_and_payments(datasets):
    orders = datasets.get("orders_batch", pd.DataFrame()).copy()
    payments = datasets.get("payments_batch", pd.DataFrame()).copy()
    target = datasets.get("orders_target", pd.DataFrame()).copy()

    if orders.empty or payments.empty:
        raise ValueError("Orders or payments dataset is empty.")

    required_order_columns = {"order_id"}
    required_payment_columns = {
        "payment_id", "order_id", "amount", "payment_status"
    }

    if not required_order_columns.issubset(orders.columns):
        raise ValueError("orders_batch.csv is missing order_id.")

    if not required_payment_columns.issubset(payments.columns):
        raise ValueError("payments_batch.csv is missing required columns.")

    # Normalize business keys for comparison.
    orders["order_id"] = orders["order_id"].astype("string").str.strip()
    payments["order_id"] = payments["order_id"].astype("string").str.strip()

    successful_statuses = [
        "SUCCESS", "SUCCESSFUL", "PAID", "COMPLETED"
    ]

    payments["normalized_status"] = (
        payments["payment_status"].astype(str).str.strip().str.upper()
    )

    successful = payments[
        payments["normalized_status"].isin(successful_statuses)
    ].copy()

    order_ids = set(orders["order_id"].dropna())
    successful_order_ids = set(successful["order_id"].dropna())

    missing_payment_ids = sorted(order_ids - successful_order_ids)
    orphan_payment_ids = sorted(
        set(successful["order_id"].dropna()) - order_ids
    )

    duplicate_payment_mask = successful.duplicated(
        subset=["order_id"], keep=False
    )

    duplicate_payment_records = successful[duplicate_payment_mask].copy()

    # Numeric payment totals are calculated from the actual payment data.
    successful["amount"] = pd.to_numeric(
        successful["amount"], errors="coerce"
    )

    valid_amounts = successful["amount"].dropna()

    payment_total = round(float(valid_amounts.sum()), 2)
    invalid_amount_count = int(successful["amount"].isna().sum())

    # Inspect duplicate order keys in target.
    duplicate_target_rows = pd.DataFrame()

    if not target.empty and "order_id" in target.columns:
        duplicate_target_rows = target[
            target.duplicated(subset=["order_id"], keep=False)
        ].copy()

    # Calculate counts.
    metrics = {
        "incoming_order_rows": int(len(orders)),
        "unique_order_ids": int(len(order_ids)),
        "payment_rows": int(len(payments)),
        "successful_payment_rows": int(len(successful)),
        "orders_without_successful_payment": int(len(missing_payment_ids)),
        "orphan_successful_payment_references": int(len(orphan_payment_ids)),
        "duplicate_successful_payment_rows": int(len(duplicate_payment_records)),
        "duplicate_target_order_rows": int(len(duplicate_target_rows)),
        "successful_payment_total": payment_total,
        "successful_payments_with_invalid_amount": invalid_amount_count,
    }

    # Build detailed exception datasets.
    missing_payments = orders[
        orders["order_id"].isin(missing_payment_ids)
    ].copy()

    orphan_payments = successful[
        successful["order_id"].isin(orphan_payment_ids)
    ].copy()

    exceptions = {
        "orders_without_successful_payment.csv": missing_payments,
        "duplicate_successful_payments.csv": duplicate_payment_records,
        "orphan_successful_payments.csv": orphan_payments,
        "duplicate_target_orders.csv": duplicate_target_rows,
    }

    for filename, dataframe in exceptions.items():
        dataframe.to_csv(OUTPUT_DIR / filename, index=False)

    return metrics, exceptions


def main():
    print("\n" + "=" * 65)
    print("NORTHSTAR - ORDER AND PAYMENT RECONCILIATION")
    print("=" * 65)

    datasets, configs, ingestion_report = run_ingestion()

    metrics, exceptions = reconcile_orders_and_payments(datasets)

    print("\nRECONCILIATION METRICS")
    print("-" * 65)

    for key, value in metrics.items():
        print(f"{key.replace('_', ' ').title()}: {value}")

    print("\nEXCEPTION REPORTS")
    print("-" * 65)

    for filename, dataframe in exceptions.items():
        print(f"{filename}: {len(dataframe)} rows")

    # Save the overall reconciliation report.
    report = {
        "project": "NorthStar Data Pipeline Reliability",
        "reconciliation_metrics": metrics,
        "exception_files": {
            filename: len(dataframe)
            for filename, dataframe in exceptions.items()
        },
    }

    report_path = OUTPUT_DIR / "reconciliation_report.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nReport saved to:", report_path)
    print("Reconciliation completed.")
    print("=" * 65)


if __name__ == "__main__":
    main()
