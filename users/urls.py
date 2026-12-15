
from rest_framework.routers import DefaultRouter
from django.urls import path

from .views import (
    UserViewSet,
    CustomerViewSet,
    LogoutAPIView,
    ForgotPasswordAPIView,
    ResetPasswordAPIView,
    MyProfileAPIView,
    UpdateMyProfileAPIView,
    CustomerRegistrationAPIView,
    CustomerActivationAPIView,
    ResendCustomerActivationAPIView,
    CustomerAccountStatusAPIView
)

router = DefaultRouter()

router.register('users', UserViewSet, basename='user')
router.register('customers', CustomerViewSet, basename='customer')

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
    path(
    'customer-register/',
    CustomerRegistrationAPIView.as_view(),
    name='customer-register'
),
path(
    'activate-account/',
    CustomerActivationAPIView.as_view(),
    name='activate-account'
),
path(
    'resend-activation/',
    ResendCustomerActivationAPIView.as_view(),
    name='resend-activation',
),
path(
    'customers/<int:customer_id>/account-status/',
    CustomerAccountStatusAPIView.as_view(),
    name='customer-account-status'
),

] + router.urls
