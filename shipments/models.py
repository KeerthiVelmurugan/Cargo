
from django.db import models
from users.models import User, Customer
from branches.models import Branch


class Shipment(models.Model):

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('CONFIRMED', 'Confirmed'),
        ('PICKED_UP', 'Picked Up'),
        ('IN_TRANSIT', 'In Transit'),
        ('DELIVERED', 'Delivered'),
        ('CANCELLED', 'Cancelled'),
    ]

    shipment_number = models.CharField(
        max_length=30,
        unique=True,
        blank=True,
        editable=False
    )

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='shipments'
    )

    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        related_name='shipments'
    )

    pickup_address = models.TextField()

    delivery_address = models.TextField()

    description = models.TextField(
        blank=True,
        default=""
    )

    weight = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):

        if not self.shipment_number:
            super().save(*args, **kwargs)

            self.shipment_number = f"SHP{self.pk:06d}"

            super().save(update_fields=['shipment_number'])

            return

        super().save(*args, **kwargs)

    def __str__(self):
        return self.shipment_number


class ShipmentCancellationHistory(models.Model):

    shipment = models.ForeignKey(
        Shipment,
        on_delete=models.PROTECT,
        related_name='cancellation_history'
    )

    previous_status = models.CharField(
        max_length=20
    )

    new_status = models.CharField(
        max_length=20,
        default='CANCELLED'
    )

    cancellation_reason = models.TextField()

    cancelled_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='shipment_cancellations'
    )

    cancelled_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.shipment.shipment_number} - "
            f"Cancelled"
        )