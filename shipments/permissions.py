
from rest_framework.permissions import BasePermission, SAFE_METHODS


class CanManageShipments(BasePermission):

    def has_permission(self, request, view):

        user = request.user
        action = getattr(view, 'action', None)

        if not user.is_authenticated:
            return False

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return True

        if user.role in [
            'BRANCH_MANAGER',
            'OPERATIONS_MANAGER'
        ]:
            return True

        # Customers can only POST to the cancellation action.
        if user.role == 'CUSTOMER':
            return (
                request.method == 'POST'
                and action == 'cancel'
            )

        return False

    def has_object_permission(self, request, view, obj):

        user = request.user
        action = getattr(view, 'action', None)

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return True

        if user.role in [
            'BRANCH_MANAGER',
            'OPERATIONS_MANAGER'
        ]:
            return (
                user.branch_id is not None
                and obj.branch_id == user.branch_id
            )

        # Customers can cancel only their own shipments.
        if user.role == 'CUSTOMER':
            return (
                request.method == 'POST'
                and action == 'cancel'
                and obj.customer.user_id == user.id
            )

        return False
