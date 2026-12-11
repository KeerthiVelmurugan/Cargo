from rest_framework.viewsets import ModelViewSet

from .models import User
from .serializers import UserSerializer
from .permissions import IsSuperAdmin
from rest_framework.permissions import AllowAny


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