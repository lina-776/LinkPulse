# LinkPulse Backend

The LinkPulse backend is a RESTful API built with Django and Django REST Framework. It powers user authentication, URL shortening, link management, redirection, click tracking, and analytics.

The backend follows a layered architecture that separates API views, serializers, business services, and database models.

---

## Table of Contents

- [Features](#features)
- [Technology Stack](#technology-stack)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Database Configuration](#database-configuration)
- [Environment Variables](#environment-variables)
- [API Endpoints](#api-endpoints)
- [Authentication](#authentication)
- [API Documentation](#api-documentation)
- [Testing](#testing)
- [Code Quality](#code-quality)
- [Production Configuration](#production-configuration)
- [Deployment](#deployment)
- [Additional Documentation](#additional-documentation)

---

## Features

### Authentication and User Management

- User registration and login.
- JWT access and refresh tokens.
- Refresh-token rotation and blacklisting.
- User profile retrieval and updates.
- Password changes with validation.
- Password hashing using Argon2 in production.
- Protected API endpoints.
- User-specific resource ownership.

### URL Shortening and Link Management

- Automatic six-character Base62 short-code generation.
- Collision-aware short-code generation.
- Custom short aliases.
- Link creation, retrieval, updating, and deletion.
- Strict destination URL validation.
- Protection against unsafe URL schemes.
- Protection against local and private network destinations.
- Redirect-loop protection.
- Duplicate alias and short-code protection.
- Link expiration by date.
- Maximum-click limits.
- Link filtering, searching, and pagination.

### Redirection and Click Tracking

- HTTP 302 redirection.
- GET-only redirect handling.
- HTTP 404 responses for unknown or inactive links.
- HTTP 410 responses for expired or exhausted links.
- Atomic click-quota enforcement.
- Click recording within database transactions.
- Anonymous redirect rate limiting.
- Referrer validation.

### Analytics

- Dashboard analytics.
- Individual-link analytics.
- Click records associated with shortened links.
- Aggregated click information.

Click counters and click records are currently processed synchronously as part of the redirect transaction.

---

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Framework | Django 5.2 |
| REST API | Django REST Framework |
| Authentication | Simple JWT |
| Database development | SQLite |
| Database production | PostgreSQL |
| Database access | Django ORM |
| API documentation | drf-spectacular |
| OpenAPI specification | OpenAPI |
| Password hashing | Argon2 |
| Production static files | WhiteNoise |
| Production application server | Gunicorn |
| Testing framework | pytest |
| Django testing integration | pytest-django |
| Code formatting | Black |
| Code linting | Ruff |

---

## Architecture

The backend follows a layered architecture:

```text
                 HTTP REQUEST
                      |
                      v
              ROUTES / URLS
                      |
                      v
               API VIEWS
               (Controllers)
                      |
                      v
                 SERIALIZERS
                      |
                      v
                SERVICES LAYER
                      |
                      v
                DJANGO MODELS
                      |
                      v
                  DJANGO ORM
                      |
                      v
                   DATABASE
```

### Applications

| Application | Responsibility |
|---|---|
| `users` | Registration, authentication, profiles, and password management |
| `links` | URL shortening, destination validation, link management, and redirection |
| `analytics` | Click recording and analytics endpoints |

### Services Layer

Business logic is separated from API views and serializers through dedicated service modules.

Located in `apps/links/services/`:

| Service | Responsibility |
|---|---|
| `link_management.py` | Link ownership, filtering, searching, creation, and alias validation |
| `redirect.py` | Redirect eligibility, safe referrer handling, and atomic click processing |
| `short_code.py` | Base62 short-code generation |
| `url_validation.py` | Destination URL validation and security checks |

This separation improves code reuse, maintainability, and testability.

---

## Project Structure

```text
backend/
|
|-- apps/
|   |
|   |-- users/
|   |   |-- migrations/
|   |   |-- serializers.py
|   |   |-- views.py
|   |   |-- urls.py
|   |   |-- models.py
|   |   |-- tests.py
|   |
|   |-- links/
|   |   |-- services/
|   |   |   |-- link_management.py
|   |   |   |-- redirect.py
|   |   |   |-- short_code.py
|   |   |   |-- url_validation.py
|   |   |
|   |   |-- management/
|   |   |-- migrations/
|   |   |-- serializers.py
|   |   |-- views.py
|   |   |-- urls.py
|   |   |-- models.py
|   |   |-- throttles.py
|   |   |-- tests.py
|   |   |-- test_business_logic.py
|   |   |-- test_integration.py
|   |   |-- test_concurrency.py
|   |
|   |-- analytics/
|   |   |-- migrations/
|   |   |-- models.py
|   |   |-- views.py
|   |   |-- urls.py
|   |   |-- utils.py
|   |   |-- tests.py
|   |
|-- config/
|   |-- settings/
|   |   |-- base.py
|   |   |-- development.py
|   |   |-- production.py
|   |
|   |-- urls.py
|   |-- asgi.py
|   |-- wsgi.py
|
|-- docs/
|   |-- api-integration.md
|
|-- requirements/
|   |-- base.txt
|   |-- development.txt
|   |-- production.txt
|
|-- pytest.ini
|-- pyproject.toml
|-- Procfile
|-- build.sh
|-- manage.py
|-- README.md
```

---

## Getting Started

### Prerequisites

- Python 3.11 or later.
- Git.
- PostgreSQL 17 or later for PostgreSQL testing and production.

SQLite is configured automatically for normal local development.

### 1. Create a Virtual Environment

From the backend directory:

```powershell
python -m venv .venv
```

Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 2. Install Development Dependencies

```powershell
python -m pip install -r requirements/development.txt
```

This installs the base backend dependencies and development tools, including:

- pytest
- pytest-django
- Black
- Ruff

### 3. Configure Environment Variables

From the project root, copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Configure a suitable development `DJANGO_SECRET_KEY`.

The development settings use SQLite by default. A PostgreSQL database URL is not required for normal development.

Environment files containing credentials must not be committed to Git.

### 4. Apply Database Migrations

From the backend directory:

```powershell
python manage.py migrate --settings=config.settings.development
```

### 5. Create an Administrator Account

Optional:

```powershell
python manage.py createsuperuser --settings=config.settings.development
```

### 6. Start the Development Server

```powershell
python manage.py runserver --settings=config.settings.development
```

The backend API will be available at:

`http://127.0.0.1:8000/`

---

## Database Configuration

### SQLite Development

The default development settings are:

`config.settings.development`

SQLite is configured automatically and stores the local database in:

`backend/db.sqlite3`

No PostgreSQL installation or database URL is required for normal development.

### PostgreSQL

Production settings use PostgreSQL through the `DATABASE_URL` environment variable.

Install production dependencies:

```powershell
python -m pip install -r requirements/production.txt
```

Configure the required environment variables in the root `.env` file.

Example PostgreSQL connection URL:

```text
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME
```

Use a dedicated database for testing. URL-encode special characters in database credentials when necessary.

To select production settings in PowerShell:

```powershell
$env:DJANGO_SETTINGS_MODULE = "config.settings.production"
```

For local PostgreSQL testing over HTTP, HTTPS redirection can be disabled in the current PowerShell session:

```powershell
$env:DJANGO_SECURE_SSL_REDIRECT = "false"
```

Check the database configuration:

```powershell
python manage.py check --settings=config.settings.production
```

Check database connectivity:

```powershell
python manage.py shell --settings=config.settings.production -c "from django.db import connection; connection.ensure_connection(); print('Database connection successful')"
```

Check migration status:

```powershell
python manage.py migrate --check --settings=config.settings.production
```

Automated tests must use a separate test database and must never run against production application data.

### Returning to Development Settings

To remove temporary PostgreSQL environment variables from the current PowerShell session:

```powershell
Remove-Item Env:DJANGO_SETTINGS_MODULE -ErrorAction SilentlyContinue
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:DJANGO_SECRET_KEY -ErrorAction SilentlyContinue
Remove-Item Env:DJANGO_SECURE_SSL_REDIRECT -ErrorAction SilentlyContinue
```

The default development configuration then uses SQLite.

---

## Environment Variables

The root `.env.example` file documents the backend environment variables.

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Django secret key |
| `DJANGO_ALLOWED_HOSTS` | Allowed backend hostnames |
| `DATABASE_URL` | PostgreSQL connection URL |
| `LINKPULSE_PUBLIC_DOMAINS` | Public domains used for redirect-loop protection |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Trusted origins for CSRF protection |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Allowed frontend origins |
| `DJANGO_SECURE_SSL_REDIRECT` | HTTPS redirection configuration |
| `DJANGO_SECURE_HSTS_SECONDS` | HSTS duration |

Development uses SQLite by default. Production settings use PostgreSQL and environment-based configuration.

Production secrets and database credentials must be configured through the deployment environment rather than committed to source control.

---

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register/` | Register a user |
| POST | `/api/auth/login/` | Obtain JWT tokens |
| POST | `/api/auth/refresh/` | Refresh JWT tokens |
| POST | `/api/auth/logout/` | Blacklist a refresh token |
| GET | `/api/auth/me/` | Retrieve the authenticated user's profile |
| PATCH | `/api/auth/me/` | Update the authenticated user's profile |
| POST | `/api/auth/change-password/` | Change the current password |

### Link Management

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/links/` | List the authenticated user's links |
| POST | `/api/links/` | Create a short link |
| GET | `/api/links/{id}/` | Retrieve a link |
| PUT/PATCH | `/api/links/{id}/` | Update a link |
| DELETE | `/api/links/{id}/` | Delete a link |

### Redirection

| Method | Endpoint | Description |
|---|---|---|
| GET | `/{short_code}` | Redirect to the original destination |

Redirect responses:

| HTTP Status | Meaning |
|---|---|
| 302 | Successful redirection |
| 404 | Unknown or inactive short link |
| 410 | Expired or exhausted short link |
| 429 | Anonymous redirect rate limit exceeded |

Only GET requests are accepted for short-link redirection.

The redirect operation enforces maximum-click limits atomically and records click activity within a database transaction.

### Analytics

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/analytics/` | Retrieve dashboard analytics |
| GET | `/api/analytics/{link_id}/` | Retrieve analytics for an individual link |

Analytics endpoints require authentication and enforce link ownership permissions.

### Health Check

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health/` | Check application and database availability |
| GET | `/api/health/` | Health-check alias |

The health endpoint verifies database connectivity and returns the service status.

---

## Authentication

The backend uses JSON Web Tokens through Simple JWT.

Token configuration:

| Setting | Duration |
|---|---|
| Access token | 15 minutes |
| Refresh token | 7 days |

Refresh tokens are rotated and blacklisted after rotation.

Authenticated requests use the following HTTP header:

```http
Authorization: Bearer <access_token>
```

---

## API Documentation

The API documentation is generated using drf-spectacular and OpenAPI.

Start the development server before accessing these endpoints.

| Resource | URL |
|---|---|
| API Root | `http://127.0.0.1:8000/` |
| Swagger UI | `http://127.0.0.1:8000/docs/` |
| Swagger UI API Alias | `http://127.0.0.1:8000/api/docs/` |
| ReDoc | `http://127.0.0.1:8000/api/redoc/` |
| OpenAPI Schema | `http://127.0.0.1:8000/api/schema/` |
| Health Check | `http://127.0.0.1:8000/health/` |

For frontend integration, see:

[`docs/api-integration.md`](docs/api-integration.md)

---

## Testing

The backend uses pytest and pytest-django.

Test discovery is configured in `pytest.ini` and includes Django test files and standalone test modules under `apps/`.

### Run the Complete Test Suite

Using development settings:

```powershell
python -m pytest --ds=config.settings.development -v
```

### Run Tests for Individual Applications

```powershell
python -m pytest apps/users/tests.py -v
python -m pytest apps/links/tests.py -v
python -m pytest apps/analytics/tests.py -v
```

### Run Business Logic Tests

```powershell
python -m pytest apps/links/test_business_logic.py -v
```

### Run Integration Tests

```powershell
python -m pytest apps/links/test_integration.py -v
```

### Run the PostgreSQL Concurrency Test

The concurrency test requires PostgreSQL and is skipped when SQLite is active.

Configure `config.settings.production` to use a dedicated PostgreSQL test database, then run:

```powershell
python -m pytest --ds=config.settings.production apps/links/test_concurrency.py -v
```

The concurrency test verifies that:

- The maximum click limit is never exceeded.
- Only eligible redirect requests succeed.
- Rejected requests do not increment click counters.
- Click records remain consistent with successful redirects.

### Database Test Safety

Django creates a separate test database for the test run and cleans it up afterward.

Always verify that the configured PostgreSQL connection points to a dedicated test database rather than production application data.

---

## Code Quality

Black and Ruff are configured in `pyproject.toml`.

### Ruff

Check the backend for linting issues:

```powershell
python -m ruff check .
```

### Black

Check Python formatting:

```powershell
python -m black --check .
```

Format Python files:

```powershell
python -m black .
```

### Django System Checks

```powershell
python manage.py check --settings=config.settings.development
```

### Migration Consistency

```powershell
python manage.py makemigrations --check --dry-run --settings=config.settings.development
```

---

## Production Configuration

Production settings are defined in:

`config/settings/production.py`

The production configuration includes:

- PostgreSQL database connectivity through `DATABASE_URL`.
- Environment-based Django secret keys.
- Configurable allowed hosts.
- Explicit CORS and CSRF trusted origins.
- HTTPS redirection and secure cookies.
- Security response headers.
- Argon2 password hashing.
- WhiteNoise static-file serving.
- Django 5.2 `STORAGES` configuration.

### Static Files

Static assets are collected into the directory configured by `STATIC_ROOT`.

Run:

```powershell
python manage.py collectstatic --noinput --settings=config.settings.production
```

WhiteNoise serves collected static files in production.

The generated `backend/staticfiles/` directory is excluded from version control.

### Deployment Configuration

The backend includes two deployment files:

**`Procfile`**

Starts the Django application using Gunicorn:

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT
```

**`build.sh`**

The production build script:

```bash
#!/usr/bin/env bash
set -o errexit

export DJANGO_SETTINGS_MODULE=config.settings.production

pip install -r requirements/production.txt
python manage.py collectstatic --no-input
python manage.py migrate
```

The build script installs production dependencies, collects static assets, and applies database migrations.

---

## Additional Documentation

| Document | Location |
|---|---|
| Root Project Documentation | [`../README.md`](../README.md) |
| API Integration Guide | [`docs/api-integration.md`](docs/api-integration.md) |
| UML Documentation | [`../docs/uml/README.md`](../docs/uml/README.md) |

---