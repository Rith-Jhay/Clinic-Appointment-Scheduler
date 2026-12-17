# Clinic Appointment Scheduler

A Django app where patients book, move and cancel clinic appointments, and staff see the schedule. The clinic and all the demo patients are made up.

![Choosing a service and time](docs/booking.png)

## What it does

- Patients create an account, choose a service and pick from the times that are actually free.
- Appointments can be moved or cancelled online until 24 hours before.
- Staff can view, search and filter the next three weeks.

![Staff schedule](docs/schedule.png)

## Design decisions

- **No double bookings.** A database constraint allows one appointment per slot, so two people submitting at the same moment can't both get it.
- **Private by default.** Patients can only open their own appointments. Anyone else's returns "not found". The schedule needs a staff account.
- **No secrets in the code.** The secret key comes from an environment variable, and the database is never committed.

This is a rebuild of a 2023 project. The first version worked, but any signed-in user could open the staff page. Fixing access control was the main reason for the rewrite.

## Run it

Needs Python 3.12 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo --password choose-a-password
python manage.py runserver
```

Open http://localhost:8000 and sign in as `asha` (patient) or `staff`, using the password you chose.

Run the tests with `python manage.py test`.

## Deploying

A `Dockerfile` is included. Set `DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS`, serve it over HTTPS, and keep `/data` on a persistent volume.

This is a portfolio project. It has not been assessed for handling real patient data.
