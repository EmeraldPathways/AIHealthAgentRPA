import unittest
from io import StringIO

from app.csv_loader import CSVSchemaError, load_patients_from_text


VALID_CSV = """appointment_id,patient_id,first_name,last_name,gender,date_of_birth,email,appointment_date,appointment_time,symptoms_text,data_validation,triage,consultation,follow_up_required,payment,cost
A001,P034,Alex,Smith,F,1/26/1950,alex.smith@mail.com,8/9/2023,15:15:00,Therapy,complete,Routine,completed,No,pending,3941.97
"""


class CSVLoaderTests(unittest.TestCase):
    def test_load_patients_from_text_parses_expected_fields(self) -> None:
        patients = load_patients_from_text(VALID_CSV)

        self.assertEqual(len(patients), 1)
        self.assertEqual(patients[0].appointment_id, "A001")
        self.assertEqual(patients[0].patient_id, "P034")
        self.assertEqual(patients[0].cost, 3941.97)

    def test_load_patients_from_text_rejects_missing_required_column(self) -> None:
        invalid_csv = VALID_CSV.replace(",cost", "")
        invalid_csv = invalid_csv.replace(",3941.97", "")

        with self.assertRaises(CSVSchemaError):
            load_patients_from_text(invalid_csv)


if __name__ == "__main__":
    unittest.main()
