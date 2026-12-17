from datetime import datetime, time, timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.formats import date_format

OPEN_WEEKDAYS = {0, 2, 5}  # Monday, Wednesday, Saturday
BOOKING_WINDOW_DAYS = 21
CHANGE_NOTICE = timedelta(hours=24)
SLOTS = [time(15 + i // 2, 30 * (i % 2)) for i in range(10)]  # 3 pm to 7:30 pm


class Appointment(models.Model):
    class Service(models.TextChoices):
        DOCTOR = "doctor", "Doctor appointment"
        NURSE = "nurse", "Nurse appointment"
        SOCIAL = "social", "Medical social services"
        HOME = "home", "Home assistance"

    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="appointments")
    service = models.CharField(max_length=10, choices=Service.choices)
    day = models.DateField()
    time = models.TimeField()
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["day", "time"]
        constraints = [
            # The database itself refuses a double booking, even if two people
            # submit at the same instant.
            models.UniqueConstraint(fields=["day", "time"], name="one_appointment_per_slot"),
        ]

    def __str__(self):
        return f"{self.get_service_display()}, {date_format(self.day, 'l j F')}, {self.time:%H:%M}"

    @property
    def starts(self):
        return timezone.make_aware(datetime.combine(self.day, self.time))

    @property
    def is_past(self):
        return self.starts < timezone.now()

    @property
    def can_change(self):
        return self.starts - timezone.now() >= CHANGE_NOTICE


def free_slots(now=None, ignore=None):
    """Return {day: [free times]} for every open day in the booking window.

    `ignore` is an appointment being moved, whose own slot counts as free.
    """
    now = timezone.localtime(now)
    days = [now.date() + timedelta(days=i) for i in range(BOOKING_WINDOW_DAYS + 1)]
    days = [d for d in days if d.weekday() in OPEN_WEEKDAYS]
    taken = Appointment.objects.filter(day__in=days)
    if ignore:
        taken = taken.exclude(pk=ignore.pk)
    taken = set(taken.values_list("day", "time"))
    free = {d: [t for t in SLOTS if (d, t) not in taken and (d > now.date() or t > now.time())] for d in days}
    return {d: times for d, times in free.items() if times}
