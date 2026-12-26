
from pathlib import Path
from datetime import datetime, timezone
import json
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "recovery_output"

OUTPUT_DIR.mkdir(exist_ok=True)

AUDIT_FILE = OUTPUT_DIR / "recovery_audit.json"


def load_csv(filename):
    """Read a raw CSV without modifying the source."""
    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")

    return pd.read_csv(path)


def save_csv(df, filename):
    """Save recovery output separately from original data."""
    path = OUTPUT_DIR / filename
    df.to_csv(path, index=False)
    return path


def load_audit():
    if AUDIT_FILE.exists():
        with open(AUDIT_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    return []


def save_audit(audit):
    with open(AUDIT_FILE, "w", encoding="utf-8") as file:
        json.dump(audit, file, indent=4, default=str)


def record_audit(operation, approved, input_file,
                 output_files, before_metrics, after_metrics,
                 status, details):
    audit = load_audit()

    audit.append({
        "audit_id": f"REC-{len(audit) + 1:03d}",
        "operation": operation,
        "approved_by": "LOCAL_DEMO_USER" if approved else None,
        "approval_status": "APPROVED" if approved else "REJECTED",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "input_file": input_file,
        "output_files": output_files,
        "before_metrics": before_metrics,
        "after_metrics": after_metrics,
        "execution_status": status,
        "details": details
    })

    save_audit(audit)


def deduplicate_target(approved=False):
    """
    Simulate duplicate removal on a copy of the target dataset.
    The raw target CSV is never overwritten.
    """

    operation = "DEDUPLICATE_TARGET"

    target = load_csv("orders_target.csv")

    if "order_id" not in target.columns:
        raise ValueError("order_id column is missing from target dataset.")

    before_metrics = {
        "rows_before": len(target),
        "duplicate_rows_before": int(
            target.duplicated(subset=["order_id"], keep=False).sum()
        ),
        "unique_order_ids_before": int(target["order_id"].nunique())
    }

    print("\nDUPLICATE REMOVAL PROPOSAL")
    print("-" * 55)
    print("Input: orders_target.csv")
    print("Rows before:", before_metrics["rows_before"])
    print("Duplicate rows:", before_metrics["duplicate_rows_before"])
    print("Action: Keep the first record for each order_id.")
    print("Output: recovery_output/orders_target_deduplicated.csv")

    if not approved:
        print("Recovery not approved. No changes made.")
        record_audit(
            operation, False, "orders_target.csv", [],
            before_metrics, {}, "NOT_EXECUTED",
            "Human approval was not granted."
        )
        return

    # Create a new copy and never modify the raw source.
    cleaned = target.drop_duplicates(
        subset=["order_id"], keep="first"
    ).copy()

    output_path = save_csv(
        cleaned, "orders_target_deduplicated.csv"
    )

    after_metrics = {
        "rows_after": len(cleaned),
        "duplicate_rows_after": int(
            cleaned.duplicated(subset=["order_id"], keep=False).sum()
        ),
        "unique_order_ids_after": int(cleaned["order_id"].nunique()),
        "rows_removed": len(target) - len(cleaned)
    }

    record_audit(
        operation, True, "orders_target.csv",
        [output_path.name], before_metrics, after_metrics,
        "COMPLETED",
        "Created a deduplicated staging copy. Original data preserved."
    )

    print("\nRECOVERY COMPLETED")
    print("Rows after:", after_metrics["rows_after"])
    print("Rows removed:", after_metrics["rows_removed"])
    print("Remaining duplicate rows:", after_metrics["duplicate_rows_after"])
    print("Saved:", output_path)


def quarantine_invalid_orders(approved=False):
    """
    Separate invalid records from a copy of the incoming orders.
    Invalid records are preserved in a separate quarantine file.
    """

    operation = "QUARANTINE_INVALID_ORDERS"

    orders = load_csv("orders_batch.csv")

    required_columns = {
        "order_id", "customer_id", "product_id",
        "order_date", "quantity"
    }

    missing_columns = required_columns - set(orders.columns)

    if missing_columns:
        raise ValueError(
            f"Required order columns missing: {sorted(missing_columns)}"
        )

    working = orders.copy()

    # Check required identifiers.
    invalid_id = (
        working["order_id"].isna()
        | working["order_id"].astype(str).str.strip().eq("")
    )

    invalid_customer = (
        working["customer_id"].isna()
        | working["customer_id"].astype(str).str.strip().eq("")
    )

    invalid_product = (
        working["product_id"].isna()
        | working["product_id"].astype(str).str.strip().eq("")
    )

    # Validate order dates.
    parsed_dates = pd.to_datetime(
        working["order_date"], errors="coerce"
    )

    invalid_date = parsed_dates.isna()

    # Quantities must be positive.
    quantities = pd.to_numeric(
        working["quantity"], errors="coerce"
    )

    invalid_quantity = quantities.isna() | (quantities <= 0)

    invalid_mask = (
        invalid_id
        | invalid_customer
        | invalid_product
        | invalid_date
        | invalid_quantity
    )

    before_metrics = {
        "rows_before": len(working),
        "invalid_order_ids": int(invalid_id.sum()),
        "missing_customer_ids": int(invalid_customer.sum()),
        "missing_product_ids": int(invalid_product.sum()),
        "invalid_dates": int(invalid_date.sum()),
        "invalid_quantities": int(invalid_quantity.sum()),
        "invalid_rows": int(invalid_mask.sum())
    }

    print("\nINVALID RECORD QUARANTINE PROPOSAL")
    print("-" * 55)
    print("Input: orders_batch.csv")
    print("Total rows:", before_metrics["rows_before"])
    print("Invalid rows:", before_metrics["invalid_rows"])
    print("Action: Separate invalid records from valid records.")
    print("Output: recovery_output/orders_quarantine.csv")
    print("Valid output: recovery_output/orders_validated.csv")

    if not approved:
        print("Recovery not approved. No changes made.")
        record_audit(
            operation, False, "orders_batch.csv", [],
            before_metrics, {}, "NOT_EXECUTED",
            "Human approval was not granted."
        )
        return

    quarantine = working[invalid_mask].copy()
    valid = working[~invalid_mask].copy()

    quarantine["quarantine_reason"] = ""

    reasons = []

    for index in quarantine.index:
        row_reasons = []

        if invalid_id.loc[index]:
            row_reasons.append("MISSING_ORDER_ID")

        if invalid_customer.loc[index]:
            row_reasons.append("MISSING_CUSTOMER_ID")

        if invalid_product.loc[index]:
            row_reasons.append("MISSING_PRODUCT_ID")

        if invalid_date.loc[index]:
            row_reasons.append("INVALID_ORDER_DATE")

        if invalid_quantity.loc[index]:
            row_reasons.append("INVALID_QUANTITY")

        reasons.append(";".join(row_reasons))

    quarantine["quarantine_reason"] = reasons

    valid_path = save_csv(valid, "orders_validated.csv")
    quarantine_path = save_csv(
        quarantine, "orders_quarantine.csv"
    )

    after_metrics = {
        "valid_rows": len(valid),
        "quarantined_rows": len(quarantine),
        "rows_after_split": len(valid) + len(quarantine),
        "row_count_reconciles": (
            len(valid) + len(quarantine) == len(working)
        )
    }

    record_audit(
        operation, True, "orders_batch.csv",
        [valid_path.name, quarantine_path.name],
        before_metrics, after_metrics,
        "COMPLETED",
        "Invalid records separated into quarantine. "
        "Original data preserved."
    )

    print("\nQUARANTINE COMPLETED")
    print("Valid rows:", after_metrics["valid_rows"])
    print("Quarantined rows:", after_metrics["quarantined_rows"])
    print("Row count reconciles:", after_metrics["row_count_reconciles"])
    print("Valid output:", valid_path)
    print("Quarantine output:", quarantine_path)


def main():
    print("\n" + "=" * 65)
    print("NORTHSTAR - SAFE RECOVERY ENGINE")
    print("=" * 65)

    print("\nAvailable recovery operations:")
    print("1. Deduplicate target orders")
    print("2. Quarantine invalid incoming orders")

    choice = input("\nSelect operation (1 or 2): ").strip()

    if choice not in ("1", "2"):
        print("Invalid selection. No recovery performed.")
        return

    print("\nReview the recovery proposal before approval.")

    approval = input(
        "Type APPROVE to execute this local simulation: "
    ).strip()

    approved = approval == "APPROVE"

    if choice == "1":
        deduplicate_target(approved)

    elif choice == "2":
        quarantine_invalid_orders(approved)

    print("\nAudit trail:", AUDIT_FILE)
    print("=" * 65)


if __name__ == "__main__":
    main()
