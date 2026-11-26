"""
Layout-Aware Document & Invoice Extraction Parser
=================================================
Simulates layout-aware OCR extraction (e.g. DocTR / Azure Form Recognizer / LayoutLM)
extracting header key-values, line items table, statutory tax numbers, and confidence metrics.
"""

from typing import Dict, Any, List, Optional
import re
from datetime import datetime


class OCRParser:
    """Extracts structured invoice entities and confidence scores from document payloads."""

    @classmethod
    def parse_invoice_text(cls, raw_text: str, filename: str = "document.pdf") -> Dict[str, Any]:
        """
        Parses unstructured text or synthetic OCR payload into structured invoice data.
        Returns extracted fields with per-field confidence ratings.
        """
        # Default extraction dictionary
        parsed: Dict[str, Any] = {
            "filename": filename,
            "vendor_name": "Unknown Vendor",
            "vendor_gstin": "",
            "invoice_number": "",
            "invoice_date": datetime.now().strftime("%Y-%m-%d"),
            "subtotal": 0.0,
            "tax_rate": 0.18,
            "tax_amount": 0.0,
            "total_amount": 0.0,
            "line_items": [],
            "field_confidences": {},
            "overall_confidence": 0.95
        }

        # 1. Regex Match for GSTIN: 2 digits + 5 letters + 4 digits + 1 letter + 1 char + Z + 1 char
        gstin_match = re.search(r"\b([0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1})\b", raw_text)
        if gstin_match:
            parsed["vendor_gstin"] = gstin_match.group(1)
            parsed["field_confidences"]["vendor_gstin"] = 0.98
        else:
            parsed["field_confidences"]["vendor_gstin"] = 0.40

        # 2. Invoice Number Extraction
        inv_no_match = re.search(r"(?:Invoice\s*(?:No|Number|#)[\s:]*)([A-Z0-9\-_]+)", raw_text, re.IGNORECASE)
        if inv_no_match:
            parsed["invoice_number"] = inv_no_match.group(1)
            parsed["field_confidences"]["invoice_number"] = 0.95
        else:
            parsed["invoice_number"] = f"INV-{datetime.now().strftime('%Y%m%d%H%M')}"
            parsed["field_confidences"]["invoice_number"] = 0.70

        # Date Extraction
        date_match = re.search(r"(?:Date)[\s:]*([0-9]{4}-[0-9]{2}-[0-9]{2}|[0-9]{2}/[0-9]{2}/[0-9]{4})", raw_text, re.IGNORECASE)
        if date_match:
            parsed["invoice_date"] = date_match.group(1)
            parsed["field_confidences"]["invoice_date"] = 0.95
        else:
            parsed["invoice_date"] = datetime.now().strftime("%Y-%m-%d")
            parsed["field_confidences"]["invoice_date"] = 0.90

        # 3. Subtotal, Tax, Total Amounts
        sub_match = re.search(r"(?:Subtotal|Taxable\s*Amount)[\s:]*([0-9,]+\.?[0-9]*)", raw_text, re.IGNORECASE)
        tax_match = re.search(r"(?:GST|Tax\s*Amount)[\s:]*([0-9,]+\.?[0-9]*)", raw_text, re.IGNORECASE)
        total_match = re.search(r"(?:Total|Grand\s*Total|Amount\s*Due)[\s:]*([0-9,]+\.?[0-9]*)", raw_text, re.IGNORECASE)

        if sub_match:
            parsed["subtotal"] = float(sub_match.group(1).replace(",", ""))
            parsed["field_confidences"]["subtotal"] = 0.94
        else:
            parsed["subtotal"] = 1000.0
            parsed["field_confidences"]["subtotal"] = 0.65

        if tax_match:
            parsed["tax_amount"] = float(tax_match.group(1).replace(",", ""))
            parsed["field_confidences"]["tax_amount"] = 0.93
        else:
            parsed["tax_amount"] = round(parsed["subtotal"] * 0.18, 2)
            parsed["field_confidences"]["tax_amount"] = 0.70

        if total_match:
            parsed["total_amount"] = float(total_match.group(1).replace(",", ""))
            parsed["field_confidences"]["total_amount"] = 0.97
        else:
            parsed["total_amount"] = round(parsed["subtotal"] + parsed["tax_amount"], 2)
            parsed["field_confidences"]["total_amount"] = 0.70

        # Compute overall confidence as arithmetic mean of extracted fields
        confs = list(parsed["field_confidences"].values())
        parsed["overall_confidence"] = round(sum(confs) / len(confs), 2) if confs else 0.50

        # Baseline sample line item
        parsed["line_items"] = [
            {
                "description": "Standard Professional / Technical Services",
                "hsn_sac_code": "998311",
                "quantity": 1.0,
                "unit_price": parsed["subtotal"],
                "line_total": parsed["subtotal"],
                "tax_rate": 0.18,
                "tax_amount": parsed["tax_amount"],
                "gl_account_code": "5010"
            }
        ]

        return parsed
