# LinkPulse Deployment

## Overview

| Part | Service |
|---|---|
| Backend API | Render web service (free plan, Frankfurt) |
| Database | Neon PostgreSQL, project `linkpulse-prod` (Frankfurt) |
| Background jobs | Upstash QStash (EU) |
| Geolocation | ipwho.is |
| Frontend | Not deployed yet |

API address: https://linkpulse-api-me31.onrender.com

## Render settings

| Setting | Value |
|---|---|
| Repository | https://github.com/lina-776/LinkPulse |
| Branch | `main` |
| Root directory | `backend` |
| Build command | `bash build.sh` |
| Start command | `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT` |

`build.sh` installs the production requirements, collects static files and applies the database migrations.

## Environment variables

Set these in Render. Never commit the secret values.

| Name | Value |
|---|---|
| `PYTHON_VERSION` | `3.11.11` |
| `DJANGO_SETTINGS_MODULE` | `config.settings.production` |
| `DJANGO_SECRET_KEY` | Secret, long random string |
| `DATABASE_URL` | Secret, Neon connection string |
| `DJANGO_ALLOWED_HOSTS` | `linkpulse-api-me31.onrender.com` |
| `LINKPULSE_PUBLIC_DOMAINS` | `linkpulse-api-me31.onrender.com` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://linkpulse-api-me31.onrender.com` |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Frontend address(es), comma-separated (to be added) |
| `QSTASH_URL` | From the Upstash console |
| `QSTASH_TOKEN` | Secret, from the Upstash console |
| `QSTASH_CURRENT_SIGNING_KEY` | Secret, from the Upstash console |
| `QSTASH_NEXT_SIGNING_KEY` | Secret, from the Upstash console |
| `QSTASH_WORKER_URL` | `https://linkpulse-api-me31.onrender.com/api/analytics/worker/click-country/` |
| `TRUSTED_PROXY_COUNT` | `3` |

## Deploying a new version

1. Merge the pull request into `main` after the CI checks pass.
2. The service was connected as a public repository, so check that Render started a deploy. If not, click **Manual Deploy**.
3. Wait for the status **Live**.

## Checks after deploying

1. Open `/api/health/`. Expected: status `ok`, database `connected`.
2. Create a short link and open it. It should redirect.
3. After a few seconds, open the link's analytics. The click should have a country.

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| `Bad Request (400)` | The address is missing from `DJANGO_ALLOWED_HOSTS`. |
| Country is `Unknown` | Check `TRUSTED_PROXY_COUNT`. With `1` the country was `Unknown`; `3` worked. |
| Country stays empty | Check the QStash variables, especially `QSTASH_WORKER_URL`, and the delivery logs in Upstash. |
| First request is slow | The free plan sleeps when idle. |

## Verified

On 2 January 2027, real QStash delivery gave the correct country for test clicks, and a forged `X-Forwarded-For` header did not change it. The proxy count depends on Render's network, so test again if the hosting changes.
