"""
General Ledger & Journal Entry Routes
=====================================
Endpoints for viewing balanced journal entries, posting manual double-entry adjustments,
and generating systemic Trial Balance.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from app.database.accounting_repository import AccountingRepository, DoubleEntryImbalanceError, InvalidAccountError


router = APIRouter(prefix="/api/journal", tags=["General Ledger & Journal"])


class JournalLineItem(BaseModel):
    account_code: str
    direction: str = Field(..., description="DEBIT or CREDIT")
    amount: float = Field(..., gt=0)
    memo: Optional[str] = ""


class ManualJournalRequest(BaseModel):
    reference_type: str = "MANUAL_ADJUSTMENT"
    reference_id: str
    entry_date: str
    lines: List[JournalLineItem]
    posted_by: str = "user_accountant"


@router.get("/entries")
def get_journal_entries(limit: int = 50):
    """Returns general ledger journal entries."""
    return AccountingRepository.get_journal_entries(limit=limit)


@router.get("/accounts")
def get_chart_of_accounts():
    """Lists active Chart of Accounts."""
    return AccountingRepository.get_accounts()


@router.get("/trial-balance")
def get_trial_balance():
    """Calculates systemic Trial Balance and verifies balanced equilibrium."""
    return AccountingRepository.get_trial_balance()


@router.post("/entries")
def post_manual_entry(req: ManualJournalRequest):
    """Posts a new balanced double-entry journal entry."""
    lines_dicts = [l.model_dump() for l in req.lines]
    try:
        entry = AccountingRepository.post_journal_entry(
            reference_type=req.reference_type,
            reference_id=req.reference_id,
            entry_date=req.entry_date,
            lines=lines_dicts,
            posted_by=req.posted_by
        )
        return entry
    except DoubleEntryImbalanceError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except (InvalidAccountError, ValueError) as e:
        raise HTTPException(status_code=422, detail=str(e))
