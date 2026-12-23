# TenseLab

An AI-powered web app for practising English grammar. Learners work through three kinds of exercises, get instant grammar feedback, and can practise in short scripted conversations.

**Live demo:** https://tenselab.pages.dev/ (the free backend sleeps when idle, so the first load can take up to a minute)


## Features

- **Word Arrangement:** tap shuffled words into a correct sentence. Several correct orders are accepted.
- **Fill in the Blanks:** choose the missing word from options, or type it.
- **Scenario Practice:** pick a scenario (phone call, travel, job interview) and answer a 10 to 20 turn conversation that mixes both exercise types.
- **Grammar feedback:** every answer shows the tense or grammar point, the word-order pattern, a short rule and, when wrong, what the mistake was.
- **Three difficulty levels** and a "Report a problem" button on questions and conversations.
- **Responsive, minimal UI** with light and dark themes that follow the device.

## How it works

### Answer checking
Accuracy comes first, so the AI is used only when code cannot decide:

1. Normalise the answer (case, punctuation, spacing).
2. Compare it with the stored correct answers and accepted alternatives.
3. If it doesn't match and could still be valid (for example a different word order or a typed word that isn't listed), ask Gemini for a structured JSON verdict, validated with Pydantic: `correct`, `incorrect`, `changed_meaning` (grammatical but a different meaning) or `needs_review` when the model isn't sure.
4. Evaluation always happens on the server. The browser never receives the accepted answers.

### Question generation
Exercises and conversations are generated ahead of time in batches, not while a learner waits:

1. Gemini generates a batch with a strict JSON schema.
2. Code checks the structure (length, option count, one correct option, consistent words).
3. A second AI call reviews grammar, labels and, for fill in the blanks, that no wrong option also fits.
4. Only approved items are saved. Duplicates are skipped.
5. When a learner's unseen items run low, a background refill generates more, within configurable limits and cooldowns.
6. An item reported three times is hidden automatically.

### Reliability and protection
- API keys stay on the server; CORS only allows the configured site.
- Per-visitor rate limits, plus a global cap on live AI calls. If the cap is reached or Gemini is unavailable, checking falls back to "needs review" and the app keeps working.
- Batch jobs retry busy-server errors and can switch to a backup model.

## Tech stack

| Area | Technology |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, TanStack Query |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| Database | PostgreSQL on Supabase |
| AI | Google Gemini (structured JSON output) |
| Testing | Pytest, Vitest, Testing Library |
| Hosting | Cloudflare Pages (frontend), Render (backend), Supabase (database), all on free tiers |

The backend is a modular monolith: exercise serving and checking, scenarios, generation, automatic checks, AI access, rate limiting and models are separate modules. AI calls go through one helper and an evaluator interface, so another provider could be added without rewriting the app.

## Project structure

```
backend/
  app/            FastAPI app: routers, models, schemas, generators, checks, AI, limits
  data/           Hand-written seed exercises and scenarios (JSON)
  migrations/     Alembic migrations
  tests/          Pytest tests
frontend/
  src/            React app: activities, scenario chat, shared UI, API client
PLAN.md           Development plan and phase history
```

## Run it locally

Requirements: Python 3.12+, Node.js 22+, a Supabase (PostgreSQL) database and a Gemini API key.

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env              # macOS/Linux: cp .env.example .env
# fill in DATABASE_URL and GEMINI_API_KEY in .env
alembic upgrade head
python -m app.seed
fastapi dev app/main.py
```

Main settings (all in `backend/app/config.py` and overridable through `.env`):

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string (`postgresql+psycopg://...`) |
| `GEMINI_API_KEY` | Gemini API key |
| `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL` | Model names (the fallback is optional) |
| `CORS_ORIGINS` | Comma-separated list of allowed site addresses |
| `CLIENT_REQUESTS_PER_MINUTE`, `CLIENT_CHECKS_PER_MINUTE` | Per-visitor rate limits |
| `GLOBAL_AI_CALLS_PER_MINUTE`, `GLOBAL_AI_CALLS_PER_DAY` | Caps on live AI calls |

Refill, report and conversation limits are in the same file.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. In development, `/api` is proxied to the backend on port 8000. For a deployed build, set `VITE_API_URL` to the backend address (see `frontend/.env.example`).

### Tests

```powershell
cd backend ; python -m pytest
cd ../frontend ; npx vitest run ; npm run build
```

### Generating content

```powershell
cd backend
python -m app.generator easy 10                          # word arrangement
python -m app.generator medium 10 --activity fill-blank  # fill in the blanks
python -m app.scenario_generator travel easy 2           # conversations
```

Scenarios: `phone-call`, `travel`, `job-interview`. Levels: `easy`, `medium`, `hard`.

## Deployment

- Frontend: Cloudflare Pages. Root directory `frontend`, build command `npm run build`, output `dist`, build variable `VITE_API_URL` set to the backend address.
- Backend: Render web service. Root directory `backend`, build command `pip install -r requirements.txt`, start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, environment variables as above plus `PYTHON_VERSION`.
- Database: Supabase. Run `alembic upgrade head` from your machine against the database.

Pushing to `main` redeploys the frontend and backend. Free tiers have limits: the backend sleeps after 15 minutes without traffic, and Supabase pauses free projects after about a week of inactivity.

## Privacy

Answers are not stored, and progress is kept only in the learner's browser (which questions were seen). Answers that need AI judgement are sent to Google's Gemini API. On the free tier, Google may use API content to improve its products, so don't enter personal information.

## Roadmap

- Sentence Correction as a third activity (and as a conversation turn type)
- Accounts with Supabase Auth, saved attempts and a progress page
- Settings page

See [PLAN.md](PLAN.md) for the full phase history.