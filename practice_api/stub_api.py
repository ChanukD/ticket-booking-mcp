import os

from time import time
from fastapi import Depends, FastAPI, Header, HTTPException
from .booking import booking
from mcp.server.mcpserver.exceptions import ToolError


app = FastAPI()
fault = {"mode": "none"} 
API_KEY = os.getenv("TICKETS_API_KEY", "dev-key")

events = [
    {"id": "rock", "name": "Rock Festival", "date": "2027-03-02", "capacity": 100},
    {"id": "jazz", "name": "Jazz Night", "date": "2027-03-02", "capacity": 50},
    {"id": "comedy", "name": "Comedy Hour", "date": "2027-03-02", "capacity": 40},
]

bookings = [
    {"event_id": "rock", "seats": 90, "cost_center": "MUSIC"},
    {"event_id": "jazz", "seats": 45, "cost_center": "ARTS"},
    {"event_id": "comedy", "seats": 37, "cost_center": "FUN"},
]

def verify_api_key(
    x_api_key: str = Header(..., alias="X-API-Key"),
) -> None:
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")


@app.get("/events")
def get_events(_: None = Depends(verify_api_key)) -> list[dict]:
    return events


@app.get("/bookings")
def get_bookings(_: None = Depends(verify_api_key)) -> list[dict]:
    return bookings


@app.post("/bookings", status_code=201, dependencies=[Depends(verify_api_key)])
def create_booking(booking: booking):
    if booking.event_id not in events:
        raise HTTPException(status_code=404, detail="Event not found")
    
    taken_seats = sum(b["seats"] for b in bookings if b["event_id"] == booking.event_id)
    if taken_seats + booking.seats > next(e["capacity"] for e in events if e["id"] == booking.event_id):
        raise HTTPException(status_code=400, detail="Not enough available seats")
    row = {"event_id": booking.event_id, "seats": booking.seats, "booked_by": booking.booked_by}
    bookings.append(row)
    
    if fault["mode"] == "slow after save":
        time.sleep(30)
    return row

@app.post("/_fault/{mode}")
def set_fault(mode: str):
    fault["mode"] = mode
    return fault
