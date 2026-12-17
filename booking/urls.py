from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("book/", views.book, name="book"),
    path("appointments/", views.my_appointments, name="my_appointments"),
    path("appointments/<int:pk>/change/", views.change, name="change"),
    path("appointments/<int:pk>/cancel/", views.cancel, name="cancel"),
    path("schedule/", views.schedule, name="schedule"),
]
