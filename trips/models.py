from django.db import models
from branches.models import Branch
from fleet.models import Vehicle
from users.models import User
from shipments.models import Shipment

class Trip(models.Model):

    STATUS_CHOICES = [
        ('PLANNED', 'Planned'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]

    trip_number = models.CharField(
        max_length=30,
        unique=True
    )

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.PROTECT,
        related_name='trips'
    )

    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        related_name='trips'
    )

    driver = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='assigned_trips',
        limit_choices_to={'role': 'DRIVER'}
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PLANNED'
    )

    start_location = models.CharField(max_length=255)
    destination = models.CharField(max_length=255)

    started_at = models.DateTimeField(
        null=True,
        blank=True
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.trip_number



class TripShipment(models.Model):

    DELIVERY_OUTCOME_CHOICES = [
        ('DELIVERED', 'Delivered'),
        ('FAILED_DELIVERY', 'Failed Delivery'),
        ('RETURNED', 'Returned'),
    ]

    FAILURE_REASON_CHOICES = [
        ('CUSTOMER_UNAVAILABLE', 'Customer unavailable'),
        ('CUSTOMER_REFUSED', 'Customer refused delivery'),
        ('INCORRECT_ADDRESS', 'Incorrect delivery address'),
        ('PHONE_UNREACHABLE', 'Customer phone unreachable'),
        ('LOCATION_INACCESSIBLE', 'Delivery location inaccessible'),
        ('OTHER', 'Other'),
    ]

    trip = models.ForeignKey(
        Trip,
        on_delete=models.PROTECT,
        related_name='trip_shipments'
    )

    shipment = models.ForeignKey(
        Shipment,
        on_delete=models.PROTECT,
        related_name='trip_assignments'
    )

    assigned_at = models.DateTimeField(auto_now_add=True)

    delivery_outcome = models.CharField(
        max_length=20,
        choices=DELIVERY_OUTCOME_CHOICES,
        null=True,
        blank=True
    )

    failure_reason = models.CharField(
        max_length=30,
        choices=FAILURE_REASON_CHOICES,
        null=True,
        blank=True
    )

    failure_description = models.TextField(blank=True)

    outcome_recorded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='recorded_delivery_outcomes'
    )

    outcome_recorded_at = models.DateTimeField(
        null=True,
        blank=True
    )
    removed_at = models.DateTimeField(
    null=True,
    blank=True
    )

    removed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='removed_trip_assignments'
    )

    removal_reason = models.TextField(
        blank=True
    )

    class Meta:
        unique_together = ('trip', 'shipment')

    def __str__(self):
        return f"{self.trip.trip_number} - {self.shipment.shipment_number}"



class TripHistory(models.Model):
    

    trip = models.ForeignKey(
        Trip,
        on_delete=models.PROTECT,
        related_name='history'
    )

    previous_status = models.CharField(
        max_length=20,
        choices=Trip.STATUS_CHOICES,
        null=True,
        blank=True
    )

    new_status = models.CharField(
        max_length=20,
        choices=Trip.STATUS_CHOICES
    )

    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='trip_status_changes'
    )

    remarks = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.trip.trip_number}: "
            f"{self.previous_status} → {self.new_status}"
        )

