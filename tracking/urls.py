from rest_framework.routers import DefaultRouter
from .views import ShipmentTrackingViewSet

router = DefaultRouter()

router.register(
    'tracking',
    ShipmentTrackingViewSet,
    basename='tracking'
)

urlpatterns = router.urls