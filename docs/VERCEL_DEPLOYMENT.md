# Deploy Citizen Assistant to Vercel

The React/Vite web application can be deployed on Vercel. The FastAPI backend and PostgreSQL database should be deployed separately because Vercel is not a persistent database host.

## 1. Deploy the backend

Use Render, Railway, Fly.io, or another Python/PostgreSQL hosting provider.

Set these backend environment variables:

- `DATABASE_URL`: PostgreSQL connection string
- `JWT_SECRET`: a long random secret
- `OTP_DEV_ECHO=true` for development/demo only
- `CORS_ORIGINS`: the Vercel frontend URL, for example `https://your-project.vercel.app`
- `EMBEDDING_PROVIDER=hashing`
- `LLM_PROVIDER=extractive`
- `UPLOAD_DIR=/tmp/uploads` only for ephemeral demo storage
- `CHROMA_DIR=/tmp/chroma` only for ephemeral demo storage

Run migrations and seed the backend database:

```sh
alembic upgrade head
python -m app.seed
python -m app.rag.ingest_samples
```

For persistent uploads and RAG data, use external object storage/vector infrastructure instead of local `/tmp` storage.

## 2. Import the repository in Vercel

1. Open Vercel and choose **Add New > Project**.
2. Import `VARUNTEJAG1/Citizen-Assistant-`.
3. Keep the root directory as the repository root so the included root `vercel.json` is used.
4. Add this environment variable:

```text
VITE_API_URL=https://your-backend-host.example.com
```

Do not add a trailing slash.

## 3. Update backend CORS

Set `CORS_ORIGINS` to the Vercel domain:

```text
CORS_ORIGINS=https://your-project.vercel.app
```

For preview deployments, add each required preview origin explicitly or use a comma-separated list.

## 4. Deploy and verify

After the Vercel deployment completes:

- Open the Vercel URL.
- Verify `GET https://your-backend-host.example.com/api/health` returns `{"status":"ok"}`.
- Sign in as `admin@example.gov` if the backend seed command ran.

## Alternative Vercel root-directory setup

If you prefer setting Vercel's **Root Directory** to `frontend`:

- Framework preset: `Vite`
- Build command: `npm run build`
- Output directory: `dist`
- Install command: `npm ci`
- Environment variable: `VITE_API_URL=https://your-backend-host.example.com`

The `frontend/vercel.json` file provides SPA routing for this configuration.

## OTP errors on Vercel

The OTP action requires a separately reachable backend. The Vercel frontend does not contain the FastAPI/PostgreSQL server.

1. In Vercel, open **Project Settings > Environment Variables**.
2. Add `VITE_API_URL` for Production and Preview:

```text
VITE_API_URL=https://your-backend-host.example.com
```

Do not use the Vercel frontend URL and do not add a trailing slash.

3. Redeploy the Vercel project after changing the variable.
4. On the backend, set `CORS_ORIGINS` to the Vercel frontend URL and redeploy/restart it.
5. Confirm `https://your-backend-host.example.com/api/health` returns `{"status":"ok"}`.

The message `Unknown env config "cache-dir"` is an npm build warning and does not cause the OTP failure. It does not disable the application.

For OTP delivery, set `OTP_DEV_ECHO=true` only on a demo backend if you want the generated code returned to the UI. Never use this setting for a real production service.
