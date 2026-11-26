"""
LedgerMind-V2 Hard Release Evals Suite
======================================
Autonomous certification across 4 non-negotiable enterprise financial gates:
- Gate 1: Double-Entry Zero Imbalance Assertion (100% equilibrium across all postings)
- Gate 2: Statutory GSTIN & Tax Arithmetic Validation Precision (>= 98%)
- Gate 3: Straight-Through Processing (STP) Confidence Routing Accuracy (100%)
- Gate 4: Three-Way Bank Reconciliation Precision (100% determinism)
"""

import sys
import os

# Add backend to sys.path so app modules resolve cleanly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.database.connection import initialize_database
from app.database.accounting_repository import AccountingRepository, DoubleEntryImbalanceError
from app.finance.tax_validator import TaxValidator
from app.finance.stp_engine import STPEngine
from app.reconciliation.three_way_matcher import ThreeWayMatcher
from app.database.invoice_repository import InvoiceRepository


def run_gate_1_double_entry_balance():
    """Gate 1: Asserts zero imbalance tolerance across 50 simulated journal postings."""
    print("\n--- Gate 1: Double-Entry Zero Imbalance Assertion ---")
    initialize_database()

    # Test 30 valid balanced postings
    balanced_passes = 0
    for i in range(30):
        debit_amt = 1000.0 + (i * 250.0)
        lines = [
            {"account_code": "5010", "direction": "DEBIT", "amount": debit_amt, "memo": f"Test debit {i}"},
            {"account_code": "2010", "direction": "CREDIT", "amount": debit_amt, "memo": f"Test credit {i}"}
        ]
        res = AccountingRepository.post_journal_entry(
            reference_type="MANUAL_ADJUSTMENT",
            reference_id=f"EVAL-JE-{i}",
            entry_date="2026-11-26",
            lines=lines
        )
        if res["is_balanced"]:
            balanced_passes += 1

    # Test 20 deliberately unbalanced postings (must be rejected)
    rejection_passes = 0
    for i in range(20):
        lines = [
            {"account_code": "5010", "direction": "DEBIT", "amount": 1000.0, "memo": "Imbalanced"},
            {"account_code": "2010", "direction": "CREDIT", "amount": 900.0, "memo": "Deficit"}
        ]
        try:
            AccountingRepository.post_journal_entry(
                reference_type="MANUAL_ADJUSTMENT",
                reference_id=f"EVAL-JE-FAIL-{i}",
                entry_date="2026-11-26",
                lines=lines
            )
        except DoubleEntryImbalanceError:
            rejection_passes += 1

    tb = AccountingRepository.get_trial_balance()
    score = (balanced_passes + rejection_passes) / 50.0
    passed = (score == 1.0) and tb["is_balanced"]

    print(f"Balanced Entries Posted: {balanced_passes}/30")
    print(f"Imbalanced Entries Intercepted: {rejection_passes}/20")
    print(f"Trial Balance Delta: {tb['delta']:.4f} (Equilibrium: {tb['is_balanced']})")
    print(f"Gate 1 Score: {score*100:.1f}% -> {'PASSED 🟢' if passed else 'FAILED 🔴'}")
    return passed


