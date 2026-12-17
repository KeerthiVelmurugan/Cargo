
from rest_framework import serializers
from .models import Shipment


class ShipmentSerializer(serializers.ModelSerializer):

    customer_name = serializers.CharField(
        source='customer.full_name',
        read_only=True
    )

    branch_name = serializers.CharField(
        source='branch.branch_name',
        read_only=True
    )

    class Meta:
        model = Shipment

        fields = '__all__'

        read_only_fields = [
            'id',
            'shipment_number',
            'created_at',
            'updated_at'
        ]

        extra_kwargs = {
            'description': {
                'required': False,
                'allow_blank': True
            }
        }

    def validate_customer(self, value):

        if value.user.role != 'CUSTOMER':
            raise serializers.ValidationError(
                "Selected user must have CUSTOMER role."
            )

        if value.verification_status != 'VERIFIED':
            raise serializers.ValidationError(
                "Only verified customers can create shipments."
            )

        if not value.user.is_active:
            raise serializers.ValidationError(
                "This customer account is inactive. "
                "New shipments cannot be created."
            )

        return value

    def validate_branch(self, value):

        user = self.context['request'].user

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return value

        if user.branch_id is None or value.id != user.branch_id:
            raise serializers.ValidationError(
                "You can only use your assigned branch."
            )

        return value
