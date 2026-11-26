"""
FastAPI HTTP Endpoint Integration Tests
========================================
Comprehensive API surface validation: invoices, journal, reconciliation, vendors, admin.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.connection import initialize_database


@pytest.fixture(scope="module")
def client():
    initialize_database()
    return TestClient(app)


def test_root_endpoint(client):
    """GET / should return service name and OPERATIONAL status."""
    res = client.get("/")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "OPERATIONAL"
    assert data["port"] == 8098


def test_admin_health_endpoint(client):
    """GET /api/admin/health should return 200 healthy."""
    res = client.get("/api/admin/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


def test_admin_stats_endpoint(client):
    """GET /api/admin/stats should return aggregated system metrics."""
    res = client.get("/api/admin/stats")
    assert res.status_code == 200
    data = res.json()
    assert "invoices" in data
    assert "journal" in data
    assert "reconciliation" in data
    assert "llm_spend" in data


def test_admin_audit_logs_endpoint(client):
    """GET /api/admin/audit-logs should return audit trail."""
    res = client.get("/api/admin/audit-logs")
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_list_vendors_endpoint(client):
    """GET /api/vendors should return seed vendors."""
    res = client.get("/api/vendors")
    assert res.status_code == 200
    vendors = res.json()
    assert len(vendors) >= 4
    assert any(v["vendor_id"] == "VEND-AWS-001" for v in vendors)


def test_create_vendor_valid_gstin(client):
    """POST /api/vendors should create a vendor with valid GSTIN."""
    payload = {
        "vendor_id": "VEND-FLIPKART-01",
        "name": "Flipkart Internet Pvt Ltd",
        "legal_name": "Flipkart Internet Private Limited",
        "gstin": "29AABCF1234M1Z2",
        "email": "vendor@flipkart.com",
        "payment_terms_days": 30,
        "default_expense_account": "5040"
    }
    res = client.post("/api/vendors", json=payload)
    assert res.status_code == 200
    assert res.json()["vendor_id"] == "VEND-FLIPKART-01"


def test_create_vendor_invalid_gstin_returns_400(client):
    """POST /api/vendors with invalid GSTIN should return 400 Bad Request."""
    payload = {
        "vendor_id": "VEND-BAD-01",
        "name": "Bad Vendor",
        "legal_name": "Bad Vendor LLC",
        "gstin": "INVALID_GSTIN_123"
    }
    res = client.post("/api/vendors", json=payload)
    assert res.status_code == 400
    assert "GSTIN validation error" in res.json()["detail"]


def test_validate_gstin_endpoint(client):
    """POST /api/vendors/validate-gstin checks GSTIN syntax."""
    res = client.post("/api/vendors/validate-gstin", json={"gstin": "27AABCA1234F1Z5"})
    assert res.status_code == 200
    data = res.json()
    assert data["is_valid"] is True
    assert data["derived_pan"] == "AABCA1234F"


def test_process_invoice_auto_posted(client):
    """POST /api/invoices/process should auto-post clean invoice to GL."""
    payload = {
        "vendor_id": "VEND-AWS-001",
        "invoice_number": "AWS-APICHECK-001",
        "invoice_date": "2026-11-26",
        "subtotal": 10000.0,
        "tax_rate": 0.18,
        "tax_amount": 1800.0,
        "total_amount": 11800.0,
        "vendor_gstin": "27AABCA1234F1Z5"
    }
    res = client.post("/api/invoices/process", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["invoice"]["stp_status"] == "AUTO_POSTED"
    assert data["stp_evaluation"]["is_stp_qualified"] is True
    assert data["journal_entry"] is not None
    assert data["journal_entry"]["is_balanced"] is True


def test_process_invoice_with_raw_text(client):
    """POST /api/invoices/process with raw OCR text."""
    raw = """
    Tax Invoice - OpenAI Ireland Ltd
    GSTIN: 07AABCO5678M1ZQ
    Invoice Number: OAI-99120
    Date: 2026-11-26
    Taxable Amount: 20000.00
    GST: 3600.00
    Grand Total: 23600.00
    """
    payload = {
        "vendor_id": "VEND-OPENAI-002",
        "raw_text": raw
    }
    res = client.post("/api/invoices/process", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["invoice"]["stp_status"] == "AUTO_POSTED"


def test_process_invoice_unknown_vendor_returns_404(client):
    """POST /api/invoices/process with unknown vendor returns 404."""
    payload = {
        "vendor_id": "VEND-NON-EXISTENT",
        "subtotal": 1000.0
    }
    res = client.post("/api/invoices/process", json=payload)
    assert res.status_code == 404


def test_get_invoice_by_id(client):
    """GET /api/invoices/{id} returns invoice details."""
    # First create
    p = {
        "vendor_id": "VEND-AWS-001",
        "invoice_number": "AWS-GET-001",
        "subtotal": 5000.0,
        "tax_rate": 0.18,
        "tax_amount": 900.0,
        "total_amount": 5900.0
    }
    post_res = client.post("/api/invoices/process", json=p)
    inv_id = post_res.json()["invoice"]["invoice_id"]

    get_res = client.get(f"/api/invoices/{inv_id}")
    assert get_res.status_code == 200
    assert get_res.json()["invoice_id"] == inv_id


def test_get_invoice_not_found(client):
    """GET /api/invoices/INV-NON-EXISTENT returns 404."""
    res = client.get("/api/invoices/INV-BOGUS-999")
    assert res.status_code == 404


def test_handle_exception_action_approve(client):
    """POST /api/invoices/{id}/exception-action manual approval."""
    # Create low confidence invoice (bad tax)
    p = {
        "vendor_id": "VEND-AWS-001",
        "invoice_number": "AWS-EXC-ACTION",
        "subtotal": 10000.0,
        "tax_rate": 0.18,
        "tax_amount": 500.0,  # Bad tax forces to EXCEPTION_QUEUE
        "total_amount": 10500.0
    }
    res = client.post("/api/invoices/process", json=p)
    inv_id = res.json()["invoice"]["invoice_id"]

    act_res = client.post(f"/api/invoices/{inv_id}/exception-action", json={"action": "APPROVE", "notes": "CPA override"})
    assert act_res.status_code == 200
    assert act_res.json()["new_status"] == "MANUALLY_APPROVED"


def test_handle_exception_action_reject(client):
    """POST /api/invoices/{id}/exception-action rejection."""
    p = {
        "vendor_id": "VEND-AWS-001",
        "invoice_number": "AWS-REJ-01",
        "subtotal": 1000.0,
        "tax_rate": 0.18,
        "tax_amount": 50.0,
        "total_amount": 1050.0
    }
    res = client.post("/api/invoices/process", json=p)
    inv_id = res.json()["invoice"]["invoice_id"]

    act_res = client.post(f"/api/invoices/{inv_id}/exception-action", json={"action": "REJECT", "notes": "Duplicate"})
    assert act_res.status_code == 200
    assert act_res.json()["new_status"] == "REJECTED"


def test_get_chart_of_accounts(client):
    """GET /api/journal/accounts returns standard chart of accounts."""
    res = client.get("/api/journal/accounts")
    assert res.status_code == 200
    accounts = res.json()
    assert len(accounts) >= 10


def test_get_trial_balance_api(client):
    """GET /api/journal/trial-balance returns systemic equilibrium."""
    res = client.get("/api/journal/trial-balance")
    assert res.status_code == 200
    data = res.json()
    assert data["is_balanced"] is True
    assert data["delta"] == 0.0


def test_post_manual_journal_entry_balanced(client):
    """POST /api/journal/entries with balanced legs returns 200."""
    payload = {
        "reference_type": "MANUAL_ADJUSTMENT",
        "reference_id": "REF-API-JE-01",
        "entry_date": "2026-11-26",
        "lines": [
            {"account_code": "5040", "direction": "DEBIT", "amount": 12000.0, "memo": "Laptops"},
            {"account_code": "1010", "direction": "CREDIT", "amount": 12000.0, "memo": "Bank"}
        ]
    }
    res = client.post("/api/journal/entries", json=payload)
    assert res.status_code == 200
    assert res.json()["is_balanced"] is True


def test_post_manual_journal_entry_unbalanced_returns_400(client):
    """POST /api/journal/entries with unbalanced legs returns 400."""
    payload = {
        "reference_type": "MANUAL_ADJUSTMENT",
        "reference_id": "REF-API-JE-FAIL",
        "entry_date": "2026-11-26",
        "lines": [
            {"account_code": "5040", "direction": "DEBIT", "amount": 12000.0, "memo": "Laptops"},
            {"account_code": "1010", "direction": "CREDIT", "amount": 10000.0, "memo": "Bank"}
        ]
    }
    res = client.post("/api/journal/entries", json=payload)
    assert res.status_code == 400
    assert "Double-entry imbalance detected" in res.json()["detail"]


def test_bank_transactions_and_reconciliation_flow(client):
    """POST bank transaction and execute 3-way match."""
    # 0. Create invoice first to satisfy foreign key constraint
    inv_res = client.post("/api/invoices/process", json={
        "vendor_id": "VEND-KPMG-003",
        "invoice_number": "INV-KPMG-REC-01",
        "subtotal": 25000.0,
        "tax_rate": 0.18,
        "tax_amount": 4500.0,
        "total_amount": 29500.0
    })
    inv_id = inv_res.json()["invoice"]["invoice_id"]

    # 1. Add bank txn
    bank_payload = {
        "bank_account_code": "1010",
        "statement_date": "2026-11-26",
        "value_date": "2026-11-26",
        "description": "KPMG Advisory payment",
        "direction": "DEBIT",
        "amount": 29500.0
    }
    b_res = client.post("/api/reconciliation/bank-transactions", json=bank_payload)
    assert b_res.status_code == 200
    txn_id = b_res.json()["txn_id"]

    # 2. Match
    match_payload = {
        "invoice_id": inv_id,
        "invoice_amount": 29500.0,
        "po_number": "PO-KPMG-2026",
        "po_amount": 29500.0,
        "bank_txn_id": txn_id,
        "bank_amount": 29500.0
    }
    m_res = client.post("/api/reconciliation/match", json=match_payload)
    assert m_res.status_code == 200
    data = m_res.json()
    assert data["status"] == "PERFECT_3WAY"
    assert data["is_perfect_3way"] is True
