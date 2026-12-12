from rest_framework.permissions import BasePermission, SAFE_METHODS


class CanManageVehicles(BasePermission):

    def has_permission(self, request, view):
        user = request.user

        return (
            user.is_authenticated
            and (
                user.is_superuser
                or user.role == 'SUPER_ADMIN'
                or user.role == 'FLEET_MANAGER'
                or (
                    user.role == 'BRANCH_MANAGER'
                    and request.method in SAFE_METHODS
                )
            )
        )

    def has_object_permission(self, request, view, obj):
        user = request.user

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return True

        if user.role == 'FLEET_MANAGER':
            return (
                user.branch_id is not None
                and obj.branch_id == user.branch_id
            )

        if user.role == 'BRANCH_MANAGER':
            return (
                request.method in SAFE_METHODS
                and user.branch_id is not None
                and obj.branch_id == user.branch_id
            )

        return False