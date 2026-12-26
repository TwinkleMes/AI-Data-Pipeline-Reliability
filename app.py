
from pathlib import Path
import sys
import json
import streamlit as st
import pandas as pd

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUTPUT = ROOT / "recovery_output"

sys.path.insert(0, str(SRC))

from ingestion import run_ingestion
from incident_detection import detect_incidents
from reconciliation import reconcile_orders_and_payments
from recovery import deduplicate_target, quarantine_invalid_orders
from verification import verify_deduplication, verify_quarantine


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="NorthStar | Pipeline Reliability",
    page_icon="🚀",
    layout="wide"
)

st.title("🚀 NORTHSTAR")
st.subheader("AI-Powered Data Pipeline Reliability Platform")

st.caption(
    "Autonomous monitoring | Incident detection | AI diagnosis | "
    "Safe recovery | Verification"
)

st.divider()


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def read_json(filename, default=None):
    path = OUTPUT / filename

    if not path.exists():
        return default

    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError):
        return default


def status_color(status):
    colors = {
        "CRITICAL": "🔴",
        "HIGH": "🟠",
        "MEDIUM": "🟡",
        "LOW": "🟢"
    }
    return colors.get(status, "⚪")


# --------------------------------------------------
# LOAD PROJECT DATA
# --------------------------------------------------

try:
    with st.spinner("Inspecting pipeline datasets..."):
        datasets, configs, ingestion_report = run_ingestion()

        incidents = detect_incidents(datasets)

        reconciliation_metrics, exceptions = (
            reconcile_orders_and_payments(datasets)
        )

except Exception as error:
    st.error(f"Unable to load project data: {error}")
    st.stop()


diagnoses = read_json("ai_diagnosis_report.json", [])
verification_results = [
    verify_deduplication(),
    verify_quarantine()
]


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("NorthStar Navigation")

page = st.sidebar.radio(
    "Select Module",
    [
        "Executive Overview",
        "Pipeline Monitoring",
        "Incident Management",
        "AI Diagnosis",
        "Reconciliation",
        "Recovery Center",
        "Verification Center"
    ]
)

st.sidebar.divider()
st.sidebar.success("Local demonstration environment")
st.sidebar.caption("Raw datasets are preserved.")


# --------------------------------------------------
# EXECUTIVE OVERVIEW
# --------------------------------------------------

