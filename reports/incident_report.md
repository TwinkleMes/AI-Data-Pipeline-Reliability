# NORTHSTAR – INCIDENT ANALYSIS REPORT

## 1. Project Overview

NorthStar is an AI-powered data pipeline reliability platform designed to monitor data ingestion, identify pipeline failures, analyze data quality issues and recommend recovery actions.

The platform uses Python, Pandas and Streamlit to provide pipeline monitoring and incident visibility.

## 2. Incident Detection

The platform implements six deterministic incident detection categories.

| No. | Incident | Description |
|---|---|---|
| 1 | Partial Pipeline Load | Detects differences between source records and successfully loaded records. |
| 2 | Duplicate Records | Identifies duplicate order records in target data. |
| 3 | Payment Reconciliation | Identifies missing, duplicate or unmatched payment records. |
| 4 | Schema Drift | Detects unexpected changes in dataset columns. |
| 5 | Late-Arriving Data | Identifies potential late-arriving records requiring further investigation. |
| 6 | Data Quality Breach | Identifies failed data quality validation rules. |

## 3. Incident Analysis Process

The platform follows this process:

1. Load source datasets and pipeline metadata.
2. Inspect dataset schemas and record counts.
3. Execute deterministic incident detection rules.
4. Collect evidence for detected incidents.
5. Assign severity and recommend corrective actions.
6. Generate AI-assisted diagnosis or deterministic fallback analysis.
7. Display incident information in the Streamlit dashboard.

## 4. AI-Assisted Diagnosis

The diagnosis module provides:

- Incident summary.
- Likely root cause.
- Supporting evidence.
- Recommended actions.
- Potential risks.
- Confidence score.

AI diagnosis is optional. When AI is disabled or unavailable, the platform uses deterministic fallback diagnosis.

AI recommendations do not directly execute pipeline changes.

## 5. Human Approval and Recovery

Recovery operations require explicit human approval.

The prototype includes two reversible recovery simulations:

- Target order deduplication.
- Invalid order quarantine.

Recovery outputs are stored separately in the `recovery_output/` directory. Original input datasets remain unchanged.

## 6. Safety and Reliability

- Original source files are preserved.
- Recovery outputs are stored separately.
- Recovery actions require human approval.
- Incident evidence is retained for investigation.
- Recovery activities are recorded in an audit report.
- Verification checks validate recovery results.

## 7. Testing Status

Initial automated tests executed successfully:

- Dataset ingestion: PASSED.
- Incident detection: PASSED.
- Incident structure validation: PASSED.

**Initial result: 3 passed, 0 failed.**

Additional testing is required to validate all recovery, reconciliation and AI-related scenarios.

## 8. Conclusion

NorthStar demonstrates a prototype approach to autonomous data pipeline reliability through deterministic incident detection, AI-assisted diagnosis, human-approved recovery and post-recovery verification.

The platform aims to improve pipeline observability, data quality and recovery reliability while keeping humans in control of operational changes.