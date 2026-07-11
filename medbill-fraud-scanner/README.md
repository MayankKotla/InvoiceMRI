# MedBill Guard

Upload a medical bill or itemized statement (PDF/image) and get an AI-powered breakdown of every charge, a fair-price estimate for each line item, automatic flags for anything that looks anomalous (duplicate charges, price outliers, upcoding, unbundling, quantity mismatches), and a downloadable detailed report.

Built in a 12-hour hackathon by a 3-person team. Full product spec: [`docs/PRD.md`](docs/PRD.md).

**Not medical, legal, or financial advice.** This tool flags items "worth asking about" — it does not assert fraud.

## Architecture

- **Frontend:** Next.js (App Router, TypeScript, Tailwind) — `frontend/`
- **Backend:** FastAPI (Python) — `backend/`
- **AI:** Google Gemini API for line-item parsing, plain-English explanations, and price estimation
- **OCR:** `pdfplumber` (text PDFs) + `pytesseract` (images / scanned PDFs)
- **Report generation:** `reportlab` (server-side PDF)

See [`docs/PRD.md`](docs/PRD.md) Section 7 for the full architecture diagram and Section 9 for the API spec.

## Quick Start

### Backend

```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your GEMINI_API_KEY
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local   # NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
npm run dev
```

Then open http://localhost:3000, upload a sample bill (PDF or image), and view the flagged results + downloadable report.

## Environment Variables

| Variable | Where | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | `backend/.env` | Google Gemini API key for AI parsing/analysis |
| `NEXT_PUBLIC_API_BASE_URL` | `frontend/.env.local` | URL of the FastAPI backend |

## Repo Structure

```
medbill-fraud-scanner/
├── docs/
│   └── PRD.md              # full product spec, architecture, API contract, timeline
├── backend/                # FastAPI app: OCR, Gemini analysis, anomaly rules, report gen
│   └── app/
│       ├── routers/        # /api/upload, /api/analyze, /api/report
│       ├── services/       # ocr_service, gemini_service, pricing_reference, report_service
│       ├── models/         # Pydantic schemas
│       └── data/           # reference_prices.json (mock fair-price benchmarks)
├── frontend/                # Next.js app: upload UI, results/report UI
│   └── app/
│       ├── page.tsx         # upload page
│       └── results/[id]/    # results + AI helper + flagged table
└── .github/                 # CI workflow + PR template
```

## Team Workflow

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for branching strategy, PR process, and the 3-person task split for the 12-hour build.
