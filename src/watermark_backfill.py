from pathlib import Path
import json
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "recovery_output"

OUTPUT_DIR.mkdir(exist_ok=True)

BATCH_FILE = DATA_DIR / "orders_batch.csv"
TARGET_FILE = DATA_DIR / "orders_target.csv"

BACKFILL_FILE = OUTPUT_DIR / "late_orders_backfill.csv"
STATE_FILE = OUTPUT_DIR / "watermark_state.json"
REPORT_FILE = OUTPUT_DIR / "watermark_backfill_report.json"


def run_backfill():
    batch = pd.read_csv(BATCH_FILE)
    target = pd.read_csv(TARGET_FILE)

    batch.columns = batch.columns.str.strip()
    target.columns = target.columns.str.strip()

    required = {"order_id", "order_date"}

    if not required.issubset(batch.columns):
        raise ValueError("Batch is missing order_id or order_date.")

    if not required.issubset(target.columns):
        raise ValueError("Target is missing order_id or order_date.")

    batch["order_date"] = pd.to_datetime(
        batch["order_date"], errors="coerce"
    )
    target["order_date"] = pd.to_datetime(
        target["order_date"], errors="coerce"
    )

    # Current watermark is the latest date already in the target.
    watermark = target["order_date"].max()

    existing_ids = set(target["order_id"].astype(str).str.strip())

    # Find records older than the watermark that are missing in target.
    late_records = batch[
        (batch["order_date"] <= watermark)
        & (~batch["order_id"].astype(str).str.strip().isin(existing_ids))
    ].copy()

    # Also identify invalid dates separately.
    invalid_date_records = batch[
        batch["order_date"].isna()
    ].copy()

    # Save late records separately for controlled backfill.
    late_records.to_csv(BACKFILL_FILE, index=False)

    # Save watermark state.
    state = {
        "watermark_column": "order_date",
        "watermark_value": (
            watermark.strftime("%Y-%m-%d")
            if pd.notna(watermark)
            else None
        ),
        "backfill_records_found": len(late_records)
    }

    STATE_FILE.write_text(
        json.dumps(state, indent=4),
        encoding="utf-8"
    )

    report = {
        "watermark": state["watermark_value"],
        "batch_rows": len(batch),
        "target_rows": len(target),
        "late_records_found": len(late_records),
        "invalid_date_records": len(invalid_date_records),
        "backfill_file": str(BACKFILL_FILE),
        "raw_data_modified": False
    }

    REPORT_FILE.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    return report


def main():
    print("\\nNORTHSTAR - WATERMARK AND BACKFILL")
    print("=" * 50)

    report = run_backfill()

    for key, value in report.items():
        print(f"{key.replace('_', ' ').title()}: {value}")

    print("\\nWatermark and backfill analysis completed.")
    print("=" * 50)


if __name__ == "__main__":
    main()