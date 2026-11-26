"""
Database Connection and Initialization Module
=============================================
Manages SQLite WAL mode connection lifecycle, table creation, and initial seeding
of standard Chart of Accounts (GAAP/IFRS compliant) and enterprise vendors.
"""

import sqlite3
import os
from contextlib import contextmanager
from typing import Generator
from app.config.settings import settings
from app.database.schema import SCHEMA_SQL


def get_db_connection() -> sqlite3.Connection:
    """Creates a configured connection to the SQLite database with WAL mode."""
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    # Enable WAL mode for high concurrency read/write without locking
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session() -> Generator[sqlite3.Connection, None, None]:
    """Context manager yielding a transactional database connection."""
    conn = get_db_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def initialize_database() -> None:
    """Executes schema DDL and populates default accounts and baseline vendors."""
    with db_session() as conn:
        conn.executescript(SCHEMA_SQL)
        
        # 1. Seed Standard Chart of Accounts (COA)
        # 1000s: Assets | 2000s: Liabilities | 3000s: Equity | 4000s: Revenue | 5000s: Expenses
        accounts_seed = [
            ("1010", "Operating Bank Account (HDFC/Chase)", "ASSET", "DEBIT", "Primary operating cash account"),
            ("1050", "Accounts Receivable", "ASSET", "DEBIT", "Uncollected customer trade receivables"),
            ("1100", "Input Tax Credit (GST/VAT Receivable)", "ASSET", "DEBIT", "Input tax credit accumulated on purchases"),
            ("2010", "Accounts Payable (Trade Creditors)", "LIABILITY", "CREDIT", "Unpaid supplier invoices"),
            ("2050", "Output GST/VAT Payable", "LIABILITY", "CREDIT", "Tax collected on sales payable to government"),
            ("3010", "Retained Earnings", "EQUITY", "CREDIT", "Accumulated net operating profits"),
            ("4010", "Enterprise SaaS Software Revenue", "REVENUE", "CREDIT", "Subscription and recurring software fees"),
            ("5010", "Cloud Hosting & Compute (AWS/GCP)", "EXPENSE", "DEBIT", "Infrastructure compute and server expenses"),
            ("5020", "AI Model Inference API Costs", "EXPENSE", "DEBIT", "OpenAI, Anthropic, Gemini, Groq token spend"),
            ("5030", "Professional Legal & Auditing Services", "EXPENSE", "DEBIT", "Corporate legal counsel and CPA fees"),
            ("5040", "Office Hardware & Equipment", "EXPENSE", "DEBIT", "Workstations, laptops, network devices"),
        ]
        
        conn.executemany("""
            INSERT OR IGNORE INTO accounts (account_code, name, account_type, normal_balance, description)
            VALUES (?, ?, ?, ?, ?)
        """, accounts_seed)
        
        # 2. Seed Baseline Verified Vendors (with valid Indian GSTIN & PAN)
        # GSTIN Format: 2 digits (state) + 5 letters (PAN letters) + 4 digits (PAN num) + 1 letter (PAN char) + 1 entity num + 1 'Z' + 1 checksum
        vendors_seed = [
            ("VEND-AWS-001", "Amazon Web Services India", "Amazon Internet Services Pvt Ltd", 
             "27AABCA1234F1Z5", "AABCA1234F", "billing@aws.amazon.com", 30, "5010", "ACTIVE"),
            ("VEND-OPENAI-002", "OpenAI Ireland Ltd", "OpenAI Commercial LLC", 
             "07AABCO5678M1ZQ", "AABCO5678M", "ar@openai.com", 15, "5020", "ACTIVE"),
            ("VEND-KPMG-003", "KPMG Assurance Services", "KPMG Advisory India LLP", 
             "29AABCK9012N1Z8", "AABCK9012N", "invoices@kpmg.com", 45, "5030", "ACTIVE"),
            ("VEND-DELL-004", "Dell Technologies India", "Dell Global Solutions India Pvt Ltd", 
             "33AABCD3456P1Z1", "AABCD3456P", "sales-in@dell.com", 30, "5040", "ACTIVE")
        ]
        
        conn.executemany("""
            INSERT OR IGNORE INTO vendors 
            (vendor_id, name, legal_name, gstin, pan, email, payment_terms_days, default_expense_account, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, vendors_seed)
