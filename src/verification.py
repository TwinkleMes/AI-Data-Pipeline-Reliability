
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUTPUT = ROOT / "recovery_output"

OUTPUT.mkdir(exist_ok=True)


def verify_deduplication():
    original_path = DATA / "orders_target.csv"
    recovered_path = OUTPUT / "orders_target_deduplicated.csv"

    if not recovered_path.exists():
        return {
            "test": "Duplicate Removal",
            "status": "NOT RUN",
            "reason": "Recovery output not found."
        }

    original = pd.read_csv(original_path)
    recovered = pd.read_csv(recovered_path)

    duplicate_count = int(
        recovered.duplicated(subset=["order_id"]).sum()
    )

    return {
        "test": "Duplicate Removal",
        "original_rows": len(original),
        "recovered_rows": len(recovered),
        "duplicate_rows_after": duplicate_count,
        "rows_removed": len(original) - len(recovered),
        "status": "PASS" if duplicate_count == 0 else "FAIL"
    }


def verify_quarantine():
    original_path = DATA / "orders_batch.csv"
    valid_path = OUTPUT / "orders_validated.csv"
    quarantine_path = OUTPUT / "orders_quarantine.csv"

    if not valid_path.exists() or not quarantine_path.exists():
        return {
            "test": "Invalid Record Quarantine",
            "status": "NOT RUN",
            "reason": "Recovery output files not found."
        }

    original = pd.read_csv(original_path)
    valid = pd.read_csv(valid_path)
    quarantine = pd.read_csv(quarantine_path)

    total_recovered = len(valid) + len(quarantine)

    return {
        "test": "Invalid Record Quarantine",
        "original_rows": len(original),
        "valid_rows": len(valid),
        "quarantined_rows": len(quarantine),
        "recovered_total": total_recovered,
        "row_count_reconciles": total_recovered == len(original),
        "status": "PASS" if total_recovered == len(original) else "FAIL"
    }


def main():
    print("\n" + "=" * 60)
    print("NORTHSTAR - RECOVERY VERIFICATION ENGINE")
    print("=" * 60)

    results = [
        verify_deduplication(),
        verify_quarantine()
    ]

    for result in results:
        print("\n" + "-" * 50)

        for key, value in result.items():
            print(f"{key.replace('_', ' ').title()}: {value}")

    passed = sum(r["status"] == "PASS" for r in results)
    failed = sum(r["status"] == "FAIL" for r in results)
    not_run = sum(r["status"] == "NOT RUN" for r in results)

    report = {
        "total_tests": len(results),
        "passed": passed,
        "failed": failed,
        "not_run": not_run,
        "results": results
    }

    report_path = OUTPUT / "verification_report.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nVERIFICATION SUMMARY")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Not run: {not_run}")
    print("\nReport saved:", report_path)
    print("=" * 60)


if __name__ == "__main__":
    main()
