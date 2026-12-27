# LinkPulse UML Documentation

This folder contains the UML source diagrams for the LinkPulse project.

## Diagrams

| File | Description |
|---|---|
| `use-case.puml` | Actors and backend use cases |
| `class-diagram.puml` | Main database entities and relationships |
| `link-creation-sequence.puml` | Short-link creation workflow |
| `redirection-sequence.puml` | Short-link redirection and click-recording workflow |

## Implementation Notes

These diagrams describe the current backend implementation.

- Authentication uses JWT access and refresh tokens.
- Each Link belongs to one User.
- Each Profile belongs to one User.
- Each Click belongs to one Link.
- Short-link codes can be generated automatically or supplied as custom aliases.
- Redirect eligibility is checked atomically.
- Click records are currently created synchronously during redirection.

The redirection sequence should be updated when asynchronous analytics processing is integrated.

## Updating the Diagrams

Edit the `.puml` files whenever the implementation changes.
Keep these diagrams synchronized with the actual source code.
