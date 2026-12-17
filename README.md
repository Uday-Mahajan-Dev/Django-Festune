# Festune

A Django web application that lets colleges run their event calendars end to end: administrators publish events and import student rosters, and students sign in with an emailed one time password to register as participants or audience members.

## Features

| Area | Capability |
|:---|:---|
| Authentication | Separate student and administrator sign in; students authenticate with an emailed OTP, with resend support |
| Event management | Create, edit and delete events with type, venue, date, registration deadline, target academic year, and separate limited or unlimited capacity for participants and audience |
| Registration | Students register as a participant or as audience, with per event switches for each mode, can decline a registration, and receive a unique ticket ID |
| Rosters | Bulk import of students from CSV, searchable student list |
| Reporting | Registrant lists per event and live remaining seat counts |
| Notifications | Automated email reminders the day before an event, scheduled through Django Q |

## Technology

| Layer | Technology |
|:---|:---|
| Backend | Python, Django |
| Database | MySQL |
| Frontend | Django templates, HTML, CSS, Bootstrap |
| Background jobs | Django Q |
| Email | SMTP (Gmail) |
| Configuration | python dotenv |

## Project structure

```
festune/
  accounts/    Models, views, templates and scheduled tasks for students, admins and events
  mainapp/     Supporting app module
  festune/     Project settings and URL configuration
  manage.py
```

## Running locally

```bash
git clone https://github.com/Uday-Mahajan-Dev/Django-Festune.git
cd Django-Festune/festune

python -m venv .venv
source .venv/bin/activate
pip install django mysqlclient django-q python-dotenv
```

Create a `.env` file with your database and email credentials, create a MySQL database named `festune`, then run:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py qcluster &       # background worker for reminders
python manage.py runserver
```

The application is served at `http://localhost:8000`.
