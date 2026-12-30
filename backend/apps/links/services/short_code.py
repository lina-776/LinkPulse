import secrets
import string

from django.db import IntegrityError, transaction


MAX_SHORT_CODE_ATTEMPTS = 10


def generate_short_code(length=6):
    """Generate a random Base62 short code."""
    alphabet = string.ascii_letters + string.digits

    return "".join(
        secrets.choice(alphabet)
        for _ in range(length)
    )


def save_with_generated_short_code(
    instance,
    *,
    save_callback,
    code_generator=generate_short_code,
    save_args=(),
    save_kwargs=None,
):
    """
    Save a new model instance with a generated unique short code.

    Retry up to MAX_SHORT_CODE_ATTEMPTS times when a generated
    short code conflicts with an existing database record.
    """
    if save_kwargs is None:
        save_kwargs = {}

    for _ in range(MAX_SHORT_CODE_ATTEMPTS):
        instance.short_code = code_generator()

        try:
            with transaction.atomic():
                save_callback(*save_args, **save_kwargs)

            return

        except IntegrityError:
            # Reset the instance before attempting another insert.
            instance.pk = None
            instance._state.adding = True

            # Retry only when the generated code caused the collision.
            if instance.__class__.objects.filter(
                short_code=instance.short_code
            ).exists():
                continue

            raise

    raise RuntimeError(
        "Could not generate a unique short code after "
        f"{MAX_SHORT_CODE_ATTEMPTS} attempts."
    )