"""Create made-up patients, a staff account and appointments for a local demo."""
import random

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from booking.models import Appointment, free_slots

NAMES = [("Asha", "Example"), ("Ben", "Sample"), ("Chloe", "Demo"), ("Dev", "Placeholder"), ("Ella", "Test")]


class Command(BaseCommand):
    help = __doc__

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="password for every demo account")

    def handle(self, *args, password, **options):
        if not settings.DEBUG:
            raise CommandError("Demo accounts can only be created when DJANGO_DEBUG=1.")
        users = get_user_model().objects
        staff, _ = users.get_or_create(username="staff", defaults={
            "first_name": "Sam", "last_name": "Staff", "is_staff": True})
        patients = [users.get_or_create(username=first.lower(), defaults={
            "first_name": first, "last_name": last, "email": f"{first.lower()}@example.com"})[0] for first, last in NAMES]
        for user in [staff, *patients]:
            user.set_password(password)
            user.save()
        rng = random.Random(1)
        slots = [(day, t) for day, times in free_slots().items() for t in times]
        for day, t in rng.sample(slots, min(24, len(slots))):
            Appointment.objects.create(patient=rng.choice(patients), service=rng.choice(Appointment.Service.values),
                                       day=day, time=t)
        self.stdout.write("Ready. Sign in as 'staff' or 'asha' with the password you chose.")
