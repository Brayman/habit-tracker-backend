from typing import Optional
from sqlmodel import SQLModel, Field

class HabitBase(SQLModel):
    name: str
    streak: int = 0

class Habit(HabitBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

class HabitCreate(HabitBase):
    pass

class HabitRead(HabitBase):
    id: int

class HabitUpdate(SQLModel):
    name: Optional[str] = None
    streak: Optional[int] = None