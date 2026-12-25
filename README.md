# CityCare Clinic booking system

Appointment booking for a single-doctor clinic: a Django website, a JSON API and an Android app that share one PostgreSQL database.

**Status:** version 1 demo. It is not ready for real patient data.

Live demo: <https://citycare-clinic-demo.onrender.com> (the free server sleeps when unused, so the first request can take about a minute).

## Features

- Patients register, log in, book free 30-minute times up to 30 days ahead, and cancel up to 2 hours before.
- Staff see the daily schedule and book walk-in patients. Working hours and holidays are set in the Django admin.
- A database constraint prevents two appointments from overlapping.
- Times use India time (Asia/Kolkata).

## Project layout

| Folder | Contents |
| --- | --- |
| `config/` | Settings, URLs, rate limiting |
| `accounts/` | Email-based user accounts |
| `bookings/` | Booking rules, website views, reminders |
| `api/` | JSON API for the app, under `/api/v1/` |
| `templates/`, `assets/`, `static/` | Website pages and styles |
| `mobile/` | Expo (React Native) Android app |

## Run the website locally

You need Python 3.13, PostgreSQL and Node.js. The commands below are for Windows PowerShell.

1. Create a PostgreSQL user and database. The user needs permission to create databases, so that tests can run.
2. Install the Python packages:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements-dev.txt
   ```

3. Copy `.env.example` to `.env` and fill in your values. Never commit `.env`.
4. Set up the database and start the server:

   ```powershell
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver
   ```

5. Open <http://127.0.0.1:8000/admin/> and add **Working hours**. Without them, no times are offered.

To rebuild the styles after changing them:

```powershell
npm ci
npm run build
```

## Run the app

```powershell
cd mobile
npm ci
npx expo start
```

Set `EXPO_PUBLIC_API_URL` to the server's address ending in `/api/v1`, in `mobile/.env` for development. A phone cannot reach your computer through `127.0.0.1`.

To build an installable APK, set the same variable in `mobile/eas.json`, then run:

```powershell
npx eas-cli build -p android --profile preview
```

## Checks

```powershell
ruff check .
ruff format --check .
python manage.py makemigrations --check --dry-run
pytest
pip-audit -r requirements.txt
```

GitHub Actions runs these on every push and pull request.

## Known limits of the demo

- Password reset and reminder emails are not delivered on the free hosting.
- Reminders are not scheduled. They are sent by `python manage.py send_reminders`.
- One clinic and one doctor. The app is built for Android only.

Before real use it needs a privacy notice and consent, a way to correct or delete data, two-step login for staff, a limit on upcoming bookings, paid hosting with tested backups, an email service, error monitoring and a legal review.
