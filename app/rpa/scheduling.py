from app.models import DoctorReviewState, PatientRecord, SchedulingResult, TriageAssessment


def determine_doctor_review(triage: TriageAssessment) -> DoctorReviewState:
    triage_level = triage.triage_level.strip().lower()
    if triage.escalation_required or triage_level == "urgent":
        return DoctorReviewState(
            status="escalated",
            note="Doctor review is required immediately before downstream actions.",
        )

    return DoctorReviewState(
        status="review_completed",
        note="Doctor review noted in the demo workflow.",
    )


def process_appointment(
    patient: PatientRecord,
    triage: TriageAssessment,
    doctor_review: DoctorReviewState,
) -> SchedulingResult:
    follow_up_required = patient.follow_up_required.strip().lower() == "yes"
    elevated_triage = triage.triage_level.strip().lower() in {"priority", "urgent"}

    appointment_confirmed = doctor_review.status in {"review_completed", "escalated"}
    follow_up_generated = follow_up_required or elevated_triage
    calendar_entry_created = appointment_confirmed

    note_parts = [
        "Appointment confirmed" if appointment_confirmed else "Appointment on hold",
        "follow-up generated" if follow_up_generated else "no follow-up required",
        "calendar entry simulated" if calendar_entry_created else "calendar entry skipped",
    ]

    return SchedulingResult(
        appointment_confirmed=appointment_confirmed,
        follow_up_generated=follow_up_generated,
        calendar_entry_created=calendar_entry_created,
        note=", ".join(note_parts) + ".",
    )
