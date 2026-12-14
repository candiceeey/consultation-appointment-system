from django.contrib.auth.models import User
from django.db import models


class Appointment(models.Model):
    STATUS = [("pending", "Pending"), ("approved", "Approved"), ("cancelled", "Cancelled")]
    student = models.ForeignKey(User, models.CASCADE, related_name="bookings")
    faculty = models.ForeignKey(User, models.CASCADE, related_name="consultations")
    topic = models.CharField(max_length=150)
    schedule = models.DateTimeField()
    details = models.CharField(max_length=300, blank=True, default="")
    status = models.CharField(max_length=10, choices=STATUS, default="pending")
    cancel_reason = models.CharField(max_length=100, blank=True, default="")


class Notification(models.Model):
    user = models.ForeignKey(User, models.CASCADE)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)


class ActivityLog(models.Model):
    appointment = models.ForeignKey(Appointment, models.SET_NULL, null=True)
    message = models.TextField()
    created = models.DateTimeField(auto_now_add=True)


class Profile(models.Model):
    user = models.OneToOneField(User, models.CASCADE, related_name="profile")
    program = models.CharField("Program or department", max_length=100, blank=True)
    contact_number = models.CharField(max_length=20, blank=True)
    office = models.CharField("Consultation room (faculty)", max_length=100, blank=True, default="")
    about = models.CharField(max_length=200, blank=True)


class OpenHours(models.Model):
    """Hours a faculty member is free on one specific date."""
    faculty = models.ForeignKey(User, models.CASCADE, related_name="open_hours")
    date = models.DateField()
    start = models.TimeField()
    end = models.TimeField()

    class Meta:
        verbose_name_plural = "open hours"
        ordering = ["date", "start"]


class Leave(models.Model):
    faculty = models.ForeignKey(User, models.CASCADE, related_name="leaves")
    start = models.DateField("First day")
    end = models.DateField("Last day")

    class Meta:
        ordering = ["start"]
