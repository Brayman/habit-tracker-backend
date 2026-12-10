from fastapi import FastAPI, HTTPException, Depends
from sqlmodel import Session, select
from typing import List

from models import Habit, HabitCreate, HabitRead, HabitUpdate
from database import get_session   # функцию get_session сделаем ниже

from database import create_db_and_tables

@app.on_event("startup")
def on_startup():
    create_db_and_tables()

app = FastAPI(title="Habit Tracker API")

# ----- CREATE -----
@app.post("/habits/", response_model=HabitRead)
def create_habit(habit: HabitCreate, session: Session = Depends(get_session)):
    db_habit = Habit.model_validate(habit)
    session.add(db_habit)
    session.commit()
    session.refresh(db_habit)
    return db_habit

# ----- READ ALL -----
@app.get("/habits/", response_model=List[HabitRead])
def read_habits(session: Session = Depends(get_session)):
    habits = session.exec(select(Habit)).all()
    return habits

# ----- READ ONE -----
@app.get("/habits/{habit_id}", response_model=HabitRead)
def read_habit(habit_id: int, session: Session = Depends(get_session)):
    habit = session.get(Habit, habit_id)
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")
    return habit

# ----- UPDATE -----
@app.patch("/habits/{habit_id}", response_model=HabitRead)
def update_habit(habit_id: int, habit_update: HabitUpdate, session: Session = Depends(get_session)):
    db_habit = session.get(Habit, habit_id)
    if not db_habit:
        raise HTTPException(status_code=404, detail="Habit not found")
    
    habit_data = habit_update.model_dump(exclude_unset=True)
    for key, value in habit_data.items():
        setattr(db_habit, key, value)
    
    session.add(db_habit)
    session.commit()
    session.refresh(db_habit)
    return db_habit

# ----- DELETE -----
@app.delete("/habits/{habit_id}")
def delete_habit(habit_id: int, session: Session = Depends(get_session)):
    habit = session.get(Habit, habit_id)
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")
    
    session.delete(habit)
    session.commit()
    return {"ok": True}