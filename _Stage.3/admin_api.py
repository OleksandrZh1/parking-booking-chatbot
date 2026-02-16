from fastapi import FastAPI
from pydantic import BaseModel
from uuid import uuid4
import requests
import time

app = FastAPI()

# ========================
# CONFIG
# ========================

MCP_URL = "http://localhost:8002/store"
MCP_API_KEY = "mcp-secret-key"


# ========================
# STORAGE (in-memory)
# ========================

reservations = {}


# ========================
# DATA MODELS
# ========================

class ReservationRequest(BaseModel):
    name: str
    car_number: str
    period: str


# ========================
# API ENDPOINTS
# ========================

@app.post("/reservations")
def create_reservation(data: ReservationRequest):
    reservation_id = str(uuid4())

    reservations[reservation_id] = {
        "id": reservation_id,
        "name": data.name,
        "car_number": data.car_number,
        "period": data.period,
        "status": "PENDING",
        "created_at": time.time()
    }

    print(f"\n📥 New reservation: {reservation_id}")
    print(reservations[reservation_id])

    return {"reservation_id": reservation_id}


@app.get("/reservations/{reservation_id}")
def get_reservation(reservation_id: str):
    return reservations.get(reservation_id, {"status": "NOT_FOUND"})


@app.post("/reservations/{reservation_id}/approve")
def approve_reservation(reservation_id: str):
    if reservation_id not in reservations:
        return {"error": "Reservation not found"}

    reservations[reservation_id]["status"] = "APPROVED"
    print(f"✅ APPROVED: {reservation_id}")

    # ---------- MCP CALL ----------
    payload = {
        "name": reservations[reservation_id]["name"],
        "car_number": reservations[reservation_id]["car_number"],
        "period": reservations[reservation_id]["period"],
        "status": "APPROVED"
    }

    try:
        r = requests.post(
            MCP_URL,
            json=payload,
            headers={"X-API-KEY": MCP_API_KEY},
            timeout=5
        )
        r.raise_for_status()
        print("📝 Booking stored in MCP")
    except Exception as e:
        print("⚠️ MCP server error:", e)

    return {"status": "APPROVED"}


@app.post("/reservations/{reservation_id}/reject")
def reject_reservation(reservation_id: str):
    if reservation_id not in reservations:
        return {"error": "Reservation not found"}

    reservations[reservation_id]["status"] = "REJECTED"
    print(f"❌ REJECTED: {reservation_id}")

    return {"status": "REJECTED"}
