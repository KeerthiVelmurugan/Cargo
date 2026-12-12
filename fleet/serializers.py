
from rest_framework import serializers
from .models import Vehicle


class VehicleSerializer(serializers.ModelSerializer):

    branch_name = serializers.CharField(
        source='branch.branch_name',
        read_only=True
    )

    class Meta:
        model = Vehicle
        fields = '__all__'
        read_only_fields = [
            'id',
            'created_at',
            'updated_at'
        ]
