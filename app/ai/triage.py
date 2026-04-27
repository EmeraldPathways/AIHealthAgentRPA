import json

from app.config import get_settings
from app.models import PatientRecord, TriageAssessment


class TriageAgent:
    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.openai_api_key
        self.model = model if model is not None else settings.openai_model
        self.timeout = 15.0

    def classify(self, patient: PatientRecord) -> TriageAssessment:
        if not self.api_key:
            return self._fallback_assessment(patient)

        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.api_key)
            completion = client.chat.completions.create(
                model=self.model,
                timeout=self.timeout,
                response_format={"type": "json_object"},
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You classify healthcare intake records for triage support. "
                            "Return only JSON with keys triage_level, recommendation, "
                            "escalation_required, reasoning_summary."
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "patient_id": patient.patient_id,
                                "name": patient.full_name,
                                "age_context": patient.date_of_birth.isoformat(),
                                "symptoms_text": patient.symptoms_text,
                                "source_triage": patient.triage,
                                "consultation": patient.consultation,
                                "follow_up_required": patient.follow_up_required,
                                "payment": patient.payment,
                            }
                        ),
                    },
                ],
            )
            content = completion.choices[0].message.content or "{}"
            payload = json.loads(content)
            triage_level = str(payload["triage_level"]).strip()
            recommendation = str(payload["recommendation"]).strip()
            escalation_required = bool(payload["escalation_required"])
            reasoning_summary = str(payload["reasoning_summary"]).strip()
            if not triage_level or not recommendation or not reasoning_summary:
                raise ValueError("incomplete triage payload")
            return TriageAssessment(
                triage_level=triage_level,
                recommendation=recommendation,
                escalation_required=escalation_required,
                reasoning_summary=reasoning_summary,
                source="openai",
            )
        except Exception:
            return self._fallback_assessment(patient)

    def _fallback_assessment(self, patient: PatientRecord) -> TriageAssessment:
        symptoms = patient.symptoms_text.strip().lower()
        source_triage = patient.triage.strip().title() or "Routine"
        urgent_keywords = {"emergency", "chest pain", "breathing", "stroke", "urgent"}
        escalation_required = source_triage.lower() == "urgent" or any(
            keyword in symptoms for keyword in urgent_keywords
        )

        triage_level = "Urgent" if escalation_required else source_triage
        if triage_level.lower() not in {"routine", "priority", "urgent"}:
            triage_level = "Priority"

        recommendation = {
            "Routine": "Proceed with the standard scheduling flow.",
            "Priority": "Prioritize physician review and schedule promptly.",
            "Urgent": "Escalate to immediate physician review.",
        }.get(triage_level, "Route for manual review.")

        reasoning = (
            f"Fallback assessment based on source triage '{patient.triage}' and "
            f"symptoms '{patient.symptoms_text}'."
        )
        return TriageAssessment(
            triage_level=triage_level,
            recommendation=recommendation,
            escalation_required=escalation_required,
            reasoning_summary=reasoning,
            source="fallback",
        )
