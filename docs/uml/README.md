
# LinkPulse UML Documentation

This folder contains the six required UML diagrams for LinkPulse.

## Required UML Diagrams

| Category | File | Description |
|---|---|---|
| Use Case | `use-case.puml` | Actors and system functionality |
| Class | `class-diagram.puml` | Main entities, attributes and relationships |
| Sequence | `redirection-sequence.puml` | Public short-link redirection and analytics workflow |
| State-Transition | `link-state-transition.puml` | Link lifecycle and eligibility states |
| Activity | `link-validation-activity.puml` | Link creation validation and redirect decisions |
| Deployment | `deployment-diagram.puml` | Application deployment architecture |

## Implementation Notes

The diagrams describe the current implementation unless explicitly marked as proposed.

- Authentication uses JWT access and refresh tokens.
- Each Link belongs to one User.
- Each Profile belongs to one User.
- Each Click belongs to one Link.
- Short codes use Base62 generation or custom aliases.
- Generated-code collision retries are limited to ten attempts.
- Destination URLs undergo security validation.
- Link ownership is enforced through authenticated API requests.
- Redirect eligibility and click quotas are checked atomically.
- Click records are currently created synchronously during redirection.

## Link Lifecycle

A short link can be:

- Created
- Active
- Manually disabled
- Expired
- Exhausted
- Deleted

Active links return HTTP 302 when successfully accessed.

Unknown or disabled links return HTTP 404.

Expired or exhausted links return HTTP 410.

## Deployment Architecture

The deployment diagram describes the proposed target architecture.

The following components remain subject to implementation or confirmation:

- PostgreSQL production database.
- Upstash QStash.
- Analytics worker.
- IP geolocation provider.
- Frontend and backend hosting providers.
- CI/CD deployment workflow.

Proposed infrastructure must not be confused with completed implementation.

## Future Updates

- Update the redirection sequence after asynchronous analytics integration.
- Update the deployment diagram when hosting providers are confirmed.
- Keep all UML diagrams synchronized with the actual source code.

## Previewing

Install the PlantUML extension in Visual Studio Code.

Open a `.puml` file and press Alt + D to preview it.
