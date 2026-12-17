from django.contrib import admin

from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ["day", "time", "service", "patient"]
    list_filter = ["service", "day"]
