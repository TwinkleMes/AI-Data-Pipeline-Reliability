# NorthStar – AI-Powered Data Pipeline Reliability Platform

**Day 06 – Real-Time Model Hackathon**

NorthStar is a Python-based data pipeline reliability platform designed to monitor e-commerce data pipelines, detect operational incidents, generate AI-assisted diagnoses, recommend recovery actions and verify recovery results.

The platform combines deterministic incident detection, optional Generative AI, human-approved recovery simulations and an interactive Streamlit dashboard.

---

## 1. Project Objectives

- Monitor data pipeline execution and ingestion.
- Detect data quality and pipeline reliability incidents.
- Identify duplicate and inconsistent records.
- Reconcile order and payment datasets.
- Detect unexpected schema changes.
- Generate evidence-based incident diagnoses.
- Recommend safe recovery actions.
- Maintain human approval and recovery audit records.
- Verify recovery results.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core implementation |
| Pandas | Data processing and analysis |
| Streamlit | Interactive dashboard |
| Generative AI / OpenAI API | Optional AI-assisted diagnosis |
| JSON | Configuration and structured reports |
| CSV | Dataset storage and recovery outputs |
| Pytest | Automated testing |
| Git and GitHub | Version control and collaboration |

## 3. Project Architecture

The application follows this workflow:

1. **Source Data:** E-commerce orders, payments, inventory and pipeline metadata.
2. **Data Ingestion:** Load and inspect CSV and JSON datasets.
3. **Incident Detection:** Identify pipeline failures and data quality issues.
4. **AI Diagnosis:** Generate structured root-cause analysis or deterministic fallback results.
5. **Human Approval:** Review and approve or reject recovery recommendations.
6. **Recovery:** Execute local recovery simulations.
7. **Verification:** Validate the recovery results.
8. **Dashboard:** Display monitoring, incidents, diagnosis and recovery information.

Architecture diagram: `architecture/architecture.png`

## 4. Main Features

### A. Data Ingestion

- Load multiple CSV and JSON datasets.
- Inspect dataset schemas.
- Check row counts and loading status.
- Generate an ingestion report.

### B. Incident Detection

The platform implements six incident categories:

1. Partial pipeline load.
2. Duplicate records.
3. Payment reconciliation mismatch.
4. Schema drift.
5. Late-arriving data.
6. Data quality threshold breach.

### C. Reconciliation

- Identify orders without successful payments.
- Detect duplicate payment records.
- Identify orphan payment references.
- Identify duplicate target orders.
- Generate reconciliation exception reports.

### D. AI-Assisted Diagnosis

The diagnosis module supports:

- Incident summaries.
- Likely root causes.
- Evidence references.
- Recommended actions.
- Risk information.
- Confidence scores.
- Structured JSON output.
- Deterministic fallback mode.

AI integration is optional and requires API configuration.

### E. Recovery Simulations

Two local recovery simulations are implemented:

- Target order deduplication.
- Invalid order quarantine.

Recovery outputs are stored separately to preserve original datasets.

### F. Verification and Audit

- Verify duplicate removal.
- Verify valid and quarantined row reconciliation.
- Record recovery approval.
- Maintain recovery audit information.
- Generate verification reports.

### G. Streamlit Dashboard

The dashboard includes:

- Executive Overview.
- Pipeline Monitoring.
- Incident Management.
- AI Diagnosis.
- Reconciliation.
- Recovery Center.
- Verification Center.

## 5. Project Folder Structure

