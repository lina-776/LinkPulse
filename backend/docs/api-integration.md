# LinkPulse API Integration Guide

This document describes the backend API contract for the LinkPulse frontend. It is based on the current Django REST Framework implementation.

## 1. Base URL and API discovery

For local development, the example backend URL is:

```text
http://127.0.0.1:8000
```

Set the frontend API base URL through an environment variable rather than repeating it throughout the application. For a Next.js frontend, a typical variable is `NEXT_PUBLIC_API_BASE_URL` when requests are made in the browser. Set it to the deployed backend URL in the production environment.

Available API information endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | API root and endpoint list |
| GET | `/api/health/` | Application/database health check |
| GET | `/api/schema/` | OpenAPI schema |
| GET | `/api/docs/` | Swagger UI |
| GET | `/api/redoc/` | ReDoc documentation |

API endpoints below use trailing slashes. Keep those trailing slashes in frontend requests.

## 2. Authentication

The API uses JWT authentication. For every protected request, send the access token in the `Authorization` header:

```http
Authorization: Bearer <access_token>
```

For JSON requests, also send:

```http
Content-Type: application/json
```

JWT settings currently configured by the backend:

| Setting | Value |
|---|---|
| Access token lifetime | 15 minutes |
| Refresh token lifetime | 7 days |
| Refresh-token rotation | Enabled |
| Previous refresh token blacklisted after rotation | Enabled |
| Authorization header prefix | `Bearer` |

### 2.1 Register

`POST /api/auth/register/`

Request body:

```json
{
  "username": "your_username",
  "email": "user@example.com",
  "password": "your_password",
  "password2": "your_password"
}
```

The password fields must match. Each password must contain at least 8 characters and must pass Django's configured password validators.

Success: `201 Created`.

Response:

```json
{
  "access": "<access_token>",
  "refresh": "<refresh_token>",
  "username": "your_username",
  "email": "user@example.com"
}
```

### 2.2 Login

`POST /api/auth/login/`

Request body:

```json
{
  "username": "your_username",
  "password": "your_password"
}
```

Login uses **username**, not email.

Success: `200 OK`. The response contains `access`, `refresh`, `username`, and `email`, as in the registration response.

Invalid credentials return `401 Unauthorized` with a `detail` message.

### 2.3 Refresh access token

`POST /api/auth/refresh/`

Request body:

```json
{
  "refresh": "<refresh_token>"
}
```

This endpoint uses Simple JWT's token refresh view. Refresh-token rotation is enabled, so save the newly returned refresh token when it is included in the response. Do not continue using the old refresh token after a successful rotation.

### 2.4 Logout

`POST /api/auth/logout/`

Requires an access token.

Request body:

```json
{
  "refresh": "<refresh_token>"
}
```

Success: `200 OK`.

```json
{
  "message": "Logged out successfully."
}
```

The refresh token must belong to the authenticated user. The backend blacklists it. Invalid, expired, already revoked, or another user's refresh tokens are rejected.

### 2.5 Get profile

`GET /api/auth/me/`

Requires an access token.

Example response:

```json
{
  "username": "your_username",
  "email": "user@example.com",
  "date_joined": "2026-01-01T10:00:00Z",
  "last_login": "2026-01-02T10:00:00Z",
  "recent_links": [
    {
      "id": 12,
      "short_code": "abc123",
      "original_url": "https://example.com",
      "is_active": true,
      "click_count": 4
    }
  ]
}
```

`recent_links` contains at most five of the user's most recently created links. `last_login` can be `null`.

### 2.6 Update profile

`PATCH /api/auth/me/`

Requires an access token. Send either field or both:

```json
{
  "username": "new_username",
  "email": "new@example.com"
}
```

Success response:

```json
{
  "username": "new_username",
  "email": "new@example.com",
  "message": "Profile updated successfully."
}
```

An empty username is rejected. A username already used by another account is rejected. A non-empty email already used by another account is rejected.

### 2.7 Change password

`POST /api/auth/change-password/`

Requires an access token.

Request body:

```json
{
  "current_password": "old_password",
  "new_password": "new_password",
  "confirm_password": "new_password"
}
```

Success response:

```json
{
  "message": "Password changed successfully."
}
```

The current password must be correct, the new password must match the confirmation, must differ from the current password, and must pass Django's password validators. The backend blacklists the user's outstanding refresh tokens after a successful password change.

## 3. Link management

All link-management endpoints require an access token. A user can only list, retrieve, update, or delete their own links.

### 3.1 List links

`GET /api/links/`

Supported query parameters:

