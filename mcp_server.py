import os
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from datetime import datetime

app = FastAPI(title="Parking MCP Server")

API_KEY = "mcp-secret-key"
FILE_PATH = "confirmed_bookings.txt"


# =====================================================
# MODEL
# =====================================================

class BookingRecord(BaseModel):
    name: str
    car_number: str
    period: str
    approval_time: str


# =====================================================
# STORE ENDPOINT
# =====================================================

@app.post("/store")
def store_booking(record: BookingRecord, x_api_key: str = Header(...)):

    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Unauthorized")

    line = (
        f"{record.name} | "
        f"{record.car_number} | "
        f"{record.period} | "
        f"{record.approval_time}\n"
    )

    with open(FILE_PATH, "a", encoding="utf-8") as f:
        f.write(line)

    return {"status": "stored"}
