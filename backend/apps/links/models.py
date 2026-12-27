
import string
import secrets

from django.conf import settings
from django.db import IntegrityError, models, transaction
from django.utils import timezone


def generate_short_code(length=6):
    """Generate a random Base62 short code."""
    alphabet = string.ascii_letters + string.digits

    return "".join(
        secrets.choice(alphabet)
        for _ in range(length)
    )


class Link(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="links",
    )

    original_url = models.URLField(max_length=2048)
    short_code = models.CharField(
        max_length=50,
        unique=True,
        blank=True,
    )

    is_active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if self.short_code:
            super().save(*args, **kwargs)
            return

        for attempt in range(10):
            self.short_code = generate_short_code()

            try:
                with transaction.atomic():
                    super().save(*args, **kwargs)

                return

            except IntegrityError:
                # Restore the object state before attempting another insert.
                self.pk = None
                self._state.adding = True

                # Retry only if the generated short code collided.
                if Link.objects.filter(
                    short_code=self.short_code
                ).exists():
                    continue

                raise

        raise RuntimeError(
            "Could not generate a unique short code after 10 attempts."
        )

    def is_expired(self):
        return (
            self.expires_at is not None
            and timezone.now() >= self.expires_at
        )

    def __str__(self):
        return f"{self.short_code} -> {self.original_url}"
