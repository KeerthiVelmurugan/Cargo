from rest_framework.viewsets import ModelViewSet

from .models import User, Customer
from .serializers import UserSerializer, CustomerSerializer, CustomerActivationSerializer
from .permissions import IsSuperAdmin
from rest_framework.permissions import AllowAny
from .activation_utils import (
    generate_customer_activation_token,
    send_customer_activation_email,
)
from .models import Customer
from .throttles import (
    ActivationEmailRateThrottle,
    ActivationIPRateThrottle,
)
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from django.shortcuts import get_object_or_404

from .models import Customer, CustomerAccountHistory
from .serializers import CustomerAccountStatusSerializer

class UserViewSet(ModelViewSet):

    queryset = User.objects.select_related('branch').all()

    serializer_class = UserSerializer

    permission_classes = [IsSuperAdmin]

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from .serializers import LogoutSerializer


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            {"message": "Logout successful."},
            status=status.HTTP_200_OK
        )



from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

from .serializers import ForgotPasswordSerializer


class ForgotPasswordAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = ForgotPasswordSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {"message": "Password reset link sent successfully."},
            status=status.HTTP_200_OK
        )

from .serializers import ResetPasswordSerializer


class ResetPasswordAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = ResetPasswordSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {"message": "Password reset successfully."},
            status=status.HTTP_200_OK
        )

from rest_framework.generics import RetrieveAPIView, UpdateAPIView
from rest_framework.permissions import IsAuthenticated

from .serializers import MyProfileSerializer


class MyProfileAPIView(RetrieveAPIView):

    serializer_class = MyProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class UpdateMyProfileAPIView(UpdateAPIView):

    serializer_class = MyProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


from rest_framework.viewsets import ModelViewSet

from branches.models import Branch
from branches.serializers import BranchSerializer
from users.permissions import IsSuperAdminOrBranchManager


class BranchViewSet(ModelViewSet):

    serializer_class = BranchSerializer
    permission_classes = [IsSuperAdminOrBranchManager]

    def get_queryset(self):
        user = self.request.user

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return Branch.objects.all()

        if user.role == 'BRANCH_MANAGER':
            return Branch.objects.filter(id=user.branch_id)

        return Branch.objects.none()


from rest_framework.viewsets import ReadOnlyModelViewSet
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied


from rest_framework.viewsets import ReadOnlyModelViewSet
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied

from .models import Customer
from .serializers import CustomerSerializer, CustomerUpdateSerializer



from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied

from .models import Customer
from .serializers import (
    CustomerSerializer,
    AdminCustomerCreateSerializer,
)


class CustomerViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet
):
    permission_classes = [IsAuthenticated]

    
    def get_queryset(self):
            user = self.request.user

            queryset = Customer.objects.select_related(
                'user', 'branch', 'created_by'
            )

            # Super Admin: all customers, active and inactive
            if user.is_superuser or user.role == 'SUPER_ADMIN':
                return queryset

            # Branch Manager and Operations Manager:
            # active and inactive customers in their own branch
            if user.role in ['BRANCH_MANAGER', 'OPERATIONS_MANAGER']:
                if user.branch_id:
                    return queryset.filter(branch_id=user.branch_id)

                return queryset.none()

            # Customer: own profile only
            if user.role == 'CUSTOMER':
                return queryset.filter(user=user)

            raise PermissionDenied(
                "You do not have permission to access customers."
            )


    def get_serializer_class(self):

        if self.action == 'create':
            return AdminCustomerCreateSerializer

        if self.action in ['update', 'partial_update']:
            return CustomerUpdateSerializer

        return CustomerSerializer

    
    def create(self, request, *args, **kwargs):
        if (
            request.user.role not in ['SUPER_ADMIN', 'BRANCH_MANAGER']
            and not request.user.is_superuser
        ):
            raise PermissionDenied(
                "You are not allowed to create customers."
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        customer = serializer.save()

        # Generate a secure activation token
        raw_token = generate_customer_activation_token(customer)

        # Send activation email
        send_customer_activation_email(customer, raw_token)

        return Response({
            'message': 'Customer created successfully. Activation email sent.',
            'customer_id': customer.id,
            'customer_code': customer.customer_code,
            'username': customer.user.username,
            'email': customer.user.email,
            'branch': customer.branch_id,
            'is_active': customer.user.is_active,
            'verification_status': customer.verification_status,
        }, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):

        user = self.request.user

        if user.role == 'OPERATIONS_MANAGER':
            raise PermissionDenied(
                "You are not allowed to update customers."
            )

        if (
            user.role not in ['SUPER_ADMIN', 'BRANCH_MANAGER', 'CUSTOMER']
            and not user.is_superuser
        ):
            raise PermissionDenied(
                "You are not allowed to update customers."
            )

        serializer.save(updated_by=user)
    
    def update(self, request, *args, **kwargs):
            partial = kwargs.pop('partial', False)

            instance = self.get_object()

            serializer = self.get_serializer(
                instance,
                data=request.data,
                partial=partial
            )

            serializer.is_valid(raise_exception=True)

            self.perform_update(serializer)

            # Return complete customer details
            response_serializer = CustomerSerializer(
                instance,
                context=self.get_serializer_context()
            )

            return Response(response_serializer.data)





from rest_framework.permissions import AllowAny
from rest_framework.generics import CreateAPIView
from .serializers import CustomerRegistrationSerializer




class CustomerRegistrationAPIView(CreateAPIView):

    serializer_class = CustomerRegistrationSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        customer = serializer.save()

        return Response(
            {
                "message": "Customer registered successfully.",
                "customer_id": customer.id,
                "customer_code": customer.customer_code,
                "username": customer.user.username,
                "email": customer.user.email,
                "verification_status": customer.verification_status,
            },
            status=status.HTTP_201_CREATED
        )



class CustomerActivationAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CustomerActivationSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'message': 'Your account has been activated successfully. You can now log in.'
        }, status=status.HTTP_200_OK)



class ResendCustomerActivationAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [
        ActivationEmailRateThrottle,
        ActivationIPRateThrottle,
    ]

    def post(self, request):
        email = request.data.get('email', '')

        if not isinstance(email, str) or not email.strip():
            return Response({
                'message': (
                    'If the account is eligible, an activation email '
                    'will be sent.'
                )
            }, status=status.HTTP_200_OK)

        email = email.strip()

        user = request.user

        # Identify the requester.
        if user and user.is_authenticated:
            if user.role == 'CUSTOMER':
                # Customers can request activation only for their own email.
                if user.email.lower() != email.lower():
                    raise PermissionDenied(
                        'You can only request activation for your own account.'
                    )

            elif user.role == 'BRANCH_MANAGER':
                pass

            elif user.role == 'SUPER_ADMIN' or user.is_superuser:
                pass

            else:
                raise PermissionDenied(
                    'You are not allowed to resend activation emails.'
                )

        # Find the customer account.
        customer = Customer.objects.select_related(
            'user', 'branch'
        ).filter(
            user__email__iexact=email
        ).first()

        # Customer self-service: always return a generic response.
        generic_response = {
            'message': (
                'If the account is eligible, an activation email '
                'will be sent.'
            )
        }

        if not customer:
            return Response(generic_response, status=status.HTTP_200_OK)

        # Never send activation emails to active accounts.
        if customer.user.is_active:
            return Response(generic_response, status=status.HTTP_200_OK)

        # Branch Managers can only resend for their own branch.
        if user and user.is_authenticated:
            if user.role == 'BRANCH_MANAGER':
                if customer.branch_id != user.branch_id:
                    raise PermissionDenied(
                        'You can only resend activation emails '
                        'for customers in your own branch.'
                    )

        # Generate a new token, invalidating previous unused tokens.
        raw_token = generate_customer_activation_token(customer)

        send_customer_activation_email(customer, raw_token)

        return Response(
            generic_response,
            status=status.HTTP_200_OK
        )


class CustomerAccountStatusAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get_customer(self, request, customer_id):

        customer = get_object_or_404(
            Customer.objects.select_related('user', 'branch'),
            id=customer_id
        )

        user = request.user

        # Super Admin: All branches
        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return customer

        # Branch Manager / Operations Manager: Own branch
        if user.role in ['BRANCH_MANAGER', 'OPERATIONS_MANAGER']:
            if (
                not user.branch_id
                or customer.branch_id != user.branch_id
            ):
                raise PermissionDenied(
                    "You cannot access customers outside your branch."
                )

            return customer

        # Customer: Own account only
        if user.role == 'CUSTOMER':
            if customer.user_id != user.id:
                raise PermissionDenied(
                    "You can only view your own account status."
                )

            return customer

        raise PermissionDenied(
            "You are not allowed to access customer account status."
        )

    def get(self, request, customer_id):

        customer = self.get_customer(request, customer_id)

        return Response({
            'customer_id': customer.id,
            'customer_code': customer.customer_code,
            'full_name': customer.full_name,
            'is_active': customer.user.is_active,
            'account_status': (
                'ACTIVE' if customer.user.is_active else 'INACTIVE'
            ),
        }, status=status.HTTP_200_OK)

    @transaction.atomic
    def post(self, request, customer_id):

        serializer = CustomerAccountStatusSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        action = serializer.validated_data['action']
        reason = serializer.validated_data.get('reason', '')

        user = request.user

        # Only Super Admin and Branch Manager can manage accounts
        if not (
            user.is_superuser
            or user.role in ['SUPER_ADMIN', 'BRANCH_MANAGER']
        ):
            raise PermissionDenied(
                "You are not allowed to manage customer accounts."
            )

        customer = get_object_or_404(
            Customer.objects.select_related('user', 'branch')
            .select_for_update(),
            id=customer_id
        )

        # Branch Manager: Own branch only
        if (
            not user.is_superuser
            and user.role == 'BRANCH_MANAGER'
        ):
            if (
                not user.branch_id
                or customer.branch_id != user.branch_id
            ):
                raise PermissionDenied(
                    "You can only manage customers in your own branch."
                )

        customer_user = customer.user

        # Get latest account history
        latest_history = (
            CustomerAccountHistory.objects
            .filter(customer=customer)
            .order_by('-created_at', '-id')
            .first()
        )

        if action == 'DEACTIVATED':

            if not customer_user.is_active:

                # Do not treat initial email activation as admin deactivation
                if not latest_history or latest_history.action != 'DEACTIVATED':
                    raise ValidationError({
                        'message': (
                            'This customer has not completed initial '
                            'email activation.'
                        )
                    })

                return Response({
                    'message': 'Customer account is already inactive.'
                }, status=status.HTTP_200_OK)

            customer_user.is_active = False
            customer_user.save(update_fields=['is_active'])

        elif action == 'ACTIVATED':

            if customer_user.is_active:
                return Response({
                    'message': 'Customer account is already active.'
                }, status=status.HTTP_200_OK)

            # Only previously deactivated accounts can be reactivated
            if (
                not latest_history
                or latest_history.action != 'DEACTIVATED'
            ):
                raise ValidationError({
                    'message': (
                        'Initial customer activation must be completed '
                        'through the email activation link.'
                    )
                })

            customer_user.is_active = True
            customer_user.save(update_fields=['is_active'])

        # Record every successful status change
        CustomerAccountHistory.objects.create(
            customer=customer,
            action=action,
            performed_by=user,
            reason=reason
        )

        return Response({
            'message': (
                'Customer account deactivated successfully.'
                if action == 'DEACTIVATED'
                else 'Customer account reactivated successfully.'
            ),
            'customer_id': customer.id,
            'customer_code': customer.customer_code,
            'is_active': customer_user.is_active,
            'account_status': (
                'ACTIVE' if customer_user.is_active else 'INACTIVE'
            ),
        }, status=status.HTTP_200_OK)
