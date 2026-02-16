from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uuid
import logging

app = FastAPI(title="Admin Reservation API")

logging.basicConfig(
    filename="admin_decisions.log",
    level=logging.INFO,
    format="%(asctime)s | %(message)s"
)

reservations = {}


class Reservation(BaseModel):
    name: str
    car_number: str
    period: str


@app.post("/reservations")
def create_reservation(reservation: Reservation):
    rid = str(uuid.uuid4())
    reservations[rid] = {
        "data": reservation.dict(),
        "status": "PENDING"
    }
    return {"reservation_id": rid}


@app.get("/reservations")
def list_reservations():
    return reservations


@app.get("/reservations/{rid}")
def get_reservation(rid: str):
    if rid not in reservations:
        raise HTTPException(status_code=404)
    return reservations[rid]


@app.post("/reservations/{rid}/decision")
def decision(rid: str, decision: str):
    if rid not in reservations:
        raise HTTPException(status_code=404)

    if decision not in ["APPROVED", "REJECTED"]:
        raise HTTPException(status_code=400)

    reservations[rid]["status"] = decision

    logging.info(
        f"Reservation {rid} | Decision={decision} | Data={reservations[rid]['data']}"
    )

    return {"status": decision}
