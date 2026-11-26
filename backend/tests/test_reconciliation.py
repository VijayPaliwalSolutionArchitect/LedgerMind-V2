"""
Unit Tests for Three-Way Reconciliation Matcher
===============================================
"""

import pytest
from app.database.connection import initialize_database
from app.database.invoice_repository import InvoiceRepository
from app.database.bank_repository import BankRepository
from app.reconciliation.three_way_matcher import ThreeWayMatcher


@pytest.fixture(autouse=True)
def setup_data():
    initialize_database()
    import uuid
    inv = InvoiceRepository.create_invoice(
        vendor_id="VEND-AWS-001",
        invoice_number=f"INV-REC-{uuid.uuid4().hex[:6].upper()}",
        invoice_date="2026-11-26",
        subtotal=10000.0,
        tax_rate=0.18,
        tax_amount=1800.0,
        total_amount=11800.0,
        confidence_score=0.95,
        stp_status="AUTO_POSTED"
    )
    return inv


def test_three_way_match_perfect_match(setup_data):
    """Verifies perfect 3-way match across PO, invoice, and bank disbursement."""
    inv = setup_data
    bank_txn = BankRepository.record_transaction(
        bank_account_code="1010",
        statement_date="2026-11-26",
        value_date="2026-11-26",
        description="AWS India settlement",
        direction="DEBIT",
        amount=11800.0
    )
    res = ThreeWayMatcher.match(
        invoice_id=inv["invoice_id"],
        invoice_amount=11800.0,
        po_number="PO-2026-AWS",
        po_amount=11800.0,
        bank_txn_id=bank_txn["txn_id"],
        bank_amount=11800.0
    )
    assert res["status"] == "PERFECT_3WAY"
    assert res["is_perfect_3way"] is True
    assert res["variance"] == 0.0
    assert res["match_confidence"] == 1.0


def test_three_way_match_amount_mismatch(setup_data):
    """Verifies variance between PO and Invoice is flagged as AMOUNT_MISMATCH."""
    inv = setup_data
    res = ThreeWayMatcher.match(
        invoice_id=inv["invoice_id"],
        invoice_amount=11800.0,
        po_number="PO-2026-AWS",
        po_amount=11000.0,  # $800 discrepancy!
        bank_amount=11800.0
    )
    assert res["status"] == "AMOUNT_MISMATCH"
    assert res["is_perfect_3way"] is False
    assert res["variance"] == 800.0


def test_three_way_match_bank_missing(setup_data):
    """Verifies matched PO and invoice without bank disbursement is status BANK_TXN_MISSING."""
    inv = setup_data
    res = ThreeWayMatcher.match(
        invoice_id=inv["invoice_id"],
        invoice_amount=11800.0,
        po_number="PO-2026-AWS",
        po_amount=11800.0,
        bank_txn_id=None,
        bank_amount=None
    )
    assert res["status"] == "BANK_TXN_MISSING"
    assert res["is_perfect_3way"] is False
    assert res["variance"] == 0.0


def test_three_way_match_po_missing(setup_data):
    """Verifies invoice and bank settlement without PO is flagged as PO_MISSING."""
    inv = setup_data
    res = ThreeWayMatcher.match(
        invoice_id=inv["invoice_id"],
        invoice_amount=11800.0,
        po_number=None,
        po_amount=None,
        bank_amount=11800.0
    )
    assert res["status"] == "PO_MISSING"
    assert res["is_perfect_3way"] is False
