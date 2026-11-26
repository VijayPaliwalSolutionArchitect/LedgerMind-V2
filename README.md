# LedgerMind-V2: Autonomous Back-Office Document Automation

[![CI Pipeline](https://github.com/VijayPaliwalSolutionArchitect/LedgerMind-V2/actions/workflows/ci.yml/badge.svg)](https://github.com/VijayPaliwalSolutionArchitect/LedgerMind-V2/actions/workflows/ci.yml)
[![Tests Passing](https://img.shields.io/badge/tests-52%20passed-brightgreen.svg)]()
[![Evals Gate](https://img.shields.io/badge/evals%20gate-100%25%20passed-success.svg)]()
[![License](https://img.shields.io/badge/license-Enterprise-blue.svg)]()

> **Part of the SHIVAM ITCS 10 AI Hero Fleet (Project 10)**  
> Autonomous Back-Office Document Automation with Layout-Aware OCR, Straight-Through Processing (STP), Indian GSTIN statutory validation, strict Double-Entry General Ledger equilibrium, and 3-Way Bank Reconciliation.

---

## System Specs
- **Backend Service**: FastAPI (`:8098`)
- **Frontend Workstation**: React 18 + Vite (`:5180`)
- **Database**: SQLite WAL Mode with zero floating-point rounding tolerance
- **Test Suite**: 52 Automated Pytest Tests (100% Pass)
- **Evals Gates**: 4 Hard Financial Gates (100% Pass)

---

## Key Capabilities
1. **Layout-Aware Document Parsing**: Extracts supplier details, statutory GSTIN/PAN, line items, and tax totals with per-field confidence ratings.
2. **Straight-Through Processing (STP)**: Invoices with $\ge 90\%$ confidence and mathematically verified tax auto-post to the General Ledger without human delay.
3. **Double-Entry General Ledger**: Enforces $\sum \text{Debits} \equiv \sum \text{Credits}$ with strict zero delta tolerance.
4. **Three-Way Reconciliation**: Reconciles Purchase Orders, Vendor Invoices, and Bank Disbursements within $\$0.01$ tolerance.
5. **Statutory Tax Compliance**: Built-in statutory validation for Indian GSTIN syntax and Input Tax Credit (ITC) eligibility.

---

## Quickstart

### 1. Backend Service
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8098 --reload
```

### 2. Frontend Workstation
```bash
cd frontend
npm install
npm run dev
```

### 3. Run Tests & Evals
```bash
cd backend
python -m pytest tests/ -v

cd ..
python -m evals.run_evals
```
