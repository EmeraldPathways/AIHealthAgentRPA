from dataclasses import dataclass, field
from datetime import date, time


@dataclass
class PatientRecord:
    appointment_id: str
    patient_id: str
    first_name: str
    last_name: str
    gender: str
    date_of_birth: date
    email: str
    appointment_date: date
    appointment_time: time
    symptoms_text: str
    data_validation: str
    triage: str
    consultation: str
    follow_up_required: str
    payment: str
    cost: float

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


@dataclass
class ValidationResult:
    valid: bool
    reasons: list[str] = field(default_factory=list)


@dataclass
class TriageAssessment:
    triage_level: str
    recommendation: str
    escalation_required: bool
    reasoning_summary: str
    source: str


@dataclass
class DoctorReviewState:
    status: str
    note: str


@dataclass
class SchedulingResult:
    appointment_confirmed: bool
    follow_up_generated: bool
    calendar_entry_created: bool
    note: str


@dataclass
class PaymentResult:
    payment_status: str
    reminder_sent: bool
    note: str


@dataclass
class PatientWorkflowResult:
    patient: PatientRecord
    validation: ValidationResult
    triage: TriageAssessment
    doctor_review: DoctorReviewState
    scheduling: SchedulingResult
    payment: PaymentResult
    final_summary: str
    action_log: list[str] = field(default_factory=list)
    halted: bool = False


@dataclass
class BatchSummary:
    total_patients: int
    valid_patients: int
    invalid_patients: int
    urgent_cases: int
    pending_payment_cases: int
    follow_up_cases: int


@dataclass
class BatchResult:
    results: list[PatientWorkflowResult]
    summary: BatchSummary
    final_ai_summary: str = ""
