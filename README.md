# Hospital Facility Management System (HFMS)

An enterprise-grade platform for managing hospital infrastructure and non-clinical operations from one workspace.

## Initial scope

- Facility directory: campuses, buildings, floors, wards, rooms and spaces
- Asset register: equipment, generators, HVAC, furniture and lifecycle records
- Maintenance: service requests, work orders, preventive schedules and technician assignments
- Inventory: consumables, spare parts, stock movements and reorder thresholds
- Housekeeping: cleaning schedules, inspections and sanitation records
- Utilities: electricity, water, fuel and generator usage logs
- Vendors: suppliers, contractors, contracts and service history
- Incidents: operational faults, safety reports, escalation and resolution tracking
- Analytics: operational KPIs, maintenance costs and service performance

## Technology

- Python 3.12+
- Flask application factory
- SQLAlchemy 2.x and Flask-Migrate
- PostgreSQL in production
- Bootstrap-based responsive interface
- Gunicorn on Render

## Architecture boundaries

HFMS manages facilities and hospital support operations. It is not an electronic medical record system and must not store clinical notes, diagnoses, prescriptions or patient medical records.

## Local development

1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and set a strong `SECRET_KEY`.
4. Run database migrations: `flask --app run.py db upgrade`
5. Start the app: `flask --app run.py run --debug`

For a quick local smoke test, the application can start with SQLite when `DATABASE_URL` is not set. Production must use PostgreSQL and a persistent secret.

## Deployment

The included `render.yaml` defines a Render web service and managed PostgreSQL database. Review the plan and expected costs in Render before provisioning production resources.

## Security baseline

- Role-based authorization is enforced server-side.
- Passwords are stored as secure hashes.
- CSRF protection is enabled for forms.
- Secrets and database credentials are supplied through environment variables.
- Production cookies are secure and HTTP-only.
- Audit-sensitive actions should be recorded as the domain modules are implemented.

## Status

Foundation scaffold in progress. Domain workflows, migrations, tests and production hardening are added incrementally.
