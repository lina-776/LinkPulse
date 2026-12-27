# LinkPulse

**LinkPulse** is a Génie Logiciel (GL) project that aims to develop a secure URL-shortening platform where users can create, customize, and manage short links, generate QR codes, and monitor link performance through analytics.

The project consists of a React frontend and a Django REST Framework backend.

> **Project status:** This documentation reflects the implementation currently available in the repository. Features, setup instructions, and architecture may change as the team merges additional contributions.

---

## Table of Contents

- [Features](#features)
- [Technology Stack](#technology-stack)
- [Project Architecture](#project-architecture)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Backend Setup](#backend-setup)
  - [Frontend Setup](#frontend-setup)
- [Environment Variables](#environment-variables)
- [API Documentation](#api-documentation)
- [Running Tests](#running-tests)
- [UML Documentation](#uml-documentation)
- [Project Documentation](#project-documentation)
- [Development Status](#development-status)

---

## Features

### Backend capabilities currently implemented

- User registration, login, logout, and JWT authentication.
- User profile management and password changes.
- Short-link creation with automatically generated or custom aliases.
- Link listing, retrieval, updating, and deletion.
- URL validation and duplicate short-code protection.
- Link expiration and maximum-click limits.
- HTTP redirection with click tracking.
- Dashboard and individual-link analytics endpoints.
- API documentation through Swagger UI and ReDoc.
- Health-check endpoint.

### Frontend

The frontend is built with React and includes source code for authentication, dashboard, link management, analytics, and profile pages.

Frontend functionality and its integration with the backend may evolve as development continues.

### Project goals

The overall project aims to provide:

- Customizable short URLs.
- QR code generation.
- Link performance monitoring.
- Analytics and visualization.
- A responsive and user-friendly interface.

---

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
| Backend | Python, Django |
| API | Django REST Framework |
| Authentication | Simple JWT |
| Development database | SQLite |
| Production database | PostgreSQL |
| API documentation | drf-spectacular |
| Frontend testing | Vitest, Testing Library |

---

## Project Architecture

LinkPulse follows a frontend/backend architecture.

```text
                 USER
                   |
                   v
          REACT FRONTEND
             (Vite)
                   |
                   | HTTP / REST API
                   v
          DJANGO REST API
                   |
          +--------+--------+
          |        |        |
          v        v        v
        USERS    LINKS   ANALYTICS
          |        |        |
          +--------+--------+
                   |
                   v
                DATABASE
             SQLite / PostgreSQL
```

### Main backend applications

| Application | Responsibility |
|---|---|
| users | Authentication, profiles, and password management |
| links | URL shortening, link management, and redirection |
| analytics | Click records and analytics endpoints |

The current redirect implementation updates the click counter and records click information synchronously within a database transaction. This workflow may evolve when additional analytics processing is integrated.

---

## Repository Structure

```text
LinkPulse/
|
|-- backend/
|   |-- apps/
|   |   |-- users/
|   |   |-- links/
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
|   |-- requirements/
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
|       |-- link-creation-sequence.puml
|       |-- redirection-sequence.puml
|
|-- .env.example
|-- .gitignore
|-- README.md
```

---

## Getting Started

### Prerequisites

Install the following before running the project:

- Python
- Node.js and npm
- Git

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

**3. Install backend dependencies.**

```powershell
pip install -r requirements/development.txt
```

**4. Configure environment variables.**

Return to the project root:

```powershell
cd ..
Copy-Item .env.example .env
```

Open `.env` and replace the Django secret key placeholder with a secure development secret.

**5. Apply database migrations.**

```powershell
cd backend
python manage.py migrate
```

**6. Start the backend server.**

```powershell
python manage.py runserver
```

The backend API will be available at:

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

The frontend will be available at:

`http://localhost:5173/`

The Vite development configuration proxies API and static-file requests to the Django server at `http://127.0.0.1:8000`.

Keep both development servers running while using the application.

---

## Environment Variables

### Backend

The root `.env.example` contains the backend environment configuration.

| Variable | Description |
|---|---|
| DJANGO_SECRET_KEY | Django secret key |
| DJANGO_ALLOWED_HOSTS | Allowed hostnames |
| DATABASE_URL | Production database connection URL |
| LINKPULSE_PUBLIC_DOMAINS | Public domains used for redirect-loop protection |
| DJANGO_CSRF_TRUSTED_ORIGINS | Trusted CSRF origins |
| DJANGO_CORS_ALLOWED_ORIGINS | Allowed frontend origins |
| DJANGO_SECURE_SSL_REDIRECT | HTTPS redirection setting |
| DJANGO_SECURE_HSTS_SECONDS | HSTS configuration |

Development uses SQLite by default. Production settings use PostgreSQL.

### Frontend

The `web/.env.example` file contains:

| Variable | Description |
|---|---|
| VITE_API_BASE_URL | Base URL for API requests; leave empty to use the Vite proxy |
| VITE_SHORT_LINK_ORIGIN | Origin used when constructing public short URLs |

Do not commit `.env` files or production credentials to GitHub.

---

## API Documentation

Start the backend server before accessing the API documentation.

| Resource | URL |
|---|---|
| API Root | http://127.0.0.1:8000/ |
| Swagger UI | http://127.0.0.1:8000/api/docs/ |
| ReDoc | http://127.0.0.1:8000/api/redoc/ |
| OpenAPI Schema | http://127.0.0.1:8000/api/schema/ |
| Health Check | http://127.0.0.1:8000/api/health/ |

### Main API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register/` | Register a user |
| POST | `/api/auth/login/` | Authenticate a user |
| POST | `/api/auth/refresh/` | Refresh JWT tokens |
| POST | `/api/auth/logout/` | Blacklist a refresh token |
| GET/PATCH | `/api/auth/me/` | Retrieve or update profile |
| POST | `/api/auth/change-password/` | Change password |
| GET/POST | `/api/links/` | List or create links |
| GET/PUT/PATCH/DELETE | `/api/links/{id}/` | Manage an individual link |
| GET | `/{short_code}/` | Redirect to the original URL |
| GET | `/api/analytics/` | Dashboard analytics |
| GET | `/api/analytics/{link_id}/` | Individual link analytics |
| GET | `/api/health/` | Check API and database availability |

---

## Running Tests

### Backend tests

From the `backend` directory, with the virtual environment activated:

```powershell
python manage.py test apps.users apps.links apps.analytics
```

### Frontend tests

From the `web` directory:

```powershell
npm test
```

### Frontend linting

```powershell
npm run lint
```

### Frontend production build

```powershell
npm run build
```

---

## UML Documentation

The project UML diagrams are available in [`docs/uml/`](docs/uml/).

| Diagram | Description |
|---|---|
| [Use Case Diagram](docs/uml/use-case.puml) | Actors and system use cases |
| [Class Diagram](docs/uml/class-diagram.puml) | Main entities and relationships |
| [Link Creation Sequence](docs/uml/link-creation-sequence.puml) | Short-link creation workflow |
| [Redirection Sequence](docs/uml/redirection-sequence.puml) | Short-link redirection and click tracking |

See [`docs/uml/README.md`](docs/uml/README.md) for more information.

The diagrams should be updated whenever relevant implementation changes are merged.

---

## Project Documentation

Additional documentation:

- [Backend Documentation](backend/README.md)
- [UML Documentation](docs/uml/README.md)

---

## Development Status

LinkPulse is being developed collaboratively. The repository documentation reflects the functionality currently available in the main branch.

As new contributions are merged:

- Update the feature list to reflect implemented functionality.
- Update installation instructions when dependencies or configuration change.
- Update architecture and UML diagrams when the system design changes.
- Document new API endpoints and integrations.
- Update the development status to distinguish completed functionality from pending work.

This README is intended to evolve alongside the project rather than describe unfinished functionality as already complete.

---

**LinkPulse — Simplifying Links, Tracking Performance.**