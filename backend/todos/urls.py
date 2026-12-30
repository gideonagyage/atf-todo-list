from django.urls import path

from . import views

urlpatterns = [
    path("auth/me/", views.MeView.as_view()),
    path("auth/signup/", views.SignupView.as_view()),
    path("auth/login/", views.LoginView.as_view()),
    path("auth/logout/", views.LogoutView.as_view()),
    path("auth/password-reset/", views.PasswordResetRequestView.as_view()),
    path("auth/password-reset/confirm/",
         views.PasswordResetConfirmView.as_view()),
    path("auth/google/", views.GoogleAuthInitView.as_view()),
    path("auth/google/callback/", views.GoogleCallbackView.as_view()),
    path("lists/", views.ListCollection.as_view()),
    path("lists/<int:pk>/", views.ListDetail.as_view()),
    path("lists/<int:list_id>/items/", views.ItemCollection.as_view()),
    path("lists/<int:list_id>/clear-completed/",
         views.ClearCompleted.as_view()),
    path("items/<int:pk>/", views.ItemDetail.as_view()),
]
