from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import CaptchaView, ChangePasswordView, LoginView, MeView

urlpatterns = [
    path("captcha/", CaptchaView.as_view(), name="captcha"),
    path("login/", LoginView.as_view(), name="login"),
    path("refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("me/", MeView.as_view(), name="me"),
    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
]