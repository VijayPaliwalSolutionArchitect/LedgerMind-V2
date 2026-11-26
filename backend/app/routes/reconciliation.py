"""
Three-Way Reconciliation & Bank Routes
======================================
Endpoints for managing bank transactions and executing 3-way matching algorithms.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from app.reconciliation.three_way_matcher import ThreeWayMatcher
from app.database.bank_repository import BankRepository
from app.database.connection import db_session


router = APIRouter(prefix="/api/reconciliation", tags=["Reconciliation"])


class ThreeWayMatchRequest(BaseModel):
    invoice_id: str
    invoice_amount: float
    po_number: Optional[str] = None
    po_amount: Optional[float] = None
    bank_txn_id: Optional[str] = None
    bank_amount: Optional[float] = None


class BankTransactionRequest(BaseModel):
    bank_account_code: str = "1010"
    statement_date: str
    value_date: str
    description: str
    direction: str = "DEBIT"
    amount: float = Field(..., gt=0)
    utr_reference: Optional[str] = None


@router.get("/matches")
def get_reconciliation_matches(limit: int = 50):
    """Lists past 3-way reconciliation audit records."""
    with db_session() as conn:
        rows = conn.execute("""
            SELECT rm.*, i.invoice_number, v.name as vendor_name
            FROM reconciliation_matches rm
            LEFT JOIN invoices i ON rm.invoice_id = i.invoice_id
            LEFT JOIN vendors v ON i.vendor_id = v.vendor_id
            ORDER BY rm.verified_at DESC LIMIT ?
        """, (limit,)).fetchall()
        return [dict(r) for r in rows]


@router.post("/match")
def execute_3way_match(req: ThreeWayMatchRequest):
    """Executes 3-way match across PO, invoice, and bank statement."""
    res = ThreeWayMatcher.match(
        invoice_id=req.invoice_id,
        invoice_amount=req.invoice_amount,
        po_number=req.po_number,
        po_amount=req.po_amount,
        bank_txn_id=req.bank_txn_id,
        bank_amount=req.bank_amount
    )
    return res


@router.get("/bank-transactions")
def get_bank_transactions(matched_status: Optional[str] = None, limit: int = 50):
    """Lists ingested bank statement transactions."""
    return BankRepository.get_transactions(matched_status=matched_status, limit=limit)


@router.post("/bank-transactions")
def add_bank_transaction(req: BankTransactionRequest):
    """Ingests a new bank transaction entry."""
    return BankRepository.record_transaction(
        bank_account_code=req.bank_account_code,
        statement_date=req.statement_date,
        value_date=req.value_date,
        description=req.description,
        direction=req.direction,
        amount=req.amount,
        utr_reference=req.utr_reference
    )
