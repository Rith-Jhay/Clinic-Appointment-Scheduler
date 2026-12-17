from datetime import timedelta

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AppointmentForm, RegisterForm
from .models import BOOKING_WINDOW_DAYS, Appointment, free_slots


def home(request):
    day, times = next(iter(free_slots().items()), (None, []))
    return render(request, "booking/home.html", {"next_day": day, "next_time": times[0] if times else None})


def register(request):
    if request.user.is_authenticated:
        return redirect("my_appointments")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        messages.success(request, "Your account is ready. You can book now.")
        return redirect("book")
    return render(request, "registration/register.html", {"form": form})


def _appointment_form(request, appointment, done):
    form = AppointmentForm(request.POST or None, instance=appointment)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                saved = form.save()
        except IntegrityError:
            # Someone else took the slot between the check and the save.
            form = AppointmentForm(request.POST, instance=appointment)
            form.full_clean()
        else:
            messages.success(request, f"{done}: {saved}.")
            return redirect("my_appointments")
    return render(request, "booking/form.html", {"form": form, "moving": appointment.pk is not None})


@login_required
def book(request):
    return _appointment_form(request, Appointment(patient=request.user), "Booked")


def _own_appointment(request, pk):
    """Patients can only ever reach their own appointments; others get a 404."""
    return get_object_or_404(Appointment, pk=pk, patient=request.user)


@login_required
def change(request, pk):
    appointment = _own_appointment(request, pk)
    if not appointment.can_change:
        messages.error(request, "Appointments can't be changed online within 24 hours. Please call the clinic.")
        return redirect("my_appointments")
    return _appointment_form(request, appointment, "Moved")


@login_required
@require_POST
def cancel(request, pk):
    appointment = _own_appointment(request, pk)
    if appointment.can_change:
        appointment.delete()
        messages.success(request, "Your appointment is cancelled.")
    else:
        messages.error(request, "Appointments can't be cancelled online within 24 hours. Please call the clinic.")
    return redirect("my_appointments")


@login_required
def my_appointments(request):
    mine = list(request.user.appointments.all())
    return render(request, "booking/mine.html", {
        "upcoming": [a for a in mine if not a.is_past], "past": [a for a in mine if a.is_past][::-1]})


@staff_member_required(login_url="login")
def schedule(request):
    today = timezone.localdate()
    items = Appointment.objects.select_related("patient").filter(
        day__range=[today, today + timedelta(days=BOOKING_WINDOW_DAYS)])
    query = request.GET.get("q", "").strip()
    for word in query.split():
        items = items.filter(Q(patient__first_name__icontains=word) | Q(patient__last_name__icontains=word))
    service = request.GET.get("service", "")
    if service in Appointment.Service.values:
        items = items.filter(service=service)
    return render(request, "booking/schedule.html", {
        "items": items, "query": query, "service": service, "services": Appointment.Service.choices})