| Parameter | Values / behavior |
|---|---|
| `search` | Case-insensitive partial search in `short_code` and `original_url` |
| `status` | `active`, `inactive`, `expired`, or `exhausted` |
| `sort` | `newest` (default), `oldest`, `clicks`, or `least_clicks` |
| `page` | Page number; default page size is 5 |

Example:

```text
GET /api/links/?search=example&status=active&sort=newest&page=1
```

The list response is paginated. The frontend must read the link array from `results`:

```json
{
  "count": 12,
  "next": "http://127.0.0.1:8000/api/links/?page=2",
  "previous": null,
  "results": [
    {
      "id": 12,
      "original_url": "https://example.com",
      "short_code": "abc123",
      "is_active": true,
      "expires_at": null,
      "max_clicks": 100,
      "click_count": 4,
      "created_at": "2026-01-01T10:00:00Z",
      "updated_at": "2026-01-01T10:00:00Z"
    }
  ]
}
```

Status filter behavior:

- `active`: `is_active` is true, the link has not expired, and its click limit has not been reached.
- `inactive`: `is_active` is false.
- `expired`: `expires_at` is set and is in the past.
- `exhausted`: `max_clicks` is set and `click_count` has reached it.

These filters are applied independently; a link can satisfy more than one non-active status condition.

### 3.2 Create a link

`POST /api/links/`

Requires an access token.

Example request:

```json
{
  "original_url": "https://example.com/page",
  "short_code": "myLink123",
  "is_active": true,
  "expires_at": null,
  "max_clicks": 100
}
```

`original_url` is required. The other fields may be omitted to use model defaults. Omit `short_code` or provide an empty value to let the backend generate one. `expires_at: null` means no expiration; `max_clicks: null` means unlimited clicks.

Success: `201 Created`. The response contains:

- `id`
- `original_url`
- `short_code`
- `is_active`
- `expires_at`
- `max_clicks`
- `click_count`
- `created_at`
- `updated_at`

`id`, `click_count`, `created_at`, and `updated_at` are read-only. Do not send `click_count` from the frontend as an editable value.

Validation rules include:

- Only valid HTTP and HTTPS destination URLs are accepted.
- Local/internal hostnames and private or reserved IP addresses are rejected.
- A destination pointing back to a configured LinkPulse public domain is rejected.
- Custom short codes may contain only letters and numbers and must be globally unique.
- `max_clicks` must be at least 1 or `null`.
- The same user cannot create another link for a destination URL they already have.

### 3.3 Retrieve, update, or delete one link

| Method | Endpoint | Behavior |
|---|---|---|
| GET | `/api/links/{id}/` | Retrieve one owned link |
| PUT | `/api/links/{id}/` | Update a link |
| PATCH | `/api/links/{id}/` | Partially update a link |
| DELETE | `/api/links/{id}/` | Delete a link |

All require an access token. A link belonging to another user is not accessible through these endpoints.

For `PUT` and `PATCH`, editable fields are `original_url`, `short_code`, `is_active`, `expires_at`, and `max_clicks`. The read-only fields listed above are managed by the backend.

## 4. Public short-link redirects

`GET /{short_code}/` (the backend also accepts the legacy form without the final slash).

This endpoint is public and does not require authentication. Use the short URL as a normal browser link or navigate to it; it is a redirect endpoint, not a JSON API endpoint.

| HTTP status | Meaning |
|---|---|
| `302 Found` | Redirect to the original destination |
| `404 Not Found` | Short code does not exist or the link is inactive |
| `410 Gone` | Link has expired or reached its click limit |
| `429 Too Many Requests` | Redirect rate limit exceeded |

Only GET requests are accepted. A successful redirect increments the click count and records the click. The backend enforces click limits atomically.

## 5. Analytics

Both analytics endpoints require an access token and are scoped to the authenticated user.

### 5.1 Dashboard analytics

`GET /api/analytics/`

Response fields:

| Field | Description |
|---|---|
| `total_links` | Total number of the user's links |
| `active_links` | Links currently enabled, unexpired, and below their click limit |
| `expired_links` | Links that are inactive or whose expiration time has passed |
| `total_clicks` | Total recorded clicks across the user's links |
| `clicks_over_time` | Daily click counts for the last 14 days |
| `top_links` | Up to five links ordered by click count, highest first |
| `recent_clicks` | Up to ten most recent clicks |

`clicks_over_time` entries contain `date` and `count`:

```json
[
  {"date": "2026-01-01", "count": 5},
  {"date": "2026-01-02", "count": 8}
]
```

Each `top_links` entry contains `id`, `short_code`, `original_url`, and `click_count`.

Each `recent_clicks` entry contains `id`, `clicked_at`, `browser`, `device_category`, `operating_system`, `referrer`, and `link__short_code`. `referrer` may be `null` or an empty string.

