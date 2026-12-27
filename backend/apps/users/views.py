
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone

from rest_framework import status, serializers
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)

from drf_spectacular.utils import extend_schema, inline_serializer

from .serializers import RegisterSerializer


User = get_user_model()


# ============================================================
# OPENAPI SCHEMAS
# ============================================================

AuthTokenResponseSchema = inline_serializer(
    name="AuthTokenResponse",
    fields={
        "access": serializers.CharField(),
        "refresh": serializers.CharField(),
        "username": serializers.CharField(),
        "email": serializers.EmailField(allow_blank=True),
    },
)

LoginRequestSchema = inline_serializer(
    name="LoginRequest",
    fields={
        "username": serializers.CharField(),
        "password": serializers.CharField(),
    },
)

LogoutRequestSchema = inline_serializer(
    name="LogoutRequest",
    fields={
        "refresh": serializers.CharField(),
    },
)

MessageResponseSchema = inline_serializer(
    name="MessageResponse",
    fields={
        "message": serializers.CharField(),
    },
)

ErrorResponseSchema = inline_serializer(
    name="AuthenticationError",
    fields={
        "detail": serializers.CharField(required=False),
        "refresh": serializers.CharField(required=False),
        "current_password": serializers.CharField(required=False),
        "new_password": serializers.CharField(required=False),
        "confirm_password": serializers.CharField(required=False),
        "username": serializers.CharField(required=False),
        "email": serializers.CharField(required=False),
    },
)

RecentProfileLinksSchema = inline_serializer(
    name="RecentProfileLink",
    fields={
        "id": serializers.IntegerField(),
        "short_code": serializers.CharField(),
        "original_url": serializers.URLField(),
        "is_active": serializers.BooleanField(),
        "click_count": serializers.IntegerField(),
    },
    many=True,
)

UserProfileResponseSchema = inline_serializer(
    name="UserProfileResponse",
    fields={
        "username": serializers.CharField(),
        "email": serializers.EmailField(allow_blank=True),
        "date_joined": serializers.DateTimeField(),
        "last_login": serializers.DateTimeField(allow_null=True),
        "recent_links": RecentProfileLinksSchema,
    },
)

ProfileUpdateRequestSchema = inline_serializer(
    name="ProfileUpdateRequest",
    fields={
        "username": serializers.CharField(
            required=False,
            allow_blank=True,
        ),
        "email": serializers.CharField(
            required=False,
            allow_blank=True,
        ),
    },
)

ProfileUpdateResponseSchema = inline_serializer(
    name="ProfileUpdateResponse",
    fields={
        "username": serializers.CharField(),
        "email": serializers.CharField(allow_blank=True),
        "message": serializers.CharField(),
    },
)

ChangePasswordRequestSchema = inline_serializer(
    name="ChangePasswordRequest",
    fields={
        "current_password": serializers.CharField(),
        "new_password": serializers.CharField(),
        "confirm_password": serializers.CharField(),
    },
)


# ============================================================
# JWT TOKEN GENERATION
# ============================================================

def generate_tokens_for_user(user):
    """Generate JWT access and refresh tokens for a user."""

    refresh = RefreshToken.for_user(user)

    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "username": user.username,
        "email": user.email,
    }


# ============================================================
# REGISTRATION
# ============================================================

class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        operation_id="auth_register",
        tags=["Authentication"],
        request=RegisterSerializer,
        responses={
            201: AuthTokenResponseSchema,
            400: ErrorResponseSchema,
        },
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.save()
        tokens = generate_tokens_for_user(user)

        return Response(
            tokens,
            status=status.HTTP_201_CREATED,
        )


# ============================================================
# LOGIN
# ============================================================

