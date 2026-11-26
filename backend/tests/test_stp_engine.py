"""
Unit Tests for Straight-Through Processing (STP) Engine
=======================================================
"""

import pytest
from app.finance.stp_engine import STPEngine


def test_stp_qualifies_high_confidence_clean_invoice():
    """Verifies high confidence, valid GSTIN, correct math invoice qualifies for AUTO_POSTED."""
    field_confs = {
        "invoice_number": 0.96,
        "total_amount": 0.98,
        "invoice_date": 0.92,
        "subtotal": 0.95
    }
    res = STPEngine.evaluate(
        overall_confidence=0.95,
        field_confidences=field_confs,
        subtotal=10000.0,
        tax_rate=0.18,
        tax_amount=1800.0,
        total_amount=11800.0,
        vendor_gstin="27AABCA1234F1Z5",
        is_known_vendor=True
    )
    assert res["is_stp_qualified"] is True
    assert res["stp_status"] == "AUTO_POSTED"
    assert len(res["flags"]) == 0


def test_stp_rejects_low_overall_confidence():
    """Verifies confidence below 0.90 is routed to EXCEPTION_QUEUE."""
    field_confs = {
        "invoice_number": 0.88,
        "total_amount": 0.89,
        "invoice_date": 0.86,
        "subtotal": 0.87
    }
    res = STPEngine.evaluate(
        overall_confidence=0.82,  # Below 0.90
        field_confidences=field_confs,
        subtotal=10000.0,
        tax_rate=0.18,
        tax_amount=1800.0,
        total_amount=11800.0,
        vendor_gstin="27AABCA1234F1Z5",
        is_known_vendor=True
    )
    assert res["is_stp_qualified"] is False
    assert res["stp_status"] == "EXCEPTION_QUEUE"
    assert any("below STP threshold" in f for f in res["flags"])


def test_stp_rejects_when_critical_field_confidence_is_low():
    """Verifies single low critical field (e.g. invoice_number) triggers exception queue."""
    field_confs = {
        "invoice_number": 0.65,  # Low!
        "total_amount": 0.98,
        "invoice_date": 0.95,
        "subtotal": 0.95
    }
    res = STPEngine.evaluate(
        overall_confidence=0.91,
        field_confidences=field_confs,
        subtotal=10000.0,
        tax_rate=0.18,
        tax_amount=1800.0,
        total_amount=11800.0,
        vendor_gstin="27AABCA1234F1Z5",
        is_known_vendor=True
    )
    assert res["is_stp_qualified"] is False
    assert res["stp_status"] == "EXCEPTION_QUEUE"
    assert any("invoice_number" in f for f in res["flags"])


def test_stp_rejects_invalid_gstin():
    """Verifies tax failure triggers exception queue even if OCR confidence is high."""
    field_confs = {"invoice_number": 0.99, "total_amount": 0.99, "invoice_date": 0.99, "subtotal": 0.99}
    res = STPEngine.evaluate(
        overall_confidence=0.99,
        field_confidences=field_confs,
        subtotal=10000.0,
        tax_rate=0.18,
        tax_amount=1800.0,
        total_amount=11800.0,
        vendor_gstin="MALFORMED_GSTIN",
        is_known_vendor=True
    )
    assert res["is_stp_qualified"] is False
    assert any("Tax compliance failed" in f for f in res["flags"])


def test_stp_rejects_arithmetic_mismatch():
    """Verifies calculation discrepancy triggers exception queue."""
    field_confs = {"invoice_number": 0.99, "total_amount": 0.99, "invoice_date": 0.99, "subtotal": 0.99}
    res = STPEngine.evaluate(
        overall_confidence=0.99,
        field_confidences=field_confs,
        subtotal=10000.0,
        tax_rate=0.18,
        tax_amount=500.0,  # Wrong tax!
        total_amount=10500.0,
        vendor_gstin="27AABCA1234F1Z5",
        is_known_vendor=True
    )
    assert res["is_stp_qualified"] is False
    assert any("arithmetic mismatch" in f for f in res["flags"])


def test_stp_rejects_unknown_vendor():
    """Verifies unverified vendor triggers exception queue."""
    field_confs = {"invoice_number": 0.99, "total_amount": 0.99, "invoice_date": 0.99, "subtotal": 0.99}
    res = STPEngine.evaluate(
        overall_confidence=0.99,
        field_confidences=field_confs,
        subtotal=10000.0,
        tax_rate=0.18,
        tax_amount=1800.0,
        total_amount=11800.0,
        vendor_gstin="27AABCA1234F1Z5",
        is_known_vendor=False
    )
    assert res["is_stp_qualified"] is False
    assert any("Vendor is unknown" in f for f in res["flags"])
