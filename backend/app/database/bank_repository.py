"""
Bank Transactions and Statement Repository
==========================================
Manages bank transactions, disbursements, and statement feed records
for 3-way automated matching against Purchase Orders and Vendor Invoices.
"""

from typing import List, Dict, Any, Optional
import uuid
from app.database.connection import db_session


class BankRepository:
    """Bank statement ingestion and disbursement ledger repository."""

    @staticmethod
    def record_transaction(
        bank_account_code: str,
        statement_date: str,
        value_date: str,
        description: str,
        direction: str,
        amount: float,
        utr_reference: Optional[str] = None
    ) -> Dict[str, Any]:
        """Ingests a single bank statement debit or credit line."""
        txn_id = f"TXN-{uuid.uuid4().hex[:10].upper()}"
        utr = utr_reference or f"UTR-{uuid.uuid4().hex[:12].upper()}"
        with db_session() as conn:
            conn.execute("""
                INSERT INTO bank_transactions 
                (txn_id, bank_account_code, statement_date, value_date, description, direction, amount, utr_reference, matched_status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'UNMATCHED')
            """, (txn_id, bank_account_code, statement_date, value_date, description, direction.upper(), amount, utr))
        return {
            "txn_id": txn_id,
            "utr_reference": utr,
            "amount": amount,
            "direction": direction.upper(),
            "matched_status": "UNMATCHED"
        }

    @staticmethod
    def get_transactions(matched_status: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieves bank statement transactions."""
        with db_session() as conn:
            if matched_status:
                rows = conn.execute(
                    "SELECT * FROM bank_transactions WHERE matched_status = ? ORDER BY value_date DESC LIMIT ?",
                    (matched_status, limit)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM bank_transactions ORDER BY value_date DESC LIMIT ?",
                    (limit,)
                ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def mark_transaction_matched(txn_id: str) -> bool:
        """Flags transaction as reconciled."""
        with db_session() as conn:
            cur = conn.execute("UPDATE bank_transactions SET matched_status = 'MATCHED' WHERE txn_id = ?", (txn_id,))
            return cur.rowcount > 0
