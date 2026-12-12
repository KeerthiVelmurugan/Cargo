from rest_framework.viewsets import ModelViewSet
from rest_framework.exceptions import ValidationError

from .models import Vehicle
from .serializers import VehicleSerializer
from .permissions import CanManageVehicles


class VehicleViewSet(ModelViewSet):
    serializer_class = VehicleSerializer
    permission_classes = [CanManageVehicles]

    def get_queryset(self):
        user = self.request.user

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return Vehicle.objects.select_related('branch').all()

        if user.role in ['FLEET_MANAGER', 'BRANCH_MANAGER']:
            if user.branch_id is None:
                return Vehicle.objects.none()

            return Vehicle.objects.select_related(
                'branch'
            ).filter(branch_id=user.branch_id)

        return Vehicle.objects.none()

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except Exception as exc:
            from django.db.models.deletion import ProtectedError

            if isinstance(exc, ProtectedError):
                raise ValidationError(
                    "This vehicle is assigned to shipment records and cannot be deleted. "
                    "Change its status to INACTIVE instead."
                )
            raise