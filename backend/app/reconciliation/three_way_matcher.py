"""
Autonomous Three-Way Reconciliation Matcher
===========================================
Reconciles Purchase Orders (PO), Vendor Invoices, and Bank Statement Disbursements.
Asserts line amounts within acceptable tolerance and flags variances for human audit.
"""

from typing import Dict, Any, Optional
import uuid
from app.config.settings import settings
from app.database.connection import db_session


class ThreeWayMatcher:
    """Executes deterministic 3-way matching algorithms."""

    @classmethod
    def match(
        cls,
        invoice_id: str,
        invoice_amount: float,
        po_number: Optional[str] = None,
        po_amount: Optional[float] = None,
        bank_txn_id: Optional[str] = None,
        bank_amount: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Evaluates 3-way match:
        - Perfect 3-Way: PO, Invoice, and Bank Disbursement are all present and match within tolerance.
        - PO Missing: Invoice matches Bank Txn, but PO is missing.
        - Bank Missing: Invoice matches PO, but payment has not yet settled in bank.
        - Amount Mismatch: Variances exist between any pair exceeding tolerance.
        """
        match_id = f"MATCH-{uuid.uuid4().hex[:10].upper()}"
        inv_amt = round(float(invoice_amount), 2)
        tol = settings.three_way_match_amount_tolerance

        # Evaluate PO match
        po_present = po_amount is not None
        po_amt = round(float(po_amount), 2) if po_present else None
        po_diff = abs(inv_amt - po_amt) if po_present else 0.0
        po_matched = po_present and (po_diff <= tol)

        # Evaluate Bank match
        bank_present = bank_amount is not None
        b_amt = round(float(bank_amount), 2) if bank_present else None
        bank_diff = abs(inv_amt - b_amt) if bank_present else 0.0
        bank_matched = bank_present and (bank_diff <= tol)

        # Status determination
        if po_present and bank_present:
            if po_matched and bank_matched:
                status = "PERFECT_3WAY"
                confidence = 1.00
                variance = 0.0
            else:
                status = "AMOUNT_MISMATCH"
                confidence = 0.40
                variance = max(po_diff, bank_diff)
        elif po_present and not bank_present:
            if po_matched:
                status = "BANK_TXN_MISSING"
                confidence = 0.85
                variance = 0.0
            else:
                status = "AMOUNT_MISMATCH"
                confidence = 0.35
                variance = po_diff
        elif not po_present and bank_present:
            if bank_matched:
                status = "PO_MISSING"
                confidence = 0.80
                variance = 0.0
            else:
                status = "AMOUNT_MISMATCH"
                confidence = 0.30
                variance = bank_diff
        else:
            status = "PO_MISSING"
            confidence = 0.20
            variance = 0.0

        # Persist record in database
        with db_session() as conn:
            conn.execute("""
                INSERT INTO reconciliation_matches (
                    match_id, invoice_id, po_number, po_amount, invoice_amount,
                    bank_txn_id, bank_amount, variance, match_confidence, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                match_id, invoice_id, po_number, po_amt, inv_amt,
                bank_txn_id, b_amt, variance, confidence, status
            ))

            # Update invoice reconciliation_status
            rec_status = "FULLY_MATCHED" if status == "PERFECT_3WAY" else "PARTIAL_MATCH"
            conn.execute("UPDATE invoices SET reconciliation_status = ? WHERE invoice_id = ?", (rec_status, invoice_id))

            # If bank transaction matched, flag it
            if bank_txn_id and bank_matched:
                conn.execute("UPDATE bank_transactions SET matched_status = 'MATCHED' WHERE txn_id = ?", (bank_txn_id,))

        return {
            "match_id": match_id,
            "invoice_id": invoice_id,
            "status": status,
            "match_confidence": confidence,
            "variance": variance,
            "is_perfect_3way": status == "PERFECT_3WAY"
        }
