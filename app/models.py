from datetime import date, datetime, timezone
from typing import Optional, Dict, Any, List
from sqlmodel import Relationship, SQLModel, Field, Column, JSON

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class HabitEvent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    habit_id: Optional[int] = Field(default=None, foreign_key="habit.id", index=True)
    event_type: str  # "completed", "uncompleted", "created", "updated"
    event_date: Optional[date] = None  # дата отметки (для completed/uncompleted)
    payload: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utc_now)

class HabitStats(SQLModel, table=True):
    habit_id: int = Field(foreign_key="habit.id", primary_key=True)
    current_streak: int = 0
    longest_streak: int = 0
    total_completions: int = 0
    last_completed_date: Optional[date] = None
    average_streak: float = 0.0
    updated_at: datetime = Field(default_factory=utc_now)

class HabitBase(SQLModel):
    name: str
    description: Optional[str] = None
    interval_days: int = Field(default=1, ge=1)

class Habit(HabitBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    completions: List["HabitCompletion"] = Relationship(back_populates="habit")

class HabitCreate(HabitBase):
    pass

class HabitRead(HabitBase):
    id: int
    current_streak: int = 0
    longest_streak: int = 0
    completed_dates: List[str] = []

class HabitUpdate(SQLModel):
    name: Optional[str] = None
    description: Optional[str] = None
    interval_days: Optional[int] = None


class HabitCompletionBase(SQLModel):
    date: date

class HabitCompletion(HabitCompletionBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    habit_id: int = Field(foreign_key="habit.id")
    habit: Optional[Habit] = Relationship(back_populates="completions")

class HabitCompletionCreate(HabitCompletionBase):
    pass

class HabitCompletionRead(HabitCompletionBase):
    id: int
    habit_id: int