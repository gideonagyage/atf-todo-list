from django.contrib.auth import authenticate, login, logout
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .email import send_password_reset_email
from .models import Item, TodoList
from .serializers import (
    ItemSerializer, ListSerializer, LoginSerializer,
    PasswordResetConfirmSerializer, PasswordResetRequestSerializer,
    SignupSerializer,
)
from .throttle import PostgresRateThrottle

import logging
import os

logger = logging.getLogger(__name__)
User = get_user_model()


# ---------- accounts ----------

@method_decorator(ensure_csrf_cookie, name="dispatch")
class MeView(APIView):
    """Who is logged in? Also hands the browser its CSRF cookie."""
    permission_classes = [AllowAny]

    def get(self, request):
        user = request.user
        return Response({"email": user.email if user.is_authenticated else None})


class PublicAuthView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PostgresRateThrottle]


@method_decorator(csrf_protect, name="dispatch")
class SignupView(PublicAuthView):
    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = serializer.save()
        except IntegrityError:
            raise ValidationError(
                {"email": ["An account with this email already exists."]})
        login(request, user)
        return Response({"email": user.email}, status=status.HTTP_201_CREATED)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(PublicAuthView):
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=serializer.validated_data["email"].lower(),
            password=serializer.validated_data["password"],
        )
        if user is None:
            raise ValidationError({"detail": "Wrong email or password."})
        login(request, user)
        return Response({"email": user.email})


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


# ---------- password reset ----------

SAME_MESSAGE = {
    "detail": "If that email has an account, a reset link is on its way."}


@method_decorator(csrf_protect, name="dispatch")
class PasswordResetRequestView(PublicAuthView):
    """
    POST { "email": "..." }

    Always returns the same 200 message regardless of whether the email
    exists, to prevent account enumeration.  Rate-limited via PostgresRateThrottle.
    """

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]

        try:
            user = User.objects.get(username=email)
        except User.DoesNotExist:
            # Return the same message so callers cannot enumerate accounts.
            return Response(SAME_MESSAGE)

        # Build the reset link using SITE_URL, never the request Host header.
        site_url = os.environ.get(
            "SITE_URL", "http://localhost:8000").rstrip("/")
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        link = f"{site_url}/reset-password?uid={uid}&token={token}"

        try:
            send_password_reset_email(email, link)
        except Exception:
            logger.exception(
                "Failed to send password reset email to %s", email)
            # Still return the neutral message — don't reveal the failure.

        return Response(SAME_MESSAGE)


@method_decorator(csrf_protect, name="dispatch")
class PasswordResetConfirmView(APIView):
    """
    POST { "uidb64": "...", "token": "...", "password": "..." }

    Validates the token, sets the new password, and invalidates all
    existing sessions so attackers who may have had access are kicked out.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        user.set_password(serializer.validated_data["password"])
        user.save()
        # Django's get_user() compares get_session_auth_hash() against the
        # _auth_user_hash stored in the session at login time.  Changing the
        # password changes the hash, so ALL existing sessions are automatically
        # rejected on their next request without any extra work here.

        return Response({"detail": "Password updated. Please sign in."})


# ---------- lists and items ----------
# SECURITY RULE: every query starts from request.user.
# Another person's id therefore returns "404 Not found".

class OwnListsMixin:
    serializer_class = ListSerializer

    def get_queryset(self):
        return TodoList.objects.filter(owner=self.request.user).annotate(
            open_count=Count("items", filter=Q(items__done=False))
        ).order_by("created_at", "id")


class ListCollection(OwnListsMixin, generics.ListCreateAPIView):
    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class ListDetail(OwnListsMixin, generics.RetrieveUpdateDestroyAPIView):
    pass


class ItemCollection(generics.ListCreateAPIView):
    serializer_class = ItemSerializer

    def get_list(self):
        return get_object_or_404(TodoList, pk=self.kwargs["list_id"], owner=self.request.user)

    def get_queryset(self):
        return self.get_list().items.all()

    def perform_create(self, serializer):
        serializer.save(todo_list=self.get_list())


class ItemDetail(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ItemSerializer

    def get_queryset(self):
        return Item.objects.filter(todo_list__owner=self.request.user)


class ClearCompleted(APIView):
    def post(self, request, list_id):
        todo_list = get_object_or_404(TodoList, pk=list_id, owner=request.user)
        todo_list.items.filter(done=True).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
