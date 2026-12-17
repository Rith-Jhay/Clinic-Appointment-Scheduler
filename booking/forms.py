from datetime import datetime

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.utils.formats import date_format

from .models import Appointment, free_slots


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=50)
    last_name = forms.CharField(max_length=50)
    email = forms.EmailField()

    class Meta:
        model = get_user_model()
        fields = ["first_name", "last_name", "email", "username"]


class AppointmentForm(forms.ModelForm):
    """Choose a service and one free slot. Only free slots are accepted."""

    slot = forms.ChoiceField()

    class Meta:
        model = Appointment
        fields = ["service"]
        widgets = {"service": forms.RadioSelect}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["service"].choices = Appointment.Service.choices
        self.days = free_slots(ignore=self.instance if self.instance.pk else None)
        self.fields["slot"].choices = [
            (f"{d}T{t:%H:%M}", f"{date_format(d, 'l j F')}, {t:%H:%M}") for d, times in self.days.items() for t in times]
        self.fields["slot"].error_messages = {
            "required": "Choose a time.",
            "invalid_choice": "That time has just been taken. Choose another.",
        }
        if self.instance.pk:
            self.initial["slot"] = f"{self.instance.day}T{self.instance.time:%H:%M}"

    def clean_slot(self):
        return datetime.fromisoformat(self.cleaned_data["slot"])

    def save(self, commit=True):
        slot = self.cleaned_data["slot"]
        self.instance.day, self.instance.time = slot.date(), slot.time()
        return super().save(commit)
