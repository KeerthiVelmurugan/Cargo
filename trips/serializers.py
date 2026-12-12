from rest_framework import serializers
from django.db.models import Sum

from .models import Trip, TripShipment



class TripShipmentSerializer(serializers.ModelSerializer):

    trip_number = serializers.CharField(
        source='trip.trip_number',
        read_only=True
    )

    shipment_number = serializers.CharField(
        source='shipment.shipment_number',
        read_only=True
    )

    class Meta:
        model = TripShipment
        fields = '__all__'
        read_only_fields = [
            'id',
            'assigned_at',
            'delivery_outcome',
            'failure_reason',
            'failure_description',
            'outcome_recorded_by',
            'outcome_recorded_at'
        ]

    def validate(self, attrs):

        trip = attrs.get(
            'trip',
            self.instance.trip if self.instance else None
        )

        shipment = attrs.get(
            'shipment',
            self.instance.shipment if self.instance else None
        )

        if trip.status not in ['PLANNED', 'IN_PROGRESS']:
            raise serializers.ValidationError(
                "Shipments can only be assigned to planned or active trips."
            )

        if shipment.branch_id != trip.branch_id:
            raise serializers.ValidationError(
                "Shipment and trip must belong to the same branch."
            )

        # Prevent duplicate assignment within the same trip.
        duplicate = trip.trip_shipments.filter(
            shipment=shipment
        )

        if self.instance:
            duplicate = duplicate.exclude(pk=self.instance.pk)

        if duplicate.exists():
            raise serializers.ValidationError(
                "This shipment is already assigned to this trip."
            )

        # Prevent assignment to another active trip.
        existing_assignment = shipment.trip_assignments.filter(
            trip__status__in=['PLANNED', 'IN_PROGRESS']
        ).exclude(trip=trip)

        if existing_assignment.exists():
            raise serializers.ValidationError(
                "This shipment is already assigned to another active trip."
            )

        # Calculate existing shipment weight.
        assignments = trip.trip_shipments.all()

        if self.instance:
            assignments = assignments.exclude(pk=self.instance.pk)

        current_load = assignments.aggregate(
            total=Sum('shipment__weight')
        )['total'] or 0

        total_load = current_load + shipment.weight

        if total_load > trip.vehicle.capacity:
            raise serializers.ValidationError(
                f"Vehicle capacity exceeded. "
                f"Capacity: {trip.vehicle.capacity} kg, "
                f"Current total: {total_load} kg."
            )

        return attrs





from django.db.models import Sum

from .models import Trip, TripShipment
from fleet.models import Vehicle



class TripSerializer(serializers.ModelSerializer):

    vehicle_number = serializers.CharField(
        source='vehicle.registration_number',
        read_only=True
    )

    driver_name = serializers.CharField(
        source='driver.username',
        read_only=True
    )

    branch_name = serializers.CharField(
        source='branch.branch_name',
        read_only=True
    )

    class Meta:
        model = Trip
        fields = '__all__'

        read_only_fields = [
            'id',
            'status',
            'started_at',
            'completed_at',
            'created_at',
            'updated_at'
        ]

        extra_kwargs = {
            'branch': {'required': False}
        }

    def validate(self, attrs):

        # Prevent all updates after a trip leaves PLANNED status.
        if self.instance and self.instance.status != 'PLANNED':
            raise serializers.ValidationError(
                "Only planned trips can be updated."
            )


        user = self.context['request'].user


        # Prevent reassignment after a trip has started.
        if self.instance and self.instance.status != 'PLANNED':

            locked_fields = ['vehicle', 'driver', 'branch']

            for field in locked_fields:
                if field in attrs:
                    current_value = getattr(
                        self.instance, f'{field}_id'
                    )
                    new_value = getattr(attrs[field], 'id')

                    if current_value != new_value:
                        raise serializers.ValidationError({
                            field: (
                                f'{field.capitalize()} cannot be changed '
                                'after the trip has started.'
                            )
                        })


        vehicle = attrs.get(
            'vehicle',
            self.instance.vehicle if self.instance else None
        )

        branch = attrs.get(
            'branch',
            self.instance.branch if self.instance else user.branch
        )

        driver = attrs.get(
            'driver',
            self.instance.driver if self.instance else None
        )

        if branch is None:
            raise serializers.ValidationError(
                "A branch must be assigned to the trip."
            )

        # Vehicle and trip must belong to the same branch.
        if vehicle and vehicle.branch_id != branch.id:
            raise serializers.ValidationError(
                "Vehicle and trip must belong to the same branch."
            )

        # Validate driver.
        if driver:
            if driver.role != 'DRIVER':
                raise serializers.ValidationError(
                    "Only users with the DRIVER role can be assigned to trips."
                )

            if driver.branch_id != branch.id:
                raise serializers.ValidationError(
                    "Driver and trip must belong to the same branch."
                )

        # Validate vehicle availability.
        if vehicle:

            if vehicle.status in ['MAINTENANCE', 'INACTIVE']:
                raise serializers.ValidationError(
                    "This vehicle is unavailable for trips."
                )

            active_trips = Trip.objects.filter(
                vehicle=vehicle,
                status__in=['PLANNED', 'IN_PROGRESS']
            )

            if self.instance:
                active_trips = active_trips.exclude(
                    pk=self.instance.pk
                )

            if active_trips.exists():
                raise serializers.ValidationError(
                    "This vehicle is already assigned to another active trip."
                )

        return attrs

class DeliveryOutcomeSerializer(serializers.Serializer):

    delivery_outcome = serializers.ChoiceField(
        choices=TripShipment.DELIVERY_OUTCOME_CHOICES
    )

    failure_reason = serializers.ChoiceField(
        choices=TripShipment.FAILURE_REASON_CHOICES,
        required=False,
        allow_null=True
    )

    failure_description = serializers.CharField(
        required=False,
        allow_blank=True
    )

    def validate(self, attrs):

        outcome = attrs.get('delivery_outcome')
        reason = attrs.get('failure_reason')
        description = attrs.get('failure_description', '').strip()

        if outcome == 'FAILED_DELIVERY':

            if not reason:
                raise serializers.ValidationError({
                    'failure_reason': 'A failure reason is mandatory.'
                })

            if reason == 'OTHER' and not description:
                raise serializers.ValidationError({
                    'failure_description':
                    'Please provide a description when the reason is OTHER.'
                })

        else:
            if reason or description:
                raise serializers.ValidationError(
                    'Failure reason and description are only allowed '
                    'for FAILED_DELIVERY.'
                )

        attrs['failure_description'] = description

        return attrs
