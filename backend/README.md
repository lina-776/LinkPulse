
# LinkPulse Backend

The LinkPulse backend is a Django REST Framework API that powers the LinkPulse URL shortening platform.

It provides user authentication, URL shortening, link management, click tracking, and analytics.

## Technology Stack

- Python
- Django 5.2
- Django REST Framework
- Simple JWT authentication
- SQLite for development
- PostgreSQL for production
- drf-spectacular for API documentation

## Project Structure

```text
backend/
|-- apps/
|   |-- users/
|   |-- links/
|   |-- analytics/
|-- config/
|   |-- settings/
|   |   |-- base.py
|   |   |-- development.py
|   |   |-- production.py
|   |-- urls.py
|-- requirements/
|-- manage.py
|-- README.md
```

## Getting Started

### 1. Create and activate the virtual environment

From the backend directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements/development.txt
```

### 3. Configure environment variables

From the project root, copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Set a suitable Django secret key in `.env`.

The development configuration uses SQLite by default. PostgreSQL settings are used for production.

### 4. Apply database migrations

From the backend directory:

```powershell
python manage.py migrate
```

### 5. Start the development server

```powershell
python manage.py runserver
```

The API will be available at:

`http://127.0.0.1:8000/`

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register/` | Register a user |
| POST | `/api/auth/login/` | Obtain JWT tokens |
| POST | `/api/auth/refresh/` | Refresh an access token |
| POST | `/api/auth/logout/` | Log out and blacklist refresh token |
| GET/PATCH | `/api/auth/me/` | Retrieve or update profile |
| POST | `/api/auth/change-password/` | Change password |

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
| GET | `/{short_code}/` | Redirect to the original URL |

Successful redirects use HTTP 302 and record click activity.

Unknown or inactive links return 404. Expired or exhausted links return 410.

### Analytics

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/analytics/` | Retrieve dashboard analytics |
| GET | `/api/analytics/{link_id}/` | Retrieve analytics for an individual link |

### Health Check

`GET /api/health/`

Checks API availability and database connectivity.

## Authentication

The API uses JSON Web Tokens (JWT).

- Access token lifetime: 15 minutes.
- Refresh token lifetime: 7 days.
- Authentication header:

```text
Authorization: Bearer <access_token>
```

## API Documentation

When the development server is running:

- Swagger UI: `http://127.0.0.1:8000/api/docs/`
- ReDoc: `http://127.0.0.1:8000/api/redoc/`
- OpenAPI schema: `http://127.0.0.1:8000/api/schema/`

## Running Tests

From the backend directory:

```powershell
python manage.py test apps.users apps.links apps.analytics
```

## Production Configuration

Production settings use PostgreSQL and include:

- Environment-based secret key and allowed hosts.
- Configurable CORS and CSRF trusted origins.
- HTTPS and secure cookie settings.
- WhiteNoise for static files.
- Argon2 password hashing.

Set the following environment variables as appropriate:

- `DJANGO_SECRET_KEY`
- `DJANGO_ALLOWED_HOSTS`
- `DATABASE_URL`
- `DJANGO_CORS_ALLOWED_ORIGINS`
- `DJANGO_CSRF_TRUSTED_ORIGINS`
- `DJANGO_SECURE_SSL_REDIRECT`
- `DJANGO_SECURE_HSTS_SECONDS`
- `LINKPULSE_PUBLIC_DOMAINS`
