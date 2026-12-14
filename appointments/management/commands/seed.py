import os

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create the Faculty group and demo accounts"

    def handle(self, *args, **options):
        group, _ = Group.objects.get_or_create(name="Faculty")
        admin_password = os.environ.get("ADMIN_PASSWORD")
        if admin_password and not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", password=admin_password)
        password = os.environ.get("DEMO_PASSWORD")
        if not password:
            self.stdout.write("DEMO_PASSWORD not set, skipping demo accounts.")
            return
        for name in ("faculty_a", "student1"):
            user, created = User.objects.get_or_create(username=name)
            if created:
                user.set_password(password)
                user.save()
            if name == "faculty_a":
                user.groups.add(group)
