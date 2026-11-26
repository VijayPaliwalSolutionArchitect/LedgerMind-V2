# LedgerMind-V2 5-Day Enterprise Onboarding Runbook

## Day 1 — Infrastructure & Secret Provisioning
- Deploy Docker container or Coolify instance mapping ports `:8098` (backend) and `:5180` (frontend).
- Set environment variables (`DATABASE_PATH`, `ENVIRONMENT=production`, `STP_CONFIDENCE_THRESHOLD=0.90`).
- Verify SQLite WAL mode initializes and seeds default Chart of Accounts and baseline vendors.
- Confirm health check at `GET /api/admin/health` returns `200 healthy`.

## Day 2 — Vendor Master & Chart of Accounts Integration
- Ingest corporate vendor master list via `POST /api/vendors` with verified GSTIN and PAN numbers.
- Map custom enterprise GL expense codes (e.g. AWS 5010, OpenAI 5020, Hardware 5040).
- Confirm vendor default accounts align with ERP accounting policies.

## Day 3 — Ingestion Pipeline & OCR Tuning
- Connect document drop directory, email webhook, or S3 bucket to `POST /api/invoices/process`.
- Ingest batch of historical sample invoices to evaluate OCR field extraction accuracy.
- Adjust `stp_confidence_threshold` and `stp_min_field_confidence` based on document quality.

## Day 4 — Three-Way Reconciliation Setup
- Connect daily banking statement CSV or automated bank feed to `POST /api/reconciliation/bank-transactions`.
- Connect Purchase Order ERP stream to matching engine.
- Verify `PERFECT_3WAY` match assertions and test amount discrepancy flags.

## Day 5 — CPA Staff Training & Exception Workflow
- Train accounting team on the Exception Queue interface (`:5180/exceptions`).
- Demonstrate manual one-click approval with automatic General Ledger journal generation.
- Review systemic Trial Balance equilibrium dashboard (`:5180/ledger`).
- Sign off production readiness certification.
