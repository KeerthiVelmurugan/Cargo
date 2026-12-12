
from rest_framework import serializers
from .models import ShipmentTracking


class ShipmentTrackingSerializer(serializers.ModelSerializer):

    shipment_number = serializers.CharField(
        source='shipment.shipment_number',
        read_only=True
    )

    updated_by_username = serializers.CharField(
        source='updated_by.username',
        read_only=True
    )

    class Meta:
        model = ShipmentTracking
        fields = '__all__'
        read_only_fields = [
            'id',
            'updated_by',
            'created_at'
        ]

    def validate_shipment(self, value):
        user = self.context['request'].user

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return value

        if user.role in ['BRANCH_MANAGER', 'OPERATIONS_MANAGER']:
            if user.branch_id != value.branch_id:
                raise serializers.ValidationError(
                    "You can only track shipments from your assigned branch."
                )

        return value
