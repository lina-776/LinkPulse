from rest_framework import serializers

from apps.links.models import Link
from apps.links.services.link_management import (
    create_user_link,
    is_short_code_available,
    user_has_destination,
)
from apps.links.services.url_validation import validate_destination_url


class LinkSerializer(serializers.ModelSerializer):
    click_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Link
        fields = [
            "id",
            "original_url",
            "short_code",
            "is_active",
            "expires_at",
            "max_clicks",
            "click_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "click_count",
            "created_at",
            "updated_at",
        ]

    def validate_short_code(self, value):
        if value and not value.isalnum():
            raise serializers.ValidationError(
                "Short code can only contain letters and numbers."
            )

        if value and not is_short_code_available(
            value,
            instance=self.instance,
        ):
            raise serializers.ValidationError("This short code is already taken.")

        return value

    def validate_max_clicks(self, value):
        if value is not None and value < 1:
            raise serializers.ValidationError(
                "Maximum clicks must be at least 1, or null for unlimited clicks."
            )

        return value

    def validate_original_url(self, value):
        return validate_destination_url(value)

    def validate(self, attrs):
        original_url = attrs.get("original_url")

        if original_url:
            request = self.context.get("request")
            user = getattr(request, "user", None)

            if user and user.is_authenticated:
                if user_has_destination(
                    user,
                    original_url,
                    instance=self.instance,
                ):
                    raise serializers.ValidationError(
                        {
                            "original_url": (
                                "You already have a link for this URL. "
                                "To create a new alias, delete the existing "
                                "link first or use a different URL."
                            )
                        }
                    )

        return attrs

    def create(self, validated_data):
        return create_user_link(validated_data)
