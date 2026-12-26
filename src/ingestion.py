
from pathlib import Path
import json
import pandas as pd


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "recovery_output"

OUTPUT_DIR.mkdir(exist_ok=True)


# --------------------------------------------------
# EXPECTED DATASETS
# --------------------------------------------------

CSV_FILES = [
    "orders_batch.csv",
    "orders_target.csv",
    "orders_schema_drift.csv",
    "payments_batch.csv",
    "inventory_snapshot.csv",
    "pipeline_runs.csv",
    "pipeline_tasks.csv",
    "pipeline_logs.csv",
    "data_quality_results.csv",
]

JSON_FILES = [
    "pipeline_config.json",
    "schema_contract.json",
]


# --------------------------------------------------
# LOAD CSV DATASETS
# --------------------------------------------------

def load_csv_datasets():
    datasets = {}
    dataset_report = []

    for filename in CSV_FILES:
        file_path = DATA_DIR / filename

        if not file_path.exists():
            dataset_report.append({
                "dataset": filename,
                "status": "MISSING",
                "rows": 0,
                "columns": 0,
                "column_names": [],
            })
            continue

        try:
            df = pd.read_csv(file_path)

            # Remove accidental spaces around column names.
            df.columns = [str(column).strip() for column in df.columns]

            datasets[filename.replace(".csv", "")] = df

            dataset_report.append({
                "dataset": filename,
                "status": "LOADED" if not df.empty else "EMPTY",
                "rows": len(df),
                "columns": len(df.columns),
                "column_names": list(df.columns),
            })

        except Exception as error:
            dataset_report.append({
                "dataset": filename,
                "status": "ERROR",
                "rows": 0,
                "columns": 0,
                "column_names": [],
                "error": str(error),
            })

    return datasets, dataset_report


# --------------------------------------------------
# LOAD JSON CONFIGURATION FILES
# --------------------------------------------------

def load_json_configs():
    configs = {}
    config_report = []

    for filename in JSON_FILES:
        file_path = DATA_DIR / filename

        if not file_path.exists():
            config_report.append({
                "file": filename,
                "status": "MISSING",
            })
            continue

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                configs[filename.replace(".json", "")] = json.load(file)

            config_report.append({
                "file": filename,
                "status": "LOADED",
            })

        except (json.JSONDecodeError, OSError) as error:
            config_report.append({
                "file": filename,
                "status": "ERROR",
                "error": str(error),
            })

    return configs, config_report


# --------------------------------------------------
# GENERATE INGESTION SUMMARY
# --------------------------------------------------

def generate_ingestion_summary(dataset_report, config_report):
    total_datasets = len(dataset_report)

    loaded = sum(
        1 for item in dataset_report
        if item["status"] in ("LOADED", "EMPTY")
    )

    missing = sum(
        1 for item in dataset_report
        if item["status"] == "MISSING"
    )

    errors = sum(
        1 for item in dataset_report
        if item["status"] == "ERROR"
    )

    summary = {
        "total_expected_csv_datasets": total_datasets,
        "successfully_read_csv_datasets": loaded,
        "missing_csv_datasets": missing,
        "csv_read_errors": errors,
        "json_files_loaded": sum(
            1 for item in config_report
            if item["status"] == "LOADED"
        ),
    }

    return summary


# --------------------------------------------------
# MAIN INGESTION FUNCTION
# --------------------------------------------------

def run_ingestion():
    print("\n" + "=" * 60)
    print("NORTHSTAR - DATA INGESTION")
    print("=" * 60)

    datasets, dataset_report = load_csv_datasets()
    configs, config_report = load_json_configs()

    summary = generate_ingestion_summary(
        dataset_report,
        config_report
    )

    print("\nDATASET INGESTION REPORT")
    print("-" * 60)

    for item in dataset_report:
        print(
            f"{item['dataset']:<30} "
            f"{item['status']:<10} "
            f"Rows: {item['rows']:<8} "
            f"Columns: {item['columns']}"
        )

        if item.get("error"):
            print("  Error:", item["error"])

    print("\nJSON CONFIGURATION REPORT")
    print("-" * 60)

    for item in config_report:
        print(f"{item['file']:<30} {item['status']}")

        if item.get("error"):
            print("  Error:", item["error"])

    print("\nINGESTION SUMMARY")
    print("-" * 60)

    for key, value in summary.items():
        print(f"{key.replace('_', ' ').title()}: {value}")

    # Save a machine-readable report.
    report = {
        "summary": summary,
        "datasets": dataset_report,
        "configurations": config_report,
    }

    report_path = OUTPUT_DIR / "ingestion_report.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, default=str)

    print(f"\nReport saved to: {report_path}")
    print("\nData ingestion completed.")
    print("=" * 60)

    return datasets, configs, report





# --------------------------------------------------
# RUN DIRECTLY
# --------------------------------------------------


def inspect_dataset_schemas():
    datasets, _, _ = run_ingestion()

    print("\n" + "=" * 60)
    print("NORTHSTAR - DATASET SCHEMA INSPECTION")
    print("=" * 60)

    for dataset_name, df in datasets.items():
        print(f"\n{dataset_name.upper()}")
        print("-" * 45)

        print("Rows:", len(df))
        print("Columns:")

        for column in df.columns:
            print(f"  - {column}: {df[column].dtype}")


if __name__ == "__main__":
    inspect_dataset_schemas()
