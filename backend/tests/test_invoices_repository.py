"""
Unit Tests for Invoices Repository & Documents Pipeline
======================================================
"""

import pytest
from app.database.connection import initialize_database
from app.database.invoice_repository import InvoiceRepository


@pytest.fixture(autouse=True)
def init_db():
    initialize_database()


def test_create_and_fetch_invoice_with_line_items():
    """Verifies complete creation and retrieval of invoice with line items."""
    line_items = [
        {"description": "AWS EC2 c6g.2xlarge compute", "quantity": 2, "unit_price": 4000.0, "line_total": 8000.0, "tax_rate": 0.18, "tax_amount": 1440.0, "gl_account_code": "5010"},
        {"description": "AWS S3 Standard storage 50TB", "quantity": 1, "unit_price": 2000.0, "line_total": 2000.0, "tax_rate": 0.18, "tax_amount": 360.0, "gl_account_code": "5010"}
    ]
    created = InvoiceRepository.create_invoice(
        vendor_id="VEND-AWS-001",
        invoice_number="INV-AWS-8891",
        invoice_date="2026-11-26",
        subtotal=10000.0,
        tax_rate=0.18,
        tax_amount=1800.0,
        total_amount=11800.0,
        confidence_score=0.96,
        stp_status="AUTO_POSTED",
        line_items=line_items
    )
    assert created["invoice_id"].startswith("INV-")
    assert created["stp_status"] == "AUTO_POSTED"

    fetched = InvoiceRepository.get_invoice_by_id(created["invoice_id"])
    assert fetched is not None
    assert fetched["invoice_number"] == "INV-AWS-8891"
    assert len(fetched["line_items"]) == 2
    assert fetched["line_items"][0]["description"] == "AWS EC2 c6g.2xlarge compute"


def test_get_invoices_filtered_by_stp_status():
    """Verifies filtering by STP status (AUTO_POSTED vs EXCEPTION_QUEUE)."""
    InvoiceRepository.create_invoice(
        vendor_id="VEND-AWS-001",
        invoice_number="INV-AUTO-1",
        invoice_date="2026-11-26",
        subtotal=1000.0,
        tax_rate=0.18,
        tax_amount=180.0,
        total_amount=1180.0,
        confidence_score=0.95,
        stp_status="AUTO_POSTED"
    )
    InvoiceRepository.create_invoice(
        vendor_id="VEND-AWS-001",
        invoice_number="INV-EXC-1",
        invoice_date="2026-11-26",
        subtotal=2000.0,
        tax_rate=0.18,
        tax_amount=360.0,
        total_amount=2360.0,
        confidence_score=0.72,
        stp_status="EXCEPTION_QUEUE"
    )

    auto_list = InvoiceRepository.get_invoices(stp_status="AUTO_POSTED")
    exc_list = InvoiceRepository.get_invoices(stp_status="EXCEPTION_QUEUE")
    
    assert any(i["invoice_number"] == "INV-AUTO-1" for i in auto_list)
    assert any(i["invoice_number"] == "INV-EXC-1" for i in exc_list)


def test_update_stp_status_transition():
    """Verifies manual transition from EXCEPTION_QUEUE to MANUALLY_APPROVED."""
    inv = InvoiceRepository.create_invoice(
        vendor_id="VEND-OPENAI-002",
        invoice_number="INV-REV-001",
        invoice_date="2026-11-26",
        subtotal=5000.0,
        tax_rate=0.18,
        tax_amount=900.0,
        total_amount=5900.0,
        confidence_score=0.84,
        stp_status="EXCEPTION_QUEUE"
    )
    ok = InvoiceRepository.update_stp_status(inv["invoice_id"], "MANUALLY_APPROVED", "CPA verified line taxes")
    assert ok is True

    updated = InvoiceRepository.get_invoice_by_id(inv["invoice_id"])
    assert updated["stp_status"] == "MANUALLY_APPROVED"
    assert "CPA verified" in updated["notes"]


def test_create_document_record():
    """Verifies raw document upload registration."""
    doc = InvoiceRepository.create_document(
        filename="aws_invoice_nov2026.pdf",
        file_type="INVOICE",
        raw_text="Sample text content",
        confidence=0.92
    )
    assert doc["doc_id"].startswith("DOC-")
    assert doc["status"] == "PENDING"
