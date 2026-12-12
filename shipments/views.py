
from rest_framework.viewsets import ModelViewSet
from rest_framework.exceptions import ValidationError

from .models import Shipment
from .serializers import ShipmentSerializer
from .permissions import CanManageShipments

from rest_framework.decorators import action
from rest_framework.response import Response

from tracking.models import ShipmentTracking
from tracking.serializers import ShipmentTrackingSerializer


class ShipmentViewSet(ModelViewSet):

    serializer_class = ShipmentSerializer
    permission_classes = [CanManageShipments]

    def get_queryset(self):

        user = self.request.user

        # Super Admin can view all shipments
        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return Shipment.objects.select_related(
                'customer', 'branch'
            ).all()

        # Branch Manager and Operations Manager
        # can view shipments from their own branch
        if user.role in [
            'BRANCH_MANAGER',
            'OPERATIONS_MANAGER'
        ]:
            if user.branch_id is None:
                return Shipment.objects.none()

            return Shipment.objects.select_related(
                'customer', 'branch'
            ).filter(branch_id=user.branch_id)

        return Shipment.objects.none()

    def perform_create(self, serializer):

        user = self.request.user

        # Super Admin can select any branch
        if user.is_superuser or user.role == 'SUPER_ADMIN':
            serializer.save()

        # Other authorized managers must use their assigned branch
        else:
            if user.branch_id is None:
                raise ValidationError(
                    "You are not assigned to any branch."
                )

            serializer.save(branch=user.branch)

    @action(detail=True,methods=['get'],url_path='tracking')
    def tracking_history(self, request, pk=None):

        shipment = self.get_object()

        tracking_records = ShipmentTracking.objects.filter(
            shipment=shipment
        ).order_by('created_at')

        serializer = ShipmentTrackingSerializer(
            tracking_records,
            many=True
        )

        return Response(serializer.data)
