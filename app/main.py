from fastapi import FastAPI

from app.accounts.router import router as accounts_router
from app.fees.router import router as fees_router
app = FastAPI(title="PayLink")
app.include_router(accounts_router)
app.include_router(fees_router)


@app.get("/health")
def health():
    return {"status": "ok"}
