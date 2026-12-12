
from rest_framework.permissions import BasePermission


class CanManageTracking(BasePermission):

    def has_permission(self, request, view):
        user = request.user

        return (
            user.is_authenticated
            and (
                user.is_superuser
                or user.role in [
                    'SUPER_ADMIN',
                    'BRANCH_MANAGER',
                    'OPERATIONS_MANAGER'
                ]
            )
        )

    def has_object_permission(self, request, view, obj):
        user = request.user

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return True

        if user.role in [
            'BRANCH_MANAGER',
            'OPERATIONS_MANAGER'
        ]:
            return (
                user.branch_id is not None
                and obj.shipment.branch_id == user.branch_id
            )

        return False
