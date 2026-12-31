from sqlmodel import Session, select
from app.models import Habit, HabitCompletion, HabitStats, utc_now
from app.streaks import calculate_streaks, get_streaks


def update_habit_stats(session: Session, habit_id: int):
    habit = session.get(Habit, habit_id)
    if not habit:
        return

    # Передаём изменения в базу, пока внутри текущей транзакции
    session.flush()

    completed_dates = list(session.exec(
        select(HabitCompletion.date).where(HabitCompletion.habit_id == habit_id)
    ).all())

    current, longest = calculate_streaks(completed_dates, habit.interval_days)
    streaks = get_streaks(completed_dates, habit.interval_days)

    stats = session.get(HabitStats, habit_id)
    if not stats:
        stats = HabitStats(habit_id=habit_id)

    stats.current_streak = current
    stats.longest_streak = longest
    stats.average_streak = round(sum(streaks) / len(streaks), 2) if streaks else 0.0
    stats.total_completions = len(completed_dates)
    stats.last_completed_date = max(completed_dates) if completed_dates else None
    stats.updated_at = utc_now()

    session.add(stats)