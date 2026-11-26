# LedgerMind-V2 System Flowcharts

## 1. Document Extraction & STP Decision Pipeline

```mermaid
flowchart TD
    Start([Document Received]) --> OCR[Layout-Aware OCR Parsing]
    OCR --> Extract[Extract GSTIN, Inv#, Subtotal, Tax, Total]
    Extract --> ConfScore[Calculate Field & Overall Confidence]
    
    ConfScore --> CheckConf{Confidence >= 0.90?}
    CheckConf -->|No| ExcQueue[Route to Exception Queue]
    CheckConf -->|Yes| CheckGSTIN{Valid Statutory GSTIN?}
    
    CheckGSTIN -->|No| ExcQueue
    CheckGSTIN -->|Yes| CheckMath{Tax Math Invariant Holds?}
    
    CheckMath -->|No| ExcQueue
    CheckMath -->|Yes| CheckVendor{Active Whitelisted Vendor?}
    
    CheckVendor -->|No| ExcQueue
    CheckVendor -->|Yes| AutoPost[STP Qualified: Auto-Post]
    
    AutoPost --> GL[Post Balanced Journal Entry to GL]
    ExcQueue --> CPA[Human CPA Review & Triage]
    CPA -->|Approved| GL
    CPA -->|Rejected| Reject([Archive & Notify])
```

---

## 2. Three-Way Reconciliation Lifecycle

```mermaid
sequenceDiagram
    participant V as Vendor Invoice
    participant PO as Purchase Order System
    participant B as Bank Statement Feed
    participant M as Three-Way Matcher
    participant GL as General Ledger

    V->>M: Submit Invoice (₹11,800)
    PO->>M: Fetch Matching PO (₹11,800)
    
    alt Bank Transaction Exists
        B->>M: Feed Bank Disbursement (₹11,800)
        M->>M: Verify Zero Variance
        M->>GL: Status = PERFECT_3WAY (Reconciled)
    else Bank Disbursement Pending
        M->>GL: Status = BANK_TXN_MISSING (Accrued)
    else Price Variance > ₹0.01
        M->>GL: Status = AMOUNT_MISMATCH (Payment Hold)
    end
```
