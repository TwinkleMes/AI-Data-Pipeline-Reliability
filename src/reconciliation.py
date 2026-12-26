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

    required_order_columns = {
        "order_id", "quantity", "unit_price"
    }
    required_payment_columns = {
        "payment_id", "order_id", "amount", "payment_status"
    }

    if not required_order_columns.issubset(orders.columns):
        raise ValueError("Orders dataset is missing required columns.")

    if not required_payment_columns.issubset(payments.columns):
        raise ValueError("Payments dataset is missing required columns.")

    orders["order_id"] = orders["order_id"].astype("string").str.strip()
    payments["order_id"] = payments["order_id"].astype("string").str.strip()

    # Calculate expected order amount.
    orders["quantity"] = pd.to_numeric(orders["quantity"], errors="coerce")
    orders["unit_price"] = pd.to_numeric(orders["unit_price"], errors="coerce")

    if "discount" in orders.columns:
        orders["discount"] = pd.to_numeric(
            orders["discount"], errors="coerce"
        ).fillna(0)
    else:
        orders["discount"] = 0

    # Assumption: discount is a fixed currency amount per order line.
    orders["expected_amount"] = (
        orders["quantity"] * orders["unit_price"] - orders["discount"]
    ).round(2)

    invalid_orders = orders[
        orders["expected_amount"].isna()
        | (orders["expected_amount"] < 0)
    ].copy()

    valid_orders = orders.drop(invalid_orders.index).copy()

    expected_by_order = (
        valid_orders.groupby("order_id")["expected_amount"]
        .sum()
        .round(2)
    )

    successful_statuses = [
        "SUCCESS", "SUCCESSFUL", "PAID", "COMPLETED"
    ]

    payments["normalized_status"] = (
        payments["payment_status"].astype(str).str.strip().str.upper()
    )

    successful = payments[
        payments["normalized_status"].isin(successful_statuses)
    ].copy()

    successful["amount"] = pd.to_numeric(
        successful["amount"], errors="coerce"
    )

    invalid_amounts = successful[successful["amount"].isna()].copy()
    valid_payments = successful.dropna(subset=["amount"]).copy()

    paid_by_order = (
        valid_payments.groupby("order_id")["amount"]
        .sum()
        .round(2)
    )

    # Compare expected order amount with actual successful payment amount.
    comparison = pd.concat(
        [
            expected_by_order.rename("expected_amount"),
            paid_by_order.rename("paid_amount")
        ],
        axis=1
    ).fillna(0)

    comparison["variance"] = (
        comparison["expected_amount"] - comparison["paid_amount"]
    ).round(2)

    amount_mismatches = comparison[
        comparison["variance"].abs() > 0.01
    ].reset_index()

    amount_mismatches["reconciliation_status"] = "MISMATCH"

    order_ids = set(orders["order_id"].dropna())
    successful_order_ids = set(successful["order_id"].dropna())

    missing_payment_ids = sorted(order_ids - successful_order_ids)
    orphan_payment_ids = sorted(successful_order_ids - order_ids)

    duplicate_payment_records = successful[
        successful.duplicated(subset=["order_id"], keep=False)
    ].copy()

    duplicate_target_rows = pd.DataFrame()

    if not target.empty and "order_id" in target.columns:
        duplicate_target_rows = target[
            target.duplicated(subset=["order_id"], keep=False)
        ].copy()

    missing_payments = orders[
        orders["order_id"].isin(missing_payment_ids)
    ].copy()

    orphan_payments = successful[
        successful["order_id"].isin(orphan_payment_ids)
    ].copy()

    payment_total = round(float(valid_payments["amount"].sum()), 2)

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
        "successful_payments_with_invalid_amount": int(len(invalid_amounts)),
        "orders_with_invalid_expected_amount": int(len(invalid_orders)),
        "amount_mismatch_count": int(len(amount_mismatches)),
        "total_absolute_payment_variance": round(
            float(amount_mismatches["variance"].abs().sum()), 2
        )
    }

    exceptions = {
        "orders_without_successful_payment.csv": missing_payments,
        "duplicate_successful_payments.csv": duplicate_payment_records,
        "orphan_successful_payments.csv": orphan_payments,
        "duplicate_target_orders.csv": duplicate_target_rows,
        "payment_amount_mismatches.csv": amount_mismatches,
        "invalid_payment_amounts.csv": invalid_amounts,
        "invalid_order_amounts.csv": invalid_orders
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

    report = {
        "project": "NorthStar Data Pipeline Reliability",
        "reconciliation_metrics": metrics,
        "exception_files": {
            filename: len(dataframe)
            for filename, dataframe in exceptions.items()
        }
    }

    report_path = OUTPUT_DIR / "reconciliation_report.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nReport saved to:", report_path)
    print("Reconciliation completed.")
    print("=" * 65)


if __name__ == "__main__":
    main()