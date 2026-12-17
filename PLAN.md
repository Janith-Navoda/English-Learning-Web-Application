# English Learning App: Plan

## Working rules
- One step at a time. Each step is run, tested and committed before the next.
- Change this file first if the plan changes.
- Add a library only when a step needs it.
- Finish Word Arrangement before starting another exercise.

## Phase 1: Word Arrangement MVP (done)
Setup, FastAPI, React, database, seed data, API, screen and Gemini answer check.

## Phase 2: AI-powered Word Arrangement

| Step | Work | Done when |
|---|---|---|
| 1 | Migration: add tense and word order fields, fill them for seed exercises | Fields are saved in the database |
| 2 | Generator: prompt and structured output | A script saves new exercises by difficulty |
| 3 | Automatic checks: format, length, duplicates, second AI review | Bad exercises are rejected, with tests |
| 4 | Automatic refill and unseen questions | A learner gets new questions without running a script |
| 5 | Grammar feedback | Shows tense, word order, rule and, if wrong, the mistake |
| 6 | Polish: difficulty choice, loading, errors, report button | Works well on phone and desktop |

## Limits (configurable)
| Setting | Value |
|---|---|
| Refill when unseen questions fall below | 5 |
| Questions per batch | 10 |
| Maximum stored per difficulty | 200 |

At the maximum, generation stops and the oldest seen questions are reused.

## Notes
- Questions are generated in batches ahead of time, not while the learner waits.
- No manual review.
- Tense, word order and rule are generated with the question. Only the mistake needs a call at answer time.
- Listed answers are checked by code. AI handles the rest.
- If Gemini is unavailable, saved exercises still work.
- Seen questions are tracked in the browser until accounts exist.

## Later phases
3. Fill in the Blanks
4. Sentence Correction
5. Scenario Practice
6. Supabase Auth, attempts and progress
7. Settings and deployment (with rate limiting)

## Phase 5: Scenario Practice
The learner picks a scenario (phone call, travel, job interview) and works through a conversation made of 10 to 20 mixed exercises.

| Step | Work | Done when |
|---|---|---|
| 1 | Database: scenarios, conversations and ordered turns | Migration applied |
| 2 | Generator: a whole conversation at once, with automatic checks | A saved conversation reads naturally |
| 3 | API: start a conversation, get turns, check answers | Tests pass |
| 4 | Screen: choose a scenario, chat-style exercises, summary at the end | Works on phone and desktop |

Scenario exercises reuse the answer checking and feedback from earlier phases.