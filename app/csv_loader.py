import csv
from datetime import datetime
from io import StringIO

from app.models import PatientRecord


class CSVSchemaError(ValueError):
    pass


REQUIRED_COLUMNS = {
    "appointment_id",
    "patient_id",
    "first_name",
    "last_name",
    "gender",
    "date_of_birth",
    "email",
    "appointment_date",
    "appointment_time",
    "symptoms_text",
    "data_validation",
    "triage",
    "consultation",
    "follow_up_required",
    "payment",
    "cost",
}


def load_patients_from_text(csv_text: str) -> list[PatientRecord]:
    reader = csv.DictReader(StringIO(csv_text))
    if not reader.fieldnames:
        raise CSVSchemaError("CSV file is empty or missing a header row.")

    columns = {name.strip() for name in reader.fieldnames}
    missing = sorted(REQUIRED_COLUMNS - columns)
    if missing:
        raise CSVSchemaError(f"Missing required columns: {', '.join(missing)}")

    patients: list[PatientRecord] = []
    for row_number, row in enumerate(reader, start=2):
        if not any((value or "").strip() for value in row.values()):
            continue
        try:
            patients.append(_parse_row(row))
        except ValueError as exc:
            raise CSVSchemaError(f"Row {row_number}: {exc}") from exc

    if not patients:
        raise CSVSchemaError("CSV file does not contain any patient rows.")

    return patients


def _parse_row(row: dict[str, str | None]) -> PatientRecord:
    normalized = {key: (value or "").strip() for key, value in row.items()}

    return PatientRecord(
        appointment_id=_require(normalized, "appointment_id"),
        patient_id=_require(normalized, "patient_id"),
        first_name=_require(normalized, "first_name"),
        last_name=_require(normalized, "last_name"),
        gender=_require(normalized, "gender"),
        date_of_birth=_parse_date(_require(normalized, "date_of_birth"), "date_of_birth"),
        email=_require(normalized, "email"),
        appointment_date=_parse_date(_require(normalized, "appointment_date"), "appointment_date"),
        appointment_time=_parse_time(_require(normalized, "appointment_time"), "appointment_time"),
        symptoms_text=_require(normalized, "symptoms_text"),
        data_validation=_require(normalized, "data_validation"),
        triage=_require(normalized, "triage"),
        consultation=_require(normalized, "consultation"),
        follow_up_required=_require(normalized, "follow_up_required"),
        payment=_require(normalized, "payment"),
        cost=_parse_cost(_require(normalized, "cost")),
    )


def _require(row: dict[str, str], key: str) -> str:
    value = row.get(key, "").strip()
    if not value:
        raise ValueError(f"{key} is required")
    return value


def _parse_date(value: str, key: str):
    try:
        return datetime.strptime(value, "%m/%d/%Y").date()
    except ValueError as exc:
        raise ValueError(f"{key} must use M/D/YYYY format") from exc


def _parse_time(value: str, key: str):
    try:
        return datetime.strptime(value, "%H:%M:%S").time()
    except ValueError as exc:
        raise ValueError(f"{key} must use HH:MM:SS format") from exc


def _parse_cost(value: str) -> float:
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError("cost must be numeric") from exc