```text
AI-Data-Pipeline-Reliability/
│
├── data/
│   ├── orders_batch.csv
│   ├── orders_target.csv
│   ├── orders_schema_drift.csv
│   ├── payments_batch.csv
│   ├── orders_schema_drift.csv
│   ├── inventory_snapshot.csv
│   ├── pipeline_runs.csv
│   ├── pipeline_tasks.csv
│   ├── pipeline_logs.csv
│   ├── data_quality_results.csv
│   ├── pipeline_config.json
│   └── schema_contract.json
│
├── src/
│   ├── ingestion.py
│   ├── incident_detection.py
│   ├── reconciliation.py
│   ├── ai_diagnosis.py
│   ├── recovery.py
│   ├── verification.py
│   ├── idempotency.py
│   └── watermark_backfill.py
│
├── tests/
│   ├── test_pipeline.py
│   └── test_results.md
│
├── architecture/
│   ├── create_architecture.py
│   └── architecture.png
│
├── screenshots/
│
├── reports/
│   ├── incident_report.md
│   ├── business_impact.md
│   └── individual_contributions.md
│
├── recovery_output/
│
├── app.py
├── requirements.txt
├── README.md
└── .gitignore
```

## 6. Installation and Setup

### Step 1 – Clone the Repository

```bash
git clone https://github.com/TwinkleMes/AI-Data-Pipeline-Reliability.git
cd AI-Data-Pipeline-Reliability
```

### Step 2 – Create a Virtual Environment

```bash
python -m venv .venv
```

### Step 3 – Activate the Environment

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 4 – Install Dependencies

```bash
pip install -r requirements.txt
```

## 7. Running the Project

### Run Data Ingestion

```bash
python src/ingestion.py
```

### Run Incident Detection

```bash
python src/incident_detection.py
```

### Run Reconciliation

```bash
python src/reconciliation.py
```

### Run AI Diagnosis

```bash
python src/ai_diagnosis.py
```

### Run Recovery Simulations

```bash
python src/recovery.py
```

### Run Verification

```bash
python src/verification.py
```

### Launch the Dashboard

```bash
streamlit run app.py
```

Open the local dashboard at:

`http://localhost:8501`

## 8. Automated Testing

Run:

```bash
python -m pytest -v
```

### Initial Test Results

| Test | Result |
|---|---|
| Dataset ingestion | PASSED |
| Incident detection returns list | PASSED |
| Incident structure validation | PASSED |

**Initial execution result: 3 passed, 0 failed.**

Additional acceptance tests are required for full scenario coverage.

## 9. Generated Outputs

The `recovery_output/` directory stores generated results, including:

- Ingestion reports.
- Incident reports.
- Reconciliation reports.
- AI diagnosis reports.
- Recovery outputs.
- Recovery audit records.
- Verification reports.
- Exception CSV files.

## 10. Safety and Reliability

- Original input datasets are preserved.
- Recovery operations use separate output files.
- Human approval is required for recovery operations.
- Recovery activities are recorded.
- AI recommendations do not directly execute operational changes.
- Verification checks validate recovery results.

## 11. Team Responsibility Allocation

| Member | Role |
|---|---|
| Kaviya | Data Engineering |
| Pujitha | SQL and Testing |
| Twinkle Meska | AI Engineering |
| Trisha | Dashboard and Recovery |

All team members are responsible for their respective modules and the final project integration.

See `reports/individual_contributions.md` for the responsibility breakdown.

## 12. Reports and Documentation

- `reports/incident_report.md`
- `reports/business_impact.md`
- `reports/individual_contributions.md`
- `tests/test_results.md`

## 13. Future Enhancements

- Production cloud data pipeline integration.
- Advanced watermark-based late-data handling.
- Expanded automated acceptance testing.
- Real-time pipeline monitoring.
- Enhanced AI diagnosis and root-cause analysis.
- Role-based approval and access control.

## 14. Conclusion

NorthStar demonstrates an approach to data pipeline reliability using Python-based ingestion, deterministic incident detection, AI-assisted diagnosis, human-approved recovery simulations and verification.

The project provides an integrated prototype for improving data observability, operational reliability and data quality in an e-commerce environment.

---

**Project:** NorthStar – AI-Powered Data Pipeline Reliability Platform  
**Hackathon:** Day 06 – Real-Time Model Hackathon  
**Domain:** Data Engineering and AI
