"""
Indian GSTIN, PAN, and Tax Arithmetic Integrity Validator
=========================================================
Strict statutory tax validation for invoice extraction:
1. Indian GSTIN regex syntax: 2 digits (State Code) + 5 letters + 4 digits + 1 letter (PAN) + 1 entity num + 1 'Z' + 1 checksum
2. PAN regex syntax: 5 letters + 4 digits + 1 letter
3. Mathematical tax assertion: Subtotal * Tax_Rate == Tax_Amount (+/- $0.05 rounding tolerance)
4. Total assertion: Subtotal + Tax_Amount == Total_Amount (+/- $0.05 tolerance)
"""

import re
from typing import Dict, Any, Tuple


# Statutory Indian GSTIN regex pattern (15 characters)
GSTIN_REGEX = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$")

# Indian Permanent Account Number (PAN) regex pattern (10 characters)
PAN_REGEX = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$")


class TaxValidationError(Exception):
    """Raised when statutory tax or arithmetic integrity fails."""
    pass


class TaxValidator:
    """Validates tax identifiers and verifies mathematical consistency across invoice figures."""

    @staticmethod
    def validate_gstin(gstin: str) -> Tuple[bool, str]:
        """
        Validates Indian 15-digit GSTIN.
        Returns: (is_valid: bool, error_message: str)
        """
        if not gstin:
            return False, "GSTIN cannot be empty"
        
        clean_gstin = gstin.strip().upper()
        if len(clean_gstin) != 15:
            return False, f"GSTIN must be exactly 15 characters, got {len(clean_gstin)}"

        if not GSTIN_REGEX.match(clean_gstin):
            return False, f"Invalid GSTIN format: '{clean_gstin}'. Must match pattern 22AAAAA0000A1Z5"

        # State code check (01 to 37 are Indian states and UTs, 97/99 for other territories)
        state_code = int(clean_gstin[:2])
        if state_code < 1 or (state_code > 37 and state_code not in (97, 99)):
            return False, f"Invalid state code in GSTIN: {state_code}"

        return True, "Valid GSTIN"

    @staticmethod
    def validate_pan(pan: str) -> Tuple[bool, str]:
        """
        Validates Indian 10-digit PAN.
        Returns: (is_valid: bool, error_message: str)
        """
        if not pan:
            return False, "PAN cannot be empty"
        
        clean_pan = pan.strip().upper()
        if len(clean_pan) != 10:
            return False, f"PAN must be exactly 10 characters, got {len(clean_pan)}"

        if not PAN_REGEX.match(clean_pan):
            return False, f"Invalid PAN format: '{clean_pan}'. Must match pattern AAAAA0000A"

        return True, "Valid PAN"

    @staticmethod
    def extract_pan_from_gstin(gstin: str) -> str:
        """Derives the 10-character PAN embedded within a 15-character GSTIN."""
        valid, _ = TaxValidator.validate_gstin(gstin)
        if not valid:
            raise ValueError(f"Cannot extract PAN from invalid GSTIN '{gstin}'")
        return gstin[2:12]

    @staticmethod
    def verify_invoice_math(
        subtotal: float,
        tax_rate: float,
        tax_amount: float,
        total_amount: float,
        tolerance: float = 0.05
    ) -> Dict[str, Any]:
        """
        Verifies arithmetic truth:
        1. expected_tax = subtotal * tax_rate
        2. expected_total = subtotal + tax_amount
        """
        sub = round(float(subtotal), 2)
        rate = float(tax_rate)
        tax = round(float(tax_amount), 2)
        tot = round(float(total_amount), 2)

        expected_tax = round(sub * rate, 2)
        tax_diff = abs(expected_tax - tax)
        tax_math_valid = tax_diff <= tolerance

        expected_total = round(sub + tax, 2)
        total_diff = abs(expected_total - tot)
        total_math_valid = total_diff <= tolerance

        is_valid = tax_math_valid and total_math_valid

        reasons = []
        if not tax_math_valid:
            reasons.append(f"Tax arithmetic mismatch: expected {expected_tax} (subtotal {sub} * {rate}), got {tax}")
        if not total_math_valid:
            reasons.append(f"Total arithmetic mismatch: expected {expected_total} (subtotal {sub} + tax {tax}), got {tot}")

        return {
            "is_valid": is_valid,
            "tax_diff": tax_diff,
            "total_diff": total_diff,
            "expected_tax": expected_tax,
            "expected_total": expected_total,
            "error_reasons": reasons
        }
