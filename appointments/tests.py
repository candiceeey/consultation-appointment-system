from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.utils import timezone

from .forms import AppointmentForm
from .models import ActivityLog, Appointment, Notification, OpenHours


class ObserverTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user("s")
        self.faculty = User.objects.create_user("f")
        self.faculty.groups.add(Group.objects.create(name="Faculty"))
        self.item = Appointment.objects.create(
            student=self.student, faculty=self.faculty, topic="Grades", schedule=timezone.now())

    def test_approval_triggers_observers(self):
        self.client.force_login(self.faculty)
        self.client.post(f"/status/{self.item.pk}/approve/")
        self.assertEqual(Notification.objects.get().user, self.student)
        self.assertEqual(ActivityLog.objects.count(), 1)
        self.assertContains(self.client.get("/"), "Approved")
        self.assertNotContains(self.client.get("/notifications/"), "was approved")
        self.client.force_login(self.student)
        self.assertContains(self.client.get("/notifications/"), "was approved")

    def test_outsider_cannot_cancel(self):
        self.client.force_login(User.objects.create_user("x"))
        self.assertEqual(self.client.post(f"/status/{self.item.pk}/cancel/").status_code, 403)


class ScheduleTests(TestCase):
    def test_calendar_hours_and_booking(self):
        faculty = User.objects.create_user("f2")
        faculty.groups.add(Group.objects.create(name="Faculty"))
        day = timezone.localdate() + timedelta(days=2)
        self.client.force_login(faculty)
        self.client.post(f"/availability/?date={day}", {"start": "08:00", "end": "09:00", "repeat": "on"})
        self.assertEqual(OpenHours.objects.count(), 4)
        self.assertContains(self.client.get(f"/availability/?date={day}"), "8:00")
        self.client.force_login(User.objects.create_user("s2"))
        url = f"/book/?faculty={faculty.pk}&date={day}"
        self.assertContains(self.client.get(url), "8:30 AM")
        self.client.post(url, {"faculty": faculty.pk, "topic": "Hi", "schedule": f"{day}T08:30"})
        self.assertEqual(Appointment.objects.count(), 1)
        self.assertContains(self.client.get(url), "8:30 AM (not available)")


class CancelAndLeaveTests(TestCase):
    def test_reason_required_and_leave_cancels(self):
        faculty = User.objects.create_user("f3", password="pw-123456x")
        faculty.groups.add(Group.objects.create(name="Faculty"))
        student = User.objects.create_user("s3")
        item = Appointment.objects.create(student=student, faculty=faculty, topic="Thesis",
                                          schedule=timezone.now() + timedelta(days=1))
        wrong = self.client.post("/login/", {"role": "student", "username": "f3", "password": "pw-123456x"})
        self.assertContains(wrong, "Faculty account")
        self.client.force_login(faculty)
        self.client.post(f"/status/{item.pk}/cancel/")
        item.refresh_from_db()
        self.assertEqual(item.status, "pending")
        day = timezone.localtime(item.schedule).date()
        self.client.post("/leave/", {"start": day, "end": day})
        item.refresh_from_db()
        self.assertEqual(item.cancel_reason, "Faculty on leave")
        self.assertIn("Faculty on leave", Notification.objects.get(user=student).message)
        self.assertNotContains(self.client.get("/"), "Thesis")
        self.assertContains(self.client.get("/availability/"), "Set On Leave")
        self.assertNotContains(self.client.get("/"), "End leave")


class AccessTests(TestCase):
    def test_student_cannot_use_faculty_actions(self):
        faculty = User.objects.create_user("f4")
        student = User.objects.create_user("s4")
        item = Appointment.objects.create(student=student, faculty=faculty, topic="A",
                                          schedule=timezone.now() + timedelta(days=1))
        self.client.force_login(student)
        self.assertEqual(self.client.post(f"/status/{item.pk}/approve/").status_code, 403)
        self.assertEqual(self.client.post("/leave/", {}).status_code, 403)
        self.assertEqual(self.client.get("/availability/").status_code, 403)
        self.assertContains(self.client.get("/"), "Waiting for approval (1)")


class FinalTests(TestCase):
    def test_register_history_and_admin_pages(self):
        self.client.post("/register/", {"username": "new1", "first_name": "A", "last_name": "B",
                         "email": "a@b.com", "password1": "Zx!93kdlq0p", "password2": "Zx!93kdlq0p"})
        user = User.objects.get(username="new1")
        Appointment.objects.create(student=user, faculty=user, topic="Old one",
                                   schedule=timezone.now() - timedelta(days=3))
        self.assertContains(self.client.get("/history/"), "Old one")
        self.client.force_login(User.objects.create_superuser("boss", password="x"))
        self.assertEqual(self.client.get("/admin/appointments/appointment/").status_code, 200)
