import calendar
from datetime import datetime, time, timedelta

from django.utils import timezone

from .models import Appointment


# every half hour from 7:00 AM to 7:00 PM
TIMES = [time(h, m) for h in range(7, 20) for m in (0, 30) if (h, m) <= (19, 0)]


def month_grid(day, notes):
    first = day.replace(day=1)
    today = timezone.localdate()
    weeks = [[{"date": d, "other": d.month != first.month, "note": notes.get(d), "past": d < today, "today": d == today}
              for d in week] for week in calendar.Calendar(6).monthdatescalendar(first.year, first.month)]
    return {"first": first, "weeks": weeks, "prev": (first - timedelta(days=1)).replace(day=1),
            "next": (first + timedelta(days=32)).replace(day=1)}


def free_slots(faculty, day, ignore=None):
    """30-minute start times that are still open."""
    taken = set(Appointment.objects.filter(faculty=faculty).exclude(status="cancelled")
                .exclude(pk=ignore).values_list("schedule", flat=True))
    if faculty.leaves.filter(start__lte=day, end__gte=day).exists():
        return []
    slots = set()
    for hours in faculty.open_hours.filter(date=day):
        time = timezone.make_aware(datetime.combine(day, hours.start))
        end = timezone.make_aware(datetime.combine(day, hours.end))
        while time < end:
            if time > timezone.now() and time not in taken:
                slots.add(time)
            time += timedelta(minutes=30)
    return sorted(slots)


def time_options(faculty, day, ignore=None):
    """All times of the day; the ones that can't be booked are marked as not free."""
    free = {timezone.localtime(t).time() for t in free_slots(faculty, day, ignore)}
    return [{"value": f"{day}T{t:%H:%M}", "label": f"{t:%I:%M %p}".lstrip("0"), "free": t in free}
            for t in TIMES]
