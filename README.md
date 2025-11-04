# Library Chatbot (FastAPI)

Small FastAPI service that provides a chatbot API for a Library Management application.

Features
- POST /chat endpoint to send messages and receive responses.
- Two modes: `rule` (built-in rule-based responses + optional calls to an existing backend) and `llm` (proxy to an LLM if configured).
- Optional integration with an existing MEAN backend via `LIBRARY_API_BASE` environment variable.

Quickstart

1. Create a virtual environment and install dependencies:

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt
```

2. Create a `.env` file (or set env vars) — see `.env.example`.

3. Run the app:

```powershell
uvicorn main:app --reload --port 8000
```

4. Example request (JSON) to `POST /chat`:

```json
{
  "user_id": "user123",
  "role": "user",
  "message": "I want to borrow 'The Hobbit'",
  "mode": "rule"
}
```

Configuration
- `LIBRARY_API_BASE` — base URL of the existing MEAN backend (optional). If set, the rule-based handler will try to call it for data (books, users, transactions).
- `OPENAI_API_KEY` — if set and `mode` is `llm`, the service will call OpenAI's chat completions (requires `openai` package).

Integration notes
- From your Angular frontend, call `POST /chat` with the user's id/role and message. The response body includes `reply` and optional `meta` data.

License: MIT
