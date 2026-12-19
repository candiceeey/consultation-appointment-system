# CCIS Faculty Consultation Appointment System

Student project for IT 120 (Integrative Programming and Technologies 2). Not an official CCIS system.

A web app where students book consultations with faculty, and faculty set their available hours, approve requests, and manage leave. Built with **Django** and **PostgreSQL**, packaged with **Docker Compose**, and using the **Observer design pattern** for notifications and the activity log.

## Features

- **Students:** register, pick an available date and time from a calendar, book, edit a pending request, cancel with a reason, view notifications and history.
- **Faculty:** set consultation hours per date, approve or decline requests, set leave (affected appointments are cancelled and students notified).
- **Admin:** manage users and groups, view all appointments and the activity log.

## Prerequisites

- [Git](https://git-scm.com/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), open and running (on Windows it uses WSL 2)
- Port `8000` free on your computer

Python is **not** needed to run the app with Docker.

## Setup and run

1. Clone the repository and open its folder:

   ```
   git clone https://github.com/candiceeey/consultation-appointment-system.git
   cd consultation-appointment-system
   ```

2. Create your `.env` file from the example:

   ```
   copy .env.example .env
   ```

   On macOS or Linux, use `cp .env.example .env`.

3. Open `.env` and replace every `change-me` with your own value. Use letters and numbers only, with no spaces around `=`.

   | Variable | What to put |
   | --- | --- |
   | `SECRET_KEY` | A long random string |
   | `POSTGRES_PASSWORD` | Any database password |
   | `DEMO_PASSWORD` | Password for the demo accounts `student1` and `faculty_a` |
   | `ADMIN_PASSWORD` | Password for the `admin` account |

   Leave the other lines as they are. Never commit `.env`.

4. Build and start everything:

   ```
   docker compose up --build -d
   ```

   The first run takes a few minutes. Check that both services are up:

   ```
   docker compose ps
   ```

5. Open http://localhost:8000

## Accounts

| Account | Password | Use |
| --- | --- | --- |
| `student1` | `DEMO_PASSWORD` | Student features (choose **Student** on the login page) |
| `faculty_a` | `DEMO_PASSWORD` | Faculty features (choose **Faculty**) |
| `admin` | `ADMIN_PASSWORD` | Admin page at http://localhost:8000/admin |

Students can also register on the site. To create another faculty account, open the admin page, add a user, then add the **Faculty** group to that user.

## Try it

1. Log in as `faculty_a`, open **My schedule**, click a date, and add hours.
2. Log in as `student1`, click **Book a consultation**, choose the date and time, and submit.
3. Log in as `faculty_a` and approve the request.
4. Log in as `student1` and open **Notifications**.

## Design pattern: Observer

The booking views only announce an event (booked, updated, approved, cancelled). Observers react on their own: one notifies the other person, one writes the activity log.

- Code: `appointments/observers.py`
- Used in: `appointments/views.py` (`appointment_events.notify(...)`)

## Docker overview

| Part | Details |
| --- | --- |
| `web` service | Django app built from the `Dockerfile`, port `8000` |
| `db` service | PostgreSQL 17, data kept in the `postgres_data` volume |
| `.env` | Settings and secrets, not stored in Git |

Useful commands:

```
docker compose ps                  # running services
docker compose logs web            # app logs
docker compose down                # stop and remove containers (data is kept)
docker compose down -v             # also erase the database
```

## Run the tests

```
docker compose exec web python manage.py test
```

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Cannot connect to the Docker API | Open Docker Desktop and wait for it to say the engine is running |
| `.env`: key cannot contain a space | Check that `.env` has only `NAME=value` lines |
| Port 8000 already in use | Stop the other program or container using it |
| Login says "This is a Faculty/Student account" | Switch the Student/Faculty toggle to match the account |
| Changes do not appear | Rebuild with `docker compose up --build -d` |

## Project structure

```
appointments/     main app: models, views, forms, observers, templates, tests
config/           Django settings
Dockerfile        builds the web image
docker-compose.yml  web + db services and the volume
.env.example      template for your .env
```

## Team

| Member | Role |
| --- | --- |
| Jade Vicente | Backend and design pattern |
| Chique Cruiz | Frontend |
| Candylyn Rose Muldez | Docker, database, repository |
