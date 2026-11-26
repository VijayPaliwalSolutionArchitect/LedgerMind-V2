"""
Unit Tests for Double-Entry Accounting Engine & General Ledger
==============================================================
"""

import pytest
from app.database.connection import initialize_database
from app.database.accounting_repository import (
    AccountingRepository, DoubleEntryImbalanceError, InvalidAccountError
)


@pytest.fixture(autouse=True)
def init_db():
    initialize_database()


def test_post_balanced_journal_entry():
    """Verifies recording of a balanced 3-line journal entry."""
    lines = [
        {"account_code": "5010", "direction": "DEBIT", "amount": 10000.0, "memo": "Cloud compute"},
        {"account_code": "1100", "direction": "DEBIT", "amount": 1800.0, "memo": "Input GST"},
        {"account_code": "2010", "direction": "CREDIT", "amount": 11800.0, "memo": "Trade Payable"}
    ]
    entry = AccountingRepository.post_journal_entry(
        reference_type="INVOICE_AUTO_POST",
        reference_id="INV-TEST-001",
        entry_date="2026-11-26",
        lines=lines,
        posted_by="test_suite"
    )
    assert entry["is_balanced"] is True
    assert entry["total_debit"] == 11800.0
    assert entry["total_credit"] == 11800.0
    assert entry["lines_count"] == 3


def test_post_unbalanced_journal_entry_raises_error():
    """Verifies that an unbalanced entry immediately raises DoubleEntryImbalanceError."""
    lines = [
        {"account_code": "5010", "direction": "DEBIT", "amount": 10000.0, "memo": "Expense"},
        {"account_code": "2010", "direction": "CREDIT", "amount": 9500.0, "memo": "Under-credited payable"}
    ]
    with pytest.raises(DoubleEntryImbalanceError):
        AccountingRepository.post_journal_entry(
            reference_type="MANUAL_ADJUSTMENT",
            reference_id="ADJ-FAIL-001",
            entry_date="2026-11-26",
            lines=lines
        )


def test_post_entry_with_invalid_account_code():
    """Verifies posting to a non-existent account raises InvalidAccountError."""
    lines = [
        {"account_code": "9999", "direction": "DEBIT", "amount": 500.0, "memo": "Bogus account"},
        {"account_code": "1010", "direction": "CREDIT", "amount": 500.0, "memo": "Bank"}
    ]
    with pytest.raises(InvalidAccountError):
        AccountingRepository.post_journal_entry(
            reference_type="MANUAL_ADJUSTMENT",
            reference_id="ADJ-FAIL-002",
            entry_date="2026-11-26",
            lines=lines
        )


def test_post_entry_with_non_positive_amount():
    """Verifies negative or zero amounts are rejected."""
    lines = [
        {"account_code": "5010", "direction": "DEBIT", "amount": -100.0, "memo": "Negative debit"},
        {"account_code": "2010", "direction": "CREDIT", "amount": -100.0, "memo": "Negative credit"}
    ]
    with pytest.raises(ValueError):
        AccountingRepository.post_journal_entry(
            reference_type="MANUAL_ADJUSTMENT",
            reference_id="ADJ-FAIL-003",
            entry_date="2026-11-26",
            lines=lines
        )


def test_trial_balance_equilibrium():
    """Verifies Trial Balance confirms systemic equilibrium (Total Debits == Total Credits)."""
    # Post a balanced entry
    lines = [
        {"account_code": "5020", "direction": "DEBIT", "amount": 5000.0, "memo": "AI API spend"},
        {"account_code": "1010", "direction": "CREDIT", "amount": 5000.0, "memo": "Paid from Bank"}
    ]
    AccountingRepository.post_journal_entry(
        reference_type="PAYMENT_SETTLEMENT",
        reference_id="SETTLE-001",
        entry_date="2026-11-26",
        lines=lines
    )

    tb = AccountingRepository.get_trial_balance()
    assert tb["is_balanced"] is True
    assert tb["delta"] == 0.0
    assert tb["total_debits"] == tb["total_credits"]
    assert len(tb["accounts"]) > 0


def test_get_journal_entries_nested_lines():
    """Verifies retrieval of journal entries includes nested lines with account names."""
    lines = [
        {"account_code": "5030", "direction": "DEBIT", "amount": 2500.0, "memo": "Audit fee"},
        {"account_code": "2010", "direction": "CREDIT", "amount": 2500.0, "memo": "Payable"}
    ]
    created = AccountingRepository.post_journal_entry(
        reference_type="INVOICE_AUTO_POST",
        reference_id="INV-AUDIT-01",
        entry_date="2026-11-26",
        lines=lines
    )
    entries = AccountingRepository.get_journal_entries(limit=10)
    target = next((e for e in entries if e["entry_id"] == created["entry_id"]), None)
    assert target is not None
    assert len(target["lines"]) == 2
    assert target["lines"][0]["account_name"] is not None
