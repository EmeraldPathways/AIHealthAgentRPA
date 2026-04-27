from app.models import BatchResult, BatchSummary, PatientRecord, PatientWorkflowResult


def build_batch_result(results: list[PatientWorkflowResult]) -> BatchResult:
    summary = BatchSummary(
        total_patients=len(results),
        valid_patients=sum(1 for result in results if result.validation.valid),
        invalid_patients=sum(1 for result in results if not result.validation.valid),
        urgent_cases=sum(
            1 for result in results if result.triage.triage_level.strip().lower() == "urgent"
        ),
        pending_payment_cases=sum(1 for result in results if result.payment.reminder_sent),
        follow_up_cases=sum(1 for result in results if result.scheduling.follow_up_generated),
    )
    return BatchResult(results=results, summary=summary)


def build_demo_overview(patients: list[PatientRecord]) -> dict[str, int]:
    triage_counts = {"routine": 0, "priority": 0, "urgent": 0}
    for patient in patients:
        triage_key = patient.triage.strip().lower()
        if triage_key in triage_counts:
            triage_counts[triage_key] += 1

    missing_data_cases = sum(
        1 for patient in patients if patient.data_validation.strip().lower() != "complete"
    )
    follow_up_required = sum(
        1 for patient in patients if patient.follow_up_required.strip().lower() == "yes"
    )
    pending_payments = sum(
        1 for patient in patients if patient.payment.strip().lower() in {"pending", "unpaid"}
    )
    completed_payments = sum(
        1 for patient in patients if patient.payment.strip().lower() == "paid"
    )

    return {
        "total_patients": len(patients),
        "missing_data_cases": missing_data_cases,
        "follow_up_required": follow_up_required,
        "pending_payments": pending_payments,
        "completed_payments": completed_payments,
        "routine_cases": triage_counts["routine"],
        "priority_cases": triage_counts["priority"],
        "urgent_cases": triage_counts["urgent"],
        "doctor_review_cases": triage_counts["urgent"],
    }
