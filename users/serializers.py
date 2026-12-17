
from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import User
from django.db import transaction
from .models import User, Customer
from branches.models import Branch
import hashlib
from django.utils import timezone
from django.contrib.auth.password_validation import validate_password


class UserSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password]
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'password',
            'first_name',
            'last_name',
            'phone',
            'role',
            'branch',
            'is_active',
            'created_at',
            'updated_at'
        ]

        read_only_fields = ['id', 'created_at', 'updated_at']

    def create(self, validated_data):
        password = validated_data.pop('password')

        user = User(**validated_data)
        user.set_password(password)
        user.save()

        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if password:
            instance.set_password(password)

        instance.save()

        return instance


from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework import serializers

class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def save(self, **kwargs):
        try:
            token = RefreshToken(self.validated_data['refresh'])
            token.blacklist()
        except Exception:
            raise serializers.ValidationError({
                'refresh': 'Invalid or expired refresh token.'
            })


from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import send_mail
from django.conf import settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import serializers

from .models import User


class ForgotPasswordSerializer(serializers.Serializer):

    email = serializers.EmailField()

    def validate_email(self, value):
        if not User.objects.filter(email=value, is_active=True).exists():
            raise serializers.ValidationError(
                "No active account found with this email."
            )

        return value

    def save(self):
        email = self.validated_data['email']

        user = User.objects.get(email=email, is_active=True)

        uid = urlsafe_base64_encode(force_bytes(user.pk))

        token = PasswordResetTokenGenerator().make_token(user)

        reset_link = (
            f"http://127.0.0.1:8000/api/auth/reset-password/"
            f"?uid={uid}&token={token}"
        )

        send_mail(
            subject="CargoFlow Password Reset",
            message=f"Use this link to reset your password: {reset_link}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )


from django.contrib.auth.password_validation import validate_password
from django.utils.http import urlsafe_base64_decode
from django.contrib.auth.tokens import PasswordResetTokenGenerator


class ResetPasswordSerializer(serializers.Serializer):

    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):

        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({
                "confirm_password": "Passwords do not match."
            })

        try:
            user_id = urlsafe_base64_decode(attrs['uid']).decode()
            user = User.objects.get(pk=user_id, is_active=True)
        except (ValueError, TypeError, OverflowError, User.DoesNotExist):
            raise serializers.ValidationError({
                "uid": "Invalid user."
            })

        if not PasswordResetTokenGenerator().check_token(user, attrs['token']):
            raise serializers.ValidationError({
                "token": "Invalid or expired reset token."
            })

        attrs['user'] = user
        return attrs

    def save(self):

        user = self.validated_data['user']

        user.set_password(self.validated_data['new_password'])
        user.save()

        return user


class MyProfileSerializer(serializers.ModelSerializer):

    branch_name = serializers.CharField(
        source='branch.branch_name',
        read_only=True
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'phone',
            'role',
            'branch',
            'branch_name',
            'is_active',
            'date_joined',
        ]

        read_only_fields = [
            'id',
            'username',
            'email',
            'role',
            'branch',
            'is_active',
            'date_joined',
        ]


class CustomerRegistrationSerializer(serializers.ModelSerializer):

    email = serializers.EmailField(write_only=True)
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )
    username = serializers.CharField(write_only=True)

    class Meta:
        model = Customer
        fields = [
            'username',
            'email',
            'password',
            'full_name',
            'mobile_number',
            'address',
            'city',
            'state',
            'pincode',
        ]

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )
        return value

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(
                "This username is already taken."
            )
        return value

    def validate_mobile_number(self, value):
        if Customer.objects.filter(mobile_number=value).exists():
            raise serializers.ValidationError(
                "This mobile number is already registered."
            )
        return value

    @transaction.atomic
    def create(self, validated_data):
       
        password = validated_data.pop('password')
        email = validated_data.pop('email')
        username = validated_data.pop('username')
        
        user = User(
            username=username,
            email=email,
            role='CUSTOMER',
            is_active=True,
        )

        user.set_password(password)
        user.save()
        customer_code = f"CUST{user.id:05d}"
        customer = Customer.objects.create(
            user=user,
             customer_code=customer_code,
            registration_source='SELF',
            verification_status='PENDING',
            **validated_data
        )

        return customer



class CustomerSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    branch_name = serializers.CharField(
        source='branch.branch_name',
        read_only=True
    )

    updated_by = serializers.SerializerMethodField()
    account_status = serializers.CharField(read_only=True)

    def get_updated_by(self, obj):
        if obj.updated_by:
            return obj.updated_by.username
        return None

    class Meta:
        model = Customer
        fields = [
            'id',
            'user_id',
            'customer_code',
            'full_name',
            'company_name',
            'email',
            'username',
            'mobile_number',
            'address',
            'city',
            'state',
            'pincode',
            'branch',
            'branch_name',
            'registration_source',
            'verification_status',
            'created_at',
            'updated_at',
            'updated_by',
            'account_status'
        ]

        read_only_fields = fields



