from fastapi import FastAPI
from app.routers import auth, org
from app.db.database import db

app = FastAPI(title="Organization Management Service")

@app.on_event("startup")
def startup_db_client():
    db.connect()

@app.on_event("shutdown")
def shutdown_db_client():
    db.close()

app.include_router(auth.router, prefix="/admin", tags=["Admin"])
app.include_router(org.router, prefix="/org", tags=["Organization"])

@app.get("/")
def read_root():
    return {"message": "Welcome to the Organization Management Service"}