if page == "Executive Overview":

    st.header("Executive Overview")

    summary = ingestion_report["summary"]

    total_rows = sum(
        len(df) for df in datasets.values()
    )

    critical_count = sum(
        i["severity"] == "CRITICAL" for i in incidents
    )

    high_count = sum(
        i["severity"] == "HIGH" for i in incidents
    )

    medium_count = sum(
        i["severity"] == "MEDIUM" for i in incidents
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Datasets Loaded", summary["successfully_read_csv_datasets"])
    col2.metric("Total Data Rows", total_rows)
    col3.metric("Incidents Detected", len(incidents))
    col4.metric("Critical Incidents", critical_count)

    st.divider()

    st.subheader("Pipeline Health")

    health_col1, health_col2, health_col3 = st.columns(3)

    health_col1.metric("High Severity", high_count)
    health_col2.metric("Medium Severity", medium_count)
    health_col3.metric("Missing Datasets", summary["missing_csv_datasets"])

    st.subheader("Incident Summary")

    if incidents:
        incident_table = pd.DataFrame([
            {
                "Incident ID": i["incident_id"],
                "Incident": i["title"],
                "Severity": i["severity"],
                "Status": i["status"]
            }
            for i in incidents
        ])

        st.dataframe(
            incident_table,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.success("No incidents detected.")

    st.info(
        "All incident metrics are calculated by deterministic "
        "Python detection rules."
    )


# --------------------------------------------------
# PIPELINE MONITORING
# --------------------------------------------------

elif page == "Pipeline Monitoring":

    st.header("Pipeline Monitoring")

    st.subheader("Dataset Inventory")

    inventory = []

    for name, df in datasets.items():
        inventory.append({
            "Dataset": name,
            "Rows": len(df),
            "Columns": len(df.columns),
            "Memory Usage (KB)": round(
                df.memory_usage(deep=True).sum() / 1024, 2
            ),
            "Status": "LOADED" if not df.empty else "EMPTY"
        })

    st.dataframe(
        pd.DataFrame(inventory),
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Pipeline Run Metadata")

    runs = datasets.get("pipeline_runs", pd.DataFrame())

    if not runs.empty:
        st.dataframe(runs, use_container_width=True, hide_index=True)

    st.subheader("Pipeline Task Details")

    tasks = datasets.get("pipeline_tasks", pd.DataFrame())

    if not tasks.empty:
        st.dataframe(tasks, use_container_width=True, hide_index=True)

    st.subheader("Pipeline Logs")

    logs = datasets.get("pipeline_logs", pd.DataFrame())

    if not logs.empty:
        st.dataframe(logs, use_container_width=True, hide_index=True)


# --------------------------------------------------
# INCIDENT MANAGEMENT
# --------------------------------------------------

elif page == "Incident Management":

    st.header("Incident Management")

    st.write(f"Total detected incidents: **{len(incidents)}**")

    if not incidents:
        st.success("No incidents currently detected.")

    for incident in incidents:

        title = (
            f"{status_color(incident['severity'])} "
            f"{incident['incident_id']} - {incident['title']}"
        )

        with st.expander(title, expanded=True):

            st.write("**Severity:**", incident["severity"])
            st.write("**Description:**", incident["description"])

            st.write("**Evidence:**")

            for evidence in incident["evidence"]:
                st.write("- ", evidence)

            st.write("**Calculated Metrics:**")
            st.json(incident["metrics"])

            st.write("**Recommended Action:**")
            st.info(incident["recommended_action"])


# --------------------------------------------------
# AI DIAGNOSIS
# --------------------------------------------------

elif page == "AI Diagnosis":

    st.header("AI Root Cause Diagnosis")

    diagnosis_file = OUTPUT / "ai_diagnosis_report.json"

    if not diagnoses:
        st.warning("Diagnosis report not found. Run the AI diagnosis module first.")

    else:
        for diagnosis in diagnoses:

            with st.expander(
                f"{diagnosis['incident_id']} - "
                f"{diagnosis['diagnosis_mode']}",
                expanded=True
            ):

                st.write("**Summary**")
                st.write(diagnosis["summary"])

                st.write("**Likely Cause**")
                st.write(diagnosis["likely_cause"])

                st.write("**Evidence References**")

                for evidence in diagnosis["evidence_refs"]:
                    st.write("- ", evidence)

                st.write("**Recommended Actions**")

                for action in diagnosis["recommended_actions"]:
                    st.write("- ", action)

                st.write("**Risks**")

                for risk in diagnosis["risks"]:
                    st.warning(risk)

                st.metric(
                    "Diagnosis Confidence",
                    f"{diagnosis['confidence'] * 100:.0f}%"
                )

                st.caption(
                    "Diagnosis is advisory and requires human review."
                )


# --------------------------------------------------
# RECONCILIATION
# --------------------------------------------------

elif page == "Reconciliation":

    st.header("Order & Payment Reconciliation")

    cols = st.columns(3)

    metrics_items = list(reconciliation_metrics.items())

    for index, (key, value) in enumerate(metrics_items):
        with cols[index % 3]:
            st.metric(
                key.replace("_", " ").title(),
                value
            )

    st.divider()

    st.subheader("Exception Records")

    for filename, dataframe in exceptions.items():

        with st.expander(
            f"{filename} ({len(dataframe)} records)"
        ):

            if dataframe.empty:
                st.success("No exception records.")
            else:
                st.dataframe(
                    dataframe,
                    use_container_width=True,
                    hide_index=True
                )


# --------------------------------------------------
# RECOVERY CENTER
# --------------------------------------------------

elif page == "Recovery Center":

    st.header("Safe Recovery Center")

    st.warning(
        "Recovery operations create local output files. "
        "Original datasets are never overwritten."
    )

    st.subheader("Simulation 1: Duplicate Removal")

    st.write(
        "Create a deduplicated staging copy of orders_target.csv "
        "using order_id."
    )

    duplicate_approval = st.checkbox(
        "I approve the duplicate-removal simulation.",
        key="duplicate_approval"
    )

    if st.button("Execute Duplicate Removal"):

        if duplicate_approval:
            try:
                deduplicate_target(approved=True)
                st.success("Duplicate-removal simulation completed.")
                st.rerun()
            except Exception as error:
                st.error(str(error))
        else:
            st.error("Approval is required before execution.")

    st.divider()

    st.subheader("Simulation 2: Invalid Record Quarantine")

    st.write(
        "Separate invalid incoming orders into a quarantine file "
        "and create a validated staging copy."
    )

    quarantine_approval = st.checkbox(
        "I approve the quarantine simulation.",
        key="quarantine_approval"
    )

    if st.button("Execute Quarantine"):

        if quarantine_approval:
            try:
                quarantine_invalid_orders(approved=True)
                st.success("Quarantine simulation completed.")
                st.rerun()
            except Exception as error:
                st.error(str(error))
        else:
            st.error("Approval is required before execution.")

    st.divider()

    st.subheader("Recovery Audit Trail")

    audit = read_json("recovery_audit.json", [])

    if audit:
        st.dataframe(
            pd.DataFrame(audit),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No recovery audit records available.")


# --------------------------------------------------
# VERIFICATION CENTER
# --------------------------------------------------

elif page == "Verification Center":

    st.header("Recovery Verification Center")

    passed = 0
    failed = 0
    not_run = 0

    for result in verification_results:

        status = result["status"]

        if status == "PASS":
            passed += 1
        elif status == "FAIL":
            failed += 1
        else:
            not_run += 1

        with st.expander(
            f"{result['test']} - {status}",
            expanded=True
        ):

            st.json(result)

            if status == "PASS":
                st.success("Verification passed.")
            elif status == "FAIL":
                st.error("Verification failed.")
            else:
                st.info("Recovery operation has not been executed.")

    st.divider()

    col1, col2, col3 = st.columns(3)

    col1.metric("Passed", passed)
    col2.metric("Failed", failed)
    col3.metric("Not Run", not_run)

    if failed == 0 and not_run == 0:
        st.success("All recovery verification checks passed.")
    elif failed > 0:
        st.error("Some recovery verification checks failed.")
    else:
        st.warning("Some recovery checks have not yet been executed.")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "NorthStar Retail Analytics | AI-Powered Data Pipeline Reliability "
    "| Local Hackathon Prototype | Human Approval Required"
)
