"""
Invoice and Document Repository
===============================
Handles persistence of ingested invoices, line items, STP classification,
and document lifecycle state transitions.
"""

from typing import List, Dict, Any, Optional
import uuid
from app.database.connection import db_session


class InvoiceRepository:
    """CRUD and analytical queries for invoices and OCR documents."""

    @staticmethod
    def create_document(
        filename: str,
        file_type: str,
        raw_text: str = "",
        confidence: float = 0.0,
        uploaded_by: str = "system_agent"
    ) -> Dict[str, Any]:
        """Registers a raw document in the pipeline."""
        doc_id = f"DOC-{uuid.uuid4().hex[:8].upper()}"
        with db_session() as conn:
            conn.execute("""
                INSERT INTO documents (doc_id, filename, file_type, raw_text, extraction_confidence, uploaded_by, status)
                VALUES (?, ?, ?, ?, ?, ?, 'PENDING')
            """, (doc_id, filename, file_type, raw_text, confidence, uploaded_by))
        return {"doc_id": doc_id, "filename": filename, "status": "PENDING"}

    @staticmethod
    def create_invoice(
        vendor_id: str,
        invoice_number: str,
        invoice_date: str,
        subtotal: float,
        tax_rate: float,
        tax_amount: float,
        total_amount: float,
        confidence_score: float,
        stp_status: str,
        doc_id: Optional[str] = None,
        due_date: Optional[str] = None,
        currency: str = "INR",
        vendor_gstin: Optional[str] = None,
        line_items: Optional[List[Dict[str, Any]]] = None,
        notes: str = ""
    ) -> Dict[str, Any]:
        """Creates an invoice record with line items atomically."""
        with db_session() as conn:
            existing = conn.execute(
                "SELECT invoice_id FROM invoices WHERE vendor_id = ? AND invoice_number = ?",
                (vendor_id, invoice_number)
            ).fetchone()

            if existing:
                invoice_id = existing["invoice_id"]
                conn.execute("""
                    UPDATE invoices SET
                        doc_id = COALESCE(?, doc_id),
                        invoice_date = ?,
                        due_date = ?,
                        subtotal = ?,
                        tax_rate = ?,
                        tax_amount = ?,
                        total_amount = ?,
                        currency = ?,
                        vendor_gstin = ?,
                        confidence_score = ?,
                        stp_status = ?,
                        notes = ?
                    WHERE invoice_id = ?
                """, (
                    doc_id, invoice_date, due_date, subtotal, tax_rate, tax_amount,
                    total_amount, currency, vendor_gstin, confidence_score, stp_status, notes,
                    invoice_id
                ))
                conn.execute("DELETE FROM invoice_line_items WHERE invoice_id = ?", (invoice_id,))
            else:
                invoice_id = f"INV-{uuid.uuid4().hex[:10].upper()}"
                conn.execute("""
                    INSERT INTO invoices (
                        invoice_id, doc_id, vendor_id, invoice_number, invoice_date, due_date,
                        subtotal, tax_rate, tax_amount, total_amount, currency, vendor_gstin,
                        confidence_score, stp_status, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    invoice_id, doc_id, vendor_id, invoice_number, invoice_date, due_date,
                    subtotal, tax_rate, tax_amount, total_amount, currency, vendor_gstin,
                    confidence_score, stp_status, notes
                ))

            if line_items:
                for idx, item in enumerate(line_items):
                    item_id = f"{invoice_id}-ITEM-{idx+1}"
                    conn.execute("""
                        INSERT INTO invoice_line_items (
                            item_id, invoice_id, line_number, description, hsn_sac_code,
                            quantity, unit_price, line_total, tax_rate, tax_amount, gl_account_code
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        item_id, invoice_id, idx + 1, item.get("description", "Item"),
                        item.get("hsn_sac_code", "998311"), float(item.get("quantity", 1)),
                        float(item.get("unit_price", item.get("line_total", 0.0))),
                        float(item.get("line_total", 0.0)), float(item.get("tax_rate", tax_rate)),
                        float(item.get("tax_amount", 0.0)), item.get("gl_account_code", "5010")
                    ))

            # If associated with a document, mark document PARSED
            if doc_id:
                conn.execute(
                    "UPDATE documents SET status = 'PARSED', extraction_confidence = ? WHERE doc_id = ?",
                    (confidence_score, doc_id)
                )

        return {
            "invoice_id": invoice_id,
            "invoice_number": invoice_number,
            "vendor_id": vendor_id,
            "total_amount": total_amount,
            "stp_status": stp_status,
            "confidence_score": confidence_score
        }

    @staticmethod
    def get_invoices(stp_status: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieves invoices, optionally filtered by STP status."""
        with db_session() as conn:
            if stp_status:
                rows = conn.execute("""
                    SELECT i.*, v.name as vendor_name, v.legal_name as vendor_legal_name
                    FROM invoices i
                    LEFT JOIN vendors v ON i.vendor_id = v.vendor_id
                    WHERE i.stp_status = ?
                    ORDER BY i.created_at DESC LIMIT ?
                """, (stp_status, limit)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT i.*, v.name as vendor_name, v.legal_name as vendor_legal_name
                    FROM invoices i
                    LEFT JOIN vendors v ON i.vendor_id = v.vendor_id
                    ORDER BY i.created_at DESC LIMIT ?
                """, (limit,)).fetchall()
            
            result = []
            for r in rows:
                inv_dict = dict(r)
                items = conn.execute(
                    "SELECT * FROM invoice_line_items WHERE invoice_id = ? ORDER BY line_number ASC",
                    (inv_dict["invoice_id"],)
                ).fetchall()
                inv_dict["line_items"] = [dict(it) for it in items]
                result.append(inv_dict)
            return result

    @staticmethod
    def get_invoice_by_id(invoice_id: str) -> Optional[Dict[str, Any]]:
        """Finds invoice by ID."""
        with db_session() as conn:
            row = conn.execute("""
                SELECT i.*, v.name as vendor_name, v.legal_name as vendor_legal_name, v.gstin as master_gstin
                FROM invoices i
                LEFT JOIN vendors v ON i.vendor_id = v.vendor_id
                WHERE i.invoice_id = ?
            """, (invoice_id,)).fetchone()
            if not row:
                return None
            inv = dict(row)
            items = conn.execute(
                "SELECT * FROM invoice_line_items WHERE invoice_id = ? ORDER BY line_number ASC",
                (invoice_id,)
            ).fetchall()
            inv["line_items"] = [dict(it) for it in items]
            return inv

    @staticmethod
    def update_stp_status(invoice_id: str, new_status: str, notes: str = "") -> bool:
        """Updates STP status (e.g., MANUALLY_APPROVED or REJECTED) from exception queue."""
        with db_session() as conn:
            cursor = conn.execute("""
                UPDATE invoices 
                SET stp_status = ?, notes = CASE WHEN notes = '' THEN ? ELSE notes || ' | ' || ? END
                WHERE invoice_id = ?
            """, (new_status, notes, notes, invoice_id))
            return cursor.rowcount > 0
