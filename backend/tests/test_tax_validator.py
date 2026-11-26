"""
Unit Tests for Tax Validator (GSTIN, PAN, and Arithmetic Verification)
======================================================================
"""

import pytest
from app.finance.tax_validator import TaxValidator, GSTIN_REGEX, PAN_REGEX


def test_valid_indian_gstin():
    """Verifies valid statutory GSTIN codes pass validation."""
    valid_gstins = [
        "27AABCA1234F1Z5",  # Maharashtra
        "07AABCO5678M1ZQ",  # Delhi
        "29AABCK9012N1Z8",  # Karnataka
        "33AABCD3456P1Z1"   # Tamil Nadu
    ]
    for g in valid_gstins:
        is_valid, msg = TaxValidator.validate_gstin(g)
        assert is_valid is True
        assert msg == "Valid GSTIN"


def test_invalid_gstin_formats():
    """Verifies malformed GSTIN codes are rejected with informative errors."""
    invalid_cases = [
        ("", "GSTIN cannot be empty"),
        ("12345", "GSTIN must be exactly 15 characters"),
        ("999AABCA1234F1", "GSTIN must be exactly 15 characters"),
        ("XXAABCA1234F1Z5", "Invalid GSTIN format"),
        ("00AABCA1234F1Z5", "Invalid state code"),
        ("88AABCA1234F1Z5", "Invalid state code")
    ]
    for g, expected_substring in invalid_cases:
        is_valid, msg = TaxValidator.validate_gstin(g)
        assert is_valid is False
        assert expected_substring.lower() in msg.lower()


def test_valid_pan_format():
    """Verifies valid Indian PAN strings pass regex validation."""
    valid_pans = ["AABCA1234F", "AABCO5678M", "AABCK9012N", "BKZPP4412K"]
    for p in valid_pans:
        is_valid, msg = TaxValidator.validate_pan(p)
        assert is_valid is True
        assert msg == "Valid PAN"


def test_invalid_pan_format():
    """Verifies malformed PAN numbers are rejected."""
    invalid_cases = ["", "12345", "AABC12345F", "AABCA12345", "AABCA1234FF"]
    for p in invalid_cases:
        is_valid, msg = TaxValidator.validate_pan(p)
        assert is_valid is False


def test_extract_pan_from_valid_gstin():
    """Verifies extraction of 10-digit PAN from valid 15-digit GSTIN."""
    gstin = "27AABCA1234F1Z5"
    pan = TaxValidator.extract_pan_from_gstin(gstin)
    assert pan == "AABCA1234F"


def test_extract_pan_from_invalid_gstin_raises_value_error():
    """Verifies error raised when attempting to extract PAN from invalid GSTIN."""
    with pytest.raises(ValueError):
        TaxValidator.extract_pan_from_gstin("INVALID_GSTIN")


def test_verify_invoice_math_exact_match():
    """Verifies arithmetic integrity passes on mathematically sound invoice."""
    subtotal = 10000.0
    tax_rate = 0.18
    tax_amount = 1800.0
    total_amount = 11800.0
    res = TaxValidator.verify_invoice_math(subtotal, tax_rate, tax_amount, total_amount)
    assert res["is_valid"] is True
    assert res["tax_diff"] == 0.0
    assert res["total_diff"] == 0.0
    assert len(res["error_reasons"]) == 0


def test_verify_invoice_math_with_acceptable_rounding():
    """Verifies small 1-cent rounding difference passes within 0.05 tolerance."""
    subtotal = 999.99
    tax_rate = 0.18
    # 999.99 * 0.18 = 179.9982 -> rounded 180.00
    tax_amount = 180.00
    total_amount = 1179.99
    res = TaxValidator.verify_invoice_math(subtotal, tax_rate, tax_amount, total_amount, tolerance=0.05)
    assert res["is_valid"] is True


def test_verify_invoice_math_detects_tax_mismatch():
    """Verifies arithmetic error is flagged when tax calculation is wrong."""
    subtotal = 10000.0
    tax_rate = 0.18
    tax_amount = 2500.0  # Incorrect tax!
    total_amount = 12500.0
    res = TaxValidator.verify_invoice_math(subtotal, tax_rate, tax_amount, total_amount)
    assert res["is_valid"] is False
    assert any("Tax arithmetic mismatch" in err for err in res["error_reasons"])


def test_verify_invoice_math_detects_total_mismatch():
    """Verifies arithmetic error is flagged when grand total doesn't match subtotal + tax."""
    subtotal = 10000.0
    tax_rate = 0.18
    tax_amount = 1800.0
    total_amount = 13000.0  # Incorrect total!
    res = TaxValidator.verify_invoice_math(subtotal, tax_rate, tax_amount, total_amount)
    assert res["is_valid"] is False
    assert any("Total arithmetic mismatch" in err for err in res["error_reasons"])
