"""Observer pattern: views announce an event, every attached observer reacts."""
from abc import ABC, abstractmethod

from django.utils.formats import date_format
from django.utils.timezone import localtime

from .models import ActivityLog, Notification


def describe(appointment, event, actor):
    when = date_format(localtime(appointment.schedule), "M d, Y g:i A")
    reason = f" Reason: {appointment.cancel_reason}" if event == "cancelled" and appointment.cancel_reason else ""
    return f"Consultation '{appointment.topic}' on {when} was {event} by {actor.username}.{reason}"


class Observer(ABC):
    @abstractmethod
    def update(self, appointment, event, actor):
        ...


class NotificationObserver(Observer):
    def update(self, appointment, event, actor):
        # only the other person is notified, not the one who did the action
        recipient = appointment.faculty if actor == appointment.student else appointment.student
        Notification.objects.create(user=recipient, message=describe(appointment, event, actor))


class ActivityLogObserver(Observer):
    def update(self, appointment, event, actor):
        ActivityLog.objects.create(appointment=appointment, message=describe(appointment, event, actor))


class AppointmentSubject:
    def __init__(self):
        self._observers = []

    def attach(self, observer):
        self._observers.append(observer)

    def detach(self, observer):
        self._observers.remove(observer)

    def notify(self, appointment, event, actor):
        for observer in self._observers:
            observer.update(appointment, event, actor)


appointment_events = AppointmentSubject()
appointment_events.attach(NotificationObserver())
appointment_events.attach(ActivityLogObserver())
