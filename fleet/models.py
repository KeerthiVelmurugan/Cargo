
from django.db import models
from branches.models import Branch


class Vehicle(models.Model):

    VEHICLE_TYPES = [
        ('TRUCK', 'Truck'),
        ('VAN', 'Van'),
        ('CONTAINER', 'Container'),
        ('BIKE', 'Bike'),
        ('OTHER', 'Other'),
    ]

    STATUS_CHOICES = [
        ('AVAILABLE', 'Available'),
        ('ASSIGNED', 'Assigned'),
        ('MAINTENANCE', 'Under Maintenance'),
        ('INACTIVE', 'Inactive'),
    ]

    registration_number = models.CharField(
        max_length=20,
        unique=True
    )

    vehicle_type = models.CharField(
        max_length=20,
        choices=VEHICLE_TYPES
    )

    manufacturer = models.CharField(max_length=100)

    model_name = models.CharField(max_length=100)

    capacity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Vehicle capacity in kilograms"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='AVAILABLE'
    )

    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        related_name='vehicles'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.registration_number
