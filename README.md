# Agentic AI Citizen Assistant

English and Telugu government-services assistant: web chat with voice, WhatsApp and IVR (sandbox), RAG with citations,
guided applications with a confirmation step, appointments, test-mode payments, tracking, admin portal, audit log.

## Run it on your computer (needs Python 3.12, Node 20+, PostgreSQL 16)

1. Create the database (Linux/macOS; on Windows use pgAdmin with the same names):
   psql -U postgres -c "CREATE USER citizen WITH PASSWORD 'citizen' SUPERUSER;"
   psql -U postgres -c "CREATE DATABASE citizen_assistant OWNER citizen;"
   psql -U postgres -c "CREATE DATABASE citizen_assistant_test OWNER citizen;"

2. Backend:
   cd backend
   python -m venv .venv && source .venv/bin/activate        (Windows: .venv\Scripts\activate)
   pip install -r requirements.txt
   cp .env.example .env                                     (then set JWT_SECRET to any long random text)
   alembic upgrade head
   python -m app.seed
   python -m app.rag.ingest_samples
   uvicorn app.main:app --reload --port 8000
   API docs: http://localhost:8000/docs

3. Frontend (new terminal):
   cd frontend
   npm install
   npm run dev
   Open http://localhost:5173

4. Sign in. The 6-digit code is shown on the sign-in screen (OTP_DEV_ECHO=true, development only).
   Citizen: choose "Create account". Admin: sign in as admin@example.gov (created by the seed step).

## Tests
   cd backend && pytest                      (103 tests, needs the citizen_assistant_test database)
   cd frontend && npm test && npm run build  (21 render tests, production build)
   cd frontend && API_URL=http://localhost:8000 npm run check:api   (needs the backend running)

## Docker
   export JWT_SECRET=some-long-random-text
   docker compose up --build        then open http://localhost:8080

## Render
   Push to GitHub, create a Blueprint from render.yaml, then set CORS_ORIGINS (web URL) and VITE_API_URL (API URL).

## Vercel
   Deploy the FastAPI/PostgreSQL backend separately on Render or another PostgreSQL-capable host.
   In Vercel, import this repository, set `VITE_API_URL` to the public backend URL, and set the backend
   `CORS_ORIGINS` value to the Vercel domain. A root `vercel.json` and `frontend/vercel.json` are included.
   Full steps: `docs/VERCEL_DEPLOYMENT.md`.

## Optional settings (backend/.env)
   GEMINI_API_KEY + EMBEDDING_PROVIDER=gemini + LLM_PROVIDER=gemini   Gemini answers and embeddings (re-run ingest_samples after switching)
   ASR_PROVIDER=gemini|whisper, TTS_PROVIDER=gtts                      server speech (otherwise the web app types and uses browser speech)
   WEBHOOK_SECRET                                                      enables /api/webhooks/whatsapp and /api/webhooks/ivr (HMAC-SHA256 in X-Signature)

## Honest limits
   Simulated (labelled SANDBOX_SIMULATED in the app): OTP delivery, government portal, appointment calendar, payment gateway,
   WhatsApp and IVR/SMS delivery. Sample services and documents are invented test data, not official rules.
   Not tested against live services: Gemini, Whisper, gTTS. The UI was build- and render-tested, not clicked through in a browser.
   There is no real SMS or email provider, so real sign-in codes cannot be delivered yet.
