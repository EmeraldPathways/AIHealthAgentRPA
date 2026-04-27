# AI Health Agent and RPA

FastAPI demo for a hybrid healthcare workflow:

1. `RPA` data validation
2. `AI` triage classification
3. `Human` doctor review state
4. `RPA` scheduling and follow-up
5. `RPA` payment processing

## Local run

```bash
python -m pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000)

## Environment variables

- `OPENAI_API_KEY`
- `OPENAI_MODEL` optional, defaults to `gpt-4.1-mini`

## Railway

Start command:

```bash
sh -c 'uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}'
```

Add the environment variables in Railway before deploying.

## GitHub

Initialize the repo, commit the files, then push to GitHub as usual.
