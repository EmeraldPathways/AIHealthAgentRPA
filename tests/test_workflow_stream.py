import unittest
from datetime import date, time

from app.models import PatientRecord, TriageAssessment
from app.orchestrator import stream_patient_workflow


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


class WorkflowStreamTests(unittest.TestCase):
    def test_stream_patient_workflow_emits_expected_stage_sequence(self) -> None:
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

        events = list(
            stream_patient_workflow(
                patient,
                triage_agent=StubTriageAgent(),
                recommendation_agent=StubRecommendationAgent(),
            )
        )

        stages = [event["stage"] for event in events]
        self.assertEqual(
            stages,
            [
                "data_validation",
                "triage_classification",
                "doctor_review",
                "scheduling_follow_up",
                "payment_processing",
                "workflow_complete",
            ],
        )
        self.assertEqual(events[-1]["result"]["doctor_review_status"], "escalated")
        self.assertIn("Next step:", events[-1]["result"]["final_summary"])


if __name__ == "__main__":
    unittest.main()
