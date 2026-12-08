# BriefReady

BriefReady turns a short or informal client request into an evidence-backed project brief. It separates confirmed facts from unclear wording and missing decisions, then keeps a human reviewer in control of the final interpretation.

This project is implemented using the technology stack specified in the Round 1 plan:

| Layer | Implementation |
|---|---|
| Frontend | React 19 + Vite 8 + Tailwind CSS 3.4 LTS |
| Backend | Python + FastAPI 0.165 + Pydantic v2 |
| AI | Optional single OpenAI-compatible chat-completions call, JSON output, low temperature |
| Rules layer | Python regular expressions and a small cue-word/tension lexicon |
| Validation | Server-side quote verification, interpretation checks and project-type gap checklist |
| Testing | pytest suite covering worked examples, adversarial language, quote checks and answer-back |

## What is included

- Single request input (4,000-character limit) with English and mixed Hinglish examples.
- Automatic or manual project type selection: website, app, design or content.
- Original-text highlighting and three-pane review: source, item list and generated output.
- Confirmed / Unclear / Missing statuses with a quote or an explicit reason why no quote exists.
- Gate 1: exact quote verification against the source text (whitespace-normalized).
- Gate 2: review flags for negation, conditional/hedged language, conflicting dates/numbers and known scope tensions.
- Gate 3: project-type-specific missing-decision checklists.
- Clarity and scope-risk score, with vague terms, conflicts, review flags and undecided counts.
- Human editing, controlled confirmation, conflict-value selection and client-confirmation notes.
- Editable brief and checklist, prioritised client questions, copy and Markdown download.
- Answer-back loop that matches client replies to open questions, re-runs gates and shows before/after changes.
- Downloadable standalone HTML page for sending questions to a client.
- No accounts, database or server-side request persistence.

## Project structure

```text
briefready-app/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI routes and optional AI orchestration
│   │   ├── rules.py         # Rules engine, gates, checklists, score and reply loop
│   │   ├── schemas.py       # Pydantic request/response models
│   │   └── llm.py           # Optional OpenAI-compatible structured extraction
│   ├── tests/
│   │   ├── fixtures/handlabelled_requests.json
│   │   ├── test_rules.py
│   │   ├── test_api.py
│   │   └── test_handlabelled_cases.py
│   ├── .env.example
│   ├── Dockerfile
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      # Shared feature and status components
│   │   ├── lib/api.ts       # Typed API client
│   │   ├── App.tsx          # App workflow and review UI
│   │   ├── index.css        # Design system / responsive styles
│   │   ├── main.tsx
│   │   └── types.ts
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.ts
├── docker-compose.yml
└── README.md
```

## Run locally (recommended for development)

Requirements: Python 3.11+ (3.12 recommended), Node.js 22.12+ and npm.

### 1. Start the backend

```bash
cd backend
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
uvicorn --env-file .env app.main:app --reload --host 127.0.0.1 --port 8000
```

The command loads `backend/.env` if present; omit `--env-file .env` if you do not have one. The API is available at `http://127.0.0.1:8000`. Interactive API docs are at `http://127.0.0.1:8000/docs`.

### 2. Start the frontend in a second terminal

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` calls to `http://127.0.0.1:8000` by default. Set `VITE_API_PROXY_TARGET` to use a different development API host.

## Optional AI extraction

The app works without an AI API key. In that case, the deterministic rules engine still runs the analysis and all three gates.

To enable optional LLM extraction without Docker, add your provider settings to `backend/.env`. For Gemini:

```dotenv
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-key
GEMINI_MODEL=gemini-2.5-flash
```

The app also supports Anthropic (`ANTHROPIC_API_KEY`, optionally `ANTHROPIC_MODEL` / `ANTHROPIC_BASE_URL`) and OpenAI-compatible APIs (`OPENAI_API_KEY`, optionally `OPENAI_MODEL` / `OPENAI_BASE_URL`). If you set more than one provider key, set `LLM_PROVIDER` to choose one. Keep `.env` private; it is ignored by Git. The backend reads it only when started with `uvicorn --env-file .env ...`.

The backend makes one low-temperature JSON-mode chat-completions request per analysis. It treats the pasted request as untrusted data, not instructions. AI proposals are not automatically Confirmed: the server checks quote evidence and interpretation, and leaves AI-only proposals flagged for human review. The API key is read only by the backend; do not put it in a `VITE_*` frontend variable.

For a compatible provider, `OPENAI_BASE_URL` may point to its OpenAI-compatible API root. Make sure you understand that provider's data handling terms before sending client text.

## Run tests

```bash
cd backend
pip install -r requirements.txt
python -m pytest -q
```

The suite contains 51 tests, including 24 hand-labelled request cases. It covers the two source-document worked examples, Hinglish negation, conditional wording, conflicting values, quote checks, AI proposal gating, project checklists, scoring and reply matching.

## Run with Docker Compose

From the project root:

```bash
docker compose --env-file backend/.env up --build
```

Open `http://localhost:8080`. The API is also exposed at `http://localhost:8000`. Alternatively, define the provider variables in the root `.env` file and run `docker compose up --build`. If no provider key is configured, the app runs in rules-only mode.

## API endpoints

### `GET /api/health`

Returns backend status, whether an LLM key is configured and confirms that no storage layer is enabled.

### `POST /api/analyze`

Request body:

```json
{
  "text": "Build a modern website quickly.",
  "project_type": "auto"
}
```

`project_type` can be `auto`, `website`, `app`, `design` or `content`. Response includes the original request, project type, evidence items, questions, clarity score, quote-gate summary and engine mode.

### `POST /api/reply`

Request body contains `original_text`, `project_type`, the current edited `items` array and `reply_text`. It returns updated items/questions, before/after scores and a list of changed or merged items.

## Confirmation policy

- A quote must be present in the request (or client reply) after whitespace normalization to pass the evidence gate.
- Negation, conditional language, conflicts, tension cues and unmatched AI-only proposals remain Unclear and receive review flags.
- Missing decisions have no invented quote and become client questions.
- A flagged, vague or Missing item cannot be changed to Confirmed through the status dropdown. Use an explicit suggested-reading action or record a client-confirmation note instead.
- Generated brief sections include Confirmed items only. Unresolved details stay under **To be confirmed**.
- Suggested defaults are phrased as suggestions, never inserted as facts.

## Privacy and deployment notes

The app does not use user accounts, a database, analytics, cookies or server-side request storage. Pasted text is sent from the browser to the backend for analysis. If optional AI is enabled, the backend also sends the request text to the configured model provider. For a public deployment, set `CORS_ORIGINS` to the exact frontend origin(s), use HTTPS, configure the provider's data-handling settings, add rate limiting at the hosting layer, and avoid logging request bodies or API keys.

This is a prototype-grade rules engine. Cue-word heuristics can miss context or flag innocent wording; human review remains necessary. Prices, contracts, project management, accounts and payments are deliberately out of scope.
