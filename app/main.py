from fastapi import FastAPI

from app.accounts.router import router as accounts_router
from app.audit.router import router as audit_router
from app.catalog.router import router as catalog_router
from app.fees.router import router as fees_router
from app.ledger.refund_router import router as refund_router
from app.ledger.router import router as ledger_router
from app.payments.router import router as payments_router
from app.reconciliation.router import router as reconciliation_router

app = FastAPI(title="PayLink")

app.include_router(accounts_router)
app.include_router(catalog_router)
app.include_router(audit_router)
app.include_router(fees_router)
app.include_router(ledger_router)
app.include_router(refund_router)
app.include_router(payments_router)
app.include_router(reconciliation_router)


@app.get("/health")
def health():
    return {"status": "ok"}
