# Stackyon Mail - AI-Powered Email Assistant

This project includes:
- Frontend: React 18 + TypeScript + Tailwind CSS + Supabase Auth
- Backend: FastAPI + Python + LangChain LCEL + LiteLLM proxy
- Persistence: Supabase PostgreSQL (`profiles`, `chat_threads`, `chat_messages`)

## 1) Database schema (Supabase SQL editor)

Run [backend/supabase_schema.sql](backend/supabase_schema.sql) in Supabase SQL editor.

## 2) Backend setup

```powershell
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001


.\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001 --app-dir C:\\AI_Forge\\backend --env-file C:\\AI_Forge\\backend\\.env
```

Required env keys in [backend/.env](backend/.env):
- `DATABASE_URL`
- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `LITELLM_PROXY_URL`
- `LITELLM_VIRTUAL_KEY`
- `LLM_MODEL` (or legacy `LITELLM_MODEL`)

## 3) Frontend setup

```powershell
cd frontend
npm install
npm run dev
```

Required env keys in `frontend/.env`:
- `VITE_SUPABASE_URL`
- `VITE_SUPABASE_ANON_KEY`
- `VITE_API_BASE` (set to `http://127.0.0.1:8001`)

Use [frontend/.env.example](frontend/.env.example) as template.

## 4) Auth + chat flow

- User logs in / signs up with Supabase (employee domain enforced)
- Backend validates Supabase JWT via `/auth/v1/user`
- App loads existing chat threads
- Selecting a thread loads all prior messages
- Sending a message persists user message, calls LCEL chain through LiteLLM, persists assistant message

## 5) API endpoints

- `GET /api/auth/me`
- `GET /api/threads`
- `POST /api/threads`
- `GET /api/threads/{thread_id}/messages`
- `POST /api/threads/{thread_id}/messages`
- `POST /api/chat` (compatibility endpoint for creating/sending in a new thread)
