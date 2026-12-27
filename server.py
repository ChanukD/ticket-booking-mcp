from datetime import date

from typing_extensions import Annotated

from mcp.server import MCPServer
from pydantic import Field
import os

import httpx

mcp = MCPServer("tickets")


@mcp.tool()
def find_events(
    day: Annotated[date, Field(description="...")],
    seats: Annotated[int, Field(ge=1, le=10, description="...")],
) -> list[dict]:
    """What it does. When to use it. What it cannot do."""
    # 1. GET /events and GET /bookings (key from an environment variable)
    # 2. free seats = capacity - booked seats
    # 3. keep events on this day with enough free seats
    # 4. return only the fields Claude needs
    """Find events on a date with enough free seats; this tool does not book seats."""
    headers = {"X-API-Key": os.environ["TICKETS_API_KEY"]}

    events_response = httpx.get(
        "http://localhost:9000/events",
        headers=headers,
    )
    events_response.raise_for_status()

    bookings_response = httpx.get(
        "http://localhost:9000/bookings",
        headers=headers,
    )
    bookings_response.raise_for_status()

    events = events_response.json()
    bookings = bookings_response.json()

    booked_seats: dict[str, int] = {}
    for booking in bookings:
        event_id = booking["event_id"]
        booked_seats[event_id] = booked_seats.get(event_id, 0) + booking["seats"]

    results = []
    for event in events:
        if date.fromisoformat(event["date"]) != day:
            continue

        available_seats = event["capacity"] - booked_seats.get(event["id"], 0)
        if available_seats >= seats:
            results.append({
                "id": event["id"],
                "name": event["name"],
                "date": event["date"],
                "available_seats": available_seats,
            })

    return results


if __name__ == "__main__":
    mcp.run(transport="stdio")