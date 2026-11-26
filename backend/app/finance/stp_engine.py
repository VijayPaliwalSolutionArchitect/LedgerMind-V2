"""
Straight-Through Processing (STP) Confidence Engine
===================================================
Autonomous decision engine evaluating whether an extracted invoice
qualifies for immediate Straight-Through Posting to General Ledger
or requires human triage in the Exception Queue.
"""

from typing import Dict, Any, List
from app.config.settings import settings
from app.finance.tax_validator import TaxValidator


class STPEngine:
    """Evaluates multi-factor confidence criteria to classify invoice processing pathway."""

    @classmethod
    def evaluate(
        cls,
        overall_confidence: float,
        field_confidences: Dict[str, float],
        subtotal: float,
        tax_rate: float,
        tax_amount: float,
        total_amount: float,
        vendor_gstin: str,
        is_known_vendor: bool = True
    ) -> Dict[str, Any]:
        """
        Applies STP gate rules:
        Rule 1: overall_confidence >= settings.stp_confidence_threshold (0.90)
        Rule 2: all critical fields (invoice_number, total, date) >= stp_min_field_confidence (0.85)
        Rule 3: GSTIN must be statutory valid format
        Rule 4: Math integrity must pass (tax diff <= 0.05 and total diff <= 0.05)
        Rule 5: Vendor must exist in active vendors master
        """
        flags: List[str] = []

        # 1. Overall Confidence Check
        if overall_confidence < settings.stp_confidence_threshold:
            flags.append(f"Overall confidence {overall_confidence:.2f} is below STP threshold {settings.stp_confidence_threshold:.2f}")

        # 2. Critical Field Confidence Checks
        critical_fields = ["invoice_number", "total_amount", "invoice_date", "subtotal"]
        for field in critical_fields:
            conf = field_confidences.get(field, 0.0)
            if conf < settings.stp_min_field_confidence:
                flags.append(f"Field '{field}' confidence {conf:.2f} is below min threshold {settings.stp_min_field_confidence:.2f}")

        # 3. GSTIN Check
        gstin_valid, gstin_err = TaxValidator.validate_gstin(vendor_gstin)
        if not gstin_valid:
            flags.append(f"Tax compliance failed: {gstin_err}")

        # 4. Arithmetic Check
        math_check = TaxValidator.verify_invoice_math(subtotal, tax_rate, tax_amount, total_amount)
        if not math_check["is_valid"]:
            flags.extend(math_check["error_reasons"])

        # 5. Vendor Whitelist Check
        if not is_known_vendor:
            flags.append("Vendor is unknown or not active in master directory")

        is_stp_qualified = len(flags) == 0
        stp_status = "AUTO_POSTED" if is_stp_qualified else "EXCEPTION_QUEUE"

        return {
            "is_stp_qualified": is_stp_qualified,
            "stp_status": stp_status,
            "overall_confidence": overall_confidence,
            "threshold": settings.stp_confidence_threshold,
            "flags": flags,
            "math_verified": math_check["is_valid"]
        }
