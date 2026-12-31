from datetime import date, datetime, timezone
from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select, SQLModel, col, delete
from typing import List, Optional
from pydantic import field_validator

from app.models import (
    Habit, HabitCreate, HabitRead, HabitUpdate,
    HabitCompletion, HabitCompletionCreate, HabitCompletionRead,
    HabitEvent, HabitStats
)
from app.database import create_db_and_tables, get_session
from app.streaks import calculate_streaks
from app.stats import update_habit_stats
from app.events import log_event

class LogRead(SQLModel):
    id: int
    habit_id: Optional[int] = None
    habit_name: Optional[str] = None
    event_type: str
    event_date: Optional[date] = None
    payload: Optional[dict] = None
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def ensure_utc(cls, value: datetime) -> datetime:
        # Если время пришло из базы без пояса, считаем его UTC
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


app = FastAPI(title="Habit Tracker API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False, 
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    create_db_and_tables()

def habit_to_read(habit: Habit) -> HabitRead:
    dates = [c.date for c in habit.completions]
    current, longest = calculate_streaks(dates, habit.interval_days)
    return HabitRead(
        id=habit.id,
        name=habit.name,
        description=habit.description,
        interval_days=habit.interval_days,
        current_streak=current,
        longest_streak=longest,
        completed_dates=[d.isoformat() for d in dates],
    )



# --- Habits CRUD ---

@app.post("/habits/", response_model=HabitRead)
def create_habit(habit: HabitCreate, session: Session = Depends(get_session)):
    db_habit = Habit.model_validate(habit)
    db_habit.description = (db_habit.description or "").strip() or None
    session.add(db_habit)
    session.flush()

    log_event(
        session,
        db_habit.id,
        "created",
        payload={
            "name": db_habit.name,
            "interval_days": db_habit.interval_days,
        }
    )

    session.commit()
    session.refresh(db_habit)
    return habit_to_read(db_habit)

@app.get("/habits/", response_model=List[HabitRead])
def read_habits(session: Session = Depends(get_session)):
    habits = session.exec(select(Habit)).all()
    print("write something")
    return [habit_to_read(h) for h in habits]

@app.get("/habits/{habit_id}", response_model=HabitRead)
def read_habit(habit_id: int, session: Session = Depends(get_session)):
    habit = session.get(Habit, habit_id)
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")
    return habit_to_read(habit)

@app.get("/logs/", response_model=List[LogRead])
def read_logs(limit: int = Query(100, ge=1, le=500), session: Session = Depends(get_session)):
    rows = session.exec(
        select(HabitEvent, Habit.name)
        .join(Habit, HabitEvent.habit_id == Habit.id, isouter=True)
        .order_by(col(HabitEvent.created_at).desc(), col(HabitEvent.id).desc())
        .limit(limit)
    ).all()
    return [
        LogRead(
            **event.model_dump(),
            habit_name=name if name is not None else (event.payload or {}).get("name"),
        )
        for event, name in rows
    ]

@app.patch("/habits/{habit_id}", response_model=HabitRead)
def update_habit(habit_id: int, habit_update: HabitUpdate, session: Session = Depends(get_session)):
    db_habit = session.get(Habit, habit_id)
    if not db_habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    data = habit_update.model_dump(exclude_unset=True)

    if "name" in data:
        new_name = (data["name"] or "").strip()
        if not new_name:
            raise HTTPException(status_code=422, detail="Name cannot be empty")
        data["name"] = new_name

        if new_name != db_habit.name:
            log_event(
                session,
                habit_id,
                "renamed",
                payload={"old": db_habit.name, "new": new_name},
            )

    if "description" in data:
        new_description = (data["description"] or "").strip() or None
        old_description = (db_habit.description or "").strip() or None
        data["description"] = new_description

        if new_description != old_description:
            log_event(
                session,
                habit_id,
                "description_changed",
                payload={"old": old_description, "new": new_description},
            )

    for key, value in data.items():
        setattr(db_habit, key, value)

    session.add(db_habit)
    session.commit()
    session.refresh(db_habit)
    return habit_to_read(db_habit)

@app.delete("/habits/{habit_id}")
def delete_habit(habit_id: int, session: Session = Depends(get_session)):
    habit = session.get(Habit, habit_id)
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    habit_name = habit.name

    session.exec(delete(HabitCompletion).where(col(HabitCompletion.habit_id) == habit_id))
    session.exec(delete(HabitStats).where(col(HabitStats.habit_id) == habit_id))
    session.exec(delete(HabitEvent).where(col(HabitEvent.habit_id) == habit_id))
    session.delete(habit)

    log_event(session, None, "deleted", payload={"name": habit_name})
    
    session.commit()
    return {"ok": True}

# --- Completions ---

@app.post("/habits/{habit_id}/completions/", response_model=HabitCompletionRead)
def mark_day(habit_id: int, completion: HabitCompletionCreate, session: Session = Depends(get_session)):
    habit = session.get(Habit, habit_id)
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    existing = session.exec(
        select(HabitCompletion).where(
            HabitCompletion.habit_id == habit_id,
            HabitCompletion.date == completion.date
        )
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already marked for this date")

    db_completion = HabitCompletion(habit_id=habit_id, date=completion.date)
    event = HabitEvent(
        habit_id=habit_id,
        event_type="completed",
        event_date=completion.date,
    )
    session.add(db_completion)
    session.add(event)

    update_habit_stats(session, habit_id)

    session.commit()
    session.refresh(db_completion)
    return db_completion

@app.delete("/habits/{habit_id}/completions/{completion_date}")
def unmark_day(habit_id: int, completion_date: date, session: Session = Depends(get_session)):
    completion = session.exec(
        select(HabitCompletion).where(
            HabitCompletion.habit_id == habit_id,
            HabitCompletion.date == completion_date
        )
    ).first()
    if not completion:
        raise HTTPException(status_code=404, detail="Completion not found")
    session.delete(completion)
    session.commit()
    return {"ok": True}

@app.get("/habits/{habit_id}/completions/", response_model=List[HabitCompletionRead])
def get_completions(habit_id: int, session: Session = Depends(get_session)):
    habit = session.get(Habit, habit_id)
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")
    return habit.completions