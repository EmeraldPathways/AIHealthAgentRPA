from app.models import PatientRecord, PaymentResult


def process_payment(patient: PatientRecord) -> PaymentResult:
    payment_state = patient.payment.strip().lower()
    if payment_state == "paid":
        return PaymentResult(
            payment_status="paid",
            reminder_sent=False,
            note="Payment already completed. No reminder sent.",
        )

    if payment_state in {"pending", "unpaid"}:
        return PaymentResult(
            payment_status="reminder_sent",
            reminder_sent=True,
            note="Payment is pending. Reminder generated for the patient.",
        )

    return PaymentResult(
        payment_status=payment_state or "unknown",
        reminder_sent=False,
        note="Payment status could not be matched to a reminder rule.",
    )
