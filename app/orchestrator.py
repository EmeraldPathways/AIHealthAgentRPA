from app.ai.recommendations import RecommendationAgent
from app.ai.triage import TriageAgent
from app.models import (
    BatchResult,
    DoctorReviewState,
    PatientRecord,
    PatientWorkflowResult,
    PaymentResult,
    SchedulingResult,
    TriageAssessment,
    ValidationResult,
)
from app.reporting import build_batch_result
from app.rpa.payments import process_payment
from app.rpa.scheduling import determine_doctor_review, process_appointment
from app.rpa.validation import validate_patient_data


def stream_patient_workflow(
    patient: PatientRecord,
    triage_agent: TriageAgent | None = None,
    recommendation_agent: RecommendationAgent | None = None,
):
    triage_agent = triage_agent or TriageAgent()
    recommendation_agent = recommendation_agent or RecommendationAgent()

    validation = validate_patient_data(patient)
    if validation.valid:
        yield {
            "stage": "data_validation",
            "status": "completed",
            "message": "RPA validation passed. Required fields and formats are valid.",
        }
    else:
        result = _invalid_result(patient, validation)
        yield {
            "stage": "data_validation",
            "status": "failed",
            "message": "; ".join(validation.reasons),
        }
        yield _complete_event(result)
        return

    triage = triage_agent.classify(patient)
    yield {
        "stage": "triage_classification",
        "status": "completed",
        "message": f"AI classified this case as {triage.triage_level}.",
    }

    doctor_review = determine_doctor_review(triage)
    yield {
        "stage": "doctor_review",
        "status": doctor_review.status,
        "message": doctor_review.note,
    }

    scheduling = process_appointment(patient, triage, doctor_review)
    yield {
        "stage": "scheduling_follow_up",
        "status": "completed",
        "message": scheduling.note,
    }

    payment = process_payment(patient)
    yield {
        "stage": "payment_processing",
        "status": payment.payment_status,
        "message": payment.note,
    }

    result = PatientWorkflowResult(
        patient=patient,
        validation=validation,
        triage=triage,
        doctor_review=doctor_review,
        scheduling=scheduling,
        payment=payment,
        final_summary="",
        action_log=[
            "RPA validation passed",
            f"AI triage classified case as {triage.triage_level}",
            f"Doctor review status: {doctor_review.status}",
            scheduling.note,
            payment.note,
        ],
        halted=False,
    )
    result.final_summary = recommendation_agent.summarize(patient, result)
    yield _complete_event(result)


def run_patient_workflow(
    patient: PatientRecord,
    triage_agent: TriageAgent | None = None,
    recommendation_agent: RecommendationAgent | None = None,
) -> PatientWorkflowResult:
    final_event = None
    for event in stream_patient_workflow(
        patient,
        triage_agent=triage_agent,
        recommendation_agent=recommendation_agent,
    ):
        final_event = event
    if final_event is None or final_event["stage"] != "workflow_complete":
        raise RuntimeError("workflow did not complete")
    return _result_from_payload(patient, final_event["result"])


def run_batch_workflow(
    patients: list[PatientRecord],
    triage_agent: TriageAgent | None = None,
    recommendation_agent: RecommendationAgent | None = None,
) -> BatchResult:
    triage_agent = triage_agent or TriageAgent()
    recommendation_agent = recommendation_agent or RecommendationAgent()
    results = [
        run_patient_workflow(
            patient,
            triage_agent=triage_agent,
            recommendation_agent=recommendation_agent,
        )
        for patient in patients
    ]
    batch_result = build_batch_result(results)
    batch_result.final_ai_summary = recommendation_agent.summarize_batch(batch_result)
    return batch_result


def _invalid_result(patient: PatientRecord, validation: ValidationResult) -> PatientWorkflowResult:
    return PatientWorkflowResult(
        patient=patient,
        validation=validation,
        triage=TriageAssessment(
            triage_level="Manual Review",
            recommendation="Validation failed. Fix the patient record before triage.",
            escalation_required=False,
            reasoning_summary="The deterministic validation stage blocked the workflow.",
            source="system",
        ),
        doctor_review=DoctorReviewState(
            status="review_required",
            note="Doctor review cannot proceed until the source data is corrected.",
        ),
        scheduling=SchedulingResult(
            appointment_confirmed=False,
            follow_up_generated=False,
            calendar_entry_created=False,
            note="Scheduling skipped because validation failed.",
        ),
        payment=PaymentResult(
            payment_status="skipped",
            reminder_sent=False,
            note="Payment processing skipped because validation failed.",
        ),
        final_summary="Source data failed validation. Correct the patient row and rerun the workflow.",
        action_log=[
            "RPA validation failed",
            "AI triage skipped",
            "Doctor review set to review_required",
            "Scheduling skipped",
            "Payment processing skipped",
        ],
        halted=True,
    )


def _complete_event(result: PatientWorkflowResult) -> dict:
    return {
        "stage": "workflow_complete",
        "status": "completed",
        "message": "Single-patient workflow completed.",
        "result": _serialize_result(result),
    }


def _serialize_result(result: PatientWorkflowResult) -> dict:
    return {
        "patient_id": result.patient.patient_id,
        "patient_name": result.patient.full_name,
        "validation_valid": result.validation.valid,
        "validation_reasons": result.validation.reasons,
        "triage_level": result.triage.triage_level,
        "triage_recommendation": result.triage.recommendation,
        "triage_reasoning_summary": result.triage.reasoning_summary,
        "doctor_review_status": result.doctor_review.status,
        "doctor_review_note": result.doctor_review.note,
        "scheduling_note": result.scheduling.note,
        "follow_up_generated": result.scheduling.follow_up_generated,
        "payment_status": result.payment.payment_status,
        "payment_note": result.payment.note,
        "final_summary": result.final_summary,
        "action_log": result.action_log,
        "halted": result.halted,
    }


def _result_from_payload(patient: PatientRecord, payload: dict) -> PatientWorkflowResult:
    return PatientWorkflowResult(
        patient=patient,
        validation=ValidationResult(
            valid=payload["validation_valid"],
            reasons=payload["validation_reasons"],
        ),
        triage=TriageAssessment(
            triage_level=payload["triage_level"],
            recommendation=payload["triage_recommendation"],
            escalation_required=payload["doctor_review_status"] == "escalated",
            reasoning_summary=payload["triage_reasoning_summary"],
            source="stream",
        ),
        doctor_review=DoctorReviewState(
            status=payload["doctor_review_status"],
            note=payload["doctor_review_note"],
        ),
        scheduling=SchedulingResult(
            appointment_confirmed="confirmed" in payload["scheduling_note"].lower(),
            follow_up_generated=payload["follow_up_generated"],
            calendar_entry_created="calendar entry simulated" in payload["scheduling_note"].lower(),
            note=payload["scheduling_note"],
        ),
        payment=PaymentResult(
            payment_status=payload["payment_status"],
            reminder_sent="reminder" in payload["payment_note"].lower(),
            note=payload["payment_note"],
        ),
        final_summary=payload["final_summary"],
        action_log=payload["action_log"],
        halted=payload["halted"],
    )
