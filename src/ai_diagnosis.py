
from pathlib import Path
import json
import os
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from incident_detection import detect_incidents
from ingestion import run_ingestion


OUTPUT_DIR = PROJECT_ROOT / "recovery_output"
OUTPUT_DIR.mkdir(exist_ok=True)


# --------------------------------------------------
# STRUCTURED AI RESPONSE CONTRACT
# --------------------------------------------------

REQUIRED_FIELDS = [
    "incident_id",
    "summary",
    "evidence_refs",
    "likely_cause",
    "recommended_actions",
    "risks",
    "confidence",
]


def validate_diagnosis(diagnosis, incident):
    """Validate diagnosis structure and evidence references."""

    if not isinstance(diagnosis, dict):
        raise ValueError("Diagnosis must be a JSON object.")

    missing_fields = [
        field for field in REQUIRED_FIELDS
        if field not in diagnosis
    ]

    if missing_fields:
        raise ValueError(f"Missing fields: {missing_fields}")

    if diagnosis["incident_id"] != incident["incident_id"]:
        raise ValueError("Incident ID does not match.")

    if not isinstance(diagnosis["evidence_refs"], list):
        raise ValueError("evidence_refs must be a list.")

    if not isinstance(diagnosis["recommended_actions"], list):
        raise ValueError("recommended_actions must be a list.")

    if not isinstance(diagnosis["risks"], list):
        raise ValueError("risks must be a list.")

    confidence = diagnosis["confidence"]

    if not isinstance(confidence, (int, float)):
        raise ValueError("Confidence must be numeric.")

    if not 0 <= confidence <= 1:
        raise ValueError("Confidence must be between 0 and 1.")

    allowed_evidence = set(incident["evidence"])

    for reference in diagnosis["evidence_refs"]:
        if reference not in allowed_evidence:
            raise ValueError(
                f"Unsupported evidence reference: {reference}"
            )

    return True


# --------------------------------------------------
# DETERMINISTIC FALLBACK DIAGNOSIS
# --------------------------------------------------

def generate_fallback_diagnosis(incident):
    """
    Produce an evidence-based diagnosis without an external AI service.
    This ensures the platform works when AI is disabled.
    """

    evidence = incident["evidence"]

    diagnosis = {
        "incident_id": incident["incident_id"],
        "summary": incident["description"],
        "evidence_refs": evidence[:5],
        "likely_cause": (
            "The observed metrics and pipeline evidence indicate "
            "a possible operational or data consistency problem. "
            "Further investigation is required to confirm the root cause."
        ),
        "recommended_actions": [
            incident["recommended_action"],
            "Preserve original input data.",
            "Validate the proposed changes in a separate staging area.",
            "Require human approval before recovery."
        ],
        "risks": [
            "Recovery without validation may introduce duplicate records.",
            "Incorrect changes may affect downstream analytics.",
            "The available evidence may not establish the complete root cause."
        ],
        "confidence": 0.70,
        "diagnosis_mode": "DETERMINISTIC_FALLBACK",
        "requires_human_review": True
    }

    validate_diagnosis(diagnosis, incident)

    return diagnosis


# --------------------------------------------------
# OPTIONAL AI PROVIDER
# --------------------------------------------------

def generate_ai_diagnosis(incident):
    """
    Optional OpenAI integration.

    AI is disabled by default. Set OPENAI_API_KEY and
    ENABLE_AI=true to enable it.
    """

    if os.getenv("ENABLE_AI", "false").lower() != "true":
        return None

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        print("AI enabled but API key not configured.")
        return None

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)

        prompt = {
            "task": "Diagnose this data pipeline incident.",
            "incident": incident,
            "rules": [
                "Use only the supplied evidence.",
                "Do not invent metrics or evidence.",
                "Do not execute recovery actions.",
                "Mark uncertain causes as hypotheses.",
                "Require human approval for changes.",
                "Return valid JSON only.",
                "Use exactly these fields: "
                + ", ".join(REQUIRED_FIELDS)
            ]
        }

        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a data pipeline reliability analyst. "
                        "Return only a JSON object matching the requested "
                        "diagnosis contract. Never invent evidence."
                    )
                },
                {
                    "role": "user",
                    "content": json.dumps(prompt, default=str)
                }
            ],
            response_format={"type": "json_object"},
            temperature=0.2
        )

        diagnosis = json.loads(
            response.choices[0].message.content
        )

        diagnosis["diagnosis_mode"] = "AI_ASSISTED"
        diagnosis["requires_human_review"] = True

        validate_diagnosis(diagnosis, incident)

        return diagnosis

    except Exception as error:
        print("AI diagnosis unavailable. Using fallback:", error)
        return None


# --------------------------------------------------
# DIAGNOSE ALL INCIDENTS
# --------------------------------------------------

def diagnose_incidents(incidents):
    diagnoses = []

    for incident in incidents:
        print("\nDiagnosing:", incident["incident_id"])

        diagnosis = generate_ai_diagnosis(incident)

        if diagnosis is None:
            diagnosis = generate_fallback_diagnosis(incident)

        diagnoses.append(diagnosis)

        print("Mode:", diagnosis["diagnosis_mode"])
        print("Summary:", diagnosis["summary"])
        print("Likely cause:", diagnosis["likely_cause"])
        print("Confidence:", diagnosis["confidence"])

    return diagnoses


# --------------------------------------------------
# MAIN EXECUTION
# --------------------------------------------------

def main():
    print("\n" + "=" * 65)
    print("NORTHSTAR - AI ROOT CAUSE DIAGNOSIS ENGINE")
    print("=" * 65)

    datasets, configs, report = run_ingestion()

    incidents = detect_incidents(datasets)

    diagnoses = diagnose_incidents(incidents)

    output_path = OUTPUT_DIR / "ai_diagnosis_report.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(diagnoses, file, indent=4, default=str)

    print("\nTotal incidents diagnosed:", len(diagnoses))
    print("Diagnosis report saved to:", output_path)
    print("=" * 65)


if __name__ == "__main__":
    main()
