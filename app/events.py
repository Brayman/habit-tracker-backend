from datetime import date
from typing import Optional
from sqlmodel import Session
from app.models import HabitEvent

def log_event(
    session: Session,
    habit_id: Optional[int],
    event_type: str,
    event_date: Optional[date] = None,
    payload: Optional[dict] = None,
) -> HabitEvent:
    event = HabitEvent(
        habit_id=habit_id,
        event_type=event_type,
        event_date=event_date,
        payload=payload,
    )
    session.add(event)
    return event