# English Learning App: Plan

## Working rules
- One step at a time. Each step is run, tested and committed before the next.
- Change this file first if the plan changes.
- Add a library only when a step needs it.
- Finish one feature before starting the next.

## Done
- **Phase 1: Word Arrangement MVP.**
- **Phase 2: AI-powered Word Arrangement.** Generator, checks with AI review, unseen questions and refill, grammar feedback, difficulty choice, report button.
- **Phase 3: Fill in the Blanks.** Same pattern, with multiple-choice and typed modes.
- **Phase 4: Scenario Practice.** AI-written conversations mixing both exercise types, refill, chat screen, reporting.

## Phase 5: Deployment (next)
Frontend on Cloudflare Pages, backend on Render, database stays on Supabase. All free tiers.

| Step | Work | Done when |
|---|---|---|
| 1 | Production configuration: CORS from environment, API address from environment, pinned requirements, "server is waking up" message | Tests pass, app still works locally |
| 2 | Rate limiting: per-client limits and a cap on AI calls | Tests pass, limits return a clear message |
| 3 | Deploy the backend to Render | The live `/health` responds and a question loads |
| 4 | Deploy the frontend to Cloudflare Pages and connect it | The live site works end to end |
| 5 | Check on a phone, review security, write the deployment notes | Checklist done |

Notes:
- Render's free backend sleeps after 15 minutes without traffic and takes about a minute to wake, so the first visitor waits.
- Local development and the live site share one Supabase database. Questions generated in either place appear in both.
- Supabase free projects pause after a week of inactivity.
- Keys and passwords live only in each host's environment settings, never in Git.

## Later phases
6. Sentence Correction (then added to scenarios)
7. Supabase Auth, attempts and progress
8. Settings