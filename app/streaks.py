from datetime import date
from typing import List


def get_streaks(dates: List[date], interval_days: int = 1) -> List[int]:
    """Длины всех стриков по порядку."""
    sorted_dates = sorted(set(dates))
    if not sorted_dates:
        return []

    streaks = [1]
    for prev, d in zip(sorted_dates, sorted_dates[1:]):
        if (d - prev).days <= interval_days:
            streaks[-1] += 1
        else:
            streaks.append(1)
    return streaks


def calculate_streaks(dates: List[date], interval_days: int = 1) -> tuple[int, int]:
    streaks = get_streaks(dates, interval_days)
    if not streaks:
        return 0, 0

    alive = (date.today() - max(dates)).days <= interval_days
    current = streaks[-1] if alive else 0
    return current, max(streaks)