
from rest_framework.permissions import BasePermission, SAFE_METHODS



class CanManageTrips(BasePermission):

    def has_permission(self, request, view):
        user = request.user

        if not user.is_authenticated:
            return False

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return True

        if user.role in ['BRANCH_MANAGER', 'OPERATIONS_MANAGER']:
            return True

        if user.role == 'DRIVER':
            return request.method in SAFE_METHODS or (
                request.method == 'POST'
                and getattr(view, 'action', None) in [
                    'start_trip', 'complete_trip'
                ]
            )

        return False

    def has_object_permission(self, request, view, obj):
        user = request.user

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return True

        if user.role in ['BRANCH_MANAGER', 'OPERATIONS_MANAGER']:
            return (
                user.branch_id is not None
                and obj.branch_id == user.branch_id
            )

        if user.role == 'DRIVER':
            return request.method in SAFE_METHODS or (
                request.method == 'POST'
                and getattr(view, 'action', None) in [
                    'start_trip', 'complete_trip'
                ]
            )

        return False




class CanManageTripShipments(BasePermission):

    def has_permission(self, request, view):
        user = request.user

        if not user.is_authenticated:
            return False

        if user.is_superuser or user.role == 'SUPER_ADMIN':
            return True

        if user.role in ['BRANCH_MANAGER', 'OPERATIONS_MANAGER']:
            return True

        if user.role == 'DRIVER':
            return (
                request.method in SAFE_METHODS
                or (
                    request.method == 'POST'
                    and getattr(view, 'action', None) == 'record_outcome'
                )
            )

        if user.role == 'FLEET_MANAGER':
            return request.method in SAFE_METHODS

        return False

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
                and obj.trip.branch_id == user.branch_id
            )

        if user.role == 'DRIVER':
            return (
                obj.trip.driver_id == user.id
                and (
                    request.method in SAFE_METHODS
                    or (
                        request.method == 'POST'
                        and getattr(view, 'action', None) == 'record_outcome'
                    )
                )
            )

        if user.role == 'FLEET_MANAGER':
            return (
                request.method in SAFE_METHODS
                and user.branch_id is not None
                and obj.trip.branch_id == user.branch_id
            )

        return False