class AdminCustomerCreateSerializer(serializers.ModelSerializer):
    username = serializers.CharField(write_only=True)
    email = serializers.EmailField(write_only=True)
    branch = serializers.PrimaryKeyRelatedField(
        queryset=Branch.objects.filter(is_active=True),
        required=False,
        allow_null=True
    )

    class Meta:
        model = Customer
        fields = [
            'username',
            'email',
            'full_name',
            'company_name',
            'mobile_number',
            'address',
            'city',
            'state',
            'pincode',
            'branch',
        ]

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(
                "This username is already taken."
            )
        return value

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )
        return value

    def validate_mobile_number(self, value):
        if Customer.objects.filter(mobile_number=value).exists():
            raise serializers.ValidationError(
                "This mobile number is already registered."
            )
        return value

    def validate(self, attrs):
        request_user = self.context['request'].user
        branch = attrs.get('branch')

        if request_user.role == 'SUPER_ADMIN' or request_user.is_superuser:
            if not branch:
                raise serializers.ValidationError({
                    'branch': 'Super Admin must select a branch.'
                })

        elif request_user.role == 'BRANCH_MANAGER':
            if not request_user.branch_id:
                raise serializers.ValidationError(
                    "Your account has no branch assigned."
                )

            if branch and branch.id != request_user.branch_id:
                raise serializers.ValidationError({
                    'branch': 'You can only create customers in your own branch.'
                })

            attrs['branch'] = request_user.branch

        else:
            raise serializers.ValidationError(
                "You do not have permission to create customers."
            )

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        username = validated_data.pop('username')
        email = validated_data.pop('email')

        branch = validated_data.pop('branch', None)

        user = User(
            username=username,
            email=email,
            role='CUSTOMER',
            branch=branch,
            phone=validated_data.get('mobile_number', ''),
            is_active=False
        )

        # Customer will create their own password through activation.
        user.set_unusable_password()
        user.save()

        customer_code = f"CUST{user.id:05d}"

        customer = Customer.objects.create(
            user=user,
            customer_code=customer_code,
            branch=branch,
            created_by=self.context['request'].user,
            registration_source='ADMIN',
            verification_status='PENDING',
            **validated_data
        )

        return customer


from .models import User, Customer, CustomerActivation
import hashlib
class CustomerActivationSerializer(serializers.Serializer):
    token = serializers.CharField(write_only=True)
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        password = attrs.get('password')
        confirm_password = attrs.get('confirm_password')

        if password != confirm_password:
            raise serializers.ValidationError({
                'confirm_password': 'Passwords do not match.'
            })

        token_hash = hashlib.sha256(
            attrs['token'].encode()
        ).hexdigest()

        try:
            activation = CustomerActivation.objects.select_related(
                'customer__user'
            ).get(
                token_hash=token_hash,
                is_used=False
            )
        except CustomerActivation.DoesNotExist:
            raise serializers.ValidationError({
                'token': 'Invalid or already used activation link.'
            })

        if activation.expires_at <= timezone.now():
            raise serializers.ValidationError({
                'token': 'Activation link has expired. Please request a new link.'
            })

        if activation.customer.user.is_active:
            raise serializers.ValidationError({
                'token': 'This account is already active.'
            })

        self.activation = activation
        return attrs

   

    def save(self):
        with transaction.atomic():
            activation = CustomerActivation.objects.select_for_update().select_related(
                'customer__user'
            ).get(pk=self.activation.pk)

            if activation.is_used:
                raise serializers.ValidationError({
                    'token': 'Invalid or already used activation link.'
                })

            if activation.expires_at <= timezone.now():
                raise serializers.ValidationError({
                    'token': 'Activation link has expired. Please request a new link.'
                })

            user = activation.customer.user

            if user.is_active:
                raise serializers.ValidationError({
                    'token': 'This account is already active.'
                })

            customer = activation.customer

            user = customer.user

            user.set_password(self.validated_data['password'])
            user.is_active = True
            user.save(update_fields=['password', 'is_active'])

            customer.verification_status = 'VERIFIED'
            customer.save(update_fields=['verification_status'])

            activation.is_used = True
            activation.save(update_fields=['is_used'])

            return user



class CustomerUpdateSerializer(serializers.ModelSerializer):

    updated_by = serializers.SerializerMethodField()

    def get_updated_by(self, obj):
        if obj.updated_by:
            return obj.updated_by.username
        return None

    class Meta:
        model = Customer
        fields = [
            'full_name',
            'company_name',
            'mobile_number',
            'address',
            'city',
            'state',
            'pincode',
            'branch',
            'updated_at',
            'updated_by',
        ]

        read_only_fields = [
            'updated_at',
            'updated_by',
        ]

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get('request')

        if request:
            user = request.user

            # Only Super Admin can change branch assignment
            if (
                not user.is_superuser
                and user.role != 'SUPER_ADMIN'
            ):
                fields['branch'].read_only = True

        return fields



class CustomerAccountStatusSerializer(serializers.Serializer):

    action = serializers.ChoiceField(
        choices=['ACTIVATED', 'DEACTIVATED']
    )

    reason = serializers.CharField(
        required=False,
        allow_blank=True
    )
