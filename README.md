# CCIS Consultation Appointment System
Student project for IT 120. Not an official CCIS system.

Django + PostgreSQL in Docker Compose, using the Observer design pattern.

## Prerequisites
Git and Docker Desktop (running).

## Run
1. Clone the repository and open its folder.
2. Copy `.env.example` to `.env` and replace every `change-me`.
3. `docker compose up --build -d`
4. Open http://localhost:8000

Demo accounts: `faculty_a` and `student1`, password = `DEMO_PASSWORD`.

## Accounts
- Students register on the site.
- Admin: http://localhost:8000/admin (user `admin`, password = `ADMIN_PASSWORD`).
- To add faculty: in admin, add a user, then add the `Faculty` group to it.

## Stop
`docker compose down` (add `-v` to also erase the database).
