# InterVue AI

AI-powered mock interview practice platform built with **Python, FastAPI, Streamlit, Supabase, Groq, and Beyond Presence** — running locally without Docker.

> **Disclaimer:** InterVue AI is strictly an interview-practice tool, not a hiring or rejection system.

## Tech Stack
- **Backend API:** FastAPI (`backend/`)
- **Frontend:** Streamlit (`frontend/`) — the only application frontend
- **Database, Auth & Private Storage:** Supabase PostgreSQL (`supabase/schema.sql`)
- **AI Brain:** Groq (model name configurable via `GROQ_MODEL`)
- **3D Avatar, Voice, Lip Sync & Transcripts:** Beyond Presence Managed Agents (`https://api.bey.dev/v1/` + `https://bey.chat/{agent_id}` iframe)

No Docker, no React/Next.js, no ElevenLabs, and no LiveKit are required.

## Local Setup (Windows PowerShell)

```powershell
# 1. Create virtual environment
python -m venv .venv

# 2. Activate virtual environment
.venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy environment template and fill in your credentials
copy .env.example .env
```

## Supabase Setup
1. Create a Supabase project.
2. Open **SQL Editor** and run `supabase/schema.sql`.
3. Copy your Project URL, `anon` key, and `service_role` key into `.env`.
   - `SUPABASE_SERVICE_ROLE_KEY` is used **only** by FastAPI, never by Streamlit.

## Run Locally (2 Terminals)

Terminal 1 — FastAPI Backend:
```powershell
.venv\Scripts\activate
uvicorn backend.main:app --reload --port 8000
```

Terminal 2 — Streamlit Frontend:
```powershell
.venv\Scripts\activate
streamlit run frontend/app.py
```

Open:
- Frontend: `http://localhost:8501`
- Backend API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

## Phase 5 Verification Gate (Beyond Presence & Groq)
Before running a full mock interview with real accounts:
1. Check currently available Groq models by calling `GET /api/v1/avatar/groq-models` (or `GET https://api.groq.com/openai/v1/models`) and set `GROQ_MODEL` in `.env`.
2. Add `BEYOND_PRESENCE_API_KEY` and `BEYOND_PRESENCE_AVATAR_ID` to `.env`.
3. Open **Interview Preparation → Phase 5 Verification**, click **Create Quick POC Avatar Test**, and verify:
   - The 3D avatar loads inside Streamlit.
   - Voice output plays clearly.
   - Lip movements match the speech.
   - Browser microphone permission works and transcripts sync back from Beyond Presence.
4. Note: Live account connectivity cannot be verified until you add real API keys to `.env`.

## Run Tests

```powershell
.venv\Scripts\activate
pytest -v
```
