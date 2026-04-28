# Project Setup and How It Works

## Overview

`AIHealthAgentRPA` is a FastAPI demo that shows a hybrid healthcare workflow combining:

1. `RPA` data validation
2. `AI` triage classification
3. `Human` doctor review state
4. `RPA` scheduling and follow-up
5. `RPA` payment processing

The app lets a user upload a CSV of patients, choose one patient, then watch that patient move through a staged workflow on the results page.

## Local Setup

### Requirements

- Python 3.12 recommended
- `pip`

### Install

```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

### Run locally

```powershell
uvicorn app.main:app --reload
```

Open:

`http://127.0.0.1:8000`

## Environment Variables

The app uses:

- `OPENAI_API_KEY`
- `OPENAI_MODEL`

`OPENAI_MODEL` is optional and defaults to `gpt-4.1-mini`.

## Deployment

The repo includes `railway.json` for Railway deployment.

Current start command:

```bash
sh -c 'uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}'
```

For Railway, make sure:

- the GitHub repo is connected
- the tracked branch is `main`
- auto deploy is enabled if you want pushes to trigger deploys
- required environment variables are set in Railway

## High-Level Flow

### 1. Upload

The landing page accepts a CSV upload.

Relevant file:

- `app/main.py`

The upload handler:

- reads the CSV
- parses it with `app/csv_loader.py`
- generates overview counts with `app/reporting.py`
- stores the uploaded patient list in memory under a generated `upload_token`

### 2. Patient selection

After upload, the app renders `templates/select_patient.html`.

This page:

- shows a processing summary
- lists patients from the uploaded file
- lets the user pick one patient to process

### 3. Results page

After patient selection, the app renders `templates/results.html`.

This page:

- shows the workflow stages on the left
- shows matching live output on the right
- streams updates from the backend using Server-Sent Events
- displays the final output dataset after completion

### 4. Streaming workflow

The frontend subscribes to:

`/stream/{upload_token}/{patient_id}`

The backend emits workflow events from:

- `app/orchestrator.py`

Each stage update is sent to the browser in sequence so the page can animate the workflow step-by-step.

## Main Files

### Backend

- `app/main.py`
  FastAPI entrypoint, routes, template rendering, streaming endpoint.

- `app/models.py`
  Dataclasses for patients, triage results, validation results, scheduling results, payment results, and workflow output.

- `app/csv_loader.py`
  Parses uploaded CSV data into patient records.

- `app/reporting.py`
  Builds dataset-level overview metrics used in the UI.

- `app/orchestrator.py`
  Runs the end-to-end single-patient workflow and emits stage events.

### AI

- `app/ai/triage.py`
  Handles triage classification.

- `app/ai/recommendations.py`
  Builds the final recommendation and summary text.

### RPA

- `app/rpa/validation.py`
  Validates patient data before the rest of the workflow runs.

- `app/rpa/scheduling.py`
  Simulates doctor review state and appointment/follow-up logic.

- `app/rpa/payments.py`
  Simulates payment status handling and reminder behavior.

### Frontend Templates

- `templates/index.html`
  Upload page.

- `templates/select_patient.html`
  Patient selection page with overview cards and preview panel.

- `templates/results.html`
  Live workflow page with linked workflow cards, inline activity panels, and output dataset display.

## Workflow Stage Behavior

### RPA Data Validation

- checks required patient data
- blocks the workflow if validation fails

### AI Triage Classification

- classifies the case, for example `Routine`, `Priority`, or `Urgent`

### Human Doctor Review

- marks the review state used by the demo
- can escalate when the case is urgent

### RPA Scheduling + Follow-up

- simulates appointment confirmation
- decides whether follow-up should be generated
- simulates calendar entry creation

### RPA Payment Processing

- evaluates payment state
- simulates a reminder when needed

## Important Runtime Notes

- Upload state is stored in memory in `UPLOAD_CACHE`
- if the server restarts, uploaded sessions are lost
- the results page depends on the `upload_token` and `patient_id`
- the workflow UI uses streaming, so the server must stay running during the session

## Current UX Notes

The current results page includes:

- a processing header card
- vertically connected workflow cards on the left
- matching live output cards on the right
- an output dataset section below

This version is intended to visually demonstrate the sequence of workflow decisions rather than act as a production clinical system.
