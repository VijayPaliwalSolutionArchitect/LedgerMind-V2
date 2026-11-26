"""
LedgerMind-V2 SQLite Database Schema DDL
========================================
Enterprise double-entry general ledger, document extraction, vendor directory,
tax compliance, and 3-way reconciliation audit schema.
"""

SCHEMA_SQL = """
-- Enable Foreign Key constraints
PRAGMA foreign_keys = ON;

-- 1. Vendors Master Directory
CREATE TABLE IF NOT EXISTS vendors (
    vendor_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    legal_name TEXT NOT NULL,
    gstin TEXT UNIQUE,
    pan TEXT,
    email TEXT,
    payment_terms_days INTEGER DEFAULT 30,
    default_expense_account TEXT DEFAULT '5010',
    status TEXT CHECK(status IN ('ACTIVE', 'SUSPENDED', 'FLAGGED')) DEFAULT 'ACTIVE',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Raw Ingested Documents
CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    file_type TEXT CHECK(file_type IN ('INVOICE', 'PO', 'BANK_STATEMENT', 'TAX_CHALLAN')) NOT NULL,
    raw_text TEXT,
    extraction_confidence REAL DEFAULT 0.0,
    uploaded_by TEXT DEFAULT 'system_agent',
    status TEXT CHECK(status IN ('PENDING', 'PARSED', 'FAILED', 'VERIFIED')) DEFAULT 'PENDING',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Invoices Master Ledger
CREATE TABLE IF NOT EXISTS invoices (
    invoice_id TEXT PRIMARY KEY,
    doc_id TEXT,
    vendor_id TEXT NOT NULL,
    invoice_number TEXT NOT NULL,
    invoice_date TEXT NOT NULL,
    due_date TEXT,
    subtotal REAL NOT NULL,
    tax_rate REAL NOT NULL,
    tax_amount REAL NOT NULL,
    total_amount REAL NOT NULL,
    currency TEXT DEFAULT 'INR',
    vendor_gstin TEXT,
    confidence_score REAL NOT NULL,
    stp_status TEXT CHECK(stp_status IN ('AUTO_POSTED', 'EXCEPTION_QUEUE', 'MANUALLY_APPROVED', 'REJECTED')) NOT NULL,
    reconciliation_status TEXT CHECK(reconciliation_status IN ('UNMATCHED', 'PARTIAL_MATCH', 'FULLY_MATCHED')) DEFAULT 'UNMATCHED',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (doc_id) REFERENCES documents(doc_id),
    FOREIGN KEY (vendor_id) REFERENCES vendors(vendor_id),
    UNIQUE(vendor_id, invoice_number)
);

-- 4. Invoice Line Items
CREATE TABLE IF NOT EXISTS invoice_line_items (
    item_id TEXT PRIMARY KEY,
    invoice_id TEXT NOT NULL,
    line_number INTEGER NOT NULL,
    description TEXT NOT NULL,
    hsn_sac_code TEXT,
    quantity REAL NOT NULL,
    unit_price REAL NOT NULL,
    line_total REAL NOT NULL,
    tax_rate REAL DEFAULT 0.18,
    tax_amount REAL NOT NULL,
    gl_account_code TEXT DEFAULT '5010',
    FOREIGN KEY (invoice_id) REFERENCES invoices(invoice_id) ON DELETE CASCADE
);

-- 5. Chart of Accounts (COA)
CREATE TABLE IF NOT EXISTS accounts (
    account_code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    account_type TEXT CHECK(account_type IN ('ASSET', 'LIABILITY', 'EQUITY', 'REVENUE', 'EXPENSE')) NOT NULL,
    normal_balance TEXT CHECK(normal_balance IN ('DEBIT', 'CREDIT')) NOT NULL,
    is_active INTEGER DEFAULT 1,
    description TEXT
);

-- 6. Journal Entries (General Ledger Header)
CREATE TABLE IF NOT EXISTS journal_entries (
    entry_id TEXT PRIMARY KEY,
    reference_type TEXT CHECK(reference_type IN ('INVOICE_AUTO_POST', 'PAYMENT_SETTLEMENT', 'MANUAL_ADJUSTMENT', 'TAX_ACCRUAL')) NOT NULL,
    reference_id TEXT,
    entry_date TEXT NOT NULL,
    total_debit REAL NOT NULL,
    total_credit REAL NOT NULL,
    is_balanced INTEGER CHECK(is_balanced = 1) NOT NULL,
    posted_by TEXT DEFAULT 'autonomous_engine',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 7. Journal Entry Lines (Double-Entry Debit / Credit Legs)
CREATE TABLE IF NOT EXISTS journal_entry_lines (
    line_id TEXT PRIMARY KEY,
    entry_id TEXT NOT NULL,
    account_code TEXT NOT NULL,
    direction TEXT CHECK(direction IN ('DEBIT', 'CREDIT')) NOT NULL,
    amount REAL NOT NULL CHECK(amount > 0),
    memo TEXT,
    FOREIGN KEY (entry_id) REFERENCES journal_entries(entry_id) ON DELETE CASCADE,
    FOREIGN KEY (account_code) REFERENCES accounts(account_code)
);

-- 8. Bank Transactions (Bank Statement Ingestion)
CREATE TABLE IF NOT EXISTS bank_transactions (
    txn_id TEXT PRIMARY KEY,
    bank_account_code TEXT NOT NULL,
    statement_date TEXT NOT NULL,
    value_date TEXT NOT NULL,
    description TEXT NOT NULL,
    direction TEXT CHECK(direction IN ('DEBIT', 'CREDIT')) NOT NULL,
    amount REAL NOT NULL CHECK(amount > 0),
    utr_reference TEXT UNIQUE,
    matched_status TEXT CHECK(matched_status IN ('UNMATCHED', 'MATCHED', 'FLAGGED')) DEFAULT 'UNMATCHED',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 9. Three-Way Reconciliation Matches (PO vs Invoice vs Bank Txn)
CREATE TABLE IF NOT EXISTS reconciliation_matches (
    match_id TEXT PRIMARY KEY,
    invoice_id TEXT NOT NULL,
    po_number TEXT,
    po_amount REAL,
    invoice_amount REAL NOT NULL,
    bank_txn_id TEXT,
    bank_amount REAL,
    variance REAL DEFAULT 0.0,
    match_confidence REAL NOT NULL,
    status TEXT CHECK(status IN ('PERFECT_3WAY', 'AMOUNT_MISMATCH', 'PO_MISSING', 'BANK_TXN_MISSING')) NOT NULL,
    verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (invoice_id) REFERENCES invoices(invoice_id),
    FOREIGN KEY (bank_txn_id) REFERENCES bank_transactions(txn_id)
);

-- 10. Immutable Audit Trail
CREATE TABLE IF NOT EXISTS audit_logs (
    log_id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    details TEXT NOT NULL,
    operator TEXT DEFAULT 'autonomous_agent',
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for lightning fast lookups
CREATE INDEX IF NOT EXISTS idx_invoices_vendor ON invoices(vendor_id);
CREATE INDEX IF NOT EXISTS idx_invoices_stp ON invoices(stp_status);
CREATE INDEX IF NOT EXISTS idx_journal_lines_entry ON journal_entry_lines(entry_id);
CREATE INDEX IF NOT EXISTS idx_reconciliation_invoice ON reconciliation_matches(invoice_id);
"""
