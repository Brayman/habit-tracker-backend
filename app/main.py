from datetime import date
from fastapi import FastAPI, HTTPException, Depends
from sqlmodel import Session, select
from typing import List

from app.models import (
    Habit, HabitCreate, HabitRead, HabitUpdate,
    HabitCompletion, HabitCompletionCreate, HabitCompletionRead
)
from app.database import create_db_and_tables, get_session
from app.streaks import calculate_streaks

from app.models import Habit, HabitCreate, HabitRead, HabitUpdate
from app.database import create_db_and_tables, get_session

app = FastAPI(title="Habit Tracker API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    create_db_and_tables()

# --- Habits CRUD ---

@app.post("/habits/", response_model=HabitRead)
def create_habit(habit: HabitCreate, session: Session = Depends(get_session)):
    db_habit = Habit.model_validate(habit)
    session.add(db_habit)
    session.commit()
    session.refresh(db_habit)
    return HabitRead(id=db_habit.id, name=db_habit.name, description=db_habit.description)

@app.get("/habits/", response_model=List[HabitRead])
def read_habits(session: Session = Depends(get_session)):
    habits = session.exec(select(Habit)).all()
    result = []
    for h in habits:
        dates = [c.date for c in h.completions]
        current, longest = calculate_streaks(dates)
        result.append(HabitRead(
            id=h.id, name=h.name, description=h.description,
            current_streak=current, longest_streak=longest
        ))
    return result

@app.get("/habits/{habit_id}", response_model=HabitRead)
def read_habit(habit_id: int, session: Session = Depends(get_session)):
    habit = session.get(Habit, habit_id)
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")
    dates = [c.date for c in habit.completions]
    current, longest = calculate_streaks(dates)
    return HabitRead(
        id=habit.id, name=habit.name, description=habit.description,
        current_streak=current, longest_streak=longest
    )

@app.patch("/habits/{habit_id}", response_model=HabitRead)
def update_habit(habit_id: int, habit_update: HabitUpdate, session: Session = Depends(get_session)):
    db_habit = session.get(Habit, habit_id)
    if not db_habit:
        raise HTTPException(status_code=404, detail="Habit not found")
    data = habit_update.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(db_habit, key, value)
    session.add(db_habit)
    session.commit()
    session.refresh(db_habit)
    dates = [c.date for c in db_habit.completions]
    current, longest = calculate_streaks(dates)
    return HabitRead(
        id=db_habit.id, name=db_habit.name, description=db_habit.description,
        current_streak=current, longest_streak=longest
    )

@app.delete("/habits/{habit_id}")
def delete_habit(habit_id: int, session: Session = Depends(get_session)):
    habit = session.get(Habit, habit_id)
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")
    session.delete(habit)
    session.commit()
    return {"ok": True}

# --- Completions (отметки дней) ---

@app.post("/habits/{habit_id}/completions/", response_model=HabitCompletionRead)
def mark_day(habit_id: int, completion: HabitCompletionCreate, session: Session = Depends(get_session)):
    habit = session.get(Habit, habit_id)
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    # Проверяем, не отмечен ли уже этот день
    existing = session.exec(
        select(HabitCompletion).where(
            HabitCompletion.habit_id == habit_id,
            HabitCompletion.date == completion.date
        )
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already marked for this date")

    db_completion = HabitCompletion(habit_id=habit_id, date=completion.date)
    session.add(db_completion)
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