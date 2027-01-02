# LinkPulse

[![LinkPulse CI](https://github.com/lina-776/LinkPulse/actions/workflows/ci.yml/badge.svg)](https://github.com/lina-776/LinkPulse/actions/workflows/ci.yml)

**LinkPulse** is a secure URL-shortening and link-analytics platform developed as a Software Engineering project. It enables users to create, customize, and manage short URLs while monitoring link performance through click tracking and analytics.

The project follows a client-server architecture consisting of a React frontend and a Django REST Framework backend.

## Table of Contents

- [Features](#features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
  - [Backend Applications](#backend-applications)
  - [Services Layer](#services-layer)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Backend Setup](#backend-setup)
  - [Frontend Setup](#frontend-setup)
- [Environment Variables](#environment-variables)
- [API Documentation](#api-documentation)
- [Testing and Code Quality](#testing-and-code-quality)
- [CI/CD Pipeline](#cicd-pipeline)
- [UML Documentation](#uml-documentation)
- [Project Documentation](#project-documentation)
- [Team Members and Responsibilities](#team-members-and-responsibilities)
- [Project Status](#project-status)

---

## Features

### Authentication and User Management

- User registration and authentication.
- JWT access and refresh tokens.
- Token rotation and refresh-token blacklisting.
- User profile management.
- Password changes with validation.
- Protected endpoints and user-specific resource access.

### URL Shortening and Link Management

- Automatic six-character Base62 short-code generation.
- Custom short aliases.
- Link creation, retrieval, updating, and deletion.
- Destination URL validation.
- Protection against unsafe URLs and redirect loops.
- Duplicate alias and short-code protection.
- Link expiration by date.
- Maximum-click limits.

### Redirection and Click Tracking

- HTTP 302 redirection.
- HTTP 404 responses for unknown or inactive links.
- HTTP 410 responses for expired or exhausted links.
- Atomic click-quota enforcement.
- Click recording and tracking.
- Anonymous redirect rate limiting.

### Analytics

- Dashboard analytics.
- Individual link analytics.
- Click records associated with shortened links.

Click counters and click records are currently updated synchronously as part of the redirect transaction. The country is filled in afterwards, in the background.

### Frontend

The React frontend contains application areas for authentication, dashboard, link management, analytics, and user profiles.

The frontend technology stack includes QR-code generation support.

---

## Country Analytics

The redirect records each click, then asks Upstash QStash to look up the visitor's country in the background, so the visitor does not wait. The analytics endpoints return it as `country_breakdown`. IP addresses are not stored in the database.

Live API: https://linkpulse-api-me31.onrender.com (documentation at `/api/docs/`)

- Setup and environment variables: [DEPLOYMENT.md](DEPLOYMENT.md)
- Design decisions: [ADR.md](ADR.md)

Status: verified against live QStash.

## Technology Stack

| Area | Technologies |
|---|---|
| Frontend | React, JavaScript, Vite |
| Routing | React Router |
| API communication | Axios |
| Data fetching | TanStack React Query |
| Charts | Recharts |
| QR codes | qrcode.react |
| Icons | Lucide React |
| Styling | Tailwind CSS |
| Backend | Python, Django 5.2 |
| REST API | Django REST Framework |
| Authentication | Simple JWT |
| Development database | SQLite |
| Production database | PostgreSQL |
| ORM | Django ORM |
| API documentation | drf-spectacular, OpenAPI |
| Password hashing | Argon2 |
| Static-file serving | WhiteNoise |
| Application server | Gunicorn |
| Backend testing | pytest, pytest-django |
| Backend formatting | Black |
| Backend linting | Ruff |
| Frontend testing | Vitest, Testing Library |
| CI/CD | GitHub Actions |
| Background jobs | Upstash QStash |
| Geolocation | ipwho.is |

---

## System Architecture

LinkPulse follows a client-server architecture with a layered backend structure.

```text
                    USER
                      |
                      v
               REACT FRONTEND
                 (Vite)
                      |
                      | HTTP / REST API
                      v
             DJANGO REST FRAMEWORK
                      |
               API / VIEW LAYER
                      |
              SERVICES LAYER
                      |
          +-----------+-----------+
          |           |           |
          v           v           v
        USERS       LINKS     ANALYTICS
          |           |           |
          +-----------+-----------+
                      |
                      v
                 DJANGO ORM
                      |
                      v
             DATABASE LAYER
               SQLite / PostgreSQL
```

### Backend Applications

The Django backend is organized into three main applications:

| Application | Responsibility |
|---|---|
| `users` | User registration, authentication, JWT management, profiles, and password management |
| `links` | URL shortening, destination validation, link management, and redirection |
| `analytics` | Click records, dashboard analytics, and individual-link analytics |

### Services Layer

The links application separates business logic from API views and serializers through dedicated service modules.

| Service | Responsibility |
|---|---|
| `link_management.py` | Link ownership, filtering, searching, creation, and custom alias validation |
| `redirect.py` | Redirect eligibility, safe referrer handling, and atomic click processing |
| `short_code.py` | Random Base62 short-code generation |
| `url_validation.py` | Destination URL validation and protection against unsafe destinations |

This separation keeps business logic reusable and makes the application easier to maintain and test.

### Database

The backend uses Django ORM for database access.

- SQLite is used for local development.
- PostgreSQL is used for production configuration and concurrency testing.
- Database migrations manage schema changes.
- Database indexes support frequently queried fields and relationships.

---

## Repository Structure

```text
LinkPulse/
|
|-- .github/
|   |-- workflows/
|       |-- ci.yml
|
|-- backend/
|   |-- apps/
|   |   |-- users/
|   |   |-- links/
|   |   |   |-- services/
|   |   |   |-- management/
|   |   |   |-- migrations/
|   |   |   |-- tests.py
|   |   |   |-- test_business_logic.py
|   |   |   |-- test_integration.py
|   |   |   |-- test_concurrency.py
|   |   |
|   |   |-- analytics/
|   |
|   |-- config/
|   |   |-- settings/
|   |   |   |-- base.py
|   |   |   |-- development.py
|   |   |   |-- production.py
|   |   |
|   |   |-- urls.py
|   |
|   |-- docs/
|   |   |-- api-integration.md
|   |
|   |-- requirements/
|   |   |-- base.txt
|   |   |-- development.txt
|   |   |-- production.txt
|   |
|   |-- pytest.ini
|   |-- pyproject.toml
|   |-- Procfile
|   |-- build.sh
|   |-- manage.py
|   |-- README.md
|
|-- web/
|   |-- public/
|   |-- src/
|   |   |-- assets/
|   |   |-- components/
|   |   |-- context/
|   |   |-- hooks/
|   |   |-- layouts/
|   |   |-- pages/
|   |   |-- services/
|   |   |-- App.jsx
|   |   |-- main.jsx
|   |
|   |-- package.json
|   |-- package-lock.json
|   |-- vite.config.js
|   |-- .env.example
|
|-- docs/
|   |-- uml/
|       |-- README.md
|       |-- use-case.puml
|       |-- class-diagram.puml
|       |-- redirection-sequence.puml
|       |-- link-state-transition.puml
|       |-- link-validation-activity.puml
|       |-- deployment-diagram.puml
|
|-- .env.example
|-- .gitignore
|-- README.md
```

---

## Getting Started

### Prerequisites

Install the following tools:

- Python 3.11 or later.
- Node.js and npm.
- Git.

PostgreSQL is required for production configuration and PostgreSQL-specific concurrency testing. SQLite is used by default for local backend development.

### Backend Setup

**1. Navigate to the backend directory.**

```powershell
cd backend
```

**2. Create and activate a virtual environment.**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**3. Install development dependencies.**

```powershell
python -m pip install -r requirements/development.txt
```

Development dependencies include pytest, pytest-django, Black, and Ruff.

**4. Configure environment variables.**

Return to the project root:

```powershell
cd ..
Copy-Item .env.example .env
```

Configure the required development environment variables in `.env`, including a suitable Django secret key.

**5. Apply database migrations.**

```powershell
cd backend
python manage.py migrate --settings=config.settings.development
```

**6. Start the backend server.**

```powershell
python manage.py runserver --settings=config.settings.development
```

The backend API is available at:

`http://127.0.0.1:8000/`

### Frontend Setup

Open a separate terminal.

**1. Navigate to the frontend directory.**

```powershell
cd web
```

**2. Install dependencies.**

```powershell
npm ci
```

**3. Configure frontend environment variables.**

```powershell
Copy-Item .env.example .env
```

**4. Start the frontend development server.**

```powershell
npm run dev
```

The frontend is available at:

`http://localhost:5173/`

The Vite development configuration proxies API and static-file requests to the Django development server.

Keep both development servers running while using the application.

---

## Environment Variables
 

### Backend

The root `.env.example` contains the backend environment configuration.

| Variable | Description |
|---|---|
| `DJANGO_SECRET_KEY` | Django secret key |
| `DJANGO_ALLOWED_HOSTS` | Allowed backend hostnames |
| `DATABASE_URL` | PostgreSQL database connection URL |
| `LINKPULSE_PUBLIC_DOMAINS` | Public domains used for redirect-loop protection |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Trusted origins for CSRF protection |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Allowed frontend origins |
| `DJANGO_SECURE_SSL_REDIRECT` | HTTPS redirection configuration |
| `DJANGO_SECURE_HSTS_SECONDS` | HSTS duration |
| `QSTASH_URL` | QStash region address |
| `QSTASH_TOKEN` | Token for sending messages |
| `QSTASH_CURRENT_SIGNING_KEY` | Verifies QStash messages |
| `QSTASH_NEXT_SIGNING_KEY` | Verifies messages after key rotation |
| `QSTASH_WORKER_URL` | Public address of the country worker |
| `TRUSTED_PROXY_COUNT` | Proxy count used to find the visitor's IP |

Development uses SQLite by default. Production settings use PostgreSQL.

### Frontend

The `web/.env.example` file contains:

| Variable | Description |
|---|---|
| `VITE_API_BASE_URL` | Base URL for backend API requests |
| `VITE_SHORT_LINK_ORIGIN` | Public origin used when constructing short URLs |

Environment files containing credentials must not be committed to version control.

---

## API Documentation

The backend uses drf-spectacular to generate OpenAPI documentation.

Start the backend server before accessing the documentation.

| Resource | Local URL |
|---|---|
| API Root | `http://127.0.0.1:8000/` |
| Swagger UI | `http://127.0.0.1:8000/docs/` |
| Swagger UI (API alias) | `http://127.0.0.1:8000/api/docs/` |
| ReDoc | `http://127.0.0.1:8000/api/redoc/` |
| OpenAPI Schema | `http://127.0.0.1:8000/api/schema/` |
| Health Check | `http://127.0.0.1:8000/health/` |
| Health Check (API alias) | `http://127.0.0.1:8000/api/health/` |

### Main API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register/` | Register a user |
| POST | `/api/auth/login/` | Authenticate a user |
| POST | `/api/auth/refresh/` | Refresh JWT tokens |
| POST | `/api/auth/logout/` | Blacklist a refresh token |
| GET/PATCH | `/api/auth/me/` | Retrieve or update a profile |
| POST | `/api/auth/change-password/` | Change password |
| GET/POST | `/api/links/` | List or create links |
| GET/PUT/PATCH/DELETE | `/api/links/{id}/` | Manage an individual link |
| GET | `/{short_code}` | Redirect to the destination URL |
| GET | `/api/analytics/` | Retrieve dashboard analytics |
| GET | `/api/analytics/{link_id}/` | Retrieve individual link analytics |
| GET | `/health/` | Check API and database availability |

---

## Testing and Code Quality

### Backend Tests

Run the complete backend test suite using development settings:

```powershell
python -m pytest --ds=config.settings.development -v
```

The project also includes a PostgreSQL-specific concurrency test.

Run the PostgreSQL concurrency test against a dedicated test database (PowerShell, from `backend`, after installing `requirements/production.txt`):

```powershell
$env:TEST_DATABASE_URL = Read-Host "Test database connection string"
python -m pytest apps/links/test_concurrency.py --ds=config.settings.pgtest
```

The concurrency test is skipped when SQLite is used. Never run automated tests against production data.

### Backend Linting and Formatting

Run Ruff:

```powershell
python -m ruff check .
```

Check Black formatting:

```powershell
python -m black --check .
```

Format backend Python files:

```powershell
python -m black .
```

### Django Checks

Run Django system checks:

```powershell
python manage.py check --settings=config.settings.development
```

Check for missing migrations:

```powershell
python manage.py makemigrations --check --dry-run --settings=config.settings.development
```

### Frontend Tests

From the `web` directory:

```powershell
npm run test
```

Run frontend linting:

```powershell
npm run lint
```

Build the frontend:

```powershell
npm run build
```

---

## CI/CD Pipeline

LinkPulse uses GitHub Actions for continuous integration.

The workflow is defined in `.github/workflows/ci.yml`.

The pipeline includes:

### Backend

- Install backend development dependencies.
- Run Ruff lint checks.
- Verify Black formatting.
- Run Django system checks.
- Execute the backend test suite using pytest.

### Frontend

- Install Node.js dependencies.
- Run frontend tests.
- Build the production frontend.

### Deployment

The deployment job can trigger a Render deployment through the configured deployment hook after the backend and frontend jobs succeed.

The deployment trigger is conditional on the availability of the corresponding GitHub Actions secret.

---

## UML Documentation

The six UML diagrams are maintained in [`docs/uml/`](docs/uml/).

| Diagram | File | Description |
|---|---|---|
| Use Case Diagram | [use-case.puml](docs/uml/use-case.puml) | Actors and system use cases |
| Class Diagram | [class-diagram.puml](docs/uml/class-diagram.puml) | Main entities, attributes, and relationships |
| Sequence Diagram | [redirection-sequence.puml](docs/uml/redirection-sequence.puml) | Link redirection and click tracking workflow |
| State Transition Diagram | [link-state-transition.puml](docs/uml/link-state-transition.puml) | Link lifecycle and state transitions |
| Activity Diagram | [link-validation-activity.puml](docs/uml/link-validation-activity.puml) | Link validation and creation workflow |
| Deployment Diagram | [deployment-diagram.puml](docs/uml/deployment-diagram.puml) | Deployment architecture and system components |

See [`docs/uml/README.md`](docs/uml/README.md) for diagram descriptions and rendering instructions.

---

## Project Documentation

Additional technical documentation is available in the repository:

| Document | Location |
|---|---|
| Backend Documentation | [backend/README.md](backend/README.md) |
| API Integration Guide | [backend/docs/api-integration.md](backend/docs/api-integration.md) |
| UML Documentation | [docs/uml/README.md](docs/uml/README.md) |

---

## Team Members and Responsibilities

LinkPulse is developed by a team of three members.

| Member | Name | Responsibility |
|---|---|---|
| Member 1 | Bouarbi Imane | Frontend development and user interface |
| Member 2 | Hadjaz Lina | Core backend development, database, and API integration |
| Member 3 | Belafrites Ahlem | Analytics processing, asynchronous services, and deployment coordination |

---

## Project Status

The core backend includes authentication, link management, URL validation, redirection, click tracking, analytics endpoints, and API documentation.

Country lookup through QStash is implemented and verified on the deployed backend.

Backend quality checks and automated testing are integrated into the GitHub Actions workflow.

The backend is deployed on Render with a Neon database. Frontend integration and deployment are still in progress.

---

**LinkPulse — Simplifying Links, Tracking Performance.**