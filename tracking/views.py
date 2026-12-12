
from rest_framework.viewsets import ModelViewSet
from .models import ShipmentTracking
from .serializers import ShipmentTrackingSerializer
from .permissions import CanManageTracking


class ShipmentTrackingViewSet(ModelViewSet):

    serializer_class = ShipmentTrackingSerializer
    permission_classes = [CanManageTracking]

    def get_queryset(self):
        user = self.request.user

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return ShipmentTracking.objects.select_related(
                'shipment', 'updated_by'
            ).all()

        if user.role in [
            'BRANCH_MANAGER',
            'OPERATIONS_MANAGER'
        ]:
            if user.branch_id is None:
                return ShipmentTracking.objects.none()

            return ShipmentTracking.objects.select_related(
                'shipment', 'updated_by'
            ).filter(shipment__branch_id=user.branch_id)

        return ShipmentTracking.objects.none()

    def perform_create(self, serializer):
        tracking = serializer.save(updated_by=self.request.user)

        shipment = tracking.shipment
        shipment.status = tracking.status
        shipment.save(update_fields=['status', 'updated_at'])
