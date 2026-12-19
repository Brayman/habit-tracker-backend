from datetime import date
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship

class HabitBase(SQLModel):
    name: str
    description: Optional[str] = None

class Habit(HabitBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    completions: List["HabitCompletion"] = Relationship(back_populates="habit")

class HabitCreate(HabitBase):
    pass

class HabitRead(HabitBase):
    id: int
    current_streak: int = 0
    longest_streak: int = 0

class HabitRead(HabitBase):
    id: int
    current_streak: int = 0
    longest_streak: int = 0
    completed_dates: List[str] = []
    
class HabitUpdate(SQLModel):
    name: Optional[str] = None
    description: Optional[str] = None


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
