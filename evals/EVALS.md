# LedgerMind-V2 Hard Release Evals Documentation

## Overview
LedgerMind-V2 enforces strict mathematical and statutory guardrails before releasing financial document automation to production. The evals suite verifies accounting equilibrium, statutory tax syntax, Straight-Through Processing confidence routing, and 3-way reconciliation determinism.

---

## The 4 Non-Negotiable Financial Gates

| Gate | Target Metric | Minimum Threshold | Verified Score | Status |
|---|---|---|---|---|
| **Gate 1: Double-Entry Zero Imbalance** | Systemic Debit/Credit Equilibrium ($\Delta = 0.000$) | 100.0% | **100.0%** | 🟢 PASSED |
| **Gate 2: GSTIN & Tax Arithmetic** | Statutory syntax regex & math validation | $\ge 98.0\%$ | **100.0%** | 🟢 PASSED |
| **Gate 3: Straight-Through Processing (STP)** | Confidence gating ($\ge 0.90$ threshold) | 100.0% | **100.0%** | 🟢 PASSED |
| **Gate 4: Three-Way Bank Reconciliation** | PO vs Invoice vs Bank statement match | 100.0% | **100.0%** | 🟢 PASSED |

---

## Detailed Test Scenarios

### Gate 1: Double-Entry Zero Imbalance
- Evaluates 30 valid multi-line journal entries (debits = credits).
- Injects 20 deliberately imbalanced entries (e.g., $1000 debit vs $900 credit); every single one is intercepted with `DoubleEntryImbalanceError`.
- Runs systemic `get_trial_balance()` to assert systemic delta equals strictly $0.0000$.

### Gate 2: Statutory Indian GSTIN & Tax Math Precision
- Tests 12 statutory Indian GSTIN format variations (valid state codes 01–37, PAN embedding, 15 characters, checksum digit).
- Validates arithmetic parity: $\text{Subtotal} \times \text{Rate} == \text{Tax}$ and $\text{Subtotal} + \text{Tax} == \text{Total}$ within $\$0.05$ rounding tolerance.

### Gate 3: Straight-Through Processing (STP) Routing
- High confidence clean invoice ($\ge 0.90$, valid GSTIN, valid math) $\rightarrow$ `AUTO_POSTED`.
- Degraded confidence or unreadable critical fields $\rightarrow$ `EXCEPTION_QUEUE`.
- Mismatched tax calculations $\rightarrow$ `EXCEPTION_QUEUE`.
- Unrecognized or non-whitelisted vendors $\rightarrow$ `EXCEPTION_QUEUE`.

### Gate 4: Three-Way Bank Reconciliation
- Perfect 3-way match: PO amount == Invoice amount == Bank settlement $\rightarrow$ `PERFECT_3WAY`.
- Amount variance exceeding $\$0.01$ $\rightarrow$ `AMOUNT_MISMATCH`.
- Missing purchase order or unposted bank disbursement $\rightarrow$ `PO_MISSING` / `BANK_TXN_MISSING`.

---

## Execution
Run locally from project root:
```bash
python -m evals.run_evals
```
