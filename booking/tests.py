from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import SLOTS, Appointment, free_slots

MONDAY = timezone.make_aware(datetime(2030, 1, 7, 16, 10))  # clinic is open, four slots gone


class BookingTests(TestCase):
    def setUp(self):
        self.asha = User.objects.create_user("asha", password="pw", first_name="Asha")
        self.ben = User.objects.create_user("ben", password="pw", first_name="Ben")
        self.staff = User.objects.create_user("staff", password="pw", is_staff=True)
        clock = patch("django.utils.timezone.now", return_value=MONDAY)
        clock.start()
        self.addCleanup(clock.stop)
        self.saturday = MONDAY.date() + timedelta(days=5)

    def appointment(self, user, day=None, at=time(15)):
        return Appointment.objects.create(patient=user, service="doctor", day=day or self.saturday, time=at)

    def test_only_open_days_and_future_times_are_free(self):
        free = free_slots()
        self.assertEqual({d.weekday() for d in free}, {0, 2, 5})
        self.assertEqual(free[MONDAY.date()][0], time(16, 30))
        self.assertEqual(max(free), MONDAY.date() + timedelta(days=21))

    def test_fully_booked_day_is_not_offered(self):
        for slot in SLOTS:
            self.appointment(self.asha, at=slot)
        self.assertNotIn(self.saturday, free_slots())

    def test_patient_can_book(self):
        self.client.force_login(self.asha)
        response = self.client.post(reverse("book"), {"service": "nurse", "slot": f"{self.saturday}T15:30"})
        self.assertRedirects(response, reverse("my_appointments"))
        self.assertEqual(self.asha.appointments.get().time, time(15, 30))

    def test_taken_closed_and_invalid_slots_are_refused(self):
        self.appointment(self.ben)
        self.client.force_login(self.asha)
        sunday = self.saturday + timedelta(days=1)
        for slot in [f"{self.saturday}T15:00", f"{sunday}T15:00", f"{self.saturday}T03:00", "nonsense", ""]:
            response = self.client.post(reverse("book"), {"service": "nurse", "slot": slot})
            self.assertEqual(response.status_code, 200, slot)
        self.assertEqual(self.asha.appointments.count(), 0)

    def test_database_refuses_double_booking(self):
        self.appointment(self.asha)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.appointment(self.ben)

    def test_losing_a_race_for_a_slot_shows_a_message(self):
        self.client.force_login(self.asha)
        from .forms import AppointmentForm
        real_save = AppointmentForm.save

        def save_after_someone_else(form, commit=True):
            self.appointment(self.ben)
            return real_save(form, commit)

        # The rival booking is rolled back with the transaction, so only the response matters.
        with patch.object(AppointmentForm, "save", save_after_someone_else):
            response = self.client.post(reverse("book"), {"service": "nurse", "slot": f"{self.saturday}T15:00"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.asha.appointments.count(), 0)

    def test_patients_cannot_touch_each_others_appointments(self):
        theirs = self.appointment(self.ben)
        self.client.force_login(self.asha)
        self.assertEqual(self.client.get(reverse("change", args=[theirs.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("cancel", args=[theirs.pk])).status_code, 404)
        self.assertTrue(Appointment.objects.filter(pk=theirs.pk).exists())

    def test_schedule_is_for_staff_only(self):
        self.appointment(self.ben)
        self.assertEqual(self.client.get(reverse("schedule")).status_code, 302)
        self.client.force_login(self.asha)
        self.assertEqual(self.client.get(reverse("schedule")).status_code, 302)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse("schedule"), {"q": "ben"}), "Ben")
        self.assertNotContains(self.client.get(reverse("schedule"), {"q": "zzz"}), "<td>Ben")

    def test_signed_out_visitors_must_sign_in(self):
        for name in ["book", "my_appointments"]:
            self.assertIn(reverse("login"), self.client.get(reverse(name)).url)

    def test_moving_keeps_one_appointment(self):
        mine = self.appointment(self.asha)
        self.client.force_login(self.asha)
        self.client.post(reverse("change", args=[mine.pk]), {"service": "doctor", "slot": f"{self.saturday}T18:00"})
        self.assertEqual(self.asha.appointments.get().time, time(18))

    def test_no_changes_within_24_hours(self):
        soon = self.appointment(self.asha, MONDAY.date(), time(18))
        self.client.force_login(self.asha)
        self.assertEqual(self.client.get(reverse("change", args=[soon.pk])).status_code, 302)
        self.client.post(reverse("cancel", args=[soon.pk]))
        self.assertTrue(Appointment.objects.filter(pk=soon.pk).exists())

    def test_cancel_needs_post(self):
        mine = self.appointment(self.asha)
        self.client.force_login(self.asha)
        self.assertEqual(self.client.get(reverse("cancel", args=[mine.pk])).status_code, 405)
        self.client.post(reverse("cancel", args=[mine.pk]))
        self.assertFalse(Appointment.objects.filter(pk=mine.pk).exists())

    def test_register_signs_in(self):
        response = self.client.post(reverse("register"), {
            "first_name": "Cleo", "last_name": "Example", "email": "cleo@example.com", "username": "cleo",
            "password1": "a-long-pass-phrase", "password2": "a-long-pass-phrase"})
        self.assertRedirects(response, reverse("book"))
