
# LinkPulse Backend

The LinkPulse backend is a Django REST Framework API that powers the LinkPulse URL shortening platform.

It provides user authentication, URL shortening, link management, click tracking, and analytics.

## Technology Stack

- Python
- Django 5.2
- Django REST Framework
- Simple JWT authentication
- SQLite for local development
- PostgreSQL for production and database concurrency testing
- drf-spectacular for OpenAPI documentation
- Argon2 password hashing

## Project Structure

```text
backend/
|-- apps/
|   |-- users/
|   |-- links/
|   |   |-- test_concurrency.py
|   |-- analytics/
|-- config/
|   |-- settings/
|   |   |-- base.py
|   |   |-- development.py
|   |   |-- production.py
|   |-- urls.py
|-- requirements/
|   |-- base.txt
|   |-- development.txt
|   |-- production.txt
|-- manage.py
|-- README.md
```

## Getting Started

### Prerequisites

- Python 3.11 or later.
- Git.
- PostgreSQL 17 or later is required only for PostgreSQL testing or production.

### 1. Create and activate the virtual environment

From the backend directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install development dependencies

```powershell
python -m pip install -r requirements/development.txt
```

### 3. Configure environment variables

From the project root, copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Configure a suitable `DJANGO_SECRET_KEY` in the root `.env` file.

The development configuration uses SQLite by default. A PostgreSQL `DATABASE_URL` is not required for normal development.

The `.env` file contains local configuration and secrets. Do not commit it or share its contents.

### 4. Apply database migrations

From the backend directory:

```powershell
python manage.py migrate
```

### 5. Create an administrator account (optional)

```powershell
python manage.py createsuperuser
```

### 6. Start the development server

```powershell
python manage.py runserver
```

The API will be available at:

`http://127.0.0.1:8000/`

## Database Configuration

### SQLite Development

The default development settings are:

`config.settings.development`

SQLite is configured automatically and uses:

`db.sqlite3`

No PostgreSQL installation or database URL is needed for normal development.

### PostgreSQL Configuration

Production settings use PostgreSQL through `DATABASE_URL`.

Install the production dependencies:

```powershell
python -m pip install -r requirements/production.txt
```

Configure the following variables in the root `.env` file:

```text
DJANGO_SECRET_KEY=your-secure-secret-key
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME
```

Use your actual database credentials and database name. URL-encode special characters in the database password when necessary.

For a local PostgreSQL installation, use `127.0.0.1` as the host. Do not use `sslmode=require` unless your PostgreSQL server is configured for SSL.

Select the PostgreSQL settings in PowerShell:

```powershell
$env:DJANGO_SETTINGS_MODULE = "config.settings.production"
```

For local PostgreSQL testing, disable HTTPS redirection in the current PowerShell session:

```powershell
$env:DJANGO_SECURE_SSL_REDIRECT = "false"
```

Check the configuration and apply migrations:

```powershell
python manage.py check
python manage.py migrate
```

Run the tests:

```powershell
python manage.py test
```

**Important:**
- Use a separate test database for automated tests.
- Never run automated tests against a production database.
- Keep database credentials out of source code and Git commits.
- Production deployment must use secure HTTPS configuration.

### Returning to SQLite Development

Close the current PowerShell session or remove the temporary environment variables:

```powershell
Remove-Item Env:DJANGO_SETTINGS_MODULE -ErrorAction SilentlyContinue
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:DJANGO_SECRET_KEY -ErrorAction SilentlyContinue
Remove-Item Env:DJANGO_SECURE_SSL_REDIRECT -ErrorAction SilentlyContinue
```

The default `manage.py` configuration then uses SQLite.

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

Only GET requests are accepted for redirects.

Unknown or inactive links return 404. Expired or exhausted links return 410.

The redirect operation atomically enforces maximum click limits and records click activity.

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

Run the complete test suite from the backend directory:

```powershell
python manage.py test
```

Run tests for individual applications:

```powershell
python manage.py test apps.users
python manage.py test apps.links
python manage.py test apps.analytics
```

Run the PostgreSQL concurrency test:

```powershell
python manage.py test apps.links.test_concurrency -v 2
```

The concurrency test uses PostgreSQL and is skipped when another database engine, such as SQLite, is active.

The concurrency test simulates simultaneous redirect requests and verifies that:

- A link's maximum click limit is never exceeded.
- Only eligible redirects succeed.
- Rejected requests do not increment the click counter.
- Click records remain consistent with successful redirects.

For PostgreSQL testing, select `config.settings.production` and configure a separate test database through `DATABASE_URL`.

### Additional Checks

Check Django configuration:

```powershell
python manage.py check
```

Check for missing database migrations:

```powershell
python manage.py makemigrations --check --dry-run
```

## Production Configuration

Production settings use PostgreSQL and include:

- Environment-based secret key and allowed hosts.
- Configurable CORS and CSRF trusted origins.
- HTTPS and secure cookie settings.
- WhiteNoise for static files.
- Argon2 password hashing.

Configure these environment variables as appropriate:

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Production Django secret key |
| `DJANGO_ALLOWED_HOSTS` | Allowed hostnames |
| `DATABASE_URL` | PostgreSQL connection URL |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Trusted frontend origins for CORS |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Trusted CSRF origins |
| `DJANGO_SECURE_SSL_REDIRECT` | Enable or disable HTTPS redirection |
| `DJANGO_SECURE_HSTS_SECONDS` | HSTS duration |
| `LINKPULSE_PUBLIC_DOMAINS` | Configured public domains |

Never commit production secrets or database credentials to Git.
