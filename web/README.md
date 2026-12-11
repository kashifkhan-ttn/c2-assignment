# Northstar Knowledge Desk

Next.js and Tailwind UI for the Secure Knowledge Assistant.

## Run locally

1. Start the Python API from the repository root:

   ```bash
   ./.venv/bin/uvicorn app.api:app --reload --port 8000
   ```

2. In another terminal, start the UI:

   ```bash
   cd web
   cp .env.example .env.local
   npm run dev
   ```

3. Open `http://localhost:3000` and connect with a key created by
   `./.venv/bin/python -m scripts.api_keys create <hr|finance|general> "<name>"`.

The key is held in browser memory only and forwarded by the Next.js route handler
to the Python API as `X-API-Key`. It is not stored in local storage or sent to a
third-party service. The user's team and document permissions are determined
only by the API key on the server.

Set `KNOWLEDGE_API_URL` in `.env.local` if the Python API is not at
`http://127.0.0.1:8000`.
