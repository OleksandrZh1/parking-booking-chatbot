from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from datetime import datetime
import os

app = FastAPI()

# ========================
# CONFIG
# ========================

API_KEY = "mcp-secret-key"
BOOKINGS_FILE = "bookings.txt"


# ========================
# DATA MODEL
# ========================

class BookingRecord(BaseModel):
    name: str
    car_number: str
    period: str
    status: str


# ========================
# UTILS
# ========================

def write_booking_to_file(record: BookingRecord):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"{record.name} | {record.car_number} | {record.period} | {timestamp}\n"

    with open(BOOKINGS_FILE, "a", encoding="utf-8") as f:
        f.write(line)


# ========================
# API ENDPOINT
# ========================

@app.post("/store")
def store_booking(
    booking: BookingRecord,
    x_api_key: str = Header(None)
):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")

    if booking.status != "APPROVED":
        raise HTTPException(
            status_code=400,
            detail="Only APPROVED bookings can be stored"
        )

    write_booking_to_file(booking)
    return {"result": "stored"}
