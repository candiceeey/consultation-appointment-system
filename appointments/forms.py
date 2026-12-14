from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Appointment, Leave, Profile


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ["faculty", "topic", "details", "schedule"]
        widgets = {"schedule": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["faculty"].queryset = User.objects.filter(groups__name="Faculty")
        self.fields["faculty"].label_from_instance = lambda u: u.get_full_name() or u.username

    def clean(self):
        data = super().clean()
        faculty, when = data.get("faculty"), data.get("schedule")
        if faculty and when:
            local = timezone.localtime(when)
            taken = Appointment.objects.filter(faculty=faculty, schedule=when)
            if faculty.leaves.filter(start__lte=local.date(), end__gte=local.date()).exists():
                raise forms.ValidationError("The faculty is on leave that day.")
            if not faculty.open_hours.filter(date=local.date(), start__lte=local.time(), end__gt=local.time()):
                raise forms.ValidationError("The faculty isn't available at that time.")
            if taken.exclude(status="cancelled").exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError("That time is already booked.")
            mine = Appointment.objects.filter(student_id=self.instance.student_id, schedule=when)
            if mine.exclude(status="cancelled").exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError("You already have a consultation at that time.")
        return data

    def clean_schedule(self):
        schedule = self.cleaned_data["schedule"]
        if schedule <= timezone.now():
            raise forms.ValidationError("Pick a date and time in the future.")
        return schedule


class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["program", "office", "contact_number", "about"]


class HoursForm(forms.Form):
    start = forms.TimeField(label="From", widget=forms.TimeInput(attrs={"type": "time"}))
    end = forms.TimeField(label="Until", widget=forms.TimeInput(attrs={"type": "time"}))
    repeat = forms.BooleanField(label="Repeat weekly for 4 weeks", required=False)

    def clean(self):
        data = super().clean()
        if data.get("start") and data.get("end") and data["end"] <= data["start"]:
            raise forms.ValidationError("The end time must be after the start time.")
        return data


class RoleLoginForm(AuthenticationForm):
    role = forms.ChoiceField(label="I am a", choices=[("student", "Student"), ("faculty", "Faculty")],
                             widget=forms.RadioSelect, initial="student")
    field_order = ["role", "username", "password"]

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        is_faculty = user.groups.filter(name="Faculty").exists()
        if (self.cleaned_data.get("role") == "faculty") != is_faculty:
            actual = "Faculty" if is_faculty else "Student"
            raise forms.ValidationError(f"This is a {actual} account. Switch the toggle to {actual}.")


class LeaveForm(forms.ModelForm):
    class Meta:
        model = Leave
        fields = ["start", "end"]
        widgets = {"start": forms.DateInput(attrs={"type": "date"}), "end": forms.DateInput(attrs={"type": "date"})}

    def clean(self):
        data = super().clean()
        start, end = data.get("start"), data.get("end")
        if start and end and (end < start or end < timezone.localdate()):
            raise forms.ValidationError("Choose a valid date range that hasn't passed.")
        return data


class RegisterForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = ["username", "first_name", "last_name", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("first_name", "last_name", "email"):
            self.fields[name].required = True
