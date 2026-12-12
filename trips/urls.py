from rest_framework.routers import DefaultRouter
from .views import TripViewSet, TripShipmentViewSet

router = DefaultRouter()

router.register('trips', TripViewSet, basename='trips')
router.register(
    'trip-shipments',
    TripShipmentViewSet,
    basename='trip-shipments'
)

urlpatterns = router.urls