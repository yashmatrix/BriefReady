# Deployment checklist

1. Deploy `backend/` as a Python web service with `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
2. Set backend environment variables: `CORS_ORIGINS`, and optionally `LLM_PROVIDER` plus the selected provider's key and settings (`GEMINI_API_KEY` / `GEMINI_MODEL`, `ANTHROPIC_API_KEY` / `ANTHROPIC_MODEL`, or `OPENAI_API_KEY` / `OPENAI_MODEL` / `OPENAI_BASE_URL`).
3. Deploy `frontend/` as a static build using `npm install && npm run build`.
4. Set `VITE_API_BASE_URL` at frontend build time to the public backend origin (include no trailing slash).
5. Add the deployed frontend origin to `CORS_ORIGINS` on the backend.
6. Enable HTTPS and platform-level rate limiting. Do not expose the model API key in frontend variables.
7. Verify `GET /api/health`, then test both worked examples from the project plan.

For a same-origin container deployment, use `docker compose --env-file backend/.env up --build` to load backend secrets into Compose; the included Nginx config proxies `/api` requests to the backend service. Do not commit `.env` files or expose model keys to the frontend.
