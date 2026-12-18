from datetime import date, timedelta
from typing import List

def calculate_streaks(dates: List[date]) -> tuple[int, int]:
    if not dates:
        return 0, 0

    sorted_dates = sorted(set(dates), reverse=True)
    today = date.today()

    # Current streak
    current = 0
    check_date = today
    date_set = set(sorted_dates)

    # Если сегодня не отмечено — начинаем со вчера
    if today not in date_set:
        check_date = today - timedelta(days=1)

    while check_date in date_set:
        current += 1
        check_date -= timedelta(days=1)

    # Longest streak
    longest = 0
    temp = 0
    prev = None

    for d in sorted(date_set):
        if prev and d == prev + timedelta(days=1):
            temp += 1
        else:
            temp = 1
        longest = max(longest, temp)
        prev = d

    return current, longest