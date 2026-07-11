# Contributing / Team Workflow

Fast rules for a 3-person, 12-hour build. Optimize for shipping a working demo, not process.

## Branching

- `main` is always demo-able. Never push broken code directly to `main`.
- Branch naming: `feat/<short-name>`, `fix/<short-name>` (e.g. `feat/upload-page`, `fix/ocr-multipage`).
- Open a PR into `main` even for small changes — a 1-line self-approve is fine, the point is a visible diff and a CI check, not review latency.
- Merge early and often (every 1–2 hours) to avoid a giant merge conflict at hour 10.

## Task Split (see `docs/PRD.md` Section 11 for the hour-by-hour plan)

| Engineer | Owns |
|---|---|
| **A — Frontend** | Upload page, results page, AI helper panel, flagged table UI, report download button |
| **B — Backend/OCR** | `/api/upload`, OCR pipeline (PDF + image), in-memory document store, `/api/report` PDF streaming |
| **C — AI/Anomaly** | Reference pricing dataset, Gemini prompt design, anomaly rules, `/api/analyze` |

Agree on the request/response shapes in `docs/PRD.md` Section 9 *before* building — that's what lets all three of you work in parallel without blocking each other. Frontend can build against mock JSON matching those shapes until the real backend endpoints are ready.

## Commits

Keep messages short and descriptive: `feat: add upload dropzone`, `fix: handle low-confidence OCR text`. No strict convention beyond that given the time budget.

## Environment / Secrets

- Never commit `.env` files or real API keys. Use `.env.example` as the template.
- Never commit real/sample patient bills with real PII — use synthetic/redacted sample bills only (put them in `backend/samples/` if needed, gitignored if they contain anything sensitive).

## Definition of Done (per feature, given the time crunch)

1. It runs locally without crashing.
2. It handles the "happy path" sample bill correctly.
3. It fails gracefully (no blank crash screen) on a bad input.
4. PRD section it maps to is noted in the PR description.
