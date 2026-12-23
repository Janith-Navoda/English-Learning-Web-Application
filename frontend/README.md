# English Learning Web Application

A simple web app for practising English grammar. See [PLAN.md](PLAN.md).

## Backend (`backend`)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # then fill in your values
alembic upgrade head
python -m app.seed
fastapi dev app/main.py
python -m pytest
```

Generate more questions: `python -m app.generator easy 10`

## Frontend (`frontend`)

```powershell
npm install
npm run dev
npx vitest run
```

Open http://localhost:5173 with the backend running.