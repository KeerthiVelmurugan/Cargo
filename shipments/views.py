
from rest_framework.viewsets import ModelViewSet
from rest_framework.exceptions import ValidationError

from .models import Shipment, ShipmentCancellationHistory
from .serializers import ShipmentSerializer
from .permissions import CanManageShipments

from rest_framework.decorators import action
from rest_framework.response import Response

from tracking.models import ShipmentTracking
from tracking.serializers import ShipmentTrackingSerializer

from django.db import transaction
from django.utils import timezone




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
        # Customers can access only their own shipments
        if user.role == 'CUSTOMER':
            return Shipment.objects.select_related(
                'customer', 'branch'
            ).filter(customer__user=user)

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

    @action(detail=True, methods=['post'], url_path='cancel')
    @transaction.atomic
    def cancel(self, request, pk=None):

        # Get shipment and check permissions
        shipment = self.get_object()

        # Lock shipment during cancellation
        shipment = Shipment.objects.select_for_update().get(
            pk=shipment.pk
        )

        self.check_object_permissions(request, shipment)

        # Get cancellation reason
        reason = request.data.get('cancellation_reason', '').strip()

        if not reason:
            raise ValidationError({
                'cancellation_reason': 'Cancellation reason is required.'
            })

        # Allow cancellation only for PENDING and CONFIRMED
        if shipment.status not in ['PENDING', 'CONFIRMED']:
            raise ValidationError(
                f'Shipment cannot be cancelled when its status is {shipment.status}.'
            )

        # Check active trip assignments
        assignments = shipment.trip_assignments.filter(
            removed_at__isnull=True
        ).select_related('trip')

        for assignment in assignments:

            if assignment.trip.status != 'PLANNED':
                raise ValidationError(
                    'Shipment cannot be cancelled because its assigned trip has already started or finished.'
                )

        # Remove shipment from planned trips without deleting history
        for assignment in assignments:

            assignment.removed_at = timezone.now()
            assignment.removed_by = request.user
            assignment.removal_reason = reason

            assignment.save(update_fields=[
                'removed_at',
                'removed_by',
                'removal_reason'
            ])

        # Store previous status
        previous_status = shipment.status

        # Update shipment status
        shipment.status = 'CANCELLED'
        shipment.save(update_fields=['status', 'updated_at'])

        # Create cancellation history
        history = ShipmentCancellationHistory.objects.create(
            shipment=shipment,
            previous_status=previous_status,
            new_status='CANCELLED',
            cancellation_reason=reason,
            cancelled_by=request.user
        )

        return Response({
            'message': 'Shipment cancelled successfully.',
            'shipment_number': shipment.shipment_number,
            'previous_status': previous_status,
            'status': shipment.status,
            'cancellation_reason': history.cancellation_reason,
            'cancelled_by': request.user.username,
            'cancelled_at': history.cancelled_at
        })