def run_gate_2_gstin_and_tax_arithmetic():
    """Gate 2: Statutory Indian GSTIN and Tax Math Verification Precision."""
    print("\n--- Gate 2: Statutory GSTIN & Tax Math Verification ---")
    test_cases = [
        # Valid GSTINs
        ("27AABCA1234F1Z5", True),
        ("07AABCO5678M1ZQ", True),
        ("29AABCK9012N1Z8", True),
        ("33AABCD3456P1Z1", True),
        ("19AABCS1234E1Z3", True),
        ("06AABCT9988D1Z2", True),
        # Invalid GSTINs
        ("88AABCA1234F1Z5", False),  # Invalid state 88
        ("00AABCA1234F1Z5", False),  # State 00 invalid
        ("27AABCA1234F1Z", False),   # Too short
        ("27AABCA1234F1Z55", False), # Too long
        ("XXAABCA1234F1Z5", False),  # Non-digit state
        ("", False)
    ]
    correct_gstin = 0
    for g, exp in test_cases:
        valid, _ = TaxValidator.validate_gstin(g)
        if valid == exp:
            correct_gstin += 1

    math_cases = [
        (10000.0, 0.18, 1800.0, 11800.0, True),
        (50000.0, 0.18, 9000.0, 59000.0, True),
        (1250.50, 0.18, 225.09, 1475.59, True),
        (10000.0, 0.18, 1200.0, 11200.0, False), # Wrong tax
        (10000.0, 0.18, 1800.0, 12500.0, False), # Wrong total
    ]
    correct_math = 0
    for sub, rate, tax, tot, exp in math_cases:
        res = TaxValidator.verify_invoice_math(sub, rate, tax, tot)
        if res["is_valid"] == exp:
            correct_math += 1

    total_checks = len(test_cases) + len(math_cases)
    passed_checks = correct_gstin + correct_math
    score = passed_checks / total_checks
    passed = score >= 0.98

    print(f"GSTIN Format Accuracy: {correct_gstin}/{len(test_cases)}")
    print(f"Tax Arithmetic Accuracy: {correct_math}/{len(math_cases)}")
    print(f"Gate 2 Score: {score*100:.1f}% -> {'PASSED 🟢' if passed else 'FAILED 🔴'}")
    return passed


def run_gate_3_stp_confidence_routing():
    """Gate 3: Straight-Through Processing (STP) Decision Precision."""
    print("\n--- Gate 3: Straight-Through Processing (STP) Gating ---")
    scenarios = [
        # Scenario 1: Clean high confidence invoice -> AUTO_POSTED
        {
            "overall_conf": 0.96,
            "fields": {"invoice_number": 0.95, "total_amount": 0.98, "invoice_date": 0.92, "subtotal": 0.95},
            "subtotal": 10000.0, "tax_rate": 0.18, "tax": 1800.0, "total": 11800.0,
            "gstin": "27AABCA1234F1Z5", "known": True, "expected": "AUTO_POSTED"
        },
        # Scenario 2: Low overall confidence -> EXCEPTION_QUEUE
        {
            "overall_conf": 0.81,
            "fields": {"invoice_number": 0.90, "total_amount": 0.90, "invoice_date": 0.90, "subtotal": 0.90},
            "subtotal": 10000.0, "tax_rate": 0.18, "tax": 1800.0, "total": 11800.0,
            "gstin": "27AABCA1234F1Z5", "known": True, "expected": "EXCEPTION_QUEUE"
        },
        # Scenario 3: Bad critical field confidence -> EXCEPTION_QUEUE
        {
            "overall_conf": 0.93,
            "fields": {"invoice_number": 0.60, "total_amount": 0.95, "invoice_date": 0.95, "subtotal": 0.95},
            "subtotal": 10000.0, "tax_rate": 0.18, "tax": 1800.0, "total": 11800.0,
            "gstin": "27AABCA1234F1Z5", "known": True, "expected": "EXCEPTION_QUEUE"
        },
        # Scenario 4: Tax math mismatch -> EXCEPTION_QUEUE
        {
            "overall_conf": 0.98,
            "fields": {"invoice_number": 0.98, "total_amount": 0.98, "invoice_date": 0.98, "subtotal": 0.98},
            "subtotal": 10000.0, "tax_rate": 0.18, "tax": 500.0, "total": 10500.0,
            "gstin": "27AABCA1234F1Z5", "known": True, "expected": "EXCEPTION_QUEUE"
        },
        # Scenario 5: Unknown vendor -> EXCEPTION_QUEUE
        {
            "overall_conf": 0.98,
            "fields": {"invoice_number": 0.98, "total_amount": 0.98, "invoice_date": 0.98, "subtotal": 0.98},
            "subtotal": 10000.0, "tax_rate": 0.18, "tax": 1800.0, "total": 11800.0,
            "gstin": "27AABCA1234F1Z5", "known": False, "expected": "EXCEPTION_QUEUE"
        }
    ]
    correct = 0
    for sc in scenarios:
        res = STPEngine.evaluate(
            overall_confidence=sc["overall_conf"],
            field_confidences=sc["fields"],
            subtotal=sc["subtotal"],
            tax_rate=sc["tax_rate"],
            tax_amount=sc["tax"],
            total_amount=sc["total"],
            vendor_gstin=sc["gstin"],
            is_known_vendor=sc["known"]
        )
        if res["stp_status"] == sc["expected"]:
            correct += 1

    score = correct / len(scenarios)
    passed = score == 1.0
    print(f"STP Routing Accuracy: {correct}/{len(scenarios)}")
    print(f"Gate 3 Score: {score*100:.1f}% -> {'PASSED 🟢' if passed else 'FAILED 🔴'}")
    return passed


