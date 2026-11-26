"""
Double-Entry Accounting Repository
==================================
Guarantees mathematically strict double-entry ledger bookkeeping.
Enforces the fundamental equation: SUM(Debits) == SUM(Credits).
Provides journal posting, general ledger ledger extraction, and trial balance validation.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
from app.database.connection import db_session
from app.config.settings import settings


class DoubleEntryImbalanceError(Exception):
    """Raised when total debits do not equal total credits."""
    pass


class InvalidAccountError(Exception):
    """Raised when journal line targets an unknown or inactive account code."""
    pass


class AccountingRepository:
    """Manages balanced journal entries and double-entry general ledger operations."""

    @staticmethod
    def get_accounts() -> List[Dict[str, Any]]:
        """Retrieves all chart of accounts."""
        with db_session() as conn:
            rows = conn.execute("SELECT * FROM accounts WHERE is_active = 1 ORDER BY account_code ASC").fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_account_by_code(code: str) -> Optional[Dict[str, Any]]:
        """Fetches account metadata by code."""
        with db_session() as conn:
            row = conn.execute("SELECT * FROM accounts WHERE account_code = ?", (code,)).fetchone()
            return dict(row) if row else None

    @staticmethod
    def post_journal_entry(
        reference_type: str,
        reference_id: str,
        entry_date: str,
        lines: List[Dict[str, Any]],
        posted_by: str = "autonomous_engine"
    ) -> Dict[str, Any]:
        """
        Atomically records a balanced double-entry journal entry.
        
        Lines structure:
        [
            {"account_code": "5010", "direction": "DEBIT", "amount": 1000.0, "memo": "Hosting expense"},
            {"account_code": "1100", "direction": "DEBIT", "amount": 180.0, "memo": "Input GST"},
            {"account_code": "2010", "direction": "CREDIT", "amount": 1180.0, "memo": "Payable to AWS"}
        ]
        
        Enforces:
        1. Non-empty lines
        2. Positive amounts
        3. Valid account codes
        4. abs(total_debit - total_credit) <= tolerance (strict zero imbalance)
        """
        if not lines or len(lines) < 2:
            raise ValueError("A journal entry requires at least two lines (one debit and one credit).")

        total_debit = 0.0
        total_credit = 0.0

        for line in lines:
            amt = float(line["amount"])
            if amt <= 0:
                raise ValueError(f"Line amount must be strictly positive, got {amt}")
            if line["direction"].upper() == "DEBIT":
                total_debit += amt
            elif line["direction"].upper() == "CREDIT":
                total_credit += amt
            else:
                raise ValueError(f"Invalid direction '{line.get('direction')}'. Must be DEBIT or CREDIT.")

        # Round to 2 decimals to prevent IEEE 754 precision artifacts
        total_debit = round(total_debit, 2)
        total_credit = round(total_credit, 2)
        delta = abs(total_debit - total_credit)

        if delta > settings.double_entry_balance_tolerance:
            raise DoubleEntryImbalanceError(
                f"Double-entry imbalance detected! Total Debits: {total_debit}, "
                f"Total Credits: {total_credit}, Imbalance: {delta:.4f}"
            )

        entry_id = f"JE-{uuid.uuid4().hex[:10].upper()}"

        with db_session() as conn:
            # Verify all accounts exist
            for line in lines:
                acc = conn.execute(
                    "SELECT account_code FROM accounts WHERE account_code = ?",
                    (line["account_code"],)
                ).fetchone()
                if not acc:
                    raise InvalidAccountError(f"Account code '{line['account_code']}' does not exist in Chart of Accounts.")

            # Insert journal entry header
            conn.execute("""
                INSERT INTO journal_entries 
                (entry_id, reference_type, reference_id, entry_date, total_debit, total_credit, is_balanced, posted_by)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            """, (entry_id, reference_type, reference_id, entry_date, total_debit, total_credit, posted_by))

            # Insert journal entry lines
            for idx, line in enumerate(lines):
                line_id = f"{entry_id}-L{idx+1}"
                conn.execute("""
                    INSERT INTO journal_entry_lines
                    (line_id, entry_id, account_code, direction, amount, memo)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    line_id,
                    entry_id,
                    line["account_code"],
                    line["direction"].upper(),
                    round(float(line["amount"]), 2),
                    line.get("memo", "")
                ))

            # Record audit log
            conn.execute("""
                INSERT INTO audit_logs (log_id, event_type, entity_type, entity_id, details, operator)
                VALUES (?, 'JOURNAL_POSTED', 'JOURNAL_ENTRY', ?, ?, ?)
            """, (
                f"LOG-{uuid.uuid4().hex[:8].upper()}",
                entry_id,
                f"Posted balanced entry with {len(lines)} lines, total amount: {total_debit}",
                posted_by
            ))

        return {
            "entry_id": entry_id,
            "reference_type": reference_type,
            "reference_id": reference_id,
            "entry_date": entry_date,
            "total_debit": total_debit,
            "total_credit": total_credit,
            "is_balanced": True,
            "lines_count": len(lines)
        }

    @staticmethod
    def get_journal_entries(limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieves recent journal entries with nested lines."""
        with db_session() as conn:
            entries = conn.execute(
                "SELECT * FROM journal_entries ORDER BY created_at DESC LIMIT ?", 
                (limit,)
            ).fetchall()
            
            result = []
            for e in entries:
                entry_dict = dict(e)
                lines = conn.execute(
                    """
                    SELECT jel.*, a.name as account_name 
                    FROM journal_entry_lines jel
                    JOIN accounts a ON jel.account_code = a.account_code
                    WHERE jel.entry_id = ?
                    ORDER BY jel.direction DESC, jel.amount DESC
                    """,
                    (entry_dict["entry_id"],)
                ).fetchall()
                entry_dict["lines"] = [dict(l) for l in lines]
                result.append(entry_dict)
            return result

    @staticmethod
    def get_trial_balance() -> Dict[str, Any]:
        """Calculates Trial Balance across all accounts and asserts systemic equilibrium."""
        with db_session() as conn:
            query = """
                SELECT 
                    a.account_code,
                    a.name,
                    a.account_type,
                    a.normal_balance,
                    COALESCE(SUM(CASE WHEN jel.direction = 'DEBIT' THEN jel.amount ELSE 0.0 END), 0.0) as total_debit,
                    COALESCE(SUM(CASE WHEN jel.direction = 'CREDIT' THEN jel.amount ELSE 0.0 END), 0.0) as total_credit
                FROM accounts a
                LEFT JOIN journal_entry_lines jel ON a.account_code = jel.account_code
                GROUP BY a.account_code
                ORDER BY a.account_code ASC
            """
            rows = conn.execute(query).fetchall()
            
            accounts_summary = []
            total_debits = 0.0
            total_credits = 0.0

            for r in rows:
                deb = round(float(r["total_debit"]), 2)
                cred = round(float(r["total_credit"]), 2)
                total_debits += deb
                total_credits += cred
                
                # Net balance based on normal balance convention
                net = deb - cred if r["normal_balance"] == "DEBIT" else cred - deb
                
                accounts_summary.append({
                    "account_code": r["account_code"],
                    "name": r["name"],
                    "account_type": r["account_type"],
                    "normal_balance": r["normal_balance"],
                    "total_debit": deb,
                    "total_credit": cred,
                    "net_balance": round(net, 2)
                })

            total_debits = round(total_debits, 2)
            total_credits = round(total_credits, 2)
            delta = abs(total_debits - total_credits)

            return {
                "accounts": accounts_summary,
                "total_debits": total_debits,
                "total_credits": total_credits,
                "delta": delta,
                "is_balanced": delta <= settings.double_entry_balance_tolerance
            }
