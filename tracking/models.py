
from django.db import models
from shipments.models import Shipment
from users.models import User


class ShipmentTracking(models.Model):

    shipment = models.ForeignKey(
        Shipment,
        on_delete=models.CASCADE,
        related_name='tracking_history'
    )

    status = models.CharField(
    max_length=20,
    choices=Shipment.STATUS_CHOICES
)

    location = models.CharField(max_length=255)

    description = models.TextField(blank=True)

    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.shipment.shipment_number} - {self.status}"
