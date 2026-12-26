from pathlib import Path
import hashlib
import json
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "recovery_output"

OUTPUT_DIR.mkdir(exist_ok=True)

BATCH_FILE = DATA_DIR / "orders_batch.csv"
TARGET_FILE = DATA_DIR / "orders_target.csv"

STATE_FILE = OUTPUT_DIR / "idempotent_orders_target.csv"
LEDGER_FILE = OUTPUT_DIR / "processed_batches.json"
REPORT_FILE = OUTPUT_DIR / "idempotency_report.json"


def get_batch_fingerprint(batch):
    content = batch.to_csv(index=False).encode("utf-8")
    return hashlib.sha256(content).hexdigest()


def process_batch():
    batch = pd.read_csv(BATCH_FILE)
    batch.columns = batch.columns.str.strip()

    target = (
        pd.read_csv(STATE_FILE)
        if STATE_FILE.exists()
        else pd.read_csv(TARGET_FILE)
    )

    if "order_id" not in batch.columns or "order_id" not in target.columns:
        raise ValueError("Both datasets must contain order_id.")

    batch["order_id"] = batch["order_id"].astype("string").str.strip()
    target["order_id"] = target["order_id"].astype("string").str.strip()

    fingerprint = get_batch_fingerprint(batch)

    ledger = (
        json.loads(LEDGER_FILE.read_text(encoding="utf-8"))
        if LEDGER_FILE.exists()
        else {"processed_batches": []}
    )

    before_count = len(target)

    if fingerprint in ledger["processed_batches"]:
        status = "SKIPPED_ALREADY_PROCESSED"
        added_rows = 0
    else:
        # Ignore duplicate IDs within the incoming batch.
        batch = batch.drop_duplicates(subset=["order_id"], keep="first")

        existing_ids = set(target["order_id"].dropna())

        new_rows = batch[
            ~batch["order_id"].isin(existing_ids)
        ].copy()

        added_rows = len(new_rows)

        target = pd.concat(
            [target, new_rows],
            ignore_index=True
        )

        ledger["processed_batches"].append(fingerprint)

        status = "PROCESSED"

    target.to_csv(STATE_FILE, index=False)
    LEDGER_FILE.write_text(
        json.dumps(ledger, indent=4),
        encoding="utf-8"
    )

    report = {
        "batch_fingerprint": fingerprint,
        "status": status,
        "rows_before": before_count,
        "rows_added": added_rows,
        "rows_after": len(target),
        "duplicate_batch_replay_prevented": (
            status == "SKIPPED_ALREADY_PROCESSED"
        )
    }

    REPORT_FILE.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    return report


def main():
    print("\\nNORTHSTAR - BATCH IDEMPOTENCY TEST")
    print("=" * 50)

    first_run = process_batch()
    second_run = process_batch()

    print("\\nFIRST EXECUTION")
    print(json.dumps(first_run, indent=4))

    print("\\nSECOND EXECUTION - REPLAY")
    print(json.dumps(second_run, indent=4))

    passed = (
        first_run["status"] == "PROCESSED"
        and second_run["status"] == "SKIPPED_ALREADY_PROCESSED"
        and second_run["rows_added"] == 0
    )

    print("\\nIDEMPOTENCY TEST:", "PASSED" if passed else "FAILED")
    print("=" * 50)

    if not passed:
        raise AssertionError("Batch replay idempotency test failed.")


if __name__ == "__main__":
    main()