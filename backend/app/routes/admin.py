"""
System Administration and Fleet Telemetry Routes
================================================
Endpoints for health probes, system statistics, LLM spend ledger, and audit logs.
"""

from fastapi import APIRouter
from app.config.settings import settings
from app.llm.router import ModelRouter
from app.database.connection import db_session


router = APIRouter(prefix="/api/admin", tags=["Admin & Telemetry"])


@router.get("/health")
def health_check():
    """Liveness and readiness probe for orchestration and K8s/Coolify."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "port": settings.backend_port
    }


@router.get("/stats")
def get_system_stats():
    """Aggregates metrics on invoices, STP rate, ledger balance, and reconciliation."""
    with db_session() as conn:
        inv_counts = conn.execute("""
            SELECT 
                COUNT(*) as total_invoices,
                SUM(CASE WHEN stp_status = 'AUTO_POSTED' THEN 1 ELSE 0 END) as auto_posted,
                SUM(CASE WHEN stp_status = 'EXCEPTION_QUEUE' THEN 1 ELSE 0 END) as exception_queue,
                SUM(CASE WHEN stp_status = 'MANUALLY_APPROVED' THEN 1 ELSE 0 END) as manually_approved,
                COALESCE(SUM(total_amount), 0.0) as total_invoice_volume
            FROM invoices
        """).fetchone()

        je_counts = conn.execute("SELECT COUNT(*) as total_entries, COALESCE(SUM(total_debit), 0.0) as total_gl_volume FROM journal_entries").fetchone()
        bank_counts = conn.execute("SELECT COUNT(*) as total_bank_txns, SUM(CASE WHEN matched_status = 'MATCHED' THEN 1 ELSE 0 END) as matched_txns FROM bank_transactions").fetchone()
        vendor_counts = conn.execute("SELECT COUNT(*) as total_vendors FROM vendors").fetchone()

        tot_inv = inv_counts["total_invoices"]
        auto_p = inv_counts["auto_posted"] or 0
        stp_rate = round((auto_p / tot_inv * 100), 1) if tot_inv > 0 else 0.0

        return {
            "invoices": {
                "total": tot_inv,
                "auto_posted": auto_p,
                "exception_queue": inv_counts["exception_queue"] or 0,
                "manually_approved": inv_counts["manually_approved"] or 0,
                "total_volume_inr": round(float(inv_counts["total_invoice_volume"]), 2),
                "stp_rate_percentage": stp_rate
            },
            "journal": {
                "total_entries": je_counts["total_entries"],
                "total_gl_volume_inr": round(float(je_counts["total_gl_volume"]), 2)
            },
            "reconciliation": {
                "total_bank_txns": bank_counts["total_bank_txns"],
                "matched_bank_txns": bank_counts["matched_txns"] or 0
            },
            "vendors_count": vendor_counts["total_vendors"],
            "llm_spend": ModelRouter.get_spend_metrics()
        }


@router.get("/audit-logs")
def get_audit_logs(limit: int = 50):
    """Retrieves immutable audit trail."""
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]
