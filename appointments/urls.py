from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.urls import path

from . import views
from .forms import RoleLoginForm

urlpatterns = [
    path("", views.home, name="home"),
    path("login/", LoginView.as_view(template_name="form.html", authentication_form=RoleLoginForm, extra_context={"title": "Log in"}), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("register/", views.register, name="register"),
    path("book/", views.save_appointment, name="book"),
    path("edit/<int:pk>/", views.save_appointment, name="edit"),
    path("status/<int:pk>/<str:action>/", views.change_status, name="status"),
    path("leave/", views.add_leave, name="add_leave"),
    path("leave/remove/<int:pk>/", views.remove_leave, name="remove_leave"),
    path("settings/", views.profile_settings, name="settings"),
    path("password/", PasswordChangeView.as_view(template_name="form.html", success_url="/settings/",
         extra_context={"title": "Change password"}), name="password"),
    path("availability/", views.availability, name="availability"),
    path("availability/remove/<int:pk>/", views.remove_hours, name="remove_hours"),
    path("history/", views.history, name="history"),
    path("notifications/", views.notifications, name="notifications"),
]
