from app.models import PatientRecord, ValidationResult


def validate_patient_data(patient: PatientRecord) -> ValidationResult:
    reasons: list[str] = []

    required_text_fields = {
        "appointment_id": patient.appointment_id,
        "patient_id": patient.patient_id,
        "first_name": patient.first_name,
        "last_name": patient.last_name,
        "email": patient.email,
        "symptoms_text": patient.symptoms_text,
    }
    for field_name, value in required_text_fields.items():
        if not value.strip():
            reasons.append(f"{field_name} is required")

    if "@" not in patient.email or "." not in patient.email.split("@")[-1]:
        reasons.append("email format is invalid")

    if patient.cost < 0:
        reasons.append("cost must be zero or greater")

    if patient.data_validation.strip().lower() != "complete":
        reasons.append("source data_validation must be 'complete'")

    valid = not reasons
    return ValidationResult(valid=valid, reasons=reasons)
