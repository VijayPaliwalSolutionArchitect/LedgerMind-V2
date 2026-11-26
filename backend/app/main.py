"""
LedgerMind-V2 FastAPI Main Entrypoint
=====================================
Autonomous Back-Office Document Automation Service (:8098).
Enforces double-entry accounting integrity, straight-through processing,
and tax compliance auditing.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn
import logging

from app.config.settings import settings
from app.database.connection import initialize_database
from app.routes import invoices, journal, reconciliation, vendors, admin

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("ledgermind")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initializes SQLite schema, Chart of Accounts, and baseline vendors upon boot."""
    logger.info("Initializing LedgerMind-V2 SQLite WAL Database & Master Ledgers...")
    initialize_database()
    logger.info("LedgerMind-V2 Core Accounting Engine Ready on port %s", settings.backend_port)
    yield
    logger.info("LedgerMind-V2 shutting down gracefully.")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Enterprise Autonomous Back-Office Document Automation with Double-Entry Integrity",
    lifespan=lifespan
)

# CORS middleware for React 18 frontend (:5180)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(invoices.router)
app.include_router(journal.router)
app.include_router(reconciliation.router)
app.include_router(vendors.router)
app.include_router(admin.router)


@app.get("/")
def root():
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "status": "OPERATIONAL",
        "docs_url": "/docs",
        "port": settings.backend_port
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.backend_host, port=settings.backend_port, reload=settings.debug)
