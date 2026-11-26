# LedgerMind-V2 REST API Specification

Backend Service Port: `:8098` • Prefix: `/api`

---

## 1. Document Ingestion & STP Endpoints

### `POST /api/invoices/process`
Ingests an invoice payload, runs OCR parsing, evaluates STP confidence, and auto-posts to the General Ledger if criteria are met.

**Request Payload:**
```json
{
  "vendor_id": "VEND-AWS-001",
  "invoice_number": "AWS-INV-2026-001",
  "invoice_date": "2026-11-26",
  "subtotal": 10000.0,
  "tax_rate": 0.18,
  "tax_amount": 1800.0,
  "total_amount": 11800.0,
  "vendor_gstin": "27AABCA1234F1Z5",
  "raw_text": "Optional raw OCR text stream"
}
```

**Response (200 OK):**
```json
{
  "invoice": {
    "invoice_id": "INV-A1B2C3D4E5",
    "invoice_number": "AWS-INV-2026-001",
    "stp_status": "AUTO_POSTED",
    "total_amount": 11800.0
  },
  "stp_evaluation": {
    "is_stp_qualified": true,
    "stp_status": "AUTO_POSTED",
    "overall_confidence": 0.95,
    "flags": []
  },
  "journal_entry": {
    "entry_id": "JE-9876543210",
    "is_balanced": true,
    "total_debit": 11800.0,
    "total_credit": 11800.0
  }
}
```

### `GET /api/invoices`
Lists registered invoices, optionally filtered by `stp_status` (`AUTO_POSTED`, `EXCEPTION_QUEUE`, `MANUALLY_APPROVED`, `REJECTED`).

---

## 2. General Ledger & Journal Endpoints

### `GET /api/journal/entries`
Retrieves recent double-entry journal entries with nested debit and credit line legs.

### `GET /api/journal/trial-balance`
Calculates systemic Trial Balance and verifies zero-delta equilibrium.

**Response:**
```json
{
  "total_debits": 142500.0,
  "total_credits": 142500.0,
  "delta": 0.0,
  "is_balanced": true,
  "accounts": [...]
}
```

### `POST /api/journal/entries`
Posts manual adjusting journal entries with strict balance enforcement.

---

## 3. Three-Way Reconciliation Endpoints

### `POST /api/reconciliation/match`
Executes 3-way match across PO, Invoice, and Bank Transaction.

**Request:**
```json
{
  "invoice_id": "INV-A1B2C3D4E5",
  "invoice_amount": 11800.0,
  "po_number": "PO-2026-AWS",
  "po_amount": 11800.0,
  "bank_txn_id": "TXN-BANK-01",
  "bank_amount": 11800.0
}
```

---

## 4. Admin & Health Endpoints

- `GET /api/admin/health` — Service liveness/readiness probe.
- `GET /api/admin/stats` — Invoice metrics, STP rates, GL volumes, and LLM token spend.
- `GET /api/admin/audit-logs` — Immutable audit trail.
