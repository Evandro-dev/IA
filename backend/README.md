# Backend

FastAPI backend. The Python package is still named `app`, so run commands from this
directory or set `PYTHONPATH=backend` from the repository root.

## Run

```powershell
cd backend
$env:OPENAI_API_KEY="test-key-local-only"
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

## Tests

From the repository root:

```powershell
$env:OPENAI_API_KEY="test-key-local-only"
$env:OPENAI_POLICY_EMBEDDING_BACKEND="hashing"
$env:OPENAI_POLICY_EMBEDDING_MODEL_PATH=""
.\.venv\Scripts\python.exe -m unittest discover -s backend\tests
```
