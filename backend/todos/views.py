from django.contrib.auth import authenticate, login, logout
from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import Item, TodoList
from .serializers import ItemSerializer, ListSerializer, LoginSerializer, SignupSerializer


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
    throttle_classes = [ScopedRateThrottle]  # slows down password guessing
    throttle_scope = "auth"


@method_decorator(csrf_protect, name="dispatch")
class SignupView(PublicAuthView):
    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = serializer.save()
        except IntegrityError:
            raise ValidationError({"email": ["An account with this email already exists."]})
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