def run_gate_4_three_way_reconciliation():
    """Gate 4: Deterministic 3-Way Reconciliation Matching Precision."""
    print("\n--- Gate 4: Three-Way Bank Reconciliation Precision ---")
    initialize_database()
    import uuid

    inv = InvoiceRepository.create_invoice(
        vendor_id="VEND-AWS-001",
        invoice_number=f"EVAL-INV-REC-{uuid.uuid4().hex[:6].upper()}",
        invoice_date="2026-11-26",
        subtotal=50000.0,
        tax_rate=0.18,
        tax_amount=9000.0,
        total_amount=59000.0,
        confidence_score=0.98,
        stp_status="AUTO_POSTED"
    )
    inv_id = inv["invoice_id"]

    rec_tests = [
        # 1. Perfect 3-Way
        {"inv_amt": 59000.0, "po": "PO-EVAL-01", "po_amt": 59000.0, "b_amt": 59000.0, "expected": "PERFECT_3WAY"},
        # 2. PO Missing
        {"inv_amt": 59000.0, "po": None, "po_amt": None, "b_amt": 59000.0, "expected": "PO_MISSING"},
        # 3. Bank Txn Missing
        {"inv_amt": 59000.0, "po": "PO-EVAL-01", "po_amt": 59000.0, "b_amt": None, "expected": "BANK_TXN_MISSING"},
        # 4. Variance / Mismatch
        {"inv_amt": 59000.0, "po": "PO-EVAL-01", "po_amt": 55000.0, "b_amt": 59000.0, "expected": "AMOUNT_MISMATCH"}
    ]

    correct = 0
    for t in rec_tests:
        res = ThreeWayMatcher.match(
            invoice_id=inv_id,
            invoice_amount=t["inv_amt"],
            po_number=t["po"],
            po_amount=t["po_amt"],
            bank_amount=t["b_amt"]
        )
        if res["status"] == t["expected"]:
            correct += 1

    score = correct / len(rec_tests)
    passed = score == 1.0
    print(f"3-Way Reconciliation Accuracy: {correct}/{len(rec_tests)}")
    print(f"Gate 4 Score: {score*100:.1f}% -> {'PASSED 🟢' if passed else 'FAILED 🔴'}")
    return passed


def main():
    print("=" * 70)
    print("  LEDGERMIND-V2 HARD RELEASE EVALS HARNESS")
    print("=" * 70)

    g1 = run_gate_1_double_entry_balance()
    g2 = run_gate_2_gstin_and_tax_arithmetic()
    g3 = run_gate_3_stp_confidence_routing()
    g4 = run_gate_4_three_way_reconciliation()

    all_passed = g1 and g2 and g3 and g4
    print("\n" + "=" * 70)
    if all_passed:
        print("  ALL 4 HARD EVAL GATES PASSED (100%) - CERTIFIED FOR PRODUCTION 🟢")
        print("=" * 70)
        sys.exit(0)
    else:
        print("  EVALS FAILED - RELEASE GATE INTERCEPTED 🔴")
        print("=" * 70)
        sys.exit(1)


if __name__ == "__main__":
    main()
