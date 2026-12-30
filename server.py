import os
from datetime import date
from typing import Annotated, Any

import httpx
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

mcp = MCPServer("tickets")


@mcp.tool()
def find_events(
    day: Annotated[date, Field(description="Date to search for events.")],
    seats: Annotated[
        int,
        Field(ge=1, le=10, description="Minimum free seats needed, from 1 to 10."),
    ],
) -> list[dict[str, Any]]:
    """Find events on a date with enough free seats. Searches only; it cannot book seats."""
    api_key = os.getenv("TICKETS_API_KEY")
    if not api_key:
        raise ToolError("TICKETS_API_KEY is not configured.")

    headers = {"X-API-Key": api_key}

    try:
        events_response = httpx.get(
            "http://localhost:9000/events",
            headers=headers,
            timeout=5.0,
        )
        events_response.raise_for_status()

        bookings_response = httpx.get(
            "http://localhost:9000/bookings",
            headers=headers,
            timeout=5.0,
        )
        bookings_response.raise_for_status()
    except httpx.TimeoutException as exc:
        raise ToolError(
            "Event search timed out. No booking was attempted; it is safe to try again later."
        ) from exc
    except httpx.RequestError as exc:
        raise ToolError(
            "The ticket service is unavailable for event search. No booking was attempted; "
            "it is safe to try again later."
        ) from exc
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status >= 500:
            raise ToolError(
                "The ticket service is temporarily unavailable for event search. "
                "No booking was attempted; it is safe to try again later."
            ) from exc
        raise ToolError(f"Event search failed with HTTP {status}.") from exc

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

@mcp.tool()
def book_seats(
    event_id: Annotated[
        int,
        Field(description="ID of an event found with find_events."),
    ],
    seats: Annotated[
        int,
        Field(ge=1, le=10, description="Number of seats to book, from 1 to 10."),
    ],
) -> dict[str, Any]:
    """Book seats for an event. Use after the person confirms the event and seat count.
    Does not change the requested seat count or retry an uncertain booking.
    """
    api_key = os.getenv("TICKETS_API_KEY")
    if not api_key:
        raise ToolError("TICKETS_API_KEY is not configured.")

    try:
        response = httpx.post(
            "http://localhost:9000/bookings",
            headers={"X-API-Key": api_key},
            json={
                "event_id": event_id,
                "seats": seats,
                "booked_by": "practice-user",
            },
            timeout=5.0,
        )
        response.raise_for_status()
    except httpx.TimeoutException as exc:
        raise ToolError(
            "The booking outcome is unknown: the API may have saved it before timing out. "
            "Do not retry. Check the bookings first."
        ) from exc
    except httpx.RequestError as exc:
        raise ToolError(
            "The booking outcome is unknown because the API connection failed. "
            "Do not retry. Check the bookings first."
        ) from exc
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status == 404:
            raise ToolError(
                f"Event {event_id} was not found. Use find_events to get a valid event ID."
            ) from exc
        if status == 409:
            raise ToolError(
                "There are not enough seats. Ask the person whether to choose fewer seats "
                "or another event; don't change the request automatically."
            ) from exc
        if status >= 500:
            raise ToolError(
                "The booking outcome is unknown: the API may have saved it before failing. "
                "Do not retry. Check the bookings first."
            ) from exc
        raise ToolError(f"The booking was rejected with HTTP {status}.") from exc

    booking = response.json()
    return {
        key: booking[key]
        for key in ("id", "event_id", "seats", "booked_by")
        if key in booking
    }

if __name__ == "__main__":
    mcp.run(transport="stdio")
    