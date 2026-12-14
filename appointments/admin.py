from django.contrib import admin

from .models import ActivityLog, Appointment, Leave, OpenHours, Profile

admin.site.site_header = "CCIS Connect Administration"
admin.site.register([Leave, OpenHours, Profile])


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ["topic", "student", "faculty", "schedule", "status"]
    list_filter = ["status"]
    search_fields = ["topic", "student__username", "faculty__username"]


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ["created", "message"]
