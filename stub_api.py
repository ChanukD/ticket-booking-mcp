import os

from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI()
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