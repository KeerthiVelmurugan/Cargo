from rest_framework.viewsets import ModelViewSet

from .models import Trip
from .serializers import TripSerializer
from .permissions import CanManageTrips
from django.utils import timezone
from django.db import transaction
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import ValidationError
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import ValidationError

from .serializers import DeliveryOutcomeSerializer

from .models import Trip, TripHistory
from django.db.models import Q


class TripViewSet(ModelViewSet):
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']

    serializer_class = TripSerializer
    permission_classes = [CanManageTrips]

    def get_queryset(self):
        user = self.request.user

        queryset = Trip.objects.select_related(
            'vehicle',
            'branch',
            'driver'
        )

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return queryset.all()

        if user.role in [
            'BRANCH_MANAGER',
            'OPERATIONS_MANAGER',
            'FLEET_MANAGER'
        ]:
            if user.branch_id is None:
                return Trip.objects.none()

            return queryset.filter(branch_id=user.branch_id)

        if user.role == 'DRIVER':
            return queryset.filter(driver=user)

        return Trip.objects.none()

    
    @transaction.atomic
    def perform_create(self, serializer):
        user = self.request.user

        if user.role == 'SUPER_ADMIN' or user.is_superuser:
            trip = serializer.save()
        else:
            if user.branch_id is None:
                raise ValidationError(
                    "You must be assigned to a branch to create trips."
                )

            trip = serializer.save(branch=user.branch)

        # Assign the vehicle to the newly created trip.
        vehicle = trip.vehicle
        vehicle.status = 'ASSIGNED'
        vehicle.save(update_fields=['status', 'updated_at'])

        # Record the initial trip status.
        TripHistory.objects.create(
            trip=trip,
            previous_status=None,
            new_status='PLANNED',
            changed_by=user,
            remarks="Trip created."
        )

    
    @action(detail=True, methods=['post'], url_path='start')
    @transaction.atomic
    def start_trip(self, request, pk=None):

        trip = self.get_object()

        if trip.status != 'PLANNED':
            raise ValidationError(
                "Only planned trips can be started."
            )

        if not trip.vehicle_id or not trip.driver_id:
            raise ValidationError(
                "A vehicle and driver must be assigned before starting."
            )

        if trip.vehicle.status in ['MAINTENANCE', 'INACTIVE']:
            raise ValidationError(
                "This vehicle is unavailable for starting the trip."
            )

        previous_status = trip.status

        trip.status = 'IN_PROGRESS'
        trip.started_at = timezone.now()

        trip.save(update_fields=[
            'status',
            'started_at',
            'updated_at'
        ])

        TripHistory.objects.create(
            trip=trip,
            previous_status=previous_status,
            new_status='IN_PROGRESS',
            changed_by=request.user,
            remarks="Trip started."
        )

        return Response({
            "message": "Trip started successfully.",
            "trip_number": trip.trip_number,
            "status": trip.status,
            "started_at": trip.started_at
        }, status=status.HTTP_200_OK)

    
    @action(detail=True, methods=['post'], url_path='complete')
    @transaction.atomic
    def complete_trip(self, request, pk=None):
        trip = self.get_object()

        # A trip must be in progress before completion.
        if trip.status != 'IN_PROGRESS':
            raise ValidationError(
                "Only trips that are in progress can be completed."
            )

        # Every assigned shipment must have a delivery outcome.
        missing_outcomes = trip.trip_shipments.filter(
            Q(delivery_outcome__isnull=True) | Q(delivery_outcome='')
        ).exists()

        if missing_outcomes:
            raise ValidationError(
                "All assigned shipments must have a delivery outcome "
                "before completing the trip."
            )

        previous_status = trip.status

        trip.status = 'COMPLETED'
        trip.completed_at = timezone.now()
        trip.save(update_fields=[
            'status', 'completed_at', 'updated_at'
        ])

        # Preserve maintenance and inactive vehicle statuses.
        vehicle = trip.vehicle
        if vehicle.status == 'ASSIGNED':
            vehicle.status = 'AVAILABLE'
            vehicle.save(update_fields=['status', 'updated_at'])

        # Record the status change.
        TripHistory.objects.create(
            trip=trip,
            previous_status=previous_status,
            new_status='COMPLETED',
            changed_by=request.user,
            remarks="Trip completed."
        )

        return Response({
            "message": "Trip completed successfully.",
            "trip_number": trip.trip_number,
            "status": trip.status,
            "completed_at": trip.completed_at,
            "vehicle_status": vehicle.status
        }, status=status.HTTP_200_OK)

    
    @action(detail=True, methods=['post'], url_path='cancel')
    @transaction.atomic
    def cancel_trip(self, request, pk=None):
        trip = self.get_object()

        if trip.status not in ['PLANNED', 'IN_PROGRESS']:
            raise ValidationError(
                "Only planned or in-progress trips can be cancelled."
            )

        previous_status = trip.status

        trip.status = 'CANCELLED'
        trip.save(update_fields=['status', 'updated_at'])

        # Release the vehicle without overriding restricted statuses.
        vehicle = trip.vehicle
        if vehicle.status == 'ASSIGNED':
            vehicle.status = 'AVAILABLE'
            vehicle.save(update_fields=['status', 'updated_at'])

        TripHistory.objects.create(
            trip=trip,
            previous_status=previous_status,
            new_status='CANCELLED',
            changed_by=request.user,
            remarks="Trip cancelled."
        )

        return Response({
            "message": "Trip cancelled successfully.",
            "trip_number": trip.trip_number,
            "status": trip.status,
            "vehicle_status": vehicle.status
        }, status=status.HTTP_200_OK)




