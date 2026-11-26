# LedgerMind-V2 Double-Entry Bookkeeping & Tax Rules

## 1. The Fundamental Bookkeeping Invariance
Every transaction in LedgerMind-V2 complies with double-entry accounting standards (US GAAP & IFRS):

$$\sum \text{Debits} \equiv \sum \text{Credits}$$

### Standard Chart of Accounts (COA)
| Account Code | Account Name | Type | Normal Balance | Description |
|---|---|---|---|---|
| **1010** | Operating Bank Account | ASSET | DEBIT | Liquid cash disbursements and receipts |
| **1050** | Accounts Receivable | ASSET | DEBIT | Uncollected trade billing |
| **1100** | Input Tax Credit (GST/VAT) | ASSET | DEBIT | Input tax paid on supplier purchases |
| **2010** | Accounts Payable (Trade Creditors) | LIABILITY | CREDIT | Invoiced supplier amounts due |
| **2050** | Output Tax Payable | LIABILITY | CREDIT | Tax collected on sales |
| **4010** | Enterprise Software Revenue | REVENUE | CREDIT | Recognized customer revenue |
| **5010** | Cloud Hosting & Infrastructure | EXPENSE | DEBIT | AWS, Azure, GCP infrastructure costs |
| **5020** | AI Model Inference API Spend | EXPENSE | DEBIT | OpenAI, Anthropic, Gemini API calls |
| **5030** | Professional & Legal Services | EXPENSE | DEBIT | CPA, legal advisory, auditing retainers |
| **5040** | Office Hardware & Equipment | EXPENSE | DEBIT | Workstations, servers, peripheral assets |

---

## 2. Statutory Invoice Auto-Posting Mechanics
When an invoice is approved by the Straight-Through Processing (STP) engine, the system generates a 3-leg balanced journal entry:

1. **DR Expense Account (e.g. 5010)**: Amount = Taxable Subtotal
2. **DR Input GST Receivable (1100)**: Amount = Extracted Tax Amount (18% ITC)
3. **CR Accounts Payable (2010)**: Amount = Invoice Total

### Indian GST Statutory Compliance Rules
- **State Codes**: Leading 2 digits must map to official Indian state/UT identifiers (01 Jammu & Kashmir through 37 Andhra Pradesh, 97 Other Territory, 99 Centre).
- **PAN Relationship**: Digits 3 through 12 must strictly match the vendor's Permanent Account Number (PAN).
- **Invariance Rule**: To claim Input Tax Credit under Section 16 of CGST Act, supplier GSTIN must be active and validated before general ledger accrual.
