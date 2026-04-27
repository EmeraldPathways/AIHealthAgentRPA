from app.config import get_settings
from app.models import BatchResult, PatientRecord, PatientWorkflowResult


class RecommendationAgent:
    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.openai_api_key
        self.model = model if model is not None else settings.openai_model
        self.timeout = 20.0

    def summarize(self, patient: PatientRecord, workflow_result: PatientWorkflowResult) -> str:
        return self._fallback_summary(patient, workflow_result)

    def summarize_batch(self, batch_result: BatchResult) -> str:
        if not self.api_key:
            return self._fallback_batch_summary(batch_result)

        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.api_key)
            completion = client.chat.completions.create(
                model=self.model,
                timeout=self.timeout,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Write a short healthcare operations batch summary with next-step "
                            "recommendations for staff. Keep it concise and practical."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Total patients: {batch_result.summary.total_patients}\n"
                            f"Valid: {batch_result.summary.valid_patients}\n"
                            f"Invalid: {batch_result.summary.invalid_patients}\n"
                            f"Urgent cases: {batch_result.summary.urgent_cases}\n"
                            f"Pending payment cases: {batch_result.summary.pending_payment_cases}\n"
                            f"Follow-up cases: {batch_result.summary.follow_up_cases}\n"
                            f"Patient snapshots: {self._serialize_batch_cases(batch_result)}"
                        ),
                    },
                ],
            )
            content = completion.choices[0].message.content
            if not content:
                raise ValueError("empty OpenAI batch summary")
            return content.strip()
        except Exception:
            return self._fallback_batch_summary(batch_result)

    def _fallback_summary(self, patient: PatientRecord, workflow_result: PatientWorkflowResult) -> str:
        next_step = "Contact the patient and document the physician outcome."
        if workflow_result.payment.reminder_sent:
            next_step = "Send the payment reminder and track completion."
        if workflow_result.triage.escalation_required:
            next_step = "Escalate to the physician immediately and confirm the appointment."
        if not workflow_result.validation.valid:
            next_step = "Correct the invalid source data before continuing."

        return (
            f"{patient.full_name} was processed with triage level "
            f"{workflow_result.triage.triage_level}. {workflow_result.doctor_review.note} "
            f"{workflow_result.scheduling.note} {workflow_result.payment.note} "
            f"Next step: {next_step}"
        )

    def _fallback_batch_summary(self, batch_result: BatchResult) -> str:
        return (
            f"Processed {batch_result.summary.total_patients} patients. "
            f"Urgent cases: {batch_result.summary.urgent_cases}. "
            f"Pending payment cases: {batch_result.summary.pending_payment_cases}. "
            f"Follow-up cases: {batch_result.summary.follow_up_cases}. "
            f"Prioritize escalated cases first, then clear payment reminders and follow-up tasks."
        )

    def _serialize_batch_cases(self, batch_result: BatchResult) -> str:
        snapshots = []
        for result in batch_result.results[:10]:
            snapshots.append(
                f"{result.patient.patient_id}:{result.triage.triage_level}:"
                f"{result.doctor_review.status}:{result.payment.payment_status}"
            )
        return " | ".join(snapshots)
