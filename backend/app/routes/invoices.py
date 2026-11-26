"""
Invoice Management and Ingestion Routes
=======================================
Endpoints for uploading raw documents, extracting invoice figures,
evaluating Straight-Through Processing (STP), and exception queue management.
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from app.ingestion.ocr_parser import OCRParser
from app.finance.stp_engine import STPEngine
from app.finance.tax_validator import TaxValidator
from app.database.invoice_repository import InvoiceRepository
from app.database.accounting_repository import AccountingRepository
from app.database.connection import db_session


router = APIRouter(prefix="/api/invoices", tags=["Invoices"])


class InvoiceProcessRequest(BaseModel):
    vendor_id: str
    raw_text: Optional[str] = None
    subtotal: Optional[float] = None
    tax_rate: float = 0.18
    tax_amount: Optional[float] = None
    total_amount: Optional[float] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    vendor_gstin: Optional[str] = None


class ExceptionActionRequest(BaseModel):
    action: str = Field(..., description="APPROVE or REJECT")
    notes: Optional[str] = "Manual review triage action"


@router.get("")
def list_invoices(stp_status: Optional[str] = None, limit: int = 50):
    """Lists invoices, optionally filtered by STP status."""
    return InvoiceRepository.get_invoices(stp_status=stp_status, limit=limit)


@router.get("/{invoice_id}")
def get_invoice(invoice_id: str):
    """Retrieves single invoice details with line items."""
    inv = InvoiceRepository.get_invoice_by_id(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return inv


@router.post("/process")
def process_invoice(req: InvoiceProcessRequest):
    """
    Parses document payload, validates GSTIN and math, evaluates STP confidence,
    persists invoice record, and auto-posts journal entry if STP criteria are met.
    """
    # 1. Check vendor existence
    with db_session() as conn:
        vendor = conn.execute("SELECT * FROM vendors WHERE vendor_id = ?", (req.vendor_id,)).fetchone()
        if not vendor:
            raise HTTPException(status_code=404, detail=f"Vendor '{req.vendor_id}' not found")
        vendor = dict(vendor)

    # 2. Extract entities via OCRParser if raw_text provided
    if req.raw_text:
        parsed = OCRParser.parse_invoice_text(req.raw_text)
        inv_num = req.invoice_number or parsed["invoice_number"]
        subtotal = req.subtotal if req.subtotal is not None else parsed["subtotal"]
        tax_amt = req.tax_amount if req.tax_amount is not None else parsed["tax_amount"]
        total_amt = req.total_amount if req.total_amount is not None else parsed["total_amount"]
        gstin = req.vendor_gstin or parsed["vendor_gstin"] or vendor["gstin"]
        inv_date = req.invoice_date or parsed["invoice_date"]
        field_confs = parsed["field_confidences"]
        overall_conf = parsed["overall_confidence"]
        line_items = parsed["line_items"]
    else:
        inv_num = req.invoice_number or f"INV-{req.vendor_id[:4]}-001"
        subtotal = req.subtotal if req.subtotal is not None else 10000.0
        tax_amt = req.tax_amount if req.tax_amount is not None else round(subtotal * req.tax_rate, 2)
        total_amt = req.total_amount if req.total_amount is not None else round(subtotal + tax_amt, 2)
        gstin = req.vendor_gstin or vendor["gstin"]
        inv_date = req.invoice_date or "2026-11-26"
        field_confs = {"invoice_number": 0.95, "total_amount": 0.95, "invoice_date": 0.95, "subtotal": 0.95}
        overall_conf = 0.95
        line_items = [{
            "description": f"Supplies / Services from {vendor['name']}",
            "quantity": 1,
            "unit_price": subtotal,
            "line_total": subtotal,
            "tax_rate": req.tax_rate,
            "tax_amount": tax_amt,
            "gl_account_code": vendor["default_expense_account"]
        }]

    # 3. Evaluate STP decision
    stp_eval = STPEngine.evaluate(
        overall_confidence=overall_conf,
        field_confidences=field_confs,
        subtotal=subtotal,
        tax_rate=req.tax_rate,
        tax_amount=tax_amt,
        total_amount=total_amt,
        vendor_gstin=gstin,
        is_known_vendor=vendor["status"] == "ACTIVE"
    )

    # 4. Save Invoice
    created_inv = InvoiceRepository.create_invoice(
        vendor_id=req.vendor_id,
        invoice_number=inv_num,
        invoice_date=inv_date,
        subtotal=subtotal,
        tax_rate=req.tax_rate,
        tax_amount=tax_amt,
        total_amount=total_amt,
        confidence_score=overall_conf,
        stp_status=stp_eval["stp_status"],
        vendor_gstin=gstin,
        line_items=line_items,
        notes="; ".join(stp_eval["flags"]) if stp_eval["flags"] else "STP Approved"
    )

    # 5. If STP AUTO_POSTED, post balanced Double-Entry Journal Entry
    journal_entry = None
    if stp_eval["is_stp_qualified"]:
        exp_account = vendor.get("default_expense_account", "5010")
        journal_lines = [
            {"account_code": exp_account, "direction": "DEBIT", "amount": subtotal, "memo": f"Expense {inv_num}"},
            {"account_code": "1100", "direction": "DEBIT", "amount": tax_amt, "memo": f"Input GST 18% {inv_num}"},
            {"account_code": "2010", "direction": "CREDIT", "amount": total_amt, "memo": f"Payable to {vendor['name']}"}
        ]
        journal_entry = AccountingRepository.post_journal_entry(
            reference_type="INVOICE_AUTO_POST",
            reference_id=created_inv["invoice_id"],
            entry_date=inv_date,
            lines=journal_lines,
            posted_by="autonomous_stp_engine"
        )

    return {
        "invoice": created_inv,
        "stp_evaluation": stp_eval,
        "journal_entry": journal_entry
    }


@router.post("/{invoice_id}/exception-action")
def handle_exception(invoice_id: str, req: ExceptionActionRequest):
    """Approves or rejects an invoice flagged in the Exception Queue."""
    inv = InvoiceRepository.get_invoice_by_id(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")

    if req.action.upper() == "APPROVE":
        new_status = "MANUALLY_APPROVED"
        # Post journal entry upon manual approval
        vendor_id = inv["vendor_id"]
        with db_session() as conn:
            v = conn.execute("SELECT default_expense_account, name FROM vendors WHERE vendor_id = ?", (vendor_id,)).fetchone()
            exp_acc = v["default_expense_account"] if v else "5010"
            v_name = v["name"] if v else "Vendor"

        journal_lines = [
            {"account_code": exp_acc, "direction": "DEBIT", "amount": inv["subtotal"], "memo": f"Manual Approval {inv['invoice_number']}"},
            {"account_code": "1100", "direction": "DEBIT", "amount": inv["tax_amount"], "memo": "Input GST"},
            {"account_code": "2010", "direction": "CREDIT", "amount": inv["total_amount"], "memo": f"Payable to {v_name}"}
        ]
        AccountingRepository.post_journal_entry(
            reference_type="INVOICE_AUTO_POST",
            reference_id=inv["invoice_id"],
            entry_date=inv["invoice_date"],
            lines=journal_lines,
            posted_by="manual_cpa_approver"
        )
    elif req.action.upper() == "REJECT":
        new_status = "REJECTED"
    else:
        raise HTTPException(status_code=400, detail="Invalid action. Use APPROVE or REJECT.")

    InvoiceRepository.update_stp_status(invoice_id, new_status, req.notes or "")
    return {"invoice_id": invoice_id, "new_status": new_status, "notes": req.notes}