### 5.2 Analytics for one link

`GET /api/analytics/{link_id}/`

The requested link must belong to the authenticated user. The response contains:

- `link`: `id`, `short_code`, `original_url`, `is_active`, `expires_at`, and `created_at`.
- `total_clicks`: total recorded clicks for this link.
- `clicks_over_time`: daily click counts for all recorded dates for this link.
- `device_breakdown`: entries with `device_category` and `count`.
- `browser_breakdown`: entries with `browser` and `count`.
- `os_breakdown`: entries with `operating_system` and `count`.
- `referrer_breakdown`: entries with `referrer` and `count`.
- `recent_clicks`: up to ten latest entries containing `id`, `clicked_at`, `browser`, `device_category`, `operating_system`, and `referrer`.

A referrer can be `null` or an empty string.

## 6. Frontend request and token-handling pattern

A protected frontend request should include the current access token:

```javascript
const response = await fetch(`${API_BASE_URL}/api/links/`, {
  method: "GET",
  headers: {
    "Authorization": `Bearer ${accessToken}`,
    "Content-Type": "application/json"
  }
});

if (!response.ok) {
  // Handle the HTTP error before reading the successful response.
  throw new Error(`API request failed: ${response.status}`);
}

const data = await response.json();
const links = data.results;
```

Recommended token flow:

1. Register or log in and retain the returned access and refresh tokens according to the frontend's security design.
2. Send the access token as `Authorization: Bearer <access_token>` on protected requests.
3. When the access token expires, submit the refresh token to `/api/auth/refresh/`.
4. Replace the stored access token and, when returned, the rotated refresh token.
5. If refresh fails, clear the local authentication state and ask the user to log in again.
6. On logout, call `/api/auth/logout/` with the access token and refresh token, then clear the frontend authentication state.

The backend currently exposes JWTs in JSON responses and authenticates protected API calls through the Bearer header. Do not assume that it automatically reads JWTs from browser cookies.

## 7. CORS and local development

The production settings configure `django-cors-headers` and read allowed frontend origins from the `DJANGO_CORS_ALLOWED_ORIGINS` environment variable. Production CSRF trusted origins are read from `DJANGO_CSRF_TRUSTED_ORIGINS`.

The current `development.py` settings do not install the CORS middleware or define `CORS_ALLOWED_ORIGINS`. Therefore, a frontend running on a different browser origin/port (for example, a Next.js dev server on port 3000 calling Django on port 8000) may be blocked by the browser's same-origin policy.

For local development, use one of these approaches:

- Configure a Next.js rewrite/proxy so browser requests go through the frontend origin and are forwarded to Django; or
- Add an explicit local development CORS configuration to Django and allow only the local frontend origin.

Do not use wildcard origins as a production workaround. Configure the exact deployed frontend origin in `DJANGO_CORS_ALLOWED_ORIGINS`.

## 8. Rate limits and error handling

Current REST framework throttle settings:

| Request category | Limit |
|---|---|
| Anonymous API requests | 30 per minute |
| Authenticated API requests | 120 per minute |
| Public short-link redirects | 60 per minute |

A throttled request returns HTTP `429`. The redirect handler also returns a `Retry-After` header when a retry delay is available.

Handle responses by HTTP status rather than assuming every response is a successful JSON object. Validation errors generally identify the relevant field, while authentication and other API errors may include a `detail` field. Redirect responses are ordinary HTTP redirects and plain-text errors, not JSON API payloads.

## 9. Endpoint quick reference

| Method | Endpoint | Authentication |
|---|---|---|
| GET | `/` | Public |
| GET | `/api/health/` | Public |
| POST | `/api/auth/register/` | Public |
| POST | `/api/auth/login/` | Public |
| POST | `/api/auth/refresh/` | Public (refresh token required) |
| POST | `/api/auth/logout/` | Required |
| GET | `/api/auth/me/` | Required |
| PATCH | `/api/auth/me/` | Required |
| POST | `/api/auth/change-password/` | Required |
| GET | `/api/links/` | Required |
| POST | `/api/links/` | Required |
| GET | `/api/links/{id}/` | Required |
| PUT | `/api/links/{id}/` | Required |
| PATCH | `/api/links/{id}/` | Required |
| DELETE | `/api/links/{id}/` | Required |
| GET | `/api/analytics/` | Required |
| GET | `/api/analytics/{link_id}/` | Required |
| GET | `/{short_code}/` | Public |

---

**Implementation note:** This guide documents the backend behavior observed in the current source code. The frontend should use the OpenAPI schema at `/api/schema/` and Swagger UI at `/api/docs/` as a live reference when the backend is running.
