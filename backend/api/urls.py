"""
URL Configuration for Supply Chain API.
"""
from rest_framework.routers import DefaultRouter
from backend.api.views import (
    LocationViewSet,
    LaneViewSet,
    ShipmentViewSet,
    RiskEventViewSet,
    ReroutePlanViewSet,
    AuditLogViewSet,
)

router = DefaultRouter()
router.register(r"locations", LocationViewSet, basename="location")
router.register(r"lanes", LaneViewSet, basename="lane")
router.register(r"shipments", ShipmentViewSet, basename="shipment")
router.register(r"risks", RiskEventViewSet, basename="risk")
router.register(r"plans", ReroutePlanViewSet, basename="plan")
router.register(r"audit-logs", AuditLogViewSet, basename="audit-log")

urlpatterns = router.urls
