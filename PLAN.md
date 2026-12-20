# English Learning App: Plan

## Working rules
- One step at a time. Each step is run, tested and committed before the next.
- Change this file first if the plan changes.
- Add a library only when a step needs it.
- Finish one feature before starting the next.

## Done
- **Phase 1: Word Arrangement MVP.** Setup, FastAPI, React, database, seed data, API, screen, Gemini answer check.
- **Phase 2: AI-powered Word Arrangement.** Generator, automatic checks with AI review, unseen questions and refill, grammar feedback, difficulty choice, report button.

## Phase 3: Fill in the Blanks (next)
One blank per sentence. Two modes: choose from options, or type the missing word.

| Step | Work | Done when |
|---|---|---|
| 1 | Database: add the sentence with a blank and the options. Seed 10 hand-written questions. | Migration applied, data visible |
| 2 | API: serve a question and check the answer. Share the serving code with Word Arrangement. | Tests pass for both activities |
| 3 | Screen: choose or type, feedback, simple switch between activities | Works on phone and desktop, Vitest passes |
| 4 | Generator with automatic checks and AI review, including a check that exactly one option is correct | Bad questions are rejected, with tests |
| 5 | Unseen questions, refill, grammar feedback and report button | Same behaviour as Word Arrangement |
| 6 | Polish and review | Reviewed end to end |

Notes:
- Listed answers are checked by code. If a typed word isn't listed, AI decides whether it fits the sentence.
- Navigation stays simple: a switch between activities, no routing library.

## Phase 4: Scenario Practice
The learner picks a scenario (phone call, travel, job interview) and works through a conversation of 10 to 20 turns. Each turn shows what the other person says, and the learner answers with a Word Arrangement or Fill in the Blanks exercise.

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

## Later phases
5. Sentence Correction
6. Supabase Auth, attempts and progress
7. Settings and deployment (with rate limiting)