from .models import Trip, TripShipment
from .serializers import TripSerializer, TripShipmentSerializer
from .permissions import CanManageTripShipments


class TripShipmentViewSet(ModelViewSet):

    serializer_class = TripShipmentSerializer
    permission_classes = [CanManageTripShipments]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        user = self.request.user

        queryset = TripShipment.objects.select_related(
            'trip',
            'shipment',
            'trip__vehicle'
        )

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return queryset.all()

        if user.role in [
            'BRANCH_MANAGER',
            'OPERATIONS_MANAGER',
            'FLEET_MANAGER'
        ]:
            if user.branch_id is None:
                return TripShipment.objects.none()

            return queryset.filter(trip__branch_id=user.branch_id)

        if user.role == 'DRIVER':
            return queryset.filter(trip__driver=user)

        return TripShipment.objects.none()

    
    @action(
        detail=True,
        methods=['post'],
        url_path='record-outcome'
    )
    def record_outcome(self, request, pk=None):

        trip_shipment = self.get_object()

        # Only active trips can record delivery outcomes.
        if trip_shipment.trip.status != 'IN_PROGRESS':
            raise ValidationError(
                "Delivery outcomes can only be recorded "
                "for trips that are in progress."
            )

        # Prevent silently overwriting an existing outcome.
        if trip_shipment.delivery_outcome:
            raise ValidationError(
                "A delivery outcome has already been recorded "
                "for this shipment."
            )

        serializer = DeliveryOutcomeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        trip_shipment.delivery_outcome = (
            serializer.validated_data['delivery_outcome']
        )

        trip_shipment.failure_reason = (
            serializer.validated_data.get('failure_reason')
        )

        trip_shipment.failure_description = (
            serializer.validated_data.get('failure_description', '')
        )

        trip_shipment.outcome_recorded_by = request.user
        trip_shipment.outcome_recorded_at = timezone.now()

        trip_shipment.save(update_fields=[
            'delivery_outcome',
            'failure_reason',
            'failure_description',
            'outcome_recorded_by',
            'outcome_recorded_at'
        ])

        return Response({
            "message": "Delivery outcome recorded successfully.",
            "shipment_number": trip_shipment.shipment.shipment_number,
            "delivery_outcome": trip_shipment.delivery_outcome,
            "failure_reason": trip_shipment.failure_reason,
            "failure_description": trip_shipment.failure_description,
            "recorded_by": request.user.username,
            "recorded_at": trip_shipment.outcome_recorded_at
        }, status=status.HTTP_200_OK)
