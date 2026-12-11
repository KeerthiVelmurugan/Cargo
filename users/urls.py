
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, LogoutAPIView, ForgotPasswordAPIView, ResetPasswordAPIView, MyProfileAPIView, UpdateMyProfileAPIView
from django.urls import path

router = DefaultRouter()

router.register('users', UserViewSet, basename='user')

urlpatterns = [
    path('logout/', LogoutAPIView.as_view(), name='logout'),
    path(
    'forgot-password/',
    ForgotPasswordAPIView.as_view(),
    name='forgot-password'
),
path(
    'reset-password/',
    ResetPasswordAPIView.as_view(),
    name='reset-password'
),
path(
    'users/me/',
    MyProfileAPIView.as_view(),
    name='my-profile'
),
path(
    'users/me/update/',
    UpdateMyProfileAPIView.as_view(),
    name='update-my-profile'
),
] + router.urls
