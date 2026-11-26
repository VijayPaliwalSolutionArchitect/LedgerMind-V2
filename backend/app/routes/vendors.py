"""
Vendor Management and Tax Compliance Routes
===========================================
Endpoints for managing vendor master records and verifying GSTIN/PAN syntax.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from app.finance.tax_validator import TaxValidator
from app.database.connection import db_session


router = APIRouter(prefix="/api/vendors", tags=["Vendors & Tax Compliance"])


class VendorCreateRequest(BaseModel):
    vendor_id: str
    name: str
    legal_name: str
    gstin: str
    pan: Optional[str] = None
    email: Optional[str] = None
    payment_terms_days: int = 30
    default_expense_account: str = "5010"


class GSTINValidateRequest(BaseModel):
    gstin: str


@router.get("")
def list_vendors():
    """Lists all registered vendors."""
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM vendors ORDER BY name ASC").fetchall()
        return [dict(r) for r in rows]


@router.post("")
def create_vendor(req: VendorCreateRequest):
    """Creates a new verified vendor record."""
    is_valid, msg = TaxValidator.validate_gstin(req.gstin)
    if not is_valid:
        raise HTTPException(status_code=400, detail=f"GSTIN validation error: {msg}")

    pan = req.pan or TaxValidator.extract_pan_from_gstin(req.gstin)

    with db_session() as conn:
        try:
            conn.execute("""
                INSERT OR REPLACE INTO vendors (vendor_id, name, legal_name, gstin, pan, email, payment_terms_days, default_expense_account, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE')
            """, (
                req.vendor_id, req.name, req.legal_name, req.gstin.upper(), pan,
                req.email, req.payment_terms_days, req.default_expense_account
            ))
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to create vendor: {str(e)}")

    return {"vendor_id": req.vendor_id, "name": req.name, "gstin": req.gstin.upper(), "pan": pan}


@router.post("/validate-gstin")
def validate_gstin_endpoint(req: GSTINValidateRequest):
    """Validates GSTIN syntax and extracts state and PAN."""
    is_valid, msg = TaxValidator.validate_gstin(req.gstin)
    pan = None
    if is_valid:
        pan = TaxValidator.extract_pan_from_gstin(req.gstin)
    return {
        "gstin": req.gstin.upper(),
        "is_valid": is_valid,
        "message": msg,
        "derived_pan": pan
    }
