# LedgerMind-V2 Automated Test Suite Documentation

## Overview
LedgerMind-V2 includes a full battery of **52 Pytest automated unit & integration tests** and **4 Hard Release Evals Gates** enforcing 100% mathematical and statutory compliance.

---

## Test Execution Commands

### 1. Run Complete Pytest Test Suite
```powershell
Set-Location "C:\Vijay-Projects\LedgerMind - V2\backend"; python -m pytest tests/ -v
```

### 2. Run Hard Release Evals Suite
```powershell
Set-Location "C:\Vijay-Projects\LedgerMind - V2"; python -m evals.run_evals
```

---

## Test Coverage Breakdown (52 Passing Tests)

| Test Module | Test Count | Scope |
|---|---|---|
| `test_tax_validator.py` | 10 | Valid Indian GSTINs, malformed rejection, state codes, PAN regex, arithmetic validation with tolerance, error detection |
| `test_stp_engine.py` | 6 | High-confidence auto-posting, low-confidence rejection, critical field confidence, invalid GSTIN interception, arithmetic mismatch, unknown vendor |
| `test_double_entry_accounting.py` | 6 | Balanced 3-line entry posting, zero imbalance enforcement, invalid account code rejection, negative amounts, systemic trial balance |
| `test_reconciliation.py` | 4 | Perfect 3-way match, amount mismatch detection, PO missing, bank disbursement missing |
| `test_invoices_repository.py` | 4 | Invoice creation with line items, STP filtering, manual status transition, raw document registration |
| `test_ocr_parser.py` | 2 | Key entity regex extraction from OCR stream, unstructured degraded fallback |
| `test_api_endpoints.py` | 20 | Health, stats, audit logs, vendor list/create, validate GSTIN endpoint, process invoice, exception action, chart of accounts, trial balance, manual journal entry, 3-way match |
| **Total Tests** | **52** | **100% Passing (0 failures, 0 errors)** |

---

## Hard Release Evals Gates
1. **Gate 1: Double-Entry Zero Imbalance**: 100.0% ($\Delta = 0.0000$ across 50 postings).
2. **Gate 2: Statutory GSTIN & Tax Math**: 100.0% (12 format checks, 5 arithmetic checks).
3. **Gate 3: Straight-Through Processing Routing**: 100.0% (5 boundary scenarios).
4. **Gate 4: Three-Way Bank Reconciliation**: 100.0% (4 determinism scenarios).
