from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from apps.links.services.short_code import (
    generate_short_code,
    save_with_generated_short_code,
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

    expires_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    max_clicks = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
    )

    click_count = models.PositiveIntegerField(
        default=0,
        editable=False,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["user", "-created_at"],
                name="link_user_created_idx",
            ),
            models.Index(
                fields=["user", "-click_count"],
                name="link_user_clicks_idx",
            ),
            models.Index(
                fields=["user", "expires_at"],
                name="link_user_expires_idx",
            ),
        ]

    def save(self, *args, **kwargs):
        # Existing links and links with custom aliases save normally.
        if not self._state.adding or self.short_code:
            super().save(*args, **kwargs)
            return

        # Generated-code creation and collision handling belong
        # to the short-code service.
        save_with_generated_short_code(
            instance=self,
            save_callback=super().save,
            code_generator=generate_short_code,
            save_args=args,
            save_kwargs=kwargs,
        )

    def is_expired(self):
        return (
            self.expires_at is not None
            and timezone.now() >= self.expires_at
        )

    def is_exhausted(self):
        return (
            self.max_clicks is not None
            and self.click_count >= self.max_clicks
        )

    def __str__(self):
        return f"{self.short_code} -> {self.original_url}"