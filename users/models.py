
from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):

    ROLE_CHOICES = [
        ('SUPER_ADMIN', 'Super Admin'),
        ('BRANCH_MANAGER', 'Branch Manager'),
        ('OPERATIONS_MANAGER', 'Operations Manager'),
        ('FLEET_MANAGER', 'Fleet Manager'),
        ('DRIVER', 'Driver'),
        ('ACCOUNTANT', 'Accountant'),
        ('CUSTOMER', 'Customer'),
    ]

    email = models.EmailField(unique=True)

    phone = models.CharField(max_length=15, blank=True)

    role = models.CharField(
        max_length=30,
        choices=ROLE_CHOICES,
        default='CUSTOMER'
    )

    branch = models.ForeignKey(
        'branches.Branch',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.username} - {self.role}"