class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        operation_id="auth_login",
        tags=["Authentication"],
        request=LoginRequestSchema,
        responses={
            200: AuthTokenResponseSchema,
            401: ErrorResponseSchema,
        },
    )
    def post(self, request):
        username = request.data.get("username")
        password = request.data.get("password")

        user = authenticate(
            request,
            username=username,
            password=password,
        )

        if user is None or not user.is_active:
            return Response(
                {"detail": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])

        return Response(
            generate_tokens_for_user(user),
            status=status.HTTP_200_OK,
        )


# ============================================================
# TOKEN REFRESH
# ============================================================

class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]
    authentication_classes = []


# ============================================================
# LOGOUT
# ============================================================

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="auth_logout",
        tags=["Authentication"],
        request=LogoutRequestSchema,
        responses={
            200: MessageResponseSchema,
            400: ErrorResponseSchema,
        },
    )
    def post(self, request):
        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {"refresh": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(refresh_token)

            if str(token.get("user_id")) != str(request.user.pk):
                return Response(
                    {
                        "refresh": (
                            "This refresh token does not belong to you."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            token.blacklist()

        except (TokenError, ValueError, TypeError):
            return Response(
                {
                    "refresh": (
                        "Invalid, expired or already revoked refresh token."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {"message": "Logged out successfully."},
            status=status.HTTP_200_OK,
        )


# ============================================================
# USER PROFILE
# ============================================================

class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="auth_profile_retrieve",
        tags=["Authentication"],
        responses={
            200: UserProfileResponseSchema,
        },
    )
    def get(self, request):
        user = request.user

        recent_links = user.links.order_by("-created_at")[:5]

        links_data = [
            {
                "id": link.id,
                "short_code": link.short_code,
                "original_url": link.original_url,
                "is_active": link.is_active,
                "click_count": link.click_count,
            }
            for link in recent_links
        ]

        return Response({
            "username": user.username,
            "email": user.email,
            "date_joined": user.date_joined,
            "last_login": user.last_login,
            "recent_links": links_data,
        })

    @extend_schema(
        operation_id="auth_profile_update",
        tags=["Authentication"],
        request=ProfileUpdateRequestSchema,
        responses={
            200: ProfileUpdateResponseSchema,
            400: ErrorResponseSchema,
        },
    )
    def patch(self, request):
        user = request.user

        new_email = request.data.get("email")
        new_username = request.data.get("username")

        if new_username is not None:
            new_username = new_username.strip()

            if not new_username:
                return Response(
                    {"username": "Username cannot be empty."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if User.objects.filter(
                username=new_username
            ).exclude(pk=user.pk).exists():
                return Response(
                    {"username": "This username is already taken."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            user.username = new_username

        if new_email is not None:
            if new_email and User.objects.filter(
                email=new_email
            ).exclude(pk=user.pk).exists():
                return Response(
                    {"email": "This email is already in use."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            user.email = new_email

        user.save()

        return Response({
            "username": user.username,
            "email": user.email,
            "message": "Profile updated successfully.",
        })


# ============================================================
# CHANGE PASSWORD
# ============================================================

class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="auth_change_password",
        tags=["Authentication"],
        request=ChangePasswordRequestSchema,
        responses={
            200: MessageResponseSchema,
            400: ErrorResponseSchema,
        },
    )
    def post(self, request):
        user = request.user

        current_password = request.data.get("current_password")
        new_password = request.data.get("new_password")
        confirm_password = request.data.get("confirm_password")

        if not current_password or not user.check_password(current_password):
            return Response(
                {"current_password": "Current password is incorrect."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not new_password:
            return Response(
                {"new_password": "New password is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if new_password != confirm_password:
            return Response(
                {"confirm_password": "Passwords do not match."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if current_password == new_password:
            return Response(
                {
                    "new_password": (
                        "New password must differ from the current password."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(new_password, user=user)

        except DjangoValidationError as error:
            return Response(
                {"new_password": error.messages},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(new_password)
        user.save(update_fields=["password"])

        # Revoke all outstanding refresh tokens after a password change.
        for outstanding_token in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(
                token=outstanding_token
            )

        return Response({
            "message": "Password changed successfully."
        })
