"""
Django REST Framework Views for Supply Chain API.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from backend.core.models import Location, Lane, Shipment, RiskEvent, ReroutePlan, AuditLog, CarrierQuote
from backend.api.serializers import (
    LocationSerializer,
    LaneSerializer,
    ShipmentSerializer,
    RiskEventSerializer,
    ReroutePlanSerializer,
    AuditLogSerializer,
    RerouteApprovalSerializer,
    CarrierQuoteSerializer,
)
import structlog

logger = structlog.get_logger(__name__)


class LocationViewSet(viewsets.ModelViewSet):
    """API endpoint for Locations."""
    queryset = Location.objects.all()
    serializer_class = LocationSerializer
    filterset_fields = ["city", "country"]
    search_fields = ["city", "state"]


class LaneViewSet(viewsets.ModelViewSet):
    """API endpoint for Lanes."""
    queryset = Lane.objects.filter(is_active=True)
    serializer_class = LaneSerializer
    filterset_fields = ["is_active", "origin", "destination"]


class ShipmentViewSet(viewsets.ModelViewSet):
    """API endpoint for Shipments."""
    queryset = Shipment.objects.all()
    serializer_class = ShipmentSerializer
    filterset_fields = ["status", "cargo_type", "priority"]
    search_fields = ["tracking_id", "carrier"]

    @action(detail=True, methods=["get"])
    def route(self, request, pk=None):
        """Get the current route for a shipment."""
        shipment = self.get_object()
        lanes = Lane.objects.filter(id__in=shipment.current_plan)
        return Response(LaneSerializer(lanes, many=True).data)

    @action(detail=False, methods=["get"])
    def delayed(self, request):
        """Get all delayed shipments."""
        delayed = Shipment.objects.filter(status="delayed")
        return Response(self.get_serializer(delayed, many=True).data)


class RiskEventViewSet(viewsets.ModelViewSet):
    """API endpoint for RiskEvents."""
    queryset = RiskEvent.objects.all()
    serializer_class = RiskEventSerializer
    filterset_fields = ["type", "severity", "is_active"]
    ordering_fields = ["start_time", "confidence"]

    @action(detail=False, methods=["get"])
    def active(self, request):
        """Get all active risk events."""
        now = timezone.now()
        active = RiskEvent.objects.filter(
            is_active=True,
            start_time__lte=now,
            end_time__gte=now,
        )
        return Response(self.get_serializer(active, many=True).data)


class ReroutePlanViewSet(viewsets.ModelViewSet):
    """API endpoint for ReroutePlans."""
    queryset = ReroutePlan.objects.all()
    serializer_class = ReroutePlanSerializer
    filterset_fields = ["status", "shipment"]

    @action(detail=False, methods=["get"])
    def pending(self, request):
        """Get all pending reroute plans."""
        pending = ReroutePlan.objects.filter(status="pending_approval")
        return Response(self.get_serializer(pending, many=True).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        """Approve or reject a reroute plan."""
        plan = self.get_object()
        serializer = RerouteApprovalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        decision = serializer.validated_data["decision"]
        decided_by = serializer.validated_data["decided_by"]

        # Update plan status
        plan.status = decision
        plan.decided_by = decided_by
        plan.decided_at = timezone.now()
        plan.save()

        # Log the action
        AuditLog.objects.create(
            reroute_plan=plan,
            shipment=plan.shipment,
            action=f"reroute_{decision}",
            actor=decided_by,
            payload={"cost_uplift_pct": plan.cost_uplift_pct, "comment": serializer.validated_data.get("comment", "")},
            message=f"Reroute plan {decision} by {decided_by}",
        )

        # If approved, apply the reroute
        if decision == "approved":
            plan.shipment.current_plan = plan.new_lanes
            plan.shipment.status = "rerouted"
            plan.shipment.save()

        logger.info(
            "reroute_decision_made",
            plan_id=str(plan.id),
            decision=decision,
            decided_by=decided_by,
        )

        return Response(self.get_serializer(plan).data)


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for Audit Logs (read-only)."""
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    filterset_fields = ["action", "shipment"]
    ordering_fields = ["timestamp"]

    @action(detail=False, methods=["get"])
    def by_shipment(self, request):
        """Get audit logs for a specific shipment."""
        shipment_id = request.query_params.get("shipment_id")
        if not shipment_id:
            return Response({"error": "shipment_id required"}, status=400)

        logs = AuditLog.objects.filter(shipment_id=shipment_id)
        return Response(self.get_serializer(logs, many=True).data)


class CarrierQuoteViewSet(viewsets.ModelViewSet):
    """API endpoint for Carrier Quotes."""
    queryset = CarrierQuote.objects.all()
    serializer_class = CarrierQuoteSerializer
    filterset_fields = ["status", "shipment", "carrier_name", "is_recommended"]

    @action(detail=False, methods=["get"])
    def by_shipment(self, request):
        """Get all quotes for a specific shipment."""
        shipment_id = request.query_params.get("shipment_id")
        if not shipment_id:
            return Response({"error": "shipment_id required"}, status=400)

        quotes = CarrierQuote.objects.filter(shipment_id=shipment_id)
        return Response(self.get_serializer(quotes, many=True).data)

    @action(detail=False, methods=["get"])
    def comparison(self, request):
        """Get quotes for comparison with recommendation."""
        shipment_id = request.query_params.get("shipment_id")
        if not shipment_id:
            return Response({"error": "shipment_id required"}, status=400)

        quotes = CarrierQuote.objects.filter(shipment_id=shipment_id)
        recommended = quotes.filter(is_recommended=True).first()

        return Response({
            "quotes": self.get_serializer(quotes, many=True).data,
            "recommended_id": str(recommended.id) if recommended else None,
            "urgency_score": recommended.risk_score if recommended else 0,
        })

    @action(detail=True, methods=["post"])
    def select(self, request, pk=None):
        """Select a quote as the winner."""
        quote = self.get_object()

        # Mark all other quotes as rejected
        CarrierQuote.objects.filter(
            shipment=quote.shipment
        ).exclude(pk=pk).update(status="rejected", is_recommended=False)

        # Mark selected quote
        quote.status = "selected"
        quote.is_recommended = True
        quote.save()

        return Response(self.get_serializer(quote).data)
