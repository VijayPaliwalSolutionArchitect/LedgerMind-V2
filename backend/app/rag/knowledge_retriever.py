"""
Accounting and Tax Policy Knowledge Base Retriever (RAG)
========================================================
Retrieves authoritative accounting principles, GST compliance rules,
TDS withholding rates, and double-entry conventions for automated assistant reasoning.
"""

from typing import List, Dict, Any


class KnowledgeRetriever:
    """Static and vector-indexed retrieval over financial regulatory playbooks."""

    POLICY_CORPUS = [
        {
            "id": "POLICY-DE-001",
            "title": "Double-Entry Bookkeeping Invariance",
            "text": "Every transaction must maintain debit-credit parity. Total Debits MUST equal Total Credits. An invoice entry debits the appropriate expense account, debits Input GST Receivable, and credits Accounts Payable."
        },
        {
            "id": "POLICY-GST-002",
            "title": "Indian GST Input Tax Credit (ITC) Eligibility",
            "text": "To claim Input Tax Credit under Section 16 of the CGST Act, the recipient must possess a valid tax invoice with a compliant 15-character GSTIN, goods or services must be received, and tax charged must be remitted by the supplier."
        },
        {
            "id": "POLICY-STP-003",
            "title": "Straight-Through Processing (STP) Thresholds",
            "text": "Invoices with OCR confidence >= 0.90, zero mathematical discrepancy between subtotal, tax rate and total, and matching verified vendor master data bypass manual review and post directly to the general ledger."
        },
        {
            "id": "POLICY-REC-004",
            "title": "Three-Way Purchase Order Matching",
            "text": "Before disbursement, accounts payable systems must match the vendor invoice against the approved Purchase Order and the bank debit record. Discrepancies exceeding $0.01 trigger a payment hold."
        }
    ]

    @classmethod
    def search(cls, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Performs semantic/keyword lookup over financial compliance corpus."""
        tokens = query.lower().split()
        scored = []
        for doc in cls.POLICY_CORPUS:
            score = sum(1 for t in tokens if t in doc["text"].lower() or t in doc["title"].lower())
            if score > 0:
                scored.append((score, doc))
        
        scored.sort(key=lambda x: x[0], reverse=True)
        results = [item[1] for item in scored[:limit]]
        return results if results else cls.POLICY_CORPUS[:limit]
