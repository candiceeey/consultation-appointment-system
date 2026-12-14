from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AppointmentForm, HoursForm, LeaveForm, ProfileForm, UserForm, RegisterForm
from .models import Appointment, Leave, OpenHours, Profile
from .observers import appointment_events
from .schedule import free_slots, month_grid, time_options


def back_to(request):
    return "home" if request.POST.get("next") == "/" else "availability"


def parse_day(text):
    try:
        return date.fromisoformat(text or "")
    except ValueError:
        return None


def is_faculty(user):
    return user.groups.filter(name="Faculty").exists()


def register(request):
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())
        return redirect("home")
    return render(request, "form.html", {"form": form, "title": "Create a student account"})


@login_required
def home(request):
    today = timezone.localdate()
    active = Appointment.objects.exclude(status="cancelled").filter(schedule__date__gte=today).order_by("schedule")
    if is_faculty(request.user):
        mine = active.filter(faculty=request.user)
        return render(request, "home.html", {
            "upcoming": mine.filter(status="approved", schedule__date__gt=today),
            "todays": mine.filter(status="approved", schedule__date=today),
            "pending": mine.filter(status="pending"),
            "leaves": request.user.leaves.filter(end__gte=today),
            "on_leave": request.user.leaves.filter(start__lte=today, end__gte=today).order_by("-end").first(),
            "leave_form": LeaveForm(initial={"start": today, "end": today})})
    mine = active.filter(student=request.user)
    return render(request, "home.html", {"groups": [
        ("Confirmed", mine.filter(status="approved"), "No confirmed consultations yet."),
        ("Waiting for approval", mine.filter(status="pending"), "No requests waiting for approval.")]})


@login_required
def save_appointment(request, pk=None):
    """Book a new appointment, or reschedule a pending one."""
    if is_faculty(request.user):
        raise PermissionDenied
    item = get_object_or_404(Appointment, pk=pk, student=request.user, status="pending") if pk else None
    today = timezone.localdate()
    faculty_list = User.objects.filter(groups__name="Faculty")
    chosen = request.GET.get("faculty", "")
    faculty = faculty_list.filter(pk=chosen).first() if chosen.isdigit() else None
    faculty = faculty or (item.faculty if item else faculty_list.first())
    form = AppointmentForm(request.POST or None, instance=item or Appointment(student=request.user))
    if form.is_valid():
        appointment = form.save(commit=False)
        appointment.student = request.user
        appointment.save()
        appointment_events.notify(appointment, "updated" if pk else "booked", request.user)
        messages.success(request, "Appointment saved.")
        return redirect("home")
    notes = {}
    if faculty:
        for d in set(faculty.open_hours.filter(date__gte=today).values_list("date", flat=True)):
            if free_slots(faculty, d, pk):
                notes[d] = " "  # highlights the date without any text
    day = parse_day(request.GET.get("date")) or min(notes, default=today)
    return render(request, "booking.html", {
        "title": "Edit appointment" if pk else "Book a consultation", "form": form, "item": item,
        "faculty_list": faculty_list, "faculty": faculty, "day": day,
        "cal": month_grid(day, notes), "query": f"faculty={faculty.pk}&" if faculty else "",
        "options": time_options(faculty, day, pk) if faculty else [],
        "has_free": day in notes})


@login_required
@require_POST
def change_status(request, pk, action):
    item = get_object_or_404(Appointment, pk=pk)
    if action == "approve" and item.faculty == request.user and item.status == "pending":
        item.status = "approved"
    elif action == "cancel" and request.user in (item.student, item.faculty) and item.status != "cancelled":
        item.cancel_reason = request.POST.get("reason", "").strip()[:100]
        if not item.cancel_reason:
            messages.error(request, "Please give a reason for cancelling.")
            return redirect("home")
        item.status = "cancelled"
    else:
        raise PermissionDenied
    item.save()
    appointment_events.notify(item, item.status, request.user)
    messages.success(request, f"Appointment {item.status}.")
    return redirect("home")


@login_required
@require_POST
def add_leave(request):
    if not is_faculty(request.user):
        raise PermissionDenied
    form = LeaveForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Choose a valid date range that hasn't passed.")
        return redirect(back_to(request))
    leave = form.save(commit=False)
    leave.faculty = request.user
    leave.save()
    first = max(leave.start, timezone.localdate())
    affected = Appointment.objects.filter(faculty=request.user, schedule__date__range=(first, leave.end))
    count = 0
    for item in affected.filter(schedule__gte=timezone.now()).exclude(status="cancelled"):
        item.status, item.cancel_reason = "cancelled", "Faculty on leave"
        item.save()
        appointment_events.notify(item, "cancelled", request.user)
        count += 1
    messages.success(request, f"Leave saved. Appointments cancelled: {count}.")
    return redirect(back_to(request))


@login_required
@require_POST
def remove_leave(request, pk):
    get_object_or_404(Leave, pk=pk, faculty=request.user).delete()
    return redirect(back_to(request))


@login_required
def notifications(request):
    items = list(request.user.notification_set.order_by("-created"))
    request.user.notification_set.update(is_read=True)
    return render(request, "notifications.html", {"items": items})


@login_required
def profile_settings(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    form = UserForm(request.POST or None, instance=request.user)
    form2 = ProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and all([form.is_valid(), form2.is_valid()]):
        form.save()
        form2.save()
        messages.success(request, "Profile saved.")
        return redirect("settings")
    return render(request, "form.html", {
        "form": form, "form2": form2, "title": "Profile settings", "button": "Save changes"})


@login_required
def availability(request):
    if not is_faculty(request.user):
        raise PermissionDenied
    today = timezone.localdate()
    day = parse_day(request.GET.get("date")) or today
    form = HoursForm(request.POST or None)
    if form.is_valid() and day >= today:
        data = form.cleaned_data
        for week in range(4 if data["repeat"] else 1):
            OpenHours.objects.get_or_create(faculty=request.user, date=day + timedelta(weeks=week),
                                            start=data["start"], end=data["end"])
        messages.success(request, "Schedule updated.")
        return redirect(f"{request.path}?date={day}")
    blocks = {}
    for h in request.user.open_hours.all():
        label = f"{h.start:%I:%M}".lstrip("0") + " - " + f"{h.end:%I:%M}".lstrip("0")
        blocks.setdefault(h.date, []).append(label)
    notes = {d: items[0] if len(items) == 1 else f"{len(items)} blocks" for d, items in blocks.items()}
    cal = month_grid(day, notes)
    leaves = request.user.leaves.filter(end__gte=today)
    for week in cal["weeks"]:
        for cell in week:
            if any(l.start <= cell["date"] <= l.end for l in leaves):
                cell["note"] = "On leave"
    return render(request, "availability.html", {
        "leaves": leaves, "leave_form": LeaveForm(initial={"start": day, "end": day}),
        "bookings": Appointment.objects.filter(faculty=request.user, schedule__date=day)
                    .exclude(status="cancelled").order_by("schedule"),
        "form": form, "day": day, "past": day < today, "cal": cal, "query": "",
        "hours": request.user.open_hours.filter(date=day)})


@login_required
@require_POST
def remove_hours(request, pk):
    item = get_object_or_404(OpenHours, pk=pk, faculty=request.user)
    item.delete()
    return redirect(f"/availability/?date={item.date}")


@login_required
def history(request):
    """Past and cancelled appointments."""
    mine = Appointment.objects.filter(Q(student=request.user) | Q(faculty=request.user))
    items = mine.filter(Q(status="cancelled") | Q(schedule__lt=timezone.now())).order_by("-schedule")
    return render(request, "history.html", {"items": items})
