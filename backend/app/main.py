"""The FastAPI application: the starting point of the backend."""

import logging

from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import engine
from app.routers import auth

logger = logging.getLogger("uvicorn.error")

app = FastAPI(title="Financial Performance and BI Platform")
app.include_router(auth.router)


@app.get("/api/hello")
def hello():
    return {"message": "Hello from the Financial BI API"}


@app.get("/api/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        logger.error("Database check failed: %s", error)
        raise HTTPException(status_code=503, detail="Database is not reachable")
    return {"status": "ok", "database": "connected"}
