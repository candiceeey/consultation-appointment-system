def unread_count(request):
    if not request.user.is_authenticated:
        return {}
    return {"unread": request.user.notification_set.filter(is_read=False).count(),
            "faculty_user": request.user.groups.filter(name="Faculty").exists()}
