import json
from pathlib import Path
from urllib.parse import urlencode
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates

from app.csv_loader import CSVSchemaError, load_patients_from_text
from app.orchestrator import stream_patient_workflow
from app.reporting import build_demo_overview


BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(title="AI Health Agent and RPA")
UPLOAD_CACHE: dict[str, dict[str, object]] = {}


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"error": None},
    )


@app.post("/process", response_class=HTMLResponse)
async def upload_csv(request: Request, file: UploadFile = File(...)):
    try:
        csv_text = (await file.read()).decode("utf-8-sig")
        patients = load_patients_from_text(csv_text)
        overview = build_demo_overview(patients)
        upload_token = uuid4().hex
        UPLOAD_CACHE[upload_token] = {
            "filename": file.filename or "uploaded.csv",
            "patients": patients,
            "overview": overview,
        }
        return templates.TemplateResponse(
            request=request,
            name="select_patient.html",
            context={
                "upload_token": upload_token,
                "filename": file.filename,
                "patients": patients,
                "overview": overview,
            },
        )
    except (UnicodeDecodeError, CSVSchemaError) as exc:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={"error": str(exc)},
            status_code=400,
        )


@app.get("/process/patient", response_class=HTMLResponse)
async def process_patient_page(
    request: Request,
    upload_token: str | None = None,
    patient_id: str | None = None,
):
    if not upload_token or not patient_id:
        return RedirectResponse(url="/", status_code=303)

    patient = _get_patient(upload_token, patient_id)
    overview = _get_upload(upload_token)["overview"]
    return templates.TemplateResponse(
        request=request,
        name="results.html",
        context={
            "upload_token": upload_token,
            "patient": patient,
            "overview": overview,
        },
    )


@app.post("/process/patient", response_class=HTMLResponse)
async def process_patient(
    request: Request,
    upload_token: str = Form(...),
    patient_id: str = Form(...),
):
    query = urlencode({"upload_token": upload_token, "patient_id": patient_id})
    return RedirectResponse(url=f"/process/patient?{query}", status_code=303)


@app.get("/stream/{upload_token}/{patient_id}")
async def stream_patient(upload_token: str, patient_id: str):
    patient = _get_patient(upload_token, patient_id)

    def event_stream():
        for event in stream_patient_workflow(patient):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.get("/health")
async def health():
    return {"status": "ok"}


def _get_patient(upload_token: str, patient_id: str):
    upload = _get_upload(upload_token)
    patients = upload["patients"]
    for patient in patients:
        if patient.patient_id == patient_id:
            return patient
    raise HTTPException(status_code=404, detail="Patient not found in upload session.")


def _get_upload(upload_token: str):
    upload = UPLOAD_CACHE.get(upload_token)
    if upload is None:
        raise HTTPException(status_code=404, detail="Upload session not found.")
    return upload
