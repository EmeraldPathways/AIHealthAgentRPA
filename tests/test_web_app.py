import io
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.models import TriageAssessment


VALID_CSV = """appointment_id,patient_id,first_name,last_name,gender,date_of_birth,email,appointment_date,appointment_time,symptoms_text,data_validation,triage,consultation,follow_up_required,payment,cost
A001,P034,Alex,Smith,F,1/26/1950,alex.smith@mail.com,8/9/2023,15:15:00,Therapy,complete,Routine,completed,No,pending,3941.97
A002,P032,Jamie,Moore,M,1/8/1981,jamie.moore@mail.com,6/9/2023,14:30:00,Emergency,complete,Urgent,completed,Yes,pending,4158.44
"""


class WebAppTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_home_page_loads(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Upload Patient CSV", response.text)

    def test_upload_route_shows_single_patient_picker(self) -> None:
        response = self.client.post(
            "/process",
            files={
                "file": (
                    "patients.csv",
                    io.BytesIO(VALID_CSV.encode("utf-8")),
                    "text/csv",
                )
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Select One Patient", response.text)
        self.assertIn("Loading patient dataset...", response.text)
        self.assertIn("2 records loaded", response.text)
        self.assertIn("[RPA] Step 1: Validating patient data", response.text)
        self.assertIn("[AI Agent] Step 4: Performing triage classification", response.text)
        self.assertIn("Alex Smith", response.text)
        self.assertIn("Jamie Moore", response.text)

    @patch("app.ai.triage.TriageAgent.classify")
    def test_stream_route_emits_stage_updates_for_one_patient(self, mock_classify) -> None:
        mock_classify.return_value = TriageAssessment(
            triage_level="Routine",
            recommendation="Proceed with standard scheduling.",
            escalation_required=False,
            reasoning_summary="No urgent signals found.",
            source="test",
        )

        upload_response = self.client.post(
            "/process",
            files={
                "file": (
                    "patients.csv",
                    io.BytesIO(VALID_CSV.encode("utf-8")),
                    "text/csv",
                )
            },
        )

        self.assertEqual(upload_response.status_code, 200)
        token = upload_response.text.split('name="upload_token" value="', 1)[1].split('"', 1)[0]

        progress_response = self.client.post(
            "/process/patient",
            data={"upload_token": token, "patient_id": "P034"},
        )

        self.assertEqual(progress_response.status_code, 200)
        self.assertIn("Processing Patient", progress_response.text)
        self.assertIn("Processed Dataset", progress_response.text)
        self.assertIn("--- PROCESS SUMMARY ---", progress_response.text)

        with self.client.stream("GET", f"/stream/{token}/P034") as response:
            payload = "".join(response.iter_text())

        self.assertEqual(response.status_code, 200)
        self.assertIn("data_validation", payload)
        self.assertIn("triage_classification", payload)
        self.assertIn("doctor_review", payload)
        self.assertIn("scheduling_follow_up", payload)
        self.assertIn("payment_processing", payload)
        self.assertIn("workflow_complete", payload)


if __name__ == "__main__":
    unittest.main()
