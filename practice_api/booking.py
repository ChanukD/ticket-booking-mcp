from pydantic import BaseModel

class booking(BaseModel):
    event_id: int
    seats: int
    booked_by: str
    
    