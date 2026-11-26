"""
LedgerMind-V2 Configuration Settings
====================================
Defines runtime configurations, financial thresholds, model routing parameters,
and double-entry accounting integrity rules for Autonomous Back-Office Document Automation.
"""

from pydantic import BaseModel, Field
from typing import Dict, List
import os


class SystemSettings(BaseModel):
    """Core runtime settings for LedgerMind-V2 backend service (:8098)."""
    
    # Application identity
    app_name: str = "LedgerMind-V2"
    app_version: str = "2.4.0-enterprise"
    environment: str = os.getenv("ENVIRONMENT", "production")
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    
    # Network bindings
    backend_host: str = "0.0.0.0"
    backend_port: int = 8098
    frontend_port: int = 5180
    cors_origins: List[str] = [
        "http://localhost:5180",
        "http://127.0.0.1:5180",
        "http://localhost:3000",
        "https://ledgermind.shivamitcs.com"
    ]
    
    # Database configuration (SQLite WAL Mode with zero-latency lock handling)
    database_path: str = os.getenv(
        "DATABASE_PATH",
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "ledgermind.db")
    )
    
    # Straight-Through Processing (STP) thresholds
    # Invoices scoring >= 0.90 confidence with valid GSTIN and zero arithmetic delta
    # are auto-posted to General Ledger without human intervention.
    stp_confidence_threshold: float = 0.90
    stp_min_field_confidence: float = 0.85
    
    # Tax Compliance & Regional Standards
    # Supported GST rate brackets for India & international VAT reconciliation
    supported_gst_rates: List[float] = [0.0, 0.05, 0.12, 0.18, 0.28]
    currency_default: str = "INR"
    
    # Double-entry balance tolerance (strictly zero tolerance for arithmetic imbalance)
    double_entry_balance_tolerance: float = 0.0001
    
    # 3-Way Reconciliation tolerance (PO vs Invoice vs Bank statement)
    three_way_match_amount_tolerance: float = 0.01


# Global singletons
settings = SystemSettings()
