# LedgerMind-V2 System Architecture

## Executive Overview
**LedgerMind-V2** is an enterprise autonomous back-office document automation workstation designed to ingest supplier invoices, parse line items and statutory tax identifiers, evaluate Straight-Through Processing (STP) thresholds, enforce strict double-entry General Ledger equilibrium, and execute deterministic 3-way reconciliation across Purchase Orders, Invoices, and Bank Disbursements.

---

## 1. High-Level Architectural Topology

```mermaid
flowchart TD
    subgraph Ingestion ["1. Document Ingestion & Parsing"]
        Doc[PDF / Image Invoice] --> OCR[Layout-Aware OCR Parser]
        OCR --> Entity[Vendor, Date, Subtotal, GST, Total]
    end

    subgraph Verification ["2. Statutory & Arithmetic Gates"]
        Entity --> TaxVal[Statutory Indian GSTIN & PAN Validator]
        Entity --> MathVal[Tax Math & Rounding Verifier]
        TaxVal --> STP[Straight-Through Processing Engine]
        MathVal --> STP
    end

    subgraph Routing ["3. Execution Routing"]
        STP -->|Confidence >= 0.90 & Math Valid| AutoPost[Auto-Post to General Ledger]
        STP -->|Confidence < 0.90 or Math Discrepancy| ExcQueue[Human Exception Review Queue]
        ExcQueue -->|CPA Approval| AutoPost
    end

    subgraph Bookkeeping ["4. Double-Entry General Ledger"]
        AutoPost --> DEEngine[Double-Entry Invariance Engine]
        DEEngine --> DB[(SQLite WAL Database)]
        DEEngine --> TB[Systemic Trial Balance Check]
    end

    subgraph Reconcile ["5. 3-Way Reconciliation"]
        AutoPost --> Matcher[Three-Way Matcher]
        PO[Purchase Order] --> Matcher
        Bank[Bank Statement Feed] --> Matcher
        Matcher --> RecAudit[Reconciliation Audit Ledger]
    end
```

---

## 2. Core Architectural Components

### 2.1 Straight-Through Processing (STP) Engine
- **Confidence Gating**: Invoices scoring overall OCR extraction confidence $\ge 0.90$ with critical fields (invoice number, subtotal, total, date) $\ge 0.85$ are candidates for STP.
- **Statutory Whitelist**: Supplier GSTIN must match statutory 15-character syntax and exist in active vendor directory.
- **Arithmetic Invariance**: Evaluates $\text{Subtotal} \times \text{Rate} == \text{Tax}$ and $\text{Subtotal} + \text{Tax} == \text{Total}$ within $\$0.05$ rounding tolerance.

### 2.2 Double-Entry Accounting Invariance Engine
- Implements fundamental GAAP/IFRS equation: $\sum \text{Debits} \equiv \sum \text{Credits}$.
- Every invoice auto-posting atomically creates:
  1. **Debit**: Target Expense Account (e.g. 5010 Cloud Infrastructure)
  2. **Debit**: Input Tax Credit (1100 GST Receivable)
  3. **Credit**: Trade Accounts Payable (2010 Supplier Liability)
- Any transaction where $|\sum \text{Debits} - \sum \text{Credits}| > 0.0001$ raises `DoubleEntryImbalanceError` and rolls back atomically.

### 2.3 Three-Way Reconciliation Matcher
- Reconciles Purchase Orders (PO), Invoices, and Bank Disbursements within a $\$0.01$ tolerance.
- Statuses:
  - `PERFECT_3WAY`: All three legs present and match within tolerance.
  - `AMOUNT_MISMATCH`: Arithmetic variance detected across legs.
  - `PO_MISSING`: Invoice and bank disbursement present without PO.
  - `BANK_TXN_MISSING`: Invoice and PO matched, awaiting banking settlement.
