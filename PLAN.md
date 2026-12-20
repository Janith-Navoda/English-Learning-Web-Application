# English Learning App: Plan

## Working rules
- One step at a time. Each step is run, tested and committed before the next.
- Change this file first if the plan changes.
- Add a library only when a step needs it.
- Finish one feature before starting the next.

## Done
- **Phase 1: Word Arrangement MVP.** Setup, FastAPI, React, database, seed data, API, screen, Gemini answer check.
- **Phase 2: AI-powered Word Arrangement.** Generator, automatic checks with AI review, unseen questions and refill, grammar feedback, difficulty choice, report button.

## Phase 3: Scenario Practice (next)
The learner picks a scenario (phone call, travel, job interview) and works through a conversation of 10 to 20 turns. Each turn shows what the other person says, and the learner builds their reply.

Version 1 uses Word Arrangement for every turn. Other exercise types plug in later.

| Step | Work | Done when |
|---|---|---|
| 1 | Database: scenarios, conversations and ordered turns. Each turn links to a normal exercise. | Migration applied, 3 scenarios added |
| 2 | Generator: a whole conversation at once, with automatic checks and AI review | A saved conversation reads naturally |
| 3 | API: list scenarios, start a conversation, get its turns | Tests pass |
| 4 | Refill: generate new conversations when unseen ones run low | New conversations appear without a script |
| 5 | Screen: scenario list, chat-style conversation, summary at the end | Works on phone and desktop |
| 6 | Polish: loading, errors, report a conversation | Reviewed end to end |

Limits (configurable):

| Setting | Value |
|---|---|
| Turns per conversation | 10 to 20 |
| Refill when a learner's unseen conversations for a scenario fall below | 2 |
| Conversations per batch | 3 |
| Maximum stored per scenario | 20 |

Notes:
- Conversations are generated ahead of time, not while the learner waits.
- Answer checking and grammar feedback reuse the Word Arrangement code.
- Seen conversations are tracked in the browser until accounts exist.

## Later phases
4. Fill in the Blanks (then added to scenarios)
5. Sentence Correction (then added to scenarios)
6. Supabase Auth, attempts and progress
7. Settings and deployment (with rate limiting)