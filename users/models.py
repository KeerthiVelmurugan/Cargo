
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


class Customer(models.Model):

    REGISTRATION_SOURCE_CHOICES = [
        ('SELF', 'Self Registration'),
        ('ADMIN', 'Admin Assisted'),
    ]

    VERIFICATION_STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('VERIFIED', 'Verified'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='customer_profile'
    )

    customer_code = models.CharField(
        max_length=30,
        unique=True
    )

    full_name = models.CharField(max_length=150)

    company_name = models.CharField(
        max_length=150,
        blank=True,
        null=True
    )

    mobile_number = models.CharField(
        max_length=15,
        unique=True,
        null=True,
        blank=True
    )

    address = models.TextField(blank=True)

    city = models.CharField(max_length=100, blank=True)

    state = models.CharField(max_length=100, blank=True)

    pincode = models.CharField(max_length=10, blank=True)

    branch = models.ForeignKey(
        'branches.Branch',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='customers'
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_customers'
    )

    registration_source = models.CharField(
        max_length=10,
        choices=REGISTRATION_SOURCE_CHOICES
    )

    verification_status = models.CharField(
        max_length=10,
        choices=VERIFICATION_STATUS_CHOICES,
        default='PENDING'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
    User,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name='updated_customers'
    )

    @property
    def account_status(self):
            if self.verification_status == 'PENDING':
                return 'PENDING_VERIFICATION'

            if self.user.is_active:
                return 'ACTIVE'

            return 'DEACTIVATED'


    def __str__(self):
        return f"{self.customer_code} - {self.full_name}"


class CustomerActivation(models.Model):
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='activation_tokens'
    )
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Activation for {self.customer.customer_code}"




class CustomerAccountHistory(models.Model):

    ACTION_CHOICES = [
        ('ACTIVATED', 'Activated'),
        ('DEACTIVATED', 'Deactivated'),
    ]

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='account_history'
    )

    action = models.CharField(
        max_length=15,
        choices=ACTION_CHOICES
    )

    performed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='customer_account_actions'
    )

    reason = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Customer Account History'
        verbose_name_plural = 'Customer Account Histories'

    def __str__(self):
        return (
            f"{self.customer.customer_code} - "
            f"{self.action} - {self.created_at}"
        )
