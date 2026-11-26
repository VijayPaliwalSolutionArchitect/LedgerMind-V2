"""
Unit Tests for Layout-Aware OCR Parser
======================================
"""

import pytest
from app.ingestion.ocr_parser import OCRParser


def test_ocr_parser_extracts_gstin_and_invoice_number():
    """Verifies regex extraction of GSTIN, invoice number, and amounts."""
    raw_payload = """
    TAX INVOICE
    Amazon Internet Services Pvt Ltd
    GSTIN: 27AABCA1234F1Z5
    Invoice Number: AWS-INV-2026-8819
    Date: 2026-11-20
    Taxable Amount: 15,000.00
    GST: 2,700.00
    Grand Total: 17,700.00
    """
    parsed = OCRParser.parse_invoice_text(raw_payload, filename="aws_nov.pdf")
    assert parsed["vendor_gstin"] == "27AABCA1234F1Z5"
    assert parsed["invoice_number"] == "AWS-INV-2026-8819"
    assert parsed["subtotal"] == 15000.0
    assert parsed["tax_amount"] == 2700.0
    assert parsed["total_amount"] == 17700.0
    assert parsed["overall_confidence"] >= 0.90
    assert len(parsed["line_items"]) == 1


def test_ocr_parser_handles_unstructured_fallback():
    """Verifies fallback defaults when parsing degraded or noisy text."""
    raw_noisy = "Scanned receipt with unreadable characters ..."
    parsed = OCRParser.parse_invoice_text(raw_noisy, filename="noisy_scan.pdf")
    assert parsed["invoice_number"].startswith("INV-")
    assert parsed["overall_confidence"] < 0.80
    assert parsed["field_confidences"]["vendor_gstin"] <= 0.50
