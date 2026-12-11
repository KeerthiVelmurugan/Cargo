from rest_framework.viewsets import ModelViewSet

from .models import Branch
from .serializers import BranchSerializer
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