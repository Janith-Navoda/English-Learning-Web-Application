# English Learning App: Plan

## Working rules
- One step at a time. Each step is run, tested and committed before the next.
- Change this file first if the plan changes.
- Add a library only when a step needs it.

## Structure
```
english-learning-app/
  PLAN.md
  README.md
  frontend/        React, TypeScript, Vite, Tailwind, TanStack Query
  backend/
    app/           FastAPI, organised by feature
    tests/         Pytest
```

## Phase 1: Word Arrangement

| Step | Work | Done when |
|---|---|---|
| 1 | Tools, Git repo, folders | Versions print, first commit made |
| 2 | Backend skeleton | `/health` responds and has a test |
| 3 | Frontend skeleton | Page shows the backend health status |
| 4 | Database: Supabase Postgres, SQLAlchemy, Alembic | Migration creates the exercise tables |
| 5 | Seed about 10 exercises with accepted answers | Data visible in the database |
| 6 | API: get an exercise, submit an answer | Pytest covers correct, alternative and wrong answers |
| 7 | UI: tap words to arrange, undo, submit, feedback | Works on phone and desktop, Vitest passes |
| 8 | Gemini check for unmatched answers | Returns correct, incorrect, changed meaning or needs review |

Notes:
- The browser never receives the accepted answers.
- Steps 1 to 7 work without AI.
- Explanations are stored with each exercise at first.
- Drag-and-drop can come later.

## Later phases
2. Fill in the Blanks
3. Sentence Correction
4. AI exercise generation, with approval before use
5. Supabase Auth, attempts and progress
6. Settings, polish and deployment