import logging
import requests
from datetime import datetime
from typing import Dict

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


# =====================================================
# CONFIG
# =====================================================

MCP_URL = "http://localhost:8002/store"
MCP_API_KEY = "mcp-secret-key"


# =====================================================
# LOGGING
# =====================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


# =====================================================
# APP
# =====================================================

app = FastAPI(title="Parking Admin API")

# In-memory storage
reservations: Dict[str, dict] = {}


# =====================================================
# MODELS
# =====================================================

class ReservationRequest(BaseModel):
    reservation_id: str
    name: str
    car_number: str
    period: str


# =====================================================
# CREATE RESERVATION
# (Called by orchestrator)
# =====================================================

@app.post("/reservations")
def create_reservation(data: ReservationRequest):
    reservation_id = data.reservation_id.strip()

    reservations[reservation_id] = {
        "name": data.name,
        "car_number": data.car_number,
        "period": data.period,
        "status": "PENDING"
    }

    logging.info(f"New reservation created: {reservation_id}")
    logging.info(reservations[reservation_id])

    return {"status": "created", "reservation_id": reservation_id}


# =====================================================
# GET RESERVATION STATUS
# =====================================================

@app.get("/reservations/{reservation_id}")
def get_reservation(reservation_id: str):
    reservation_id = reservation_id.strip()

    if reservation_id not in reservations:
        logging.warning(f"Reservation not found: {reservation_id}")
        return {"error": "Reservation not found"}

    return {
        "reservation_id": reservation_id,
        "status": reservations[reservation_id]["status"]
    }


# =====================================================
# APPROVE (Event-driven MCP call)
# =====================================================

@app.post("/reservations/{reservation_id}/approve")
def approve_reservation(reservation_id: str):
    reservation_id = reservation_id.strip()

    logging.info(f"Approve request for: {reservation_id}")

    if reservation_id not in reservations:
        logging.error("Reservation not found during approve")
        return {"error": "Reservation not found"}

    reservations[reservation_id]["status"] = "APPROVED"

    # -------- CALL MCP HERE --------
    payload = {
        "name": reservations[reservation_id]["name"],
        "car_number": reservations[reservation_id]["car_number"],
        "period": reservations[reservation_id]["period"],
        "approval_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    try:
        response = requests.post(
            MCP_URL,
            json=payload,
            headers={"X-API-KEY": MCP_API_KEY},
            timeout=5
        )

        if response.status_code != 200:
            logging.error(f"MCP error: {response.text}")
            raise HTTPException(
                status_code=500,
                detail="MCP storage failed"
            )

        logging.info("Booking successfully stored in MCP")

    except Exception as e:
        logging.error(f"MCP connection error: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to connect to MCP server"
        )

    return {
        "status": "APPROVED",
        "reservation_id": reservation_id
    }


# =====================================================
# REJECT
# =====================================================

@app.post("/reservations/{reservation_id}/reject")
def reject_reservation(reservation_id: str):
    reservation_id = reservation_id.strip()

    logging.info(f"Reject request for: {reservation_id}")

    if reservation_id not in reservations:
        return {"error": "Reservation not found"}

    reservations[reservation_id]["status"] = "REJECTED"

    return {
        "status": "REJECTED",
        "reservation_id": reservation_id
    }


# =====================================================
# LIST ALL (Debug)
# =====================================================

@app.get("/reservations")
def list_reservations():
    return reservations
