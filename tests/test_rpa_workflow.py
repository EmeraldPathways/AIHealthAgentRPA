import unittest
from datetime import date, time

from app.models import PatientRecord, TriageAssessment
from app.orchestrator import run_batch_workflow, run_patient_workflow


class StubTriageAgent:
    def classify(self, patient: PatientRecord) -> TriageAssessment:
        return TriageAssessment(
            triage_level="Urgent",
            recommendation="Immediate physician review.",
            escalation_required=True,
            reasoning_summary="Symptoms indicate elevated risk.",
            source="test",
        )


class StubRecommendationAgent:
    def summarize(self, patient: PatientRecord, workflow_result) -> str:
        return "Next step: Escalate and contact the patient immediately."

    def summarize_batch(self, batch_result) -> str:
        return "Escalate and contact the patient immediately."


class WorkflowTests(unittest.TestCase):
    def test_pending_payment_and_follow_up_trigger_rpa_actions(self) -> None:
        patient = PatientRecord(
            appointment_id="A100",
            patient_id="P100",
            first_name="Jamie",
            last_name="Lee",
            gender="F",
            date_of_birth=date(1985, 5, 17),
            email="jamie.lee@example.com",
            appointment_date=date(2023, 8, 9),
            appointment_time=time(15, 15),
            symptoms_text="Emergency breathing issue",
            data_validation="complete",
            triage="Urgent",
            consultation="completed",
            follow_up_required="Yes",
            payment="pending",
            cost=950.0,
        )

        result = run_patient_workflow(
            patient,
            triage_agent=StubTriageAgent(),
            recommendation_agent=StubRecommendationAgent(),
        )

        self.assertTrue(result.validation.valid)
        self.assertEqual(result.triage.triage_level, "Urgent")
        self.assertEqual(result.doctor_review.status, "escalated")
        self.assertTrue(result.scheduling.follow_up_generated)
        self.assertTrue(result.payment.reminder_sent)
        self.assertIn("Next step:", result.final_summary)

    def test_batch_workflow_uses_single_batch_summary(self) -> None:
        patient = PatientRecord(
            appointment_id="A101",
            patient_id="P101",
            first_name="Taylor",
            last_name="Ng",
            gender="M",
            date_of_birth=date(1990, 2, 1),
            email="taylor.ng@example.com",
            appointment_date=date(2023, 8, 9),
            appointment_time=time(15, 15),
            symptoms_text="Checkup",
            data_validation="complete",
            triage="Routine",
            consultation="completed",
            follow_up_required="No",
            payment="paid",
            cost=100.0,
        )

        batch = run_batch_workflow(
            [patient],
            triage_agent=StubTriageAgent(),
            recommendation_agent=StubRecommendationAgent(),
        )

        self.assertEqual(batch.summary.total_patients, 1)
        self.assertEqual(batch.final_ai_summary, "Escalate and contact the patient immediately.")


if __name__ == "__main__":
    unittest.main()